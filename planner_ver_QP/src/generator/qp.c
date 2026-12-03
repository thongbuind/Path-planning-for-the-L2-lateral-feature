#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "qp.h"

#define N PP_QP_N
#define DT PP_GRID_STEP_S
#define QP_INF (1.0e9)
#define QP_MIN_Q (0.1)
#define QP_MIN_SPEED_MPS (1.0)
#define QP_MIN_COS3 (0.1)
#define QP_MAX_D1 (2.0)
#define QP_SIGMA (1.0e-6)
#define QP_RHO_ADAPTS (6U)
#define QP_RHO_MIN (1.0e-3)
#define QP_RHO_MAX (1.0e4)
#define QP_RHO_CHANGE (2.5)
#define QP_ALPHA (1.6)

/* Thứ tự nhóm hàng (8 * N):
 * 0: a in [lo_a, hi_a],
 * 1: a - sc <= hi_sc, 2: a + sc >= lo_sc, 3: sc >= 0,
 * 4: e >= 0, 5: d - e <= d_max - d_free, 6: d + e >= d_min - d_free,
 * 7: j in [lo_j, hi_j].
 * Các cặp đối xứng (1,2) và (5,6) dùng cùng trọng số để khối KKT của j và các slack tách rời. */
static const double rho_block[8] = {10.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.1};

void pp_qp_reset(pp_qp_ws_t *ws)
{
    ws->warm = false;
    ws->rho = 0.0;
}

/* Dùng cùng số hạng hình học cho bài toán, đặc trưng và seed. */
double pp_qp_reference_jerk(const pp_qp_problem_t *pb, size_t k)
{
    return (pb->v[k] * pb->v[k] * pb->v[k] * pb->dkappa[k])
           + (2.0 * pb->v[k] * pb->ax[k] * pb->kappa[k]);
}

double pp_qp_continuity_target(const pp_qp_problem_t *pb, size_t k)
{
    return pb->d_old[k] + pb->d_target_shift;
}

static size_t lower_index(size_t a, size_t b)
{
    return a * (a + 1U) / 2U + b;
}

/* Các cột của toán tử tích phân chỉ khác nhau độ trễ. Lập A^T R A một lần
 * bằng cách thêm mẫu cuối vào tổng của cặp cột kế tiếp. */
static void integrators(pp_qp_matrices_t *w)
{
    const double ra = rho_block[0] + rho_block[1] + rho_block[2];
    const double rd = rho_block[5] + rho_block[6];
    for (size_t lag = 0U; lag < N; ++lag) {
        const double t = (double)lag * DT;
        w->velocity[lag] = DT * (t + 0.5 * DT);
        w->position[lag] = DT * (0.5 * t * (t + DT) + (DT * DT) / 6.0);
    }
    for (size_t a = N; a-- > 0U;) {
        for (size_t b = 0U; b <= a; ++b) {
            const double last = (ra * DT * DT) + (rd * w->position[N - 1U - a] * w->position[N - 1U - b]);
            const double rest = a + 1U < N ? w->gram[lower_index(a + 1U, b + 1U)] : 0.0;
            w->gram[lower_index(a, b)] = last + rest;
        }
    }
}

static double ramp(const pp_calibration_t *cal, size_t k)
{
    const double t = (double)(k + 1U) * DT;
    return fmin(1.0, t / (double)cal->qp_T_ramp);
}

static double cont_weight(const pp_calibration_t *cal, const pp_qp_problem_t *pb, size_t k)
{
    if (!pb->has_old[k] || !((double)cal->qp_w_cont > 0.0)) {
        return 0.0;
    }
    const double t = (double)(k + 1U) * DT;
    const double u = 1.0 - (t / (double)cal->qp_T_cont);
    return (u > 0.0) ? ((double)cal->qp_w_cont * u * u) : 0.0;
}

