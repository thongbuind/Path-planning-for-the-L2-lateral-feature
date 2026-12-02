#include "road_estimator.h"

#include <math.h>
#include <stddef.h>
#include <string.h>

#include "pp_math.h"

/* PP-TS-036: giá trị khởi đầu, cần chốt. Khi study được quyết định thì chuyển vào calibration. */
#define PP_ROAD_RHO (0.8)             /* Tương quan giữa hai ô, như curve_preview. */
#define PP_ROAD_PRIOR_VAR (1.0e-4)    /* [1/m²] Phương sai độ cong, như curve_preview. */
#define PP_ROAD_SIGMA_FIT_M (0.01)    /* Sàn nhiễu hình dạng của phép khớp vạch. */
#define PP_ROAD_SIGMA_C0_M (0.02)     /* Sàn sai số vị trí chung của một vạch. */
#define PP_ROAD_SIGMA_C1 (1.0e-3)     /* [rad] Sàn sai số hướng chung của một vạch. */
#define PP_ROAD_SIGMA_VY_MPS (0.05)   /* Software Architectural Design A.4. */
#define PP_ROAD_VY_TIME_S (1.0)       /* v_y sai kéo dài cỡ này; 1 s ra 0,05 m như A.4. */
#define PP_ROAD_SIGMA_BIAS (5.2359877559829887e-3)  /* 0,3 °/s, PP-SWR-136. */
#define PP_ROAD_BIAS_TIME_S (600.0)   /* Thời gian để bias có thể đổi một lần PP_ROAD_SIGMA_BIAS. */
#define PP_ROAD_SIGMA_E0_M (0.5)
#define PP_ROAD_SIGMA_THETA0 (0.05)
#define PP_ROAD_SIGMA_THETA_RELAX (0.02)
#define PP_ROAD_HOLD_S (0.5)          /* Thời gian đứng yên tối đa để phân định vạch tách ra. */
#define PP_ROAD_FRAME_MAX_S (0.25)    /* Tuổi tối đa của LaneModel (PP-SWR-131). */
#define PP_ROAD_RATIO_EARLY (0.5)     /* Tỉ lệ NIS để chốt sớm. */
#define PP_ROAD_RATIO (0.75)          /* Giữa hai nhóm ca chỉnh: một bên tách <= 0,70; cùng mở >= 0,81. */

#define PP_WALK_STEP_M (1.0)
#define PP_WALK_STEPS_MAX (400U)
#define PP_WALK_TOL_M (1.0e-9)
#define PP_FOOT_STEPS (6U)
#define PP_OFFSET_STEPS (2U)
#define PP_MIN_COS (0.2)              /* Đa thức y(x) không mô tả được đường quay quá gần 80°. */
#define PP_MIN_SCALE (0.1)
#define PP_MIN_OVERLAP_M (3.0)
#define PP_CUBIC_SPAN_M (10.0)
#define PP_QUAD (8U)
#define PP_MAX_TERMS (PP_CUBIC_TERMS)
#define PP_BOTH_LINES (2U)

/* Cầu phương Gauss–Legendre 8 điểm, đúng cho tích của đa thức bậc 3 và đường tới bậc 12. */
static const double GAUSS_U[PP_QUAD] = {
    -0.9602898564975363, -0.7966664774136267, -0.5255324099163290, -0.1834346424956498,
    0.1834346424956498, 0.5255324099163290, 0.7966664774136267, 0.9602898564975363};
static const double GAUSS_W[PP_QUAD] = {
    0.1012285362903763, 0.2223810344533745, 0.3137066458778873, 0.3626837833783620,
    0.3626837833783620, 0.3137066458778873, 0.2223810344533745, 0.1012285362903763};

/* Phần chênh giữa camera và dự báo, chiếu lên các đa thức Legendre mà phép khớp camera dùng. Phép
 * chiếu này đúng với mọi hình dạng đường, nên cắt bậc của camera không thành sai số đo. */
typedef struct {
    uint32_t n;
    double nu[PP_MAX_TERMS];
    double h[PP_MAX_TERMS][PP_ROAD_N];
    double r[PP_MAX_TERMS][PP_MAX_TERMS];
    double width[PP_MAX_TERMS];  /* Đạo hàm theo độ lệch của vạch so với tâm làn. */
    double end_s;                /* s nơi tâm làn có x bằng cuối đoạn đo, cùng quy ước với view_end. */
} pp_road_measure_t;

/* Đi dọc đường dự báo, kèm tích phân của hàm hình từng ô để tính Jacobian. */
typedef struct {
    double s;
    double x;
    double y;
    double theta;
    double phi[PP_ROAD_CELLS];
    double phi_x[PP_ROAD_CELLS];
    double phi_y[PP_ROAD_CELLS];
} pp_road_walk_t;

static double legendre(uint32_t k, double u)
{
    double value = 1.0;
    if (k == 1U) {
        value = u;
    } else if (k == 2U) {
        value = 0.5 * ((3.0 * u * u) - 1.0);
    } else if (k == 3U) {
        value = 0.5 * ((5.0 * u * u * u) - (3.0 * u));
    } else {
    }
    return value;
}

static double legendre_slope(uint32_t k, double u)
{
    double value = 0.0;
    if (k == 1U) {
        value = 1.0;
    } else if (k == 2U) {
        value = 3.0 * u;
    } else if (k == 3U) {
        value = 0.5 * ((15.0 * u * u) - 3.0);
    } else {
    }
    return value;
}

/* Wilson–Hilferty: ngưỡng chi bình phương n bậc ứng với k sigma một phía. */
static double gate(uint32_t n, const pp_calibration_t *cal)
{
    const double a = 2.0 / (9.0 * (double)n);
    const double root = (1.0 - a) + ((double)cal->k_jump * sqrt(a));
    return (double)n * root * root * root;
}

static void cell_at(const pp_road_t *road, double s, uint32_t *cell, double *fraction)
{
    const double pos = pp_clamp((s + road->phase) / PP_ROAD_CELL_M, 0.0, (double)(PP_ROAD_CELLS - 1U));
    uint32_t i = (uint32_t)floor(pos);
    if (i > (PP_ROAD_CELLS - 2U)) {
        i = PP_ROAD_CELLS - 2U;
    }
    *cell = i;
    *fraction = pos - (double)i;
}

static double past_at(const pp_road_t *road, uint32_t i)
{
    if (i == 0U) {
        return road->x[PP_ROAD_KAPPA];
    }
    return road->past[(i <= PP_ROAD_PAST) ? (i - 1U) : (PP_ROAD_PAST - 1U)];
}

static double kappa_at(const pp_road_t *road, double s)
{
    const double pos = (s + road->phase) / PP_ROAD_CELL_M;
    if (pos < 0.0) {
        const uint32_t i = (uint32_t)fmin(floor(-pos), (double)PP_ROAD_PAST);
        const double f = fmin(-pos - (double)i, 1.0);
        const double near_value = past_at(road, i);
        return near_value + (f * (past_at(road, i + 1U) - near_value));
    }
    uint32_t i = 0U;
    double f = 0.0;
    cell_at(road, s, &i, &f);
    const double *kappa = &road->x[PP_ROAD_KAPPA];
    return kappa[i] + (f * (kappa[i + 1U] - kappa[i]));
}

static void walk_begin(pp_road_walk_t *w, const pp_road_t *road)
{
    (void)memset(w, 0, sizeof(*w));
    w->theta = road->x[PP_ROAD_THETA];
    w->x = -road->x[PP_ROAD_E] * sin(w->theta);
    w->y = road->x[PP_ROAD_E] * cos(w->theta);
}

