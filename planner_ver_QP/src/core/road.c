#include "road.h"

#include <math.h>
#include <stddef.h>
#include <string.h>

#include "pp_math.h"

/* Hằng số mô hình lọc kế thừa từ PP-TS-036. */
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

#define PP_WALK_STEP_M (1.0)
#define PP_WALK_STEPS_MAX (400U)
#define PP_WALK_TOL_M (1.0e-9)
#define PP_FOOT_STEPS (6U)
#define PP_OFFSET_STEPS (2U)
#define PP_MIN_COS (0.2)              /* Đa thức y(x) không mô tả được đường quay quá gần 80°. */
#define PP_MIN_SCALE (0.1)
#define PP_MIN_OVERLAP_M (3.0)
#define PP_CUBIC_SPAN_M (10.0)
#define PP_ROAD_CUBIC_TRUST_M (100.0)
#define PP_ROAD_CUBIC_SLOPE_ERR (0.01)
#define PP_ROAD_HARD_GATE_FACTOR (16.0)
#define PP_ROAD_HOLD_S (0.5)
#define PP_ROAD_FRAME_MAX_S (0.25)
#define PP_ROAD_RATIO_EARLY (0.5)
#define PP_ROAD_RATIO (0.75)
#define PP_FLARE_C2_MIN (0.0015)
#define PP_FLARE_C1_MIN (0.015)
#define PP_FLARE_C2_HOLD (0.0005)
#define PP_FLARE_SIGMA_MIN (5.0e-5)
#define PP_PARALLEL_C1_MAX (0.03)
#define PP_PARALLEL_C2_MAX (0.0015)
#define PP_BOTH_LINES (2U)
#define PP_QUAD (8U)
#define PP_MAX_TERMS (PP_CUBIC_TERMS)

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
    const double root = (1.0 - a) + ((double)cal->road_gate_sigma * sqrt(a));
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

static void pp_road_reset(pp_road_t *road)
{
    (void)memset(road, 0, sizeof(*road));
}

static double signed_offset(const pp_ref_point_t *point)
{
    return (-point->x * sin(point->theta)) + (point->y * cos(point->theta));
}

static void pp_road_start(pp_road_t *road, const pp_reference_line_t *ref)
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
    road->inferred = ref->inferred;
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

static pp_road_walk_t motion_projection(const pp_road_t *road, const pp_motion_t *motion)
{
    pp_road_walk_t w;
    walk_begin(&w, road);
    for (uint32_t i = 0U; i < PP_FOOT_STEPS; i++) {
        const double c = cos(w.theta);
        const double sn = sin(w.theta);
        const double along = ((motion->dx - w.x) * c) + ((motion->dy - w.y) * sn);
        const double across = (-(motion->dx - w.x) * sn) + ((motion->dy - w.y) * c);
        walk_by(&w, road, along / fmax(PP_MIN_SCALE, 1.0 - (kappa_at(road, w.s) * across)));
    }
    return w;
}

static void predict_covariance(pp_road_t *road, const pp_road_walk_t *w, double e, double dt,
                               const pp_calibration_t *cal)
{
    const double c = cos(w->theta);
    const double sn = sin(w->theta);
    /* Ở chân đường vuông góc, e chỉ đổi theo pháp tuyến; hướng đổi thêm vì chân trượt theo đường. */
    double row_e[PP_ROAD_N];
    double row_theta[PP_ROAD_N];
    walk_jacobian(w, road, -sn, c, row_e);
    walk_jacobian(w, road, c, sn, row_theta);
    const double kappa = kappa_at(road, w->s);
    const double slide = -kappa / fmax(PP_MIN_SCALE, 1.0 + (kappa * e));
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        const double turn = (i >= PP_ROAD_KAPPA) ? w->phi[i - PP_ROAD_KAPPA]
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
        road->p[i][i] += (double)cal->q_kappa * fabs(w->s);
    }
}

static bool valid_motion(const pp_motion_t *motion, double dt)
{
    const double vals[3] = {motion->dx, motion->dy, motion->dyaw};
    bool ok = (isfinite(dt) != 0) && (dt >= 0.0);
    for (size_t i = 0U; ok && (i < 3U); i++) {
        ok = (isfinite(vals[i]) != 0);
    }
    return ok;
}

static void advance_cells(pp_road_t *road)
{
    for (uint32_t i = 0U; (i < PP_ROAD_CELLS) && (road->phase >= PP_ROAD_CELL_M); i++) {
        shift_cell(road);
        road->phase -= PP_ROAD_CELL_M;
    }
}