static void jerk_cost(pp_qp_matrices_t *w, const pp_calibration_t *cal, const pp_qp_problem_t *pb)
{
    const double scale = (pb->recentering || pb->follow) ? (double)cal->qp_recenter_scale : 1.0;
    const double w_dev = (double)cal->qp_w_dev * scale;
    const double w_td = (double)cal->qp_w_term_d * scale;
    const double w_vel = (double)cal->qp_w_vel;
    const double w_acc = (double)cal->qp_w_acc;
    const double w_jtot = pb->follow ? 0.0 : (double)cal->qp_w_jerk_tot;
    const double w_j = ((double)cal->qp_w_jerk + w_jtot) * DT;
    double tracking[N];
    for (size_t k = 0U; k < N; ++k) {
        tracking[k] = ((w_dev * ramp(cal, k)) + cont_weight(cal, pb, k)) * DT;
    }

    for (size_t a = 0U; a < N; a++) {
        for (size_t b = 0U; b <= a; b++) {
            double sum = 0.0;
            for (size_t k = a; k < N; k++) {
                sum += (tracking[k] * w->position[k - a] * w->position[k - b])
                       + (w_vel * DT * w->velocity[k - a] * w->velocity[k - b])
                       + (w_acc * DT * DT * DT);
            }
            sum += (w_td * w->position[N - 1U - a] * w->position[N - 1U - b])
                   + ((double)cal->qp_w_term_v * w->velocity[N - 1U - a] * w->velocity[N - 1U - b])
                   + ((double)cal->qp_w_term_a * DT * DT)
                   + ((a == b) ? w_j : 0.0);
            w->p[a][b] = sum;
            w->p[b][a] = sum;
        }
    }
}

static bool factor(pp_qp_matrices_t *w, double rho)
{
    for (size_t a = 0U; a < N; a++) {
        for (size_t b = 0U; b <= a; b++) {
            const double ata = w->gram[lower_index(a, b)];
            double sum = w->p[a][b] + (rho * ata) + ((a == b) ? (QP_SIGMA + (rho_block[7] * rho)) : 0.0);
            for (size_t c = 0U; c < b; c++) {
                sum -= w->l[a][c] * w->l[b][c];
            }
            if (a == b) {
                if (!isfinite(sum) || !(sum > 0.0)) {
                    return false;
                }
                w->l[a][a] = sqrt(sum);
            } else {
                w->l[a][b] = sum / w->l[b][b];
            }
        }
    }
    return true;
}

static void chol_solve(const pp_qp_matrices_t *w, double r[N])
{
    for (size_t a = 0U; a < N; a++) {
        double sum = r[a];
        for (size_t c = 0U; c < a; c++) {
            sum -= w->l[a][c] * r[c];
        }
        r[a] = sum / w->l[a][a];
    }
    for (size_t i = N; i > 0U; i--) {
        const size_t a = i - 1U;
        double sum = r[a];
        for (size_t c = a + 1U; c < N; c++) {
            sum -= w->l[c][a] * r[c];
        }
        r[a] = sum / w->l[a][a];
    }
}

typedef struct {
    double d;
    double v;
    double a;
} qp_motion_t;

static void integrate_jerk(qp_motion_t *motion, double jerk)
{
    motion->d += (motion->v * DT) + (0.5 * motion->a * DT * DT) + ((jerk * DT * DT * DT) / 6.0);
    motion->v += (motion->a * DT) + (0.5 * jerk * DT * DT);
    motion->a += jerk * DT;
}

/* z = A x. Thứ tự nhóm hàng là a, a-sc, a+sc, sc, e, d-e, d+e, j. */
static void constraint_values(double z[PP_QP_ROWS], size_t k,
                              qp_motion_t motion, double sc, double e, double j)
{
    z[k] = motion.a;
    z[N + k] = motion.a - sc;
    z[(2U * N) + k] = motion.a + sc;
    z[(3U * N) + k] = sc;
    z[(4U * N) + k] = e;
    z[(5U * N) + k] = motion.d - e;
    z[(6U * N) + k] = motion.d + e;
    z[(7U * N) + k] = j;
}

static void mul_a(const double x[PP_QP_VARS], double z[PP_QP_ROWS])
{
    qp_motion_t motion = {0};
    for (size_t k = 0U; k < N; k++) {
        integrate_jerk(&motion, x[k]);
        constraint_values(z, k, motion, x[N + k], x[(2U * N) + k], x[k]);
    }
}