static void walk_by(pp_road_walk_t *w, const pp_road_t *road, double length)
{
    const double middle = w->s + (0.5 * length);
    const double kappa = kappa_at(road, middle);
    const double turn = kappa * length;
    const double theta = w->theta + (0.5 * turn);
    const double chord = length * (1.0 - ((turn * turn) / 24.0));
    const double dx = chord * cos(theta);
    const double dy = chord * sin(theta);
    if ((middle + road->phase) >= 0.0) {
        uint32_t i = 0U;
        double f = 0.0;
        cell_at(road, middle, &i, &f);
        const double weights[2] = {(1.0 - f) * length, f * length};
        for (uint32_t k = 0U; k < 2U; k++) {
            w->phi[i + k] += weights[k];
            w->phi_x[i + k] += weights[k] * (w->x + (0.5 * dx));
            w->phi_y[i + k] += weights[k] * (w->y + (0.5 * dy));
        }
    }
    w->x += dx;
    w->y += dy;
    w->theta += turn;
    w->s += length;
}

/* Đạo hàm của vị trí điểm hiện tại, chiếu lên hướng (ux, uy). */
static void walk_jacobian(const pp_road_walk_t *w, const pp_road_t *road, double ux, double uy,
                          double out[PP_ROAD_N])
{
    const double theta0 = road->x[PP_ROAD_THETA];
    out[PP_ROAD_E] = (-ux * sin(theta0)) + (uy * cos(theta0));
    out[PP_ROAD_THETA] = (-ux * w->y) + (uy * w->x);
    out[PP_ROAD_BIAS] = 0.0;
    for (uint32_t j = 0U; j < PP_ROAD_CELLS; j++) {
        out[PP_ROAD_KAPPA + j] = (-ux * ((w->y * w->phi[j]) - w->phi_y[j]))
                                 + (uy * ((w->x * w->phi[j]) - w->phi_x[j]));
    }
}

static void prior_curvature(pp_road_t *road)
{
    const double rho2 = PP_ROAD_RHO * PP_ROAD_RHO;
    for (uint32_t i = 0U; i < PP_ROAD_CELLS; i++) {
        double power = PP_ROAD_PRIOR_VAR;
        for (uint32_t j = i; j < PP_ROAD_CELLS; j++) {
            const double lag = (double)(j - i);
            const double value = power * (1.0 + ((lag * (1.0 - rho2)) / (1.0 + rho2)));
            road->p[PP_ROAD_KAPPA + i][PP_ROAD_KAPPA + j] = value;
            road->p[PP_ROAD_KAPPA + j][PP_ROAD_KAPPA + i] = value;
            power *= PP_ROAD_RHO;
        }
    }
}

void pp_road_reset(pp_road_t *road)
{
    (void)memset(road, 0, sizeof(*road));
}

static double signed_offset(const pp_ref_point_t *point)
{
    return (-point->x * sin(point->theta)) + (point->y * cos(point->theta));
}

bool pp_road_agrees(const pp_road_t *road, const pp_reference_line_t *ref, const pp_calibration_t *cal)
{
    pp_ref_walker_t walker;
    pp_ref_point_t point;
    if (!road->valid || !ref->valid) {
        return false;
    }
    pp_ref_walk_begin(&walker, ref, &point);
    const double variance = road->p[PP_ROAD_E][PP_ROAD_E]
                            + ((double)cal->sigma_mem0 * (double)cal->sigma_mem0);
    return fabs(signed_offset(&point) - road->x[PP_ROAD_E]) <= ((double)cal->k_jump * sqrt(variance));
}

void pp_road_start(pp_road_t *road, const pp_reference_line_t *ref)
{
    /* Bias là của cảm biến, không phải của đường, nên giữ qua lần bắt đầu lại. Độ chắc chắn thì không. */
    const double bias = (isfinite(road->x[PP_ROAD_BIAS]) != 0) ? road->x[PP_ROAD_BIAS] : 0.0;
    pp_ref_walker_t walker;
    pp_ref_point_t point;
    pp_road_reset(road);
    road->x[PP_ROAD_BIAS] = bias;
    if (!ref->valid) {
        return;
    }
    pp_ref_walk_begin(&walker, ref, &point);
    road->x[PP_ROAD_E] = signed_offset(&point);
    road->x[PP_ROAD_THETA] = point.theta;
    /* Độ cong của T2 chỉ là điểm tuyến tính hóa; hiệp phương sai vẫn là của đường chưa biết. */
    for (uint32_t j = 0U; j < PP_ROAD_CELLS; j++) {
        pp_ref_walk_to(&walker, (double)j * PP_ROAD_CELL_M, &point);
        road->x[PP_ROAD_KAPPA + j] = point.kappa;
    }
    for (uint32_t i = 0U; i < PP_ROAD_PAST; i++) {
        road->past[i] = road->x[PP_ROAD_KAPPA];
    }
    prior_curvature(road);
    road->p[PP_ROAD_E][PP_ROAD_E] = PP_ROAD_SIGMA_E0_M * PP_ROAD_SIGMA_E0_M;
    road->p[PP_ROAD_THETA][PP_ROAD_THETA] = PP_ROAD_SIGMA_THETA0 * PP_ROAD_SIGMA_THETA0;
    road->p[PP_ROAD_BIAS][PP_ROAD_BIAS] = PP_ROAD_SIGMA_BIAS * PP_ROAD_SIGMA_BIAS;
    road->seen_s = fmax(0.0, ref->view_end);
    road->width = ref->width;
    road->valid = true;
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        road->valid = road->valid && (isfinite(road->x[i]) != 0);
    }
}

static void shift_cell(pp_road_t *road)
{
    const double a = 2.0 * PP_ROAD_RHO;
    const double b = -PP_ROAD_RHO * PP_ROAD_RHO;
    const uint32_t first = PP_ROAD_KAPPA;
    const uint32_t last = PP_ROAD_N - 1U;
    const size_t moved = (PP_ROAD_CELLS - 1U) * sizeof(double);

    (void)memmove(&road->past[1], &road->past[0], (PP_ROAD_PAST - 1U) * sizeof(double));
    road->past[0] = road->x[first];
    (void)memmove(&road->x[first], &road->x[first + 1U], moved);
    road->x[last] = (a * road->x[last - 1U]) + (b * road->x[last - 2U]);
    for (uint32_t i = 0U; i < first; i++) {
        (void)memmove(&road->p[i][first], &road->p[i][first + 1U], moved);
    }
    for (uint32_t i = first; i < last; i++) {
        (void)memcpy(road->p[i], road->p[i + 1U], first * sizeof(double));
        (void)memcpy(&road->p[i][first], &road->p[i + 1U][first + 1U], moved);
    }
    for (uint32_t i = 0U; i < last; i++) {
        const double value = (a * road->p[i][last - 1U]) + (b * road->p[i][last - 2U]);
        road->p[i][last] = value;
        road->p[last][i] = value;
    }
    const double left = 1.0 + b;
    road->p[last][last] = (a * road->p[last - 1U][last]) + (b * road->p[last - 2U][last])
                          + (PP_ROAD_PRIOR_VAR * left * left * left / (1.0 - b));
}

static bool finite_state(const pp_road_t *road)
{
    bool ok = true;
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        ok = ok && (isfinite(road->x[i]) != 0) && (road->p[i][i] > 0.0)
             && (isfinite(road->p[i][i]) != 0);
    }
    return ok;
}