static void pp_road_predict(pp_road_t *road, const pp_motion_t *motion, double dt,
                     const pp_calibration_t *cal)
{
    if (!road->valid) {
        return;
    }
    if (!valid_motion(motion, dt)) {
        road->valid = false;
        return;
    }
    const pp_road_walk_t w = motion_projection(road, motion);
    const double c = cos(w.theta);
    const double sn = sin(w.theta);
    const double e = (-(w.x - motion->dx) * sn) + ((w.y - motion->dy) * c);
    predict_covariance(road, &w, e, dt, cal);

    road->x[PP_ROAD_THETA] = w.theta - (motion->dyaw - (road->x[PP_ROAD_BIAS] * dt));
    road->x[PP_ROAD_E] = e;
    road->phase += w.s;
    road->seen_s -= w.s;
    road->blind_s += dt;
    advance_cells(road);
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
    const double excess = fmax(0.0, (b->view_end - b->view_start) - PP_ROAD_CUBIC_TRUST_M);
    const double fit_floor = PP_ROAD_SIGMA_FIT_M + (PP_ROAD_CUBIC_SLOPE_ERR * excess);
    *fit = fmax(var, fit_floor * fit_floor);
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

static bool double_finite(double x)
{
    return isfinite(x) != 0;
}

static bool valid_measure_coefficients(const pp_boundary_t *b)
{
    for (uint32_t k = 0U; k < PP_CUBIC_TERMS; k++) {
        if (!double_finite(b->poly.c[k]) || !double_finite(b->variance[k])
            || !(b->variance[k] >= 0.0)) {
            return false;
        }
    }
    return true;
}

static bool valid_boundary_for_measure(const pp_boundary_t *b, double lo, double hi)
{
    return double_finite(lo) && double_finite(hi) && hi > lo
        && b->view_end > b->view_start && b->terms >= 2U && b->terms <= PP_MAX_TERMS
        && valid_measure_coefficients(b);
}

static void fill_measure_noise(const pp_boundary_t *b, double m, double h, pp_road_measure_t *out)
{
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
}

/* So vạch b, lệch offset so với tâm làn, trên đoạn [lo, hi] của nó. */
static bool measure(const pp_road_t *road, const pp_boundary_t *b, double lo, double hi,
                    double offset, pp_road_measure_t *out)
{
    (void)memset(out, 0, sizeof(*out));
    const double grid_max = ((double)(PP_ROAD_CELLS - 2U) * PP_ROAD_CELL_M) - road->phase;
    if (hi > grid_max) {
        hi = grid_max;
    }
    if (!valid_boundary_for_measure(b, lo, hi)) {
        return false;
    }
    const double m = 0.5 * (lo + hi);
    const double h = 0.5 * (hi - lo);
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
    fill_measure_noise(b, m, h, out);
    return true;
}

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

static void clear_selection(pp_road_t *road)
{
    road->suspect[0] = false;
    road->suspect[1] = false;
    road->settled = false;
    road->hold_s = 0.0;
    road->nis[0] = 0.0;
    road->nis[1] = 0.0;
}

static void clear_flares(pp_road_t *road)
{
    for (uint32_t i = 0U; i < 2U; i++) {
        road->flaring[i] = false;
        road->flare_sum[i] = 0.0;
        road->flare_weight[i] = 0.0;
        road->flaring_s[i] = 0.0;
    }
}

static void correct_estimate(pp_road_t *road, const pp_road_measure_t *z,
                             const pp_road_innovation_t *v, double scale)
{
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        double gain[PP_MAX_TERMS];
        for (uint32_t b = 0U; b < z->n; b++) {
            gain[b] = 0.0;
            for (uint32_t a = 0U; a < z->n; a++) {
                gain[b] += scale * v->ph[i][a] * v->inverse.m[a][b];
            }
            road->x[i] += gain[b] * z->nu[b];
        }
        for (uint32_t j = 0U; j <= i; j++) {
            for (uint32_t b = 0U; b < z->n; b++) {
                road->p[i][j] -= gain[b] * v->ph[j][b];
            }
            road->p[j][i] = road->p[i][j];
        }
    }
}

/* Cổng chi bình phương hai vùng: nới nhiễu mềm để vượt cua gắt không rơi phép đo,
 * và loại cứng outlier vượt xa ngưỡng. */
static bool apply(pp_road_t *road, const pp_road_measure_t *z, const pp_calibration_t *cal,
                  bool disputed)
{
    pp_road_innovation_t v;
    if (!innovate(road, z, &v)) {
        return false;
    }
    const double limit = gate(z->n, cal);
    /* Một vạch còn lại trong vùng loe chỉ được sửa prior nếu qua cổng đầy đủ. */
    if (disputed && v.nis > limit) {
        return false;
    }
    const double normalized = v.nis / (double)z->n;
    const double step_s = fmin(road->measurement_dt, PP_ROAD_FRAME_MAX_S);
    road->nis_mean += -expm1(-road->measurement_dt / (double)cal->tau_mem)
                      * (normalized - road->nis_mean);
    if (v.nis > (PP_ROAD_HARD_GATE_FACTOR * limit)) {
        road->conflict_s += step_s;
        return false;
    }
    const double scale = (v.nis > limit) ? (limit / v.nis) : 1.0;
    correct_estimate(road, z, &v, scale);
    road->conflict_s = (v.nis > limit) ? (road->conflict_s + step_s) : 0.0;
    road->blind_s = 0.0;
    road->frame_corrected = true;
    return true;
}