/* Adjoint của bước tích phân đi từ cuối horizon về đầu. */
static void mul_at(const double y[PP_QP_ROWS], double out[PP_QP_VARS])
{
    qp_motion_t gradient = {0};
    for (size_t i = N; i-- > 0U;) {
        gradient.a += y[i] + y[N + i] + y[(2U * N) + i];
        gradient.d += y[(5U * N) + i] + y[(6U * N) + i];
        out[i] = (DT * gradient.a) + (0.5 * DT * DT * gradient.v)
                 + ((DT * DT * DT / 6.0) * gradient.d) + y[(7U * N) + i];
        out[N + i] = -y[N + i] + y[(2U * N) + i] + y[(3U * N) + i];
        out[(2U * N) + i] = y[(4U * N) + i] - y[(5U * N) + i] + y[(6U * N) + i];
        gradient.a += (DT * gradient.v) + (0.5 * DT * DT * gradient.d);
        gradient.v += DT * gradient.d;
    }
}

static double rho_row(const pp_qp_ws_t *ws, size_t r)
{
    return rho_block[r / N] * ws->rho;
}

static double clamp(double v, double lo, double hi)
{
    return (v < lo) ? lo : ((v > hi) ? hi : v);
}

static double max_abs(const double *v, size_t n)
{
    double m = 0.0;
    for (size_t i = 0U; i < n; i++) {
        m = fmax(m, fabs(v[i]));
    }
    return m;
}

typedef struct {
    double lo;
    double hi;
} qp_interval_t;

typedef struct {
    double d;
    double v;
    bool from_old;
} qp_linearization_t;

static qp_linearization_t linearize(qp_linearization_t previous, const pp_qp_problem_t *pb,
                                     size_t k, double free_d, double free_v)
{
    if (pb->has_old[k]) {
        return (qp_linearization_t){pb->d_old[k], (pb->d_old[k] - previous.d) / DT, true};
    }
    if (previous.from_old) {
        return (qp_linearization_t){previous.d + (previous.v * DT), previous.v, true};
    }
    /* Cold start: tư thế tuyến tính hóa nằm trong khoảng từ xe đến hành lang.
     * d_free thực vẫn được dùng trong chi phí và các hàng khoảng ngang. */
    const double lo = fmin(pb->d_min[k], pb->start.d);
    const double hi = fmax(pb->d_max[k], pb->start.d);
    return (qp_linearization_t){clamp(free_d, lo, hi), free_v, false};
}

/* Đảo công thức Frenet của pp_output_points tại điểm tuyến tính hóa (d, v).
 * Biên trả về giới hạn phần d'' do jerk tạo ra, sau khi trừ gia tốc đầu. */
static qp_interval_t acceleration_interval(const pp_qp_problem_t *pb, size_t k,
                                            qp_linearization_t point, qp_interval_t ay)
{
    const double speed = fmax(pb->v[k], QP_MIN_SPEED_MPS);
    const double need = speed * speed * pb->kappa[k];
    const double d1 = clamp(point.v / speed, -QP_MAX_D1, QP_MAX_D1);
    const double q = fmax(1.0 - (pb->kappa[k] * point.d), QP_MIN_Q);
    const double tangent = d1 / q;
    const double c = 1.0 / sqrt(1.0 + (tangent * tangent));
    const double extra = ((pb->dkappa[k] * point.d) + (pb->kappa[k] * d1)) * tangent;
    const double offset = (d1 * pb->ax[k]) - (speed * speed * extra);
    const double scale = (q * q) / fmax(c * c * c, QP_MIN_COS3);
    const double ref_ay = (c / q) * need;
    return (qp_interval_t){
        offset + (scale * (ay.lo - ref_ay)) - pb->start.d_ddot,
        offset + (scale * (ay.hi - ref_ay)) - pb->start.d_ddot
    };
}

static qp_interval_t project_interval(qp_interval_t acceleration, qp_interval_t reachable)
{
    acceleration.lo = fmin(acceleration.lo, reachable.hi);
    acceleration.hi = fmax(acceleration.hi, reachable.lo);
    if (acceleration.lo > acceleration.hi) {
        const double mid = clamp(0.5 * (acceleration.lo + acceleration.hi), reachable.lo, reachable.hi);
        acceleration = (qp_interval_t){mid, mid};
    }
    return acceleration;
}