void pp_road_predict(pp_road_t *road, const pp_motion_t *motion, double dt,
                     const pp_calibration_t *cal)
{
    if (!road->valid) {
        return;
    }
    if ((isfinite(motion->dx) == 0) || (isfinite(motion->dy) == 0) || (isfinite(motion->dyaw) == 0)
        || !(dt >= 0.0) || (isfinite(dt) == 0)) {
        road->valid = false;
        return;
    }
    pp_road_walk_t w;
    walk_begin(&w, road);
    for (uint32_t i = 0U; i < PP_FOOT_STEPS; i++) {
        const double c = cos(w.theta);
        const double sn = sin(w.theta);
        const double along = ((motion->dx - w.x) * c) + ((motion->dy - w.y) * sn);
        const double across = (-(motion->dx - w.x) * sn) + ((motion->dy - w.y) * c);
        walk_by(&w, road, along / fmax(PP_MIN_SCALE, 1.0 - (kappa_at(road, w.s) * across)));
    }
    const double c = cos(w.theta);
    const double sn = sin(w.theta);
    const double e = (-(w.x - motion->dx) * sn) + ((w.y - motion->dy) * c);
    const double kappa = kappa_at(road, w.s);

    /* Ở chân đường vuông góc, e chỉ đổi theo pháp tuyến; hướng đổi thêm vì chân trượt theo đường. */
    double row_e[PP_ROAD_N];
    double row_theta[PP_ROAD_N];
    walk_jacobian(&w, road, -sn, c, row_e);
    walk_jacobian(&w, road, c, sn, row_theta);
    const double slide = -kappa / fmax(PP_MIN_SCALE, 1.0 + (kappa * e));
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        const double turn = (i >= PP_ROAD_KAPPA) ? w.phi[i - PP_ROAD_KAPPA]
                            : ((i == PP_ROAD_THETA) ? 1.0 : 0.0);
        row_theta[i] = turn + (slide * (row_theta[i] + (e * turn)));
    }
    row_theta[PP_ROAD_BIAS] += dt;

    double cov_e[PP_ROAD_N];
    double cov_theta[PP_ROAD_N];
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        cov_e[i] = 0.0;
        cov_theta[i] = 0.0;
        for (uint32_t j = 0U; j < PP_ROAD_N; j++) {
            cov_e[i] += road->p[i][j] * row_e[j];
            cov_theta[i] += road->p[i][j] * row_theta[j];
        }
    }
    double ee = 0.0;
    double et = 0.0;
    double tt = 0.0;
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        ee += row_e[i] * cov_e[i];
        et += row_e[i] * cov_theta[i];
        tt += row_theta[i] * cov_theta[i];
    }
    for (uint32_t i = PP_ROAD_BIAS; i < PP_ROAD_N; i++) {
        road->p[PP_ROAD_E][i] = cov_e[i];
        road->p[i][PP_ROAD_E] = cov_e[i];
        road->p[PP_ROAD_THETA][i] = cov_theta[i];
        road->p[i][PP_ROAD_THETA] = cov_theta[i];
    }
    road->p[PP_ROAD_E][PP_ROAD_E] = ee
        + (PP_ROAD_SIGMA_VY_MPS * PP_ROAD_SIGMA_VY_MPS * PP_ROAD_VY_TIME_S * dt);
    road->p[PP_ROAD_E][PP_ROAD_THETA] = et;
    road->p[PP_ROAD_THETA][PP_ROAD_E] = et;
    const double yaw_noise = (double)cal->sigma_r * dt;
    road->p[PP_ROAD_THETA][PP_ROAD_THETA] = tt + (yaw_noise * yaw_noise);
    road->p[PP_ROAD_BIAS][PP_ROAD_BIAS] += PP_ROAD_SIGMA_BIAS * PP_ROAD_SIGMA_BIAS * dt
                                           / PP_ROAD_BIAS_TIME_S;
    for (uint32_t i = PP_ROAD_KAPPA; i < PP_ROAD_N; i++) {
        road->p[i][i] += (double)cal->q_kappa * fabs(w.s);
    }

    road->x[PP_ROAD_THETA] = w.theta - (motion->dyaw - (road->x[PP_ROAD_BIAS] * dt));
    road->x[PP_ROAD_E] = e;
    road->phase += w.s;
    road->seen_s -= w.s;
    road->frame_s += dt;
    for (uint32_t i = 0U; (i < PP_ROAD_CELLS) && (road->phase >= PP_ROAD_CELL_M); i++) {
        shift_cell(road);
        road->phase -= PP_ROAD_CELL_M;
    }
    /* Xe chỉ chạy tiến: lùi hoặc nhảy xa hơn cả lưới là dữ liệu hỏng. */
    road->valid = (road->phase < PP_ROAD_CELL_M) && (road->phase > -PP_ROAD_CELL_M)
                  && finite_state(road);
}

/* Sai số của một vạch. Phương sai c3 (khớp bậc 3) hoặc c2 (bậc 2) cho biết nhiễu của phép khớp; phần
 * phương sai c0, c1 mà nhiễu đó không giải thích được là sai số chung của cả vạch. */
static void line_noise(const pp_boundary_t *b, double *fit, double *common_c0, double *common_c1)
{
    const double m = 0.5 * (b->view_start + b->view_end);
    const double h = 0.5 * (b->view_end - b->view_start);
    const double h2 = h * h;
    const double u0 = -m / h;
    double var = 0.0;
    if (b->terms == 4U) {
        var = b->variance[3] * h2 * h2 * h2 / 43.75;
    } else if (b->terms == 3U) {
        var = b->variance[2] * h2 * h2 / 11.25;
    } else {
    }
    double fit_c0 = 0.0;
    double fit_c1 = 0.0;
    for (uint32_t k = 0U; k < b->terms; k++) {
        const double slope = legendre_slope(k, u0) / h;
        const double value = legendre(k, u0);
        fit_c0 += ((2.0 * (double)k) + 1.0) * value * value * var;
        fit_c1 += ((2.0 * (double)k) + 1.0) * slope * slope * var;
    }
    *fit = fmax(var, PP_ROAD_SIGMA_FIT_M * PP_ROAD_SIGMA_FIT_M);
    *common_c0 = fmax(b->variance[0] - fit_c0, PP_ROAD_SIGMA_C0_M * PP_ROAD_SIGMA_C0_M);
    *common_c1 = fmax(b->variance[1] - fit_c1, PP_ROAD_SIGMA_C1 * PP_ROAD_SIGMA_C1);
}

/* Đi tới điểm mà vạch lệch offset so với tâm làn có hoành độ x. */
static bool walk_to_x(pp_road_walk_t *w, const pp_road_t *road, double x, double offset)
{
    for (uint32_t i = 0U; i < PP_WALK_STEPS_MAX; i++) {
        const double c = cos(w->theta);
        if (!(c >= PP_MIN_COS)) {
            return false;
        }
        const double remaining = (x - (w->x - (offset * sin(w->theta))))
                                 / fmax(PP_MIN_SCALE, c * (1.0 - (kappa_at(road, w->s) * offset)));
        if (fabs(remaining) <= PP_WALK_TOL_M) {
            return true;
        }
        walk_by(w, road, pp_clamp(remaining, -PP_WALK_STEP_M, PP_WALK_STEP_M));
    }
    return false;
}