static bool apply_line(pp_road_t *road, const pp_boundary_t *b, double lo, double offset,
                       double var_offset, const pp_calibration_t *cal, bool disputed)
{
    pp_road_measure_t z;
    bool ok = measure(road, b, lo, b->view_end, offset, &z);
    if (ok) {
        for (uint32_t i = 0U; i < z.n; i++) {
            for (uint32_t j = 0U; j < z.n; j++) {
                z.r[i][j] += var_offset * z.width[i] * z.width[j];
            }
        }
        ok = apply(road, &z, cal, disputed);
    }
    if (ok) {
        road->seen_s = fmax(road->seen_s, z.end_s);
    }
    return ok;
}

static bool pp_road_change_lane(pp_road_t *road, bool leftward, const pp_calibration_t *cal)
{
    const double shift = leftward ? road->width : -road->width;
    const double e = road->x[PP_ROAD_E] + shift;
    const double slack = (double)cal->k_jump * sqrt(fmax(0.0, road->p[PP_ROAD_E][PP_ROAD_E]));
    if (!road->valid || !(fabs(e) <= (0.5 * road->width) + slack)) {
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
    clear_flares(road);
    road->absent_s[0] = 0.0;
    road->absent_s[1] = 0.0;
    road->parallel_s = 0.0;
    road->conflict_s = 0.0;
    return true;
}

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
    const bool ok = apply(road, &z[0], cal, false);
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

static void pp_road_write(const pp_road_t *road, pp_reference_line_t *ref)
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

/* Đường cubic chỉ dùng làm điểm tuyến tính hóa ban đầu. Hình học xuất ra lấy từ x của bộ lọc. */
static void seed_from_line(pp_reference_line_t *seed, const pp_boundary_t *b, double offset)
{
    seed->valid = true;
    seed->centre = b->poly;
    const double x = fmax(0.0, b->view_start);
    seed->centre.c[0] -= offset * hypot(1.0, pp_cubic_slope(&b->poly, x));
}

static void seed_pair(const pp_boundary_t *left, const pp_boundary_t *right,
                      pp_reference_line_t *out)
{
    out->valid = out->width > 0.0;
    for (size_t k = 0U; k < PP_CUBIC_TERMS; k++) {
        out->centre.c[k] = 0.5 * (left->poly.c[k] + right->poly.c[k]);
    }
}

static void seed_inferred(const pp_association_t *a, pp_reference_line_t *out)
{
    for (size_t i = 0U; i < PP_BOUNDARIES; i++) {
        const pp_associated_line_t *line = &a->line[i];
        if (line->role != PP_ROLE_REJECTED && line->offset_known) {
            seed_from_line(out, &line->geometry, line->offset);
            out->inferred = true;
            return;
        }
    }
}

static bool ego_pair_measured(const pp_association_t *a)
{
    return a->width_observed && a->event == PP_LANE_EVENT_NONE
        && a->line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT
        && a->line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT;
}

static void seed_reference(const pp_association_t *a, pp_reference_line_t *out)
{
    const pp_associated_line_t *left = &a->line[PP_LINE_L1];
    const pp_associated_line_t *right = &a->line[PP_LINE_R1];
    const bool l = left->role == PP_ROLE_EGO_LEFT;
    const bool r = right->role == PP_ROLE_EGO_RIGHT;
    out->width = ego_pair_measured(a) ? a->near_width : a->width;
    if (l && r) {
        seed_pair(&left->geometry, &right->geometry, out);
        return;
    }
    if (!(out->width > 0.0)) {
        return;
    }
    if (l) {
        seed_from_line(out, &left->geometry, 0.5 * out->width);
    } else if (r) {
        seed_from_line(out, &right->geometry, -0.5 * out->width);
    } else {
        seed_inferred(a, out);
    }
}

static void reference_extent(const pp_association_t *a, pp_reference_line_t *ref)
{
    const pp_associated_line_t *left = &a->line[PP_LINE_L1];
    const pp_associated_line_t *right = &a->line[PP_LINE_R1];
    ref->view_start = INFINITY;
    ref->view_end = -INFINITY;
    for (size_t i = 0U; i < PP_BOUNDARIES; i++) {
        const pp_associated_line_t *line = &a->line[i];
        const bool own = line->role == PP_ROLE_EGO_LEFT || line->role == PP_ROLE_EGO_RIGHT;
        const bool inferred = ref->inferred && line->role != PP_ROLE_REJECTED && line->offset_known;
        if (own || inferred) {
            ref->view_start = fmin(ref->view_start, line->geometry.view_start);
            ref->view_end = fmax(ref->view_end, line->geometry.view_end);
        }
    }
    if (ego_pair_measured(a)) {
        ref->view_end = fmin(left->geometry.view_end, right->geometry.view_end);
    }
    if (a->ambiguous) {
        ref->view_end = fmin(ref->view_end, a->split_x);
    }
    ref->valid = ref->view_end >= ref->view_start && ref->view_end >= 0.0;
}

typedef enum { PP_PAIR_NONE, PP_PAIR_HOLD, PP_PAIR_BOTH, PP_PAIR_SINGLE } pp_pair_status_t;

static bool gap_opens(const pp_road_measure_t *left, const pp_road_measure_t *right,
                      const pp_calibration_t *cal)
{
    const uint32_t n = (left->n < right->n) ? left->n : right->n;
    const double var_width = (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
    double gap[PP_MAX_TERMS] = {0.0};
    pp_mat4_t total = {0};
    double end = 0.0;
    pp_mat4_t inverse;
    for (uint32_t i = 0U; i < n; i++) {
        gap[i] = left->nu[i] - right->nu[i];
        end += gap[i];
        for (uint32_t j = 0U; j < n; j++) {
            total.m[i][j] = left->r[i][j] + right->r[i][j]
                            + (var_width * left->width[i] * left->width[j]);
        }
    }
    return (end > 0.0) && invert(&total, n, &inverse)
           && (quadratic(&inverse, gap, n) > gate(n, cal));
}

static bool select_line_ratio(pp_road_t *road, const pp_road_measure_t z[2],
                              const pp_calibration_t *cal, double step_s)
{
    const uint32_t n = (z[0].n < z[1].n) ? z[0].n : z[1].n;
    pp_road_innovation_t v[2];
    if (!innovate(road, &z[0], &v[0]) || !innovate(road, &z[1], &v[1])) {
        return true;
    }
    const double step = fmax(step_s, 1.0e-3);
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
    return false;
}

static bool select_line(pp_road_t *road, const pp_road_measure_t z[2],
                        const pp_calibration_t *cal, double step_s)
{
    if (!gap_opens(&z[0], &z[1], cal)) {
        road->parallel_s += step_s;
        const bool decided = road->suspect[0] || road->suspect[1] || road->settled;
        if (!decided || (road->parallel_s >= PP_ROAD_HOLD_S)) {
            clear_selection(road);
        }
        return false;
    }
    road->parallel_s = 0.0;
    if (road->suspect[0] || road->suspect[1] || road->settled) {
        return false;
    }
    return select_line_ratio(road, z, cal, step_s);
}

static pp_pair_status_t resolved_pair_status(const pp_road_t *road)
{
    if (road->suspect[0] || road->suspect[1]) {
        return PP_PAIR_SINGLE;
    }
    if (road->flaring[0] && road->flaring[1]) {
        return PP_PAIR_HOLD;
    }
    return road->flaring[0] != road->flaring[1] ? PP_PAIR_SINGLE : PP_PAIR_BOTH;
}

static pp_pair_status_t update_pair(pp_road_t *road, const pp_boundary_t *left,
                                    const pp_boundary_t *right, const pp_calibration_t *cal,
                                    double step_s)
{
    double lo = 0.0;
    double hi = 0.0;
    pp_road_measure_t z[2];
    const double half = 0.5 * road->width;
    if (!overlap(left, right, &lo, &hi)
        || !measure(road, left, lo, hi, half, &z[0])
        || !measure(road, right, lo, hi, -half, &z[1])) {
        return PP_PAIR_NONE;
    }
    if (select_line(road, z, cal, step_s)) {
        return PP_PAIR_HOLD;
    }
    const pp_pair_status_t status = resolved_pair_status(road);
    if (status == PP_PAIR_BOTH && !apply_mean(road, z, cal)) {
        return PP_PAIR_NONE;
    }
    return status;
}

static bool parts_outward(const pp_cubic_t *diff, double sign, double lo, double hi)
{
    return (hi <= lo) || ((sign * (pp_cubic_value(diff, hi) - pp_cubic_value(diff, lo))) > 0.0);
}

static bool road_compare_boundary(const pp_road_t *road, const pp_boundary_t *b, pp_cubic_t *diff)
{
    pp_road_measure_t z;
    double offset = 0.0;
    (void)memset(diff, 0, sizeof(*diff));
    bool ok = road->valid && b->present;
    for (uint32_t i = 0U; ok && (i < PP_OFFSET_STEPS); i++) {
        ok = measure(road, b, b->view_start, b->view_end, offset, &z);
        offset += (ok && (fabs(z.width[0]) > 1.0e-9)) ? (z.nu[0] / z.width[0]) : 0.0;
    }
    if (ok) {
        const double m = 0.5 * (b->view_start + b->view_end);
        const double h = 0.5 * (b->view_end - b->view_start);
        const double a1 = (z.nu[1] - (1.5 * z.nu[3])) / h;
        const double a2 = 1.5 * z.nu[2] / (h * h);
        const double a3 = 2.5 * z.nu[3] / (h * h * h);
        diff->c[0] = (z.nu[0] - (0.5 * z.nu[2])) - (m * (a1 - (m * (a2 - (m * a3)))));
        diff->c[1] = a1 - (m * ((2.0 * a2) - (3.0 * a3 * m)));
        diff->c[2] = a2 - (3.0 * a3 * m);
        diff->c[3] = a3;
    }
    return ok;
}

static bool road_predicted_cubic(const pp_road_t *road, pp_cubic_t *cubic, double *end_out)
{
    pp_cubic_fit_t fit;
    pp_road_walk_t w;
    const double span = fmax(fmax(0.0, road->seen_s), PP_CUBIC_SPAN_M);
    walk_begin(&w, road);
    pp_cubic_fit_begin(&fit, w.x, w.x + span);
    pp_cubic_fit_add(&fit, w.x, w.y);
    while (((w.s + PP_WALK_STEP_M) <= (span + 1.0e-9)) && (cos(w.theta) >= PP_MIN_COS)) {
        walk_by(&w, road, PP_WALK_STEP_M);
        pp_cubic_fit_add(&fit, w.x, w.y);
    }
    *end_out = w.x;
    return pp_cubic_fit_solve(&fit, cubic);
}

static bool lines_parallel_at(const pp_boundary_t *left, const pp_boundary_t *right, double x)
{
    return (fabs(pp_cubic_slope(&left->poly, x) - pp_cubic_slope(&right->poly, x)) <= PP_PARALLEL_C1_MAX)
           && (fabs(pp_cubic_bend(&left->poly, x) - pp_cubic_bend(&right->poly, x)) <= (2.0 * PP_PARALLEL_C2_MAX));
}

static void detect_flare_side(pp_road_t *road, const pp_boundary_t *b, uint32_t side,
                              const pp_cubic_t *ref_c, double ref_end,
                              const pp_calibration_t *cal, double step_s)
{
    const bool was_flaring = road->flaring[side];
    const double sign = (side == 0U) ? 1.0 : -1.0;
    const double x = fmax(0.0, b->view_start);
    const double d1 = b->poly.c[1] - ref_c->c[1];
    const double d2 = b->poly.c[2] - ref_c->c[2];
    const double d3 = b->poly.c[3] - ref_c->c[3];
    const double dc2 = sign * (d2 + (3.0 * d3 * x));
    const double dc1 = sign * (d1 + (2.0 * d2 * x) + (3.0 * d3 * x * x));
    const pp_cubic_t diff = {{0.0, d1, d2, d3}};
    const double variance = fmax(b->variance[2] + (9.0 * x * x * b->variance[3]),
                                 PP_FLARE_SIGMA_MIN * PP_FLARE_SIGMA_MIN);
    const double c2_min = fmax(PP_FLARE_C2_MIN, (double)cal->k_jump * sqrt(variance));
    const double keep = was_flaring ? fmax(0.0, 1.0 - (step_s / (double)cal->T_confirm)) : 0.0;
    road->flare_sum[side] = (keep * road->flare_sum[side]) + (dc2 / variance);
    road->flare_weight[side] = (keep * road->flare_weight[side]) + (1.0 / variance);
    if (was_flaring) {
        road->flaring[side] = road->flare_sum[side] > (PP_FLARE_C2_HOLD * road->flare_weight[side]);
        return;
    }
    if (!(dc2 > c2_min && dc1 < -PP_FLARE_C1_MIN)) {
        return;
    }
    pp_cubic_t road_diff;
    const bool diff_valid = road_compare_boundary(road, b, &road_diff);
    const double same_span = sign * (road_diff.c[2] + (3.0 * road_diff.c[3] * x));
    if (diff_valid && (!(same_span > PP_FLARE_C2_HOLD) || !parts_outward(&road_diff, sign, x, b->view_end))) {
        road->flaring[side] = false;
        return;
    }
    const bool parts = parts_outward(&diff, sign, x, fmin(b->view_end, ref_end));
    road->flaring[side] = diff_valid || parts;
}

static void clear_absent_flares(pp_road_t *road, const bool present[2], const pp_calibration_t *cal)
{
    for (uint32_t i = 0U; i < 2U; i++) {
        if (!present[i] && (road->absent_s[i] > ((double)cal->T_confirm - 1.0e-9))) {
            road->flaring[i] = false;
            road->flare_sum[i] = 0.0;
            road->flare_weight[i] = 0.0;
        }
    }
}

static void update_flare_timers(pp_road_t *road, const bool present[2], double step_s)
{
    for (uint32_t i = 0U; i < 2U; i++) {
        const bool only = present[i] && road->flaring[i] && (!present[1U - i] || !road->flaring[1U - i]);
        road->flaring_s[i] = only ? (road->flaring_s[i] + step_s) : 0.0;
        if (road->flaring_s[i] >= (PP_ROAD_HOLD_S - 1.0e-9)) {
            road->suspect[i] = true;
        }
    }
}

static bool both_lines_parallel(const pp_road_t *road, const pp_boundary_t *const lines[2],
                                const bool present[2])
{
    const double pair_x = fmax(0.0, fmax(lines[0]->view_start, lines[1]->view_start));
    return present[0] && present[1] && !road->flaring[0] && !road->flaring[1]
        && lines_parallel_at(lines[0], lines[1], pair_x);
}

static void update_flares(pp_road_t *road, const pp_association_t *a,
                          const pp_calibration_t *cal, double step_s)
{
    const pp_boundary_t *lines[2] = {&a->line[PP_LINE_L1].geometry, &a->line[PP_LINE_R1].geometry};
    const bool present[2] = {
        a->line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT,
        a->line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT
    };
    if (a->lane_change != PP_SIDE_NONE) {
        clear_flares(road);
        return;
    }
    clear_absent_flares(road, present, cal);
    pp_cubic_t ref_c;
    double ref_end = 0.0;
    if (road->valid && (present[0] || present[1]) && road_predicted_cubic(road, &ref_c, &ref_end)) {
        for (uint32_t i = 0U; i < 2U; i++) {
            if (present[i]) {
                detect_flare_side(road, lines[i], i, &ref_c, ref_end, cal, step_s);
            }
        }
    }
    if (both_lines_parallel(road, lines, present)) {
        clear_flares(road);
    }
    update_flare_timers(road, present, step_s);
}

static void track_selection_timers(pp_road_t *road, const pp_association_t *a,
                                   const pp_calibration_t *cal, double step_s)
{
    const bool present[2] = {
        a->line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT,
        a->line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT
    };
    for (uint32_t i = 0U; i < 2U; i++) {
        road->absent_s[i] = !present[i] ? (road->absent_s[i] + step_s) : 0.0;
        if (road->absent_s[i] > (double)cal->T_confirm) {
            road->suspect[i] = false;
        }
    }
    if (a->event == PP_LANE_EVENT_SPLIT && !a->ambiguous && a->event_side != PP_SIDE_NONE) {
        const uint32_t split_idx = (a->event_side == PP_SIDE_LEFT) ? 0U : 1U;
        road->suspect[split_idx] = true;
        road->suspect[1U - split_idx] = false;
    }
}

static void apply_inferred_lines(pp_road_t *road, const pp_association_t *a,
                                 const pp_calibration_t *cal)
{
    for (size_t i = 0U; i < PP_BOUNDARIES; i++) {
        const pp_associated_line_t *line = &a->line[i];
        if (line->role != PP_ROLE_REJECTED && line->offset_known) {
            (void)apply_line(road, &line->geometry, line->geometry.view_start,
                             line->offset, line->offset_variance, cal, false);
        }
    }
}

static bool distant_bend_disagrees(const pp_road_t *road, const pp_boundary_t *b)
{
    /* Giữ đoạn đã quan sát khi vạch còn lại chỉ bắt đầu xa trước ego. */
    pp_cubic_t diff;
    return b->view_start > 0.0 && road->seen_s > b->view_start
           && road_compare_boundary(road, b, &diff)
           && fabs(pp_cubic_bend(&diff, b->view_start)) > 2.0 * PP_FLARE_C2_HOLD;
}

static void update_single_line(pp_road_t *road, const pp_associated_line_t *line, uint32_t side,
                               double variance, const pp_calibration_t *cal)
{
    const pp_boundary_role_t expected = (side == 0U) ? PP_ROLE_EGO_LEFT : PP_ROLE_EGO_RIGHT;
    const bool disputed = road->flaring[1U - side];
    if ((line->role == expected) && !road->suspect[side] && !road->flaring[side]) {
        const pp_boundary_t *b = &line->geometry;
        if (distant_bend_disagrees(road, b)) {
            return;
        }
        const double offset = (side == 0U) ? (0.5 * road->width) : (-0.5 * road->width);
        (void)apply_line(road, &line->geometry, line->geometry.view_start,
                         offset, variance, cal, disputed);
    }
}

static void update_measurements(pp_road_t *road, const pp_association_t *a,
                                const pp_calibration_t *cal)
{
    const pp_associated_line_t *left = &a->line[PP_LINE_L1];
    const pp_associated_line_t *right = &a->line[PP_LINE_R1];
    const bool l = left->role == PP_ROLE_EGO_LEFT;
    const bool r = right->role == PP_ROLE_EGO_RIGHT;
    const double step_s = fmin(road->measurement_dt, PP_ROAD_FRAME_MAX_S);
    track_selection_timers(road, a, cal, step_s);
    update_flares(road, a, cal, step_s);

    const pp_pair_status_t pair = (l && r)
        ? update_pair(road, &left->geometry, &right->geometry, cal, step_s)
        : PP_PAIR_NONE;
    if ((pair == PP_PAIR_HOLD) || (pair == PP_PAIR_BOTH)) {
        road->valid = finite_state(road);
        return;
    }
    const double variance = 0.25 * (double)cal->sigma_mem0 * (double)cal->sigma_mem0;

    update_single_line(road, left, 0U, variance, cal);
    update_single_line(road, right, 1U, variance, cal);
    if (!l && !r) {
        apply_inferred_lines(road, a, cal);
    }
    road->valid = finite_state(road);
}

static void publish_variance(const pp_road_t *road, pp_road_estimate_t *out)
{
    for (uint32_t i = 0U; i < out->ref.nodes.n; i++) {
        uint32_t cell;
        double fraction;
        cell_at(road, out->ref.nodes.s[i], &cell, &fraction);
        const uint32_t a = PP_ROAD_KAPPA + cell;
        const uint32_t b = a + 1U;
        const double f = 1.0 - fraction;
        out->curvature_variance[i] = fmax(0.0, f * f * road->p[a][a] + fraction * fraction * road->p[b][b]
                                         + 2.0 * fraction * f * road->p[a][b]);
    }
}

static void predict_frame(pp_road_t *road, const pp_input_frame_t *in, const pp_calibration_t *cal)
{
    if (in->moved) {
        pp_road_predict(road, &in->since_last, in->dt, cal);
    } else {
        pp_road_reset(road);
    }
}

static bool seed_flaring(const pp_road_t *road, const pp_association_t *a)
{
    const bool l = a->line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT;
    const bool r = a->line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT;
    const bool l_bad = road->flaring[0] || road->suspect[0];
    const bool r_bad = road->flaring[1] || road->suspect[1];
    return (l && l_bad && (!r || r_bad)) || (r && r_bad && (!l || l_bad));
}

static bool distant_seed_agrees(const pp_road_t *road, const pp_reference_line_t *seed,
                                 const pp_calibration_t *cal)
{
    pp_ref_walker_t walker;
    pp_ref_point_t foot;
    pp_ref_walk_begin(&walker, seed, &foot);
    const double variance = road->p[PP_ROAD_E][PP_ROAD_E]
                            + (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
    return fabs(signed_offset(&foot) - road->x[PP_ROAD_E]) <= (double)cal->k_jump * sqrt(variance);
}

static bool can_reacquire(const pp_road_t *road, const pp_association_t *a,
                          const pp_reference_line_t *seed, const pp_calibration_t *cal)
{
    if (!seed->valid || a->ambiguous || a->event != PP_LANE_EVENT_NONE
        || seed->width <= 0.0 || seed_flaring(road, a)) {
        return false;
    }
    /* Biên xác nhận làn mới chứa ego trước khi bỏ prior đã hết hạn. */
    const double x = fmax(0.0, seed->view_start);
    const double y = pp_cubic_value(&seed->centre, x);
    const double slope = pp_cubic_slope(&seed->centre, x);
    return fabs(y) < 0.5 * seed->width * hypot(1.0, slope)
           && (seed->view_start <= PP_CUBIC_SPAN_M || distant_seed_agrees(road, seed, cal));
}

static bool dual_jump(const pp_association_t *a)
{
    return a->line[PP_LINE_L1].reason == PP_ASSOC_JUMP
        && a->line[PP_LINE_R1].reason == PP_ASSOC_JUMP;
}

static bool road_width_locked(const pp_road_t *road)
{
    const bool undecided = (road->hold_s > 0.0) && !road->settled;
    return undecided || road->suspect[0] || road->suspect[1]
           || road->flaring[0] || road->flaring[1];
}

static void measure_with_seed_width(pp_road_t *road, const pp_association_t *a,
                                    const pp_calibration_t *cal, double width)
{
    if (!road_width_locked(road) && (width > 0.0)) {
        road->width = width;
    }
    update_measurements(road, a, cal);
}

static bool can_restart_road(const pp_road_t *road, const pp_association_t *a,
                             const pp_reference_line_t *seed, const pp_calibration_t *cal)
{
    return road->valid && seed->valid && (a->line_changed || road->conflict_s > (double)cal->T_confirm)
        && road->conflict_s > 0.0 && can_reacquire(road, a, seed, cal);
}

static void update_with_lane_change(pp_road_t *road, const pp_association_t *a, const pp_calibration_t *cal,
                                    const pp_reference_line_t *seed, const pp_road_t *before)
{
    const double width = road->width;
    measure_with_seed_width(road, a, cal, seed->width);
    if (before != NULL && !road->frame_corrected) {
        const uint64_t stamp_us = road->stamp_us;
        const double dt = road->measurement_dt;
        const bool hold_jump = road->hold_jump;
        *road = *before;
        road->frame_seen = true;
        road->stamp_us = stamp_us;
        road->measurement_dt = dt;
        road->hold_jump = hold_jump;
        road->frame_corrected = false;
        measure_with_seed_width(road, a, cal, seed->width);
    }
    if (can_restart_road(road, a, seed, cal)) {
        pp_road_start(road, seed);
        road->frame_corrected = road->valid;
        update_measurements(road, a, cal);
    }
    if (road->frame_corrected) {
        road->expired = false;
        road->inferred = seed->inferred;
    } else {
        road->width = width;
    }
}

static bool should_seed_reference(const pp_road_t *road, const pp_association_t *a,
                                  const pp_reference_line_t *seed, const pp_calibration_t *cal)
{
    return seed->valid && (!road->valid || (road->expired && can_reacquire(road, a, seed, cal)));
}

static void update_frame(pp_road_t *road, const pp_association_t *a, const pp_calibration_t *cal,
                         const pp_reference_line_t *seed)
{
    const double dt = road->frame_seen && a->stamp_us > road->stamp_us
        ? (double)(a->stamp_us - road->stamp_us) / PP_US_PER_S
        : (double)PP_PLANNER_PERIOD_US / PP_US_PER_S;
    const pp_road_t before = *road;
    const bool shifted = a->lane_change != PP_SIDE_NONE &&
                         pp_road_change_lane(road, a->lane_change == PP_SIDE_LEFT, cal);
    /* Frame camera có thể được giữ qua nhiều chu kỳ planner. Chỉ frame nhảy đầu tiên
     * ngay sau một lần cập nhật hợp lệ được phép dùng đường dự báo. */
    road->hold_jump = before.frame_corrected && dual_jump(a);
    road->frame_corrected = false;
    if (should_seed_reference(road, a, seed, cal)) {
        pp_road_start(road, seed);
        road->frame_corrected = road->valid;
    }
    road->frame_seen = true;
    road->stamp_us = a->stamp_us;
    road->measurement_dt = dt;
    if (!road->valid) {
        return;
    }
    /* Prior đã hết hạn chỉ được dùng lại sau khi seed qua can_reacquire. */
    if (seed->valid && !road->expired) {
        update_with_lane_change(road, a, cal, seed, shifted ? &before : NULL);
    } else {
        const double step_s = fmin(dt, PP_ROAD_FRAME_MAX_S);
        track_selection_timers(road, a, cal, step_s);
        update_flares(road, a, cal, step_s);
    }
}

static bool only_flaring_ego(const pp_road_t *road, const pp_association_t *a)
{
    const bool l = a->line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT;
    const bool r = a->line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT;
    return (l && road->flaring[0] && !r)
           || (r && road->flaring[1] && !l)
           || (l && r && road->flaring[0] && road->flaring[1]);
}

static void apply_predicted_view(const pp_road_t *road, const pp_association_t *a,
                                 bool has_extent, bool flare_hold, const pp_calibration_t *cal,
                                 pp_road_estimate_t *out)
{
    if (flare_hold) {
        out->ref.width = road->width;
        out->ref.inferred = false;
        out->ref.view_start = 0.0;
        out->ref.view_end = road->seen_s;
    } else if (out->ref.valid && out->predicted) {
        out->ref.width = road->width;
        out->ref.inferred = road->inferred;
        if (!has_extent) {
            out->ref.view_start = 0.0;
            out->ref.view_end = fmin(road->seen_s, a->split_x);
        }
        out->ref.valid = out->ref.view_end > out->ref.view_start;
    } else {
    }
    if (out->ref.valid) {
        pp_road_write(road, &out->ref);
        publish_variance(road, out);
        if (flare_hold) {
            /* Khi chỉ còn prior, không kéo độ cong chưa phân biệt được với nhiễu qua vùng chưa thấy. */
            pp_ref_nodes_t *nodes = &out->ref.nodes;
            const uint32_t last = nodes->n - 1U;
            const double noise = (double)cal->k_jump * sqrt(out->curvature_variance[last]);
            if (fabs(nodes->kappa[last]) <= noise) {
                nodes->kappa[last] = 0.0;
                nodes->dkappa[last] = 0.0;
            }
        }
    }
}

static bool keep_flaring_reference(const pp_road_t *road, const pp_association_t *a)
{
    return road->valid && !road->expired && !road->frame_corrected && !road->inferred
        && road->seen_s > 0.0 && only_flaring_ego(road, a);
}

static void finalize_road_output(pp_road_t *road, const pp_association_t *a,
                                 const pp_calibration_t *cal, pp_road_estimate_t *out)
{
    const bool has_extent = out->ref.valid;
    const bool flare_hold = keep_flaring_reference(road, a);
    road->expired = !flare_hold && (road->blind_s > (double)cal->T_coast + 1.0e-9);
    out->predicted = road->valid && !flare_hold && (!road->frame_corrected || !has_extent);
    out->has_associated_lane = has_extent;
    out->ref.valid = road->valid && (has_extent || flare_hold || (road->hold_jump && dual_jump(a)));
    apply_predicted_view(road, a, has_extent, flare_hold, cal, out);
}

void pp_road_step(pp_road_t *road, const pp_input_frame_t *in, const pp_association_t *a,
                  const pp_calibration_t *cal, pp_road_estimate_t *out)
{
    (void)memset(out, 0, sizeof(*out));
    if (!in->forward) {
        pp_road_reset(road);
        return;
    }
    predict_frame(road, in, cal);
    seed_reference(a, &out->ref);
    if (out->ref.valid) {
        reference_extent(a, &out->ref);
    }
    if (a->new_frame) {
        update_frame(road, a, cal, &out->ref);
    }
    out->initialized = road->valid;
    out->blind_s = road->blind_s;
    out->nis_mean = road->nis_mean;
    out->bias = road->valid ? road->x[PP_ROAD_BIAS] : 0.0;
    finalize_road_output(road, a, cal, out);
}