static void soft_bounds(pp_qp_bounds_t *data, const pp_qp_problem_t *pb, size_t k,
                        double comfort, bool beyond)
{
    data->lo[N + k] = -QP_INF;
    data->hi[N + k] = beyond ? QP_INF : comfort - pb->start.d_ddot;
    data->lo[(2U * N) + k] = beyond ? -QP_INF : -comfort - pb->start.d_ddot;
    data->hi[(2U * N) + k] = QP_INF;
    data->lo[(3U * N) + k] = 0.0;
    data->hi[(3U * N) + k] = QP_INF;
    data->lo[(4U * N) + k] = 0.0;
    data->hi[(4U * N) + k] = QP_INF;
    data->lo[(5U * N) + k] = -QP_INF;
    data->hi[(5U * N) + k] = pb->d_max[k] - data->d_free[k];
    data->lo[(6U * N) + k] = pb->d_min[k] - data->d_free[k];
    data->hi[(6U * N) + k] = QP_INF;
}

static void constraint_rows(const pp_qp_problem_t *pb, const pp_calibration_t *cal, pp_qp_bounds_t *data)
{
    const double a0 = pb->start.d_ddot;
    const double comfort = pb->recentering ? fmin((double)cal->qp_a_comfort, (double)cal->qp_recenter_comfort)
                                          : (double)cal->qp_a_comfort;
    qp_linearization_t point = {pb->start.d, pb->start.d_dot, false};
    qp_interval_t reachable = {0.0, 0.0};
    for (size_t k = 0U; k < N; ++k) {
        const double t = (double)(k + 1U) * DT;
        data->d_free[k] = pb->start.d + (pb->start.d_dot * t) + (0.5 * a0 * t * t);
        data->v_free[k] = pb->start.d_dot + (a0 * t);
        point = linearize(point, pb, k, data->d_free[k], data->v_free[k]);
        const double j_ref = pp_qp_reference_jerk(pb, k);
        const double lo_j = -pb->jerk_limit - j_ref;
        const double hi_j = pb->jerk_limit - j_ref;
        data->lo[(7U * N) + k] = lo_j;
        data->hi[(7U * N) + k] = hi_j;

        const double speed = fmax(pb->v[k], QP_MIN_SPEED_MPS);
        const double v2 = speed * speed;
        const double need = v2 * pb->kappa[k];
        const double cap = pb->wheel_curvature_max > 0.0
            ? fmin(pb->ay_limit, v2 * pb->wheel_curvature_max) : pb->ay_limit;
        const double eps = fmin(cap, 0.5 * (double)cal->epsilon_ay);
        const double keep = cap - eps;
        const qp_interval_t ay = {
            need > keep ? fmin(need, cap) - eps : -cap,
            need < -keep ? fmax(need, -cap) + eps : cap
        };
        const qp_interval_t raw = acceleration_interval(pb, k, point, ay);
        data->raw_lo_a[k] = raw.lo;
        data->raw_hi_a[k] = raw.hi;

        /* Ưu tiên jerk khi biên gia tốc tuyến tính nằm ngoài tập có thể đạt được. */
        reachable.lo += lo_j * DT;
        reachable.hi += hi_j * DT;
        const qp_interval_t projected = project_interval(raw, reachable);
        reachable.lo = fmax(projected.lo, reachable.lo);
        reachable.hi = fmin(projected.hi, reachable.hi);
        data->lo[k] = projected.lo;
        data->hi[k] = projected.hi;

        soft_bounds(data, pb, k, comfort, need > keep || need < -keep);
    }
}

static void linear_cost(const pp_qp_matrices_t *w, const pp_qp_request_t *request,
                        pp_qp_bounds_t *data)
{
    const pp_qp_problem_t *pb = request->problem;
    const pp_calibration_t *cal = request->cal;
    const double a0 = pb->start.d_ddot;
    const double scale = (pb->recentering || pb->follow) ? (double)cal->qp_recenter_scale : 1.0;
    const double w_dev = (double)cal->qp_w_dev * scale;
    const double w_td = (double)cal->qp_w_term_d * scale;
    const double w_jtot = pb->follow ? 0.0 : (double)cal->qp_w_jerk_tot;
    double rd[N];
    double rv[N];
    const double ra = (double)cal->qp_w_acc * DT * a0;
    for (size_t k = 0U; k < N; ++k) {
        const double d_free = data->d_free[k];
        const double weight = cont_weight(cal, pb, k);
        const double tracking = weight > 0.0 ? weight * (d_free - pp_qp_continuity_target(pb, k)) : 0.0;
        rd[k] = ((w_dev * ramp(cal, k) * (d_free - pb->d_target)) + tracking) * DT;
        rv[k] = (double)cal->qp_w_vel * DT * data->v_free[k];
    }
    for (size_t i = 0U; i < N; ++i) {
        double sum = 0.0;
        for (size_t k = i; k < N; ++k) {
            sum += (w->position[k - i] * rd[k]) + (w->velocity[k - i] * rv[k]) + (DT * ra);
        }
        data->q[i] = sum
            + (w_td * w->position[N - 1U - i] * (data->d_free[N - 1U] - pb->d_target))
            + ((double)cal->qp_w_term_v * w->velocity[N - 1U - i] * data->v_free[N - 1U])
            + ((double)cal->qp_w_term_a * DT * a0)
            + (w_jtot * DT * pp_qp_reference_jerk(pb, i));
        data->q[N + i] = 0.0;
        data->q[(2U * N) + i] = 0.0;
    }
}