/* So vạch b, lệch offset so với tâm làn, trên đoạn [lo, hi] của nó. */
static bool measure(const pp_road_t *road, const pp_boundary_t *b, double lo, double hi,
                    double offset, pp_road_measure_t *out)
{
    const double m = 0.5 * (lo + hi);
    const double h = 0.5 * (hi - lo);
    bool ok = (h > 0.0) && (b->view_end > b->view_start) && (b->terms >= 2U)
              && (b->terms <= PP_MAX_TERMS) && (isfinite(hi) != 0) && (isfinite(lo) != 0);
    for (uint32_t k = 0U; k < PP_CUBIC_TERMS; k++) {
        ok = ok && (isfinite(b->poly.c[k]) != 0) && (isfinite(b->variance[k]) != 0)
             && (b->variance[k] >= 0.0);
    }
    (void)memset(out, 0, sizeof(*out));
    if (!ok) {
        return false;
    }
    out->n = b->terms;

    pp_road_walk_t w;
    walk_begin(&w, road);
    for (uint32_t q = 0U; q < PP_QUAD; q++) {
        const double x = m + (h * GAUSS_U[q]);
        if (!walk_to_x(&w, road, x, offset)) {
            return false;
        }
        const double c = cos(w.theta);
        double row[PP_ROAD_N];
        walk_jacobian(&w, road, -sin(w.theta), c, row);
        const double residual = pp_cubic_value(&b->poly, x) - (w.y + (offset * c));
        for (uint32_t k = 0U; k < out->n; k++) {
            const double weight = ((double)k + 0.5) * GAUSS_W[q] * legendre(k, GAUSS_U[q]);
            out->nu[k] += weight * residual;
            out->width[k] += weight / c;
            for (uint32_t j = 0U; j < PP_ROAD_N; j++) {
                out->h[k][j] += (weight / c) * row[j];
            }
        }
    }

    /* Trong cua gắt, tâm làn có thể quay gần vuông góc trước khi tới hi; khi đó dừng ở điểm xa nhất. */
    (void)walk_to_x(&w, road, hi, 0.0);
    out->end_s = w.s;

    double fit = 0.0;
    double common_c0 = 0.0;
    double common_c1 = 0.0;
    line_noise(b, &fit, &common_c0, &common_c1);
    for (uint32_t k = 0U; k < out->n; k++) {
        out->r[k][k] = ((2.0 * (double)k) + 1.0) * fit;
    }
    out->r[0][0] += common_c0 + (common_c1 * m * m);
    out->r[0][1] += common_c1 * m * h;
    out->r[1][0] += common_c1 * m * h;
    out->r[1][1] += common_c1 * h * h;
    return true;
}

void pp_road_compare(const pp_road_t *road, pp_boundary_t *b)
{
    pp_road_measure_t z;
    double offset = 0.0;
    (void)memset(&b->road_diff, 0, sizeof(b->road_diff));
    b->road_diff_valid = road->valid && b->present;
    bool ok = b->road_diff_valid;
    for (uint32_t i = 0U; ok && (i < PP_OFFSET_STEPS); i++) {
        ok = measure(road, b, b->view_start, b->view_end, offset, &z);
        offset += ok ? (z.nu[0] / z.width[0]) : 0.0;
    }
    if (ok) {
        const double m = 0.5 * (b->view_start + b->view_end);
        const double h = 0.5 * (b->view_end - b->view_start);
        const double a1 = (z.nu[1] - (1.5 * z.nu[3])) / h;
        const double a2 = 1.5 * z.nu[2] / (h * h);
        const double a3 = 2.5 * z.nu[3] / (h * h * h);
        b->road_diff.c[0] = (z.nu[0] - (0.5 * z.nu[2])) - (m * (a1 - (m * (a2 - (m * a3)))));
        b->road_diff.c[1] = a1 - (m * ((2.0 * a2) - (3.0 * a3 * m)));
        b->road_diff.c[2] = a2 - (3.0 * a3 * m);
        b->road_diff.c[3] = a3;
    }
}

/* Nghịch đảo ma trận n×n, phần còn lại của ma trận 4×4 là đơn vị. */
static bool invert(const pp_mat4_t *in, uint32_t n, pp_mat4_t *out)
{
    pp_mat4_t full;
    bool ok = true;
    for (uint32_t i = 0U; i < PP_MAX_TERMS; i++) {
        for (uint32_t j = 0U; j < PP_MAX_TERMS; j++) {
            full.m[i][j] = ((i < n) && (j < n)) ? in->m[i][j] : ((i == j) ? in->m[0][0] : 0.0);
        }
    }
    for (uint32_t j = 0U; ok && (j < PP_MAX_TERMS); j++) {
        double unit[PP_CUBIC_TERMS] = {0.0};
        double column[PP_CUBIC_TERMS] = {0.0};
        unit[j] = 1.0;
        ok = pp_solve4(&full, unit, column);
        for (uint32_t i = 0U; ok && (i < PP_MAX_TERMS); i++) {
            out->m[i][j] = column[i];
        }
    }
    return ok;
}

static double quadratic(const pp_mat4_t *a, const double v[PP_MAX_TERMS], uint32_t n)
{
    double sum = 0.0;
    for (uint32_t i = 0U; i < n; i++) {
        for (uint32_t j = 0U; j < n; j++) {
            sum += v[i] * a->m[i][j] * v[j];
        }
    }
    return sum;
}

typedef struct {
    double ph[PP_ROAD_N][PP_MAX_TERMS];
    pp_mat4_t inverse;
    double nis;
} pp_road_innovation_t;

/* Hiệp phương sai của phép đo z dự báo từ road: H P Hᵀ + R. */
static void predicted_cov(const pp_road_t *road, const pp_road_measure_t *z,
                          double ph[PP_ROAD_N][PP_MAX_TERMS], pp_mat4_t *total)
{
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        for (uint32_t k = 0U; k < z->n; k++) {
            double sum = 0.0;
            for (uint32_t j = 0U; j < PP_ROAD_N; j++) {
                sum += road->p[i][j] * z->h[k][j];
            }
            ph[i][k] = sum;
        }
    }
    for (uint32_t a = 0U; a < z->n; a++) {
        for (uint32_t b = 0U; b < z->n; b++) {
            total->m[a][b] = z->r[a][b];
            for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
                total->m[a][b] += z->h[a][i] * ph[i][b];
            }
        }
    }
}

static bool innovate(const pp_road_t *road, const pp_road_measure_t *z, pp_road_innovation_t *out)
{
    pp_mat4_t total;
    predicted_cov(road, z, out->ph, &total);
    const bool ok = invert(&total, z->n, &out->inverse);
    out->nis = ok ? quadratic(&out->inverse, z->nu, z->n) : INFINITY;
    return ok && (isfinite(out->nis) != 0) && (out->nis >= 0.0);
}

/* Phép đo vượt ngưỡng vẫn được dùng nhưng nới nhiễu để NIS về đúng ngưỡng, nên một frame xấu chỉ kéo
 * được một đoạn có chặn. */
static bool apply(pp_road_t *road, const pp_road_measure_t *z, const pp_calibration_t *cal)
{
    pp_road_innovation_t v;
    if (!innovate(road, z, &v)) {
        return false;
    }
    const double limit = gate(z->n, cal);
    const double scale = (v.nis > limit) ? (limit / v.nis) : 1.0;
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        double gain[PP_MAX_TERMS];
        for (uint32_t b = 0U; b < z->n; b++) {
            gain[b] = 0.0;
            for (uint32_t a = 0U; a < z->n; a++) {
                gain[b] += scale * v.ph[i][a] * v.inverse.m[a][b];
            }
            road->x[i] += gain[b] * z->nu[b];
        }
        for (uint32_t j = 0U; j <= i; j++) {
            for (uint32_t b = 0U; b < z->n; b++) {
                road->p[i][j] -= gain[b] * v.ph[j][b];
            }
            road->p[j][i] = road->p[i][j];
        }
    }
    road->conflict_s = (v.nis > limit) ? (road->conflict_s + road->frame_s) : 0.0;
    road->blind_s = 0.0;
    return true;
}

static bool apply_line(pp_road_t *road, const pp_boundary_t *b, double offset, double var_offset,
                       const pp_calibration_t *cal)
{
    pp_road_measure_t z;
    bool ok = measure(road, b, b->view_start, b->view_end, offset, &z);
    if (ok) {
        for (uint32_t i = 0U; i < z.n; i++) {
            for (uint32_t j = 0U; j < z.n; j++) {
                z.r[i][j] += var_offset * z.width[i] * z.width[j];
            }
        }
        ok = apply(road, &z, cal);
    }
    if (ok) {
        road->seen_s = fmax(road->seen_s, z.end_s);
    }
    return ok;
}

/* Sau khi đã cập nhật theo vạch sai, giữ giá trị nhưng bỏ độ chắc chắn về hình dạng. */
static void relax(pp_road_t *road)
{
    for (uint32_t i = 0U; i < PP_ROAD_KAPPA; i++) {
        for (uint32_t j = PP_ROAD_KAPPA; j < PP_ROAD_N; j++) {
            road->p[i][j] = 0.0;
            road->p[j][i] = 0.0;
        }
    }
    prior_curvature(road);
    road->p[PP_ROAD_THETA][PP_ROAD_THETA] += PP_ROAD_SIGMA_THETA_RELAX * PP_ROAD_SIGMA_THETA_RELAX;
}

static void clear_selection(pp_road_t *road)
{
    road->suspect[0] = false;
    road->suspect[1] = false;
    road->settled = false;
    road->hold_s = 0.0;
    road->nis[0] = 0.0;
    road->nis[1] = 0.0;
}