static double next_rho(const pp_qp_matrices_t *w, const pp_qp_ws_t *ws, const pp_calibration_t *cal,
                       const pp_qp_bounds_t *data)
{
    double ax[PP_QP_ROWS];
    double px[PP_QP_VARS];
    double aty[PP_QP_VARS];
    double rp[PP_QP_ROWS];
    double rdual[PP_QP_VARS];
    mul_a(ws->x, ax);
    mul_at(ws->y, aty);
    for (size_t a = 0U; a < N; a++) {
        double sum = 0.0;
        for (size_t b = 0U; b < N; b++) {
            sum += w->p[a][b] * ws->x[b];
        }
        px[a] = sum;
        px[N + a] = (double)cal->qp_w_comfort * ws->x[N + a];
        px[(2U * N) + a] = (double)cal->qp_w_corridor * ws->x[(2U * N) + a];
    }
    for (size_t r = 0U; r < PP_QP_ROWS; r++) {
        rp[r] = ax[r] - ws->z[r];
    }
    for (size_t i = 0U; i < PP_QP_VARS; i++) {
        rdual[i] = px[i] + data->q[i] + aty[i];
    }
    const double prim = max_abs(rp, PP_QP_ROWS)
        / fmax(fmax(max_abs(ax, PP_QP_ROWS), max_abs(ws->z, PP_QP_ROWS)), 1.0e-9);
    const double dual = max_abs(rdual, PP_QP_VARS)
        / fmax(fmax(max_abs(px, PP_QP_VARS), max_abs(aty, PP_QP_VARS)), fmax(max_abs(data->q, PP_QP_VARS), 1.0e-9));
    return clamp(ws->rho * sqrt(prim / fmax(dual, 1.0e-12)), QP_RHO_MIN, QP_RHO_MAX);
}

static void iterate(const pp_qp_matrices_t *w, pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_bounds_t *data)
{
    double rhs[PP_QP_VARS];
    double at[PP_QP_VARS];
    double xt[PP_QP_VARS];
    double zt[PP_QP_ROWS];
    double tmp[PP_QP_ROWS];
    for (size_t r = 0U; r < PP_QP_ROWS; r++) {
        tmp[r] = (rho_row(ws, r) * ws->z[r]) - ws->y[r];
    }
    mul_at(tmp, at);
    for (size_t i = 0U; i < PP_QP_VARS; i++) {
        rhs[i] = (QP_SIGMA * ws->x[i]) - data->q[i] + at[i];
    }
    chol_solve(w, rhs);
    const double ks = (double)cal->qp_w_comfort + QP_SIGMA
                      + ((rho_block[1] + rho_block[2] + rho_block[3]) * ws->rho);
    const double ke = (double)cal->qp_w_corridor + QP_SIGMA
                      + ((rho_block[4] + rho_block[5] + rho_block[6]) * ws->rho);
    for (size_t i = 0U; i < N; i++) {
        xt[i] = rhs[i];
        xt[N + i] = rhs[N + i] / ks;
        xt[(2U * N) + i] = rhs[(2U * N) + i] / ke;
    }
    mul_a(xt, zt);
    for (size_t i = 0U; i < PP_QP_VARS; i++) {
        ws->x[i] = (QP_ALPHA * xt[i]) + ((1.0 - QP_ALPHA) * ws->x[i]);
    }
    for (size_t r = 0U; r < PP_QP_ROWS; r++) {
        const double zr = (QP_ALPHA * zt[r]) + ((1.0 - QP_ALPHA) * ws->z[r]);
        const double rho = rho_row(ws, r);
        const double zn = clamp(zr + (ws->y[r] / rho), data->lo[r], data->hi[r]);
        ws->y[r] += rho * (zr - zn);
        ws->z[r] = zn;
    }
}

static bool should_adapt_rho(uint32_t it, uint32_t iters)
{
    if (it == iters) {
        return true;
    }
    if (iters <= 60U) {
        const uint32_t every = (iters + QP_RHO_ADAPTS - 1U) / QP_RHO_ADAPTS;
        return (it % every) == 0U;
    }
    return (it == 12U) || (it == 30U) || (it == 75U);
}

static void seed_rows(const pp_qp_bounds_t *b, const double j[N], double ax[PP_QP_ROWS])
{
    qp_motion_t motion = {0};
    for (size_t k = 0U; k < N; k++) {
        integrate_jerk(&motion, j[k]);
        const double sc = fmax(0.0, fmax(motion.a - b->hi[N + k], b->lo[(2U * N) + k] - motion.a));
        const double e = fmax(0.0, fmax(motion.d - b->hi[(5U * N) + k], b->lo[(6U * N) + k] - motion.d));
        constraint_values(ax, k, motion, sc, e, j[k]);
    }
}

static double cand_score(const pp_qp_matrices_t *w, const pp_qp_bounds_t *data, const pp_calibration_t *cal,
                         const double j[N])
{
    double ax[PP_QP_ROWS];
    seed_rows(data, j, ax);
    double cost = 0.0;
    for (size_t a = 0U; a < N; a++) {
        double px_a = 0.0;
        for (size_t b = 0U; b < N; b++) {
            px_a += w->p[a][b] * j[b];
        }
        const double sc = ax[(3U * N) + a];
        const double e = ax[(4U * N) + a];
        cost += (0.5 * j[a] * px_a) + (data->q[a] * j[a])
                + (0.5 * (double)cal->qp_w_comfort * sc * sc)
                + (0.5 * (double)cal->qp_w_corridor * e * e);
    }
    double viol = 0.0;
    for (size_t r = 0U; r < PP_QP_ROWS; r++) {
        const double over = fmax(0.0, ax[r] - data->hi[r]);
        const double under = fmax(0.0, data->lo[r] - ax[r]);
        viol += (over * over) + (under * under);
    }
    return cost + ((double)cal->qp_seed_violation_weight * viol);
}

void pp_qp_clamp_seed(const pp_qp_problem_t *pb, double seed[PP_QP_N])
{
    for (size_t k = 0U; k < N; ++k) {
        const double ref = pp_qp_reference_jerk(pb, k);
        seed[k] = clamp(seed[k], -pb->jerk_limit - ref, pb->jerk_limit - ref);
    }
}

static void reset_dual(pp_qp_ws_t *ws, const pp_calibration_t *cal)
{
    (void)memset(ws->y, 0, sizeof(ws->y));
    ws->rho = (double)cal->qp_rho0;
}

static void seed_primal(pp_qp_ws_t *ws, const pp_qp_bounds_t *bounds, const double *seed)
{
    if (seed != NULL) {
        (void)memcpy(ws->x, seed, sizeof(double) * N);
    }
    seed_rows(bounds, ws->x, ws->z);
    for (size_t k = 0U; k < N; ++k) {
        ws->x[N + k] = ws->z[(3U * N) + k];
        ws->x[(2U * N) + k] = ws->z[(4U * N) + k];
    }
}

static const double *better_seed(const pp_qp_ws_t *ws, const pp_qp_scratch_t *scratch,
                                 const pp_qp_request_t *request)
{
    const double *seed = request->seed;
    const pp_qp_matrices_t *w = &scratch->matrices;
    const pp_qp_bounds_t *b = &scratch->bounds;
    if (seed != NULL && cand_score(w, b, request->cal, seed) < cand_score(w, b, request->cal, ws->x)) {
        return seed;
    }
    return NULL;
}

static void initialize(pp_qp_ws_t *ws, const pp_qp_scratch_t *scratch,
                       const pp_qp_request_t *request)
{
    const pp_calibration_t *cal = request->cal;
    const bool cold = !ws->warm || !isfinite(ws->rho) || ws->rho <= 0.0;
    if (cold) {
        (void)memset(ws->x, 0, sizeof(ws->x));
    }
    const pp_qp_bounds_t *b = &scratch->bounds;
    const double *seed = better_seed(ws, scratch, request);
    const bool target_changed = !cold && fabs(request->problem->d_target - ws->d_target)
                                       > (double)cal->qp_target_change;
    if (cold || seed != NULL || target_changed) {
        reset_dual(ws, cal);
        seed_primal(ws, b, seed);
    } else {
        mul_a(ws->x, ws->z);
    }
    for (size_t r = 0U; r < PP_QP_ROWS; ++r) {
        ws->z[r] = clamp(ws->z[r], b->lo[r], b->hi[r]);
    }
}