bool pp_road_change_lane(pp_road_t *road, bool leftward, const pp_calibration_t *cal)
{
    const double shift = leftward ? road->width : -road->width;
    const double e = road->x[PP_ROAD_E] + shift;
    const double slack = (double)cal->k_jump * sqrt(fmax(0.0, road->p[PP_ROAD_E][PP_ROAD_E]));
    /* Làn mới phải chứa xe, theo định nghĩa của làn mình. */
    if (!road->valid || !(fabs(e) <= ((0.5 * road->width) + slack))) {
        return false;
    }
    road->x[PP_ROAD_E] = e;
    road->p[PP_ROAD_E][PP_ROAD_E] += (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
    /* Đường song song cách shift về bên trái có độ cong kappa / (1 - kappa * shift). */
    for (uint32_t i = PP_ROAD_KAPPA; i < PP_ROAD_N; i++) {
        road->x[i] /= fmax(PP_MIN_SCALE, 1.0 - (road->x[i] * shift));
    }
    for (uint32_t i = 0U; i < PP_ROAD_PAST; i++) {
        road->past[i] /= fmax(PP_MIN_SCALE, 1.0 - (road->past[i] * shift));
    }
    clear_selection(road);
    for (uint32_t i = 0U; i < 2U; i++) {
        road->flaring_s[i] = 0.0;
        road->absent_s[i] = 0.0;
    }
    road->parallel_s = 0.0;
    road->conflict_s = 0.0;
    return true;
}

/* Trung bình hai vạch không phụ thuộc bề rộng làn. Ghi phép đo trung bình vào z[0]. */
static void average_lines(pp_road_measure_t z[2])
{
    z[0].n = (z[0].n < z[1].n) ? z[0].n : z[1].n;
    for (uint32_t i = 0U; i < z[0].n; i++) {
        z[0].nu[i] = 0.5 * (z[0].nu[i] + z[1].nu[i]);
        for (uint32_t j = 0U; j < PP_ROAD_N; j++) {
            z[0].h[i][j] = 0.5 * (z[0].h[i][j] + z[1].h[i][j]);
        }
        for (uint32_t j = 0U; j < z[0].n; j++) {
            z[0].r[i][j] = 0.25 * (z[0].r[i][j] + z[1].r[i][j]);
        }
    }
}

static bool apply_mean(pp_road_t *road, pp_road_measure_t z[2], const pp_calibration_t *cal)
{
    average_lines(z);
    const bool ok = apply(road, &z[0], cal);
    if (ok) {
        road->seen_s = fmax(road->seen_s, fmin(z[0].end_s, z[1].end_s));
    }
    return ok;
}

/* Đoạn chung của hai vạch đủ dài để so. */
static bool overlap(const pp_boundary_t *left, const pp_boundary_t *right, double *lo, double *hi)
{
    *lo = fmax(left->view_start, right->view_start);
    *hi = fmin(left->view_end, right->view_end);
    const double shorter = fmin(left->view_end - left->view_start, right->view_end - right->view_start);
    return (*hi - *lo) >= fmax(PP_MIN_OVERLAP_M, 0.5 * shorter);
}

/* Khe giữa hai vạch mở ra so với bề rộng đã nhớ. Chỉ dùng nhiễu đo, không dùng hiệp phương sai của
 * đường, nên không phụ thuộc đường đang đúng hay sai. */
static bool gap_opens(const pp_road_measure_t *left, const pp_road_measure_t *right,
                      const pp_calibration_t *cal)
{
    const uint32_t n = (left->n < right->n) ? left->n : right->n;
    const double var_width = (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
    double gap[PP_MAX_TERMS] = {0.0};
    pp_mat4_t total;
    double end = 0.0;
    pp_mat4_t inverse;
    for (uint32_t i = 0U; i < n; i++) {
        gap[i] = left->nu[i] - right->nu[i];
        end += gap[i];  /* Mọi đa thức Legendre bằng 1 ở cuối đoạn. */
        for (uint32_t j = 0U; j < n; j++) {
            total.m[i][j] = left->r[i][j] + right->r[i][j]
                            + (var_width * left->width[i] * left->width[j]);
        }
    }
    return (end > 0.0) && invert(&total, n, &inverse)
           && (quadratic(&inverse, gap, n) > gate(n, cal));
}

/* Trả true khi phải đứng yên chờ phân định. */
static bool select_line(pp_road_t *road, const pp_road_measure_t z[2], const pp_calibration_t *cal)
{
    if (!gap_opens(&z[0], &z[1], cal)) {
        road->parallel_s += road->frame_s;
        const bool decided = road->suspect[0] || road->suspect[1] || road->settled;
        if (!decided || (road->parallel_s >= PP_ROAD_HOLD_S)) {
            clear_selection(road);
        }
        return false;
    }
    road->parallel_s = 0.0;
    if (road->suspect[0] || road->suspect[1]) {
        return false;
    }
    if (!road->settled) {
        const uint32_t n = (z[0].n < z[1].n) ? z[0].n : z[1].n;
        pp_road_innovation_t v[2];
        if (!innovate(road, &z[0], &v[0]) || !innovate(road, &z[1], &v[1])) {
            return true;
        }
        const double step = fmax(road->frame_s, 1.0e-3);
        road->hold_s += step;
        road->nis[0] += step * v[0].nis;
        road->nis[1] += step * v[1].nis;
        const bool timeout = road->hold_s >= (PP_ROAD_HOLD_S - 1.0e-9);
        const double high = fmax(road->nis[0], road->nis[1]);
        const double low = fmin(road->nis[0], road->nis[1]);
        if ((high > (road->hold_s * gate(n, cal)))
            && (low < ((timeout ? PP_ROAD_RATIO : PP_ROAD_RATIO_EARLY) * high))) {
            road->suspect[0] = road->nis[0] > road->nis[1];
            road->suspect[1] = !road->suspect[0];
            return false;
        }
        if (!timeout) {
            return true;
        }
        road->settled = true;
    }
    /* Cờ loe của T2 nhiễu ở ngưỡng, nên phải bật ở đúng một bên trong suốt thời gian phân định. */
    for (uint32_t i = 0U; i < 2U; i++) {
        if (road->flaring_s[i] >= (PP_ROAD_HOLD_S - 1.0e-9)) {
            road->suspect[i] = true;
            relax(road);
            break;
        }
    }
    return false;
}

/* Vạch dùng khi thấy cả hai. Khe mở chậm có thể chưa vượt ngưỡng ở từng frame, nên nếu T2 đánh dấu
 * đúng một vạch đang loe thì dùng ngay vạch kia. Cờ sai ở đầu cua ít hại vì hai vạch cùng cong. */
static uint32_t chosen_line(const pp_road_t *road, const bool flaring[2])
{
    uint32_t keep = PP_BOTH_LINES;
    if (road->suspect[0] || road->suspect[1]) {
        keep = road->suspect[0] ? 1U : 0U;
    } else if (flaring[0] != flaring[1]) {
        keep = flaring[0] ? 1U : 0U;
    } else {
    }
    return keep;
}

static bool update_pair(pp_road_t *road, const pp_road_frame_t *frame, double lo, double hi,
                        const pp_calibration_t *cal)
{
    const pp_boundary_t *const *side = frame->side;
    pp_road_measure_t z[2];
    if (!measure(road, side[0], lo, hi, 0.5 * road->width, &z[0])
        || !measure(road, side[1], lo, hi, -0.5 * road->width, &z[1])) {
        return false;
    }
    if (select_line(road, z, cal)) {
        return true;
    }
    const uint32_t keep = chosen_line(road, frame->flaring);
    if (keep != PP_BOTH_LINES) {
        const double var_width = 0.25 * (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
        return apply_line(road, side[keep], (keep == 0U) ? (0.5 * road->width) : (-0.5 * road->width),
                          var_width, cal);
    }
    return apply_mean(road, z, cal);
}

static void update_current(pp_road_t *road, const pp_road_frame_t *frame, const pp_calibration_t *cal)
{
    if (!road->valid) {
        return;
    }
    if (road->frame_s > PP_ROAD_FRAME_MAX_S) {
        /* Không phải hai frame liên tiếp, ví dụ sau khi T2 giữ đường: không tính là bằng chứng. */
        road->frame_s = PP_ROAD_FRAME_MAX_S;
        road->flaring_s[0] = 0.0;
        road->flaring_s[1] = 0.0;
    }
    road->blind_s += road->frame_s;
    for (uint32_t i = 0U; i < 2U; i++) {
        const bool only = frame->flaring[i] && !frame->flaring[1U - i];
        road->flaring_s[i] = only ? (road->flaring_s[i] + road->frame_s) : 0.0;
        road->absent_s[i] = (frame->side[i] == NULL) ? (road->absent_s[i] + road->frame_s) : 0.0;
        if (road->absent_s[i] > (double)cal->T_confirm) {
            road->suspect[i] = false;
        }
    }
    const bool undecided = (road->hold_s > 0.0) && !road->settled;
    if (!undecided && !road->suspect[0] && !road->suspect[1] && (frame->width > 0.0)) {
        road->width = frame->width;
    }

    const pp_boundary_t *left = frame->side[0];
    const pp_boundary_t *right = frame->side[1];
    bool used = false;
    if ((left != NULL) && (right != NULL)) {
        const double lo = fmax(left->view_start, right->view_start);
        const double hi = fmin(left->view_end, right->view_end);
        const double shorter = fmin(left->view_end - left->view_start,
                                    right->view_end - right->view_start);
        if ((hi - lo) >= fmax(PP_MIN_OVERLAP_M, 0.5 * shorter)) {
            used = update_pair(road, frame, lo, hi, cal);
        }
    }
    if (!used) {
        const double var_width = 0.25 * (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
        const uint32_t keep = ((left != NULL) && (right != NULL)) ? chosen_line(road, frame->flaring)
                                                                  : PP_BOTH_LINES;
        for (uint32_t i = 0U; i < 2U; i++) {
            const bool dropped = road->suspect[i] || ((keep != PP_BOTH_LINES) && (keep != i));
            if ((frame->side[i] != NULL) && !dropped) {
                (void)apply_line(road, frame->side[i], (i == 0U) ? (0.5 * road->width) : (-0.5 * road->width),
                                 var_width, cal);
            }
        }
        if ((left == NULL) && (right == NULL) && (frame->centre != NULL)) {
            (void)apply_line(road, frame->centre, 0.0, 0.0, cal);
        }
    }
    road->frame_s = 0.0;
    road->valid = finite_state(road);
}

/* Cập nhật bằng mọi vạch được đưa vào, không chọn vạch (PP-TS-037 V1, V2). */
static void update_plain(pp_road_t *road, const pp_boundary_t *left, const pp_boundary_t *right,
                         const pp_road_frame_t *frame, const pp_calibration_t *cal)
{
    if (!road->valid) {
        return;
    }
    road->frame_s = fmin(road->frame_s, PP_ROAD_FRAME_MAX_S);
    road->blind_s += road->frame_s;
    if (frame->width > 0.0) {
        road->width = frame->width;
    }
    bool used = false;
    double lo = 0.0;
    double hi = 0.0;
    if ((left != NULL) && (right != NULL) && overlap(left, right, &lo, &hi)) {
        pp_road_measure_t z[2];
        used = measure(road, left, lo, hi, 0.5 * road->width, &z[0])
               && measure(road, right, lo, hi, -0.5 * road->width, &z[1]) && apply_mean(road, z, cal);
    }
    if (!used) {
        const double var_width = 0.25 * (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
        if (left != NULL) {
            (void)apply_line(road, left, 0.5 * road->width, var_width, cal);
        }
        if (right != NULL) {
            (void)apply_line(road, right, -0.5 * road->width, var_width, cal);
        }
        if ((left == NULL) && (right == NULL) && (frame->centre != NULL)) {
            (void)apply_line(road, frame->centre, 0.0, 0.0, cal);
        }
    }
    road->frame_s = 0.0;
    road->valid = finite_state(road);
}

void pp_road_update_flag(pp_road_t *road, const pp_road_frame_t *frame, const pp_calibration_t *cal)
{
    const pp_boundary_t *side[2] = {frame->side[0], frame->side[1]};
    if ((side[0] != NULL) && (side[1] != NULL) && (frame->flaring[0] != frame->flaring[1])) {
        side[frame->flaring[0] ? 0U : 1U] = NULL;
    }
    update_plain(road, side[0], side[1], frame, cal);
}

void pp_road_update(pp_road_t *road, const pp_road_frame_t *frame, const pp_calibration_t *cal)
{
    /* Hằng lúc biên dịch; viết bằng if để mọi phương án đều được biên dịch và kiểm cảnh báo. */
    if (PP_ROAD_SELECT_MODE == PP_ROAD_SELECT_FLAG) {
        pp_road_update_flag(road, frame, cal);
    } else {
        update_current(road, frame, cal);
    }
}

/* PP-TS-037 V1. */
#define PP_HYP_SPEED_MIN_MPS (1.0)  /* Chặn chia cho tốc độ khi xe gần đứng yên. */
#define PP_HYP_FLAG_LOG (0.69314718055994531)  /* ln 2: cờ loe nghiêng tỉ số hai giả thuyết một vạch. */
#define PP_LOG_2PI (1.8378770664093453)

void pp_road_hyps_reset(pp_road_hyps_t *hyps)
{
    (void)memset(hyps, 0, sizeof(*hyps));
}

/* Log của xác suất đổi giả thuyết trong một frame: sàn và độ trễ của việc chọn. */
static double switch_cost(double dt, const pp_calibration_t *cal)
{
    return -log((double)cal->road_hyp_switch_per_s * fmax(dt, 1.0e-3));
}

void pp_road_hyps_seed(pp_road_hyps_t *hyps, const pp_road_t *road, const pp_calibration_t *cal)
{
    const double floor_score = -switch_cost(PP_ROAD_FRAME_MAX_S, cal);
    for (uint32_t k = 0U; k < PP_ROAD_HYPS; k++) {
        hyps->hyp[k] = *road;
        hyps->score[k] = (k == PP_ROAD_H2) ? 0.0 : floor_score;
    }
    hyps->best = PP_ROAD_H2;
}

static void hyps_invalidate(pp_road_hyps_t *hyps)
{
    for (uint32_t k = 0U; k < PP_ROAD_HYPS; k++) {
        hyps->hyp[k].valid = false;
    }
}

void pp_road_hyps_predict(pp_road_hyps_t *hyps, pp_road_t *out, const pp_motion_t *motion, double dt,
                          const pp_calibration_t *cal)
{
    if (!out->valid) {
        hyps_invalidate(hyps);
        return;
    }
    for (uint32_t k = 0U; k < PP_ROAD_HYPS; k++) {
        pp_road_predict(&hyps->hyp[k], motion, dt, cal);
    }
    if (dt > 0.0) {
        const double speed = sqrt((motion->dx * motion->dx) + (motion->dy * motion->dy)) / dt;
        hyps->speed = (isfinite(speed) != 0) ? speed : hyps->speed;
    }
    *out = hyps->hyp[hyps->best];
}

/* Log mật độ Gauss của v với hiệp phương sai s (n×n), qua Cholesky. */
static bool gauss_log(const pp_mat4_t *s, const double v[PP_MAX_TERMS], uint32_t n, double *out)
{
    double l[PP_MAX_TERMS][PP_MAX_TERMS] = {{0.0}};
    double y[PP_MAX_TERMS] = {0.0};
    double log_det = 0.0;
    double q = 0.0;
    bool ok = true;
    for (uint32_t i = 0U; ok && (i < n); i++) {
        for (uint32_t j = 0U; ok && (j <= i); j++) {
            double sum = s->m[i][j];
            for (uint32_t k = 0U; k < j; k++) {
                sum -= l[i][k] * l[j][k];
            }
            if (i == j) {
                ok = (sum > 0.0) && (isfinite(sum) != 0);
                l[i][i] = ok ? sqrt(sum) : 1.0;
                log_det += 2.0 * log(l[i][i]);
            } else {
                l[i][j] = sum / l[j][j];
            }
        }
    }
    for (uint32_t i = 0U; ok && (i < n); i++) {
        double sum = v[i];
        for (uint32_t k = 0U; k < i; k++) {
            sum -= l[i][k] * y[k];
        }
        y[i] = sum / l[i][i];
        q += y[i] * y[i];
    }
    *out = -0.5 * (q + log_det + ((double)n * PP_LOG_2PI));
    return ok && (isfinite(*out) != 0);
}

/* Log độ hợp lý của phép đo z theo đường dự báo của road. */
static bool line_log(const pp_road_t *road, const pp_road_measure_t *z, double *out)
{
    double ph[PP_ROAD_N][PP_MAX_TERMS];
    pp_mat4_t total;
    predicted_cov(road, z, ph, &total);
    return gauss_log(&total, z->nu, z->n, out);
}

/* Một vạch theo giả thuyết chỉ tin vạch đó, trên đoạn [lo, hi] chung với vạch kia. */
static bool single_log(const pp_road_t *road, const pp_boundary_t *b, double lo, double hi, double offset,
                       uint32_t n, const pp_calibration_t *cal, double *out)
{
    pp_road_measure_t z;
    if (!measure(road, b, lo, hi, offset, &z)) {
        return false;
    }
    const double var_width = 0.25 * (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
    z.n = n;
    for (uint32_t i = 0U; i < n; i++) {
        for (uint32_t j = 0U; j < n; j++) {
            z.r[i][j] += var_width * z.width[i] * z.width[j];
        }
    }
    return line_log(road, &z, out);
}

/* Log độ hợp lý của hai vạch theo từng giả thuyết, trên cùng dữ liệu: (trái, phải) đổi biến sang (trung
 * bình, khe) cho H2 và sang (vạch tin, khe) cho HL, HR, cả hai phép đổi có định thức 1.
 * - Khe theo H2: bề rộng nhớ của T2 cộng độ dốc của bề rộng dọc đường, độ lệch chuẩn sigma_wdot / v.
 *   Mỗi thành phần hình dạng của khe được mang cả độ dốc đó.
 * - Khe theo HL, HR: vạch kia là vạch lạ, độ lệch chuẩn sigma_out ở mọi điểm của đoạn. */
static bool hyps_log(const pp_road_hyps_t *hyps, const pp_road_frame_t *frame,
                     const pp_calibration_t *cal, double ll[PP_ROAD_HYPS])
{
    const pp_boundary_t *left = frame->side[0];
    const pp_boundary_t *right = frame->side[1];
    const pp_road_t *both = &hyps->hyp[PP_ROAD_H2];
    double lo = 0.0;
    double hi = 0.0;
    pp_road_measure_t z[2];
    if (!both->valid || !hyps->hyp[PP_ROAD_HL].valid || !hyps->hyp[PP_ROAD_HR].valid
        || !overlap(left, right, &lo, &hi) || !measure(both, left, lo, hi, 0.5 * both->width, &z[0])
        || !measure(both, right, lo, hi, -0.5 * both->width, &z[1])) {
        return false;
    }
    const uint32_t n = (z[0].n < z[1].n) ? z[0].n : z[1].n;
    const double m = 0.5 * (lo + hi);
    const double h = 0.5 * (hi - lo);
    const double var_width = (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
    const double slope = (double)cal->road_hyp_sigma_wdot_mps / fmax(hyps->speed, PP_HYP_SPEED_MIN_MPS);
    const double var_out = (double)cal->road_hyp_sigma_out_m * (double)cal->road_hyp_sigma_out_m;
    const double reach[PP_MAX_TERMS] = {m, h, 0.0, 0.0};  /* Thành phần Legendre của x trên đoạn. */
    double gap[PP_MAX_TERMS] = {0.0};
    pp_mat4_t lane;
    pp_mat4_t foreign;
    for (uint32_t i = 0U; i < n; i++) {
        gap[i] = z[0].nu[i] - z[1].nu[i];
        for (uint32_t j = 0U; j < n; j++) {
            const double noise = z[0].r[i][j] + z[1].r[i][j] + (var_width * z[0].width[i] * z[0].width[j]);
            lane.m[i][j] = noise + (slope * slope * reach[i] * reach[j]);
            foreign.m[i][j] = noise;
        }
        if (i >= 2U) {
            /* Độ dốc trung bình bình phương của P_k trên [-1, 1] là k(k+1)/2. */
            lane.m[i][i] += slope * slope * h * h * 2.0 / ((double)i * (double)(i + 1U));
        }
        foreign.m[i][i] += var_out * ((2.0 * (double)i) + 1.0);
    }
    double gap_lane = 0.0;
    double gap_foreign = 0.0;
    double keep[2] = {0.0, 0.0};
    bool ok = gauss_log(&lane, gap, n, &gap_lane) && gauss_log(&foreign, gap, n, &gap_foreign)
              && single_log(&hyps->hyp[PP_ROAD_HL], left, lo, hi, 0.5 * hyps->hyp[PP_ROAD_HL].width, n, cal,
                            &keep[0])
              && single_log(&hyps->hyp[PP_ROAD_HR], right, lo, hi, -0.5 * hyps->hyp[PP_ROAD_HR].width, n, cal,
                            &keep[1]);
    average_lines(z);
    z[0].n = n;
    double mean = 0.0;
    ok = ok && line_log(both, &z[0], &mean);
    if (ok) {
        ll[PP_ROAD_H2] = mean + gap_lane;
        for (uint32_t i = 0U; i < 2U; i++) {
            /* Cờ loe chỉ ở vạch i: giả thuyết chỉ tin vạch i kém đi. */
            const bool flagged = frame->flaring[i] && !frame->flaring[1U - i];
            ll[PP_ROAD_HL + i] = keep[i] + gap_foreign - (flagged ? PP_HYP_FLAG_LOG : 0.0);
        }
    }
    return ok;
}

void pp_road_hyps_update(pp_road_hyps_t *hyps, pp_road_t *out, const pp_road_frame_t *frame,
                         const pp_calibration_t *cal)
{
    if (!out->valid) {
        hyps_invalidate(hyps);
        return;
    }
    const double dt = fmin(hyps->hyp[hyps->best].frame_s, PP_ROAD_FRAME_MAX_S);
    const pp_boundary_t *left = frame->side[0];
    const pp_boundary_t *right = frame->side[1];
    double ll[PP_ROAD_HYPS] = {0.0, 0.0, 0.0};
    const bool compared = (left != NULL) && (right != NULL) && hyps_log(hyps, frame, cal, ll);
    const double decay = exp(-dt / (double)cal->road_hyp_tau_s);
    for (uint32_t k = 0U; k < PP_ROAD_HYPS; k++) {
        hyps->score[k] = (decay * hyps->score[k]) + (compared ? ll[k] : 0.0);
    }

    update_plain(&hyps->hyp[PP_ROAD_H2], left, right, frame, cal);
    update_plain(&hyps->hyp[PP_ROAD_HL], left, NULL, frame, cal);
    update_plain(&hyps->hyp[PP_ROAD_HR], NULL, right, frame, cal);

    /* Giả thuyết thắng chỉ đổi khi giả thuyết khác vượt hẳn. */
    uint32_t best = hyps->best;
    for (uint32_t k = 0U; k < PP_ROAD_HYPS; k++) {
        if (hyps->hyp[k].valid && (!hyps->hyp[best].valid || (hyps->score[k] > hyps->score[best]))) {
            best = k;
        }
    }
    hyps->best = best;
    if (!hyps->hyp[best].valid) {
        out->valid = false;
        return;
    }
    const double cost = switch_cost(dt, cal);
    const double top = hyps->score[best];
    for (uint32_t k = 0U; k < PP_ROAD_HYPS; k++) {
        hyps->score[k] = fmax(hyps->score[k] - top, -cost);
        /* Giả thuyết yếu lấy lại trạng thái của giả thuyết thắng để ba trạng thái không trôi xa nhau.
         * Khi H2 thắng, HL và HR giữ trạng thái riêng theo vạch của mình, trừ khi vạch đó vắng. */
        const bool weak = hyps->score[k] <= (1.0e-9 - cost);
        const bool idle = (k != PP_ROAD_H2) && (frame->side[k - 1U] == NULL);
        const bool reseed = !hyps->hyp[k].valid
                            || ((best != PP_ROAD_H2) && weak) || ((best == PP_ROAD_H2) && idle);
        if ((k != best) && reseed) {
            hyps->hyp[k] = hyps->hyp[best];
        }
    }
    *out = hyps->hyp[best];
}

static void write_node(const pp_road_t *road, const pp_road_walk_t *w, pp_ref_nodes_t *nodes, uint32_t i)
{
    nodes->s[i] = w->s;
    nodes->x[i] = w->x;
    nodes->y[i] = w->y;
    nodes->theta[i] = w->theta;
    nodes->kappa[i] = kappa_at(road, w->s);
    nodes->dkappa[i] = (kappa_at(road, w->s + PP_REF_STEP_M) - kappa_at(road, w->s - PP_REF_STEP_M))
                       / (2.0 * PP_REF_STEP_M);
}

/* Đi một bước node, dừng sớm ở s_end hoặc x_end. Trả true khi đã dừng sớm. */
static bool walk_node(pp_road_walk_t *w, const pp_road_t *road, double s_end, double x_end)
{
    const pp_road_walk_t start = *w;
    const uint32_t steps = (uint32_t)lround(PP_REF_STEP_M / PP_WALK_STEP_M);
    for (uint32_t i = 0U; i < steps; i++) {
        walk_by(w, road, PP_WALK_STEP_M);
    }
    if ((w->s <= s_end) && (w->x <= x_end) && (cos(w->theta) >= PP_MIN_COS)) {
        return false;
    }
    double length = fmin(PP_REF_STEP_M, s_end - start.s);
    if ((w->x > x_end) && (w->x > start.x)) {
        length = fmin(length, PP_REF_STEP_M * (x_end - start.x) / (w->x - start.x));
    }
    *w = start;
    if (length > 0.0) {
        walk_by(w, road, length);
    }
    return true;
}

static void walk_node_back(pp_road_walk_t *w, const pp_road_t *road)
{
    const uint32_t steps = (uint32_t)lround(PP_REF_STEP_M / PP_WALK_STEP_M);
    for (uint32_t i = 0U; i < steps; i++) {
        walk_by(w, road, -PP_WALK_STEP_M);
    }
}

/* Phép chiếu tìm node theo x nên x phải tăng theo s. Đường sau xe quay quá PP_MIN_COS thì dừng ở đó;
 * đọc xa hơn sẽ nối cung. */
static uint32_t nodes_behind(const pp_road_t *road)
{
    const uint32_t most = (uint32_t)lround(PP_REF_BACK_M / PP_REF_STEP_M);
    pp_road_walk_t w;
    uint32_t n = 0U;
    walk_begin(&w, road);
    walk_node_back(&w, road);
    while ((n < most) && (cos(w.theta) >= PP_MIN_COS)) {
        n++;
        walk_node_back(&w, road);
    }
    return n;
}

void pp_road_write(const pp_road_t *road, pp_reference_line_t *ref)
{
    pp_ref_nodes_t *nodes = &ref->nodes;
    const uint32_t back = nodes_behind(road);
    pp_road_walk_t w;

    walk_begin(&w, road);
    nodes->origin = back;
    write_node(road, &w, nodes, back);
    for (uint32_t i = back; i > 0U; i--) {
        walk_node_back(&w, road);
        write_node(road, &w, nodes, i - 1U);
    }

    walk_begin(&w, road);
    const double s_end = fmax(0.0, road->seen_s);
    const double x_end = fmax(ref->view_end, w.x);
    uint32_t n = back + 1U;
    bool done = false;
    while (!done && (n < PP_REF_NODES)) {
        done = walk_node(&w, road, s_end, x_end);
        if (w.s > (nodes->s[n - 1U] + 1.0e-6)) {
            write_node(road, &w, nodes, n);
            n++;
        }
    }
    nodes->n = n;
    ref->view_end = fmin(ref->view_end, fmax(nodes->x[n - 1U], nodes->x[back]));
    ref->sampled = true;

    /* Nơi khác còn đọc cubic: COAST và so vạch của T2, gốc của FOLLOW. */
    pp_cubic_fit_t fit;
    pp_cubic_t cubic;
    const double span = fmax(nodes->s[n - 1U], PP_CUBIC_SPAN_M);
    walk_begin(&w, road);
    pp_cubic_fit_begin(&fit, w.x, w.x + span);
    pp_cubic_fit_add(&fit, w.x, w.y);
    while (((w.s + PP_WALK_STEP_M) <= (span + 1.0e-9)) && (cos(w.theta) >= PP_MIN_COS)) {
        walk_by(&w, road, PP_WALK_STEP_M);
        pp_cubic_fit_add(&fit, w.x, w.y);
    }
    if (pp_cubic_fit_solve(&fit, &cubic)) {
        ref->centre = cubic;
    }
}