static bool run_admm(pp_qp_ws_t *ws, pp_qp_scratch_t *scratch, const pp_calibration_t *cal)
{
    pp_qp_matrices_t *w = &scratch->matrices;
    const pp_qp_bounds_t *b = &scratch->bounds;
    if (!factor(w, ws->rho)) {
        return false;
    }
    for (uint32_t it = 1U; it <= cal->qp_iters; ++it) {
        iterate(w, ws, cal, b);
        if (!should_adapt_rho(it, cal->qp_iters)) {
            continue;
        }
        const double rho = next_rho(w, ws, cal, b);
        if (rho > QP_RHO_CHANGE * ws->rho || rho < ws->rho / QP_RHO_CHANGE) {
            ws->rho = rho;
            if (it < cal->qp_iters && !factor(w, ws->rho)) {
                return false;
            }
        }
    }
    return true;
}

static bool integrate_path(const double jerk[PP_QP_N], const pp_lateral_state_t *start,
                           pp_lateral_path_t *out)
{
    out->d[0] = start->d;
    out->d_dot[0] = start->d_dot;
    out->d_ddot[0] = start->d_ddot;
    qp_motion_t motion = {.d = start->d, .v = start->d_dot, .a = start->d_ddot};
    for (size_t k = 0U; k < N; ++k) {
        integrate_jerk(&motion, jerk[k]);
        out->d[k + 1U] = motion.d;
        out->d_dot[k + 1U] = motion.v;
        out->d_ddot[k + 1U] = motion.a;
        if (!isfinite(motion.d) || !isfinite(motion.v) || !isfinite(motion.a)) {
            return false;
        }
    }
    return true;
}

static bool finite_iterates(const pp_qp_ws_t *ws)
{
    for (size_t k = 0U; k < PP_QP_VARS; ++k) {
        if (!isfinite(ws->x[k])) {
            return false;
        }
    }
    for (size_t k = 0U; k < PP_QP_ROWS; ++k) {
        if (!isfinite(ws->z[k]) || !isfinite(ws->y[k])) {
            return false;
        }
    }
    return isfinite(ws->rho);
}

static bool inside_hard_bounds(const pp_qp_ws_t *ws, const pp_qp_bounds_t *b,
                               const pp_lateral_path_t *path)
{
    /* Dung sai chẩn đoán hàng nội bộ. Giới hạn path cuối kiểm ở đơn vị vật lý. */
    const double tolerance = 1.0e-6;
    for (size_t k = 0U; k < N; ++k) {
        const double a = path->d_ddot[k + 1U] - path->d_ddot[0];
        const size_t j = 7U * N + k;
        if (a < b->raw_lo_a[k] - tolerance || a > b->raw_hi_a[k] + tolerance
            || ws->x[k] < b->lo[j] - tolerance || ws->x[k] > b->hi[j] + tolerance) {
            return false;
        }
    }
    return true;
}

pp_qp_status_t pp_qp_solve(pp_qp_ws_t *ws, pp_qp_scratch_t *scratch,
                            const pp_qp_request_t *request, pp_lateral_path_t *out)
{
    const pp_qp_problem_t *pb = request->problem;
    integrators(&scratch->matrices);
    jerk_cost(&scratch->matrices, request->cal, pb);
    constraint_rows(pb, request->cal, &scratch->bounds);
    linear_cost(&scratch->matrices, request, &scratch->bounds);
    initialize(ws, scratch, request);
    if (!run_admm(ws, scratch, request->cal) || !finite_iterates(ws)
        || !integrate_path(ws->x, &pb->start, out)) {
        pp_qp_reset(ws);
        return PP_QP_NUMERIC_FAILURE;
    }
    ws->warm = true;
    ws->d_target = pb->d_target;
    return inside_hard_bounds(ws, &scratch->bounds, out) ? PP_QP_CONSTRAINTS_MET : PP_QP_APPROXIMATE;
}
