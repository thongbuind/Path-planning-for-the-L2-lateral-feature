#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "generators/qp.h"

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

/* Ma trận làm việc tính lại mỗi chu kỳ trên stack để pp_qp_ws_t gọn nhẹ trong state LCC. */
typedef struct {
    double ma[N][N];
    double mv[N][N];
    double md[N][N];
    double p[N][N];
    double l[N][N];
} qp_work_t;

typedef struct {
    double q[PP_QP_VARS];
    double lo[PP_QP_ROWS];
    double hi[PP_QP_ROWS];
    double raw_lo_a[N];
    double raw_hi_a[N];
    double d_free[N];
    double v_free[N];
    double a_free[N];
} qp_data_t;

void pp_qp_reset(pp_qp_ws_t *ws)
{
    if (ws != NULL) {
        ws->warm = false;
        ws->rho = 0.0;
    }
}

/* Tích phân chính xác jerk hằng từng đoạn để lập các ma trận của d'', d' và d. */
static void integrators(qp_work_t *w)
{
    for (size_t k = 0U; k < N; k++) {
        const double t = (double)(k + 1U) * DT;
        for (size_t i = 0U; i < N; i++) {
            const double tau = t - ((double)i * DT);
            const bool before = i <= k;
            w->ma[k][i] = before ? DT : 0.0;
            w->mv[k][i] = before ? (((tau * tau) - ((tau - DT) * (tau - DT))) / 2.0) : 0.0;
            w->md[k][i] = before ? (((tau * tau * tau) - ((tau - DT) * (tau - DT) * (tau - DT))) / 6.0)
                                 : 0.0;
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

static void jerk_cost(qp_work_t *w, const pp_calibration_t *cal, const pp_qp_problem_t *pb)
{
    const double scale = (pb->recentering || pb->follow) ? (double)cal->qp_recenter_scale : 1.0;
    const double w_dev = (double)cal->qp_w_dev * scale;
    const double w_td = (double)cal->qp_w_term_d * scale;
    const double w_vel = (double)cal->qp_w_vel;
    const double w_acc = (double)cal->qp_w_acc;
    const double w_jtot = pb->follow ? 0.0 : (double)cal->qp_w_jerk_tot;
    const double w_j = ((double)cal->qp_w_jerk + w_jtot) * DT;

    for (size_t a = 0U; a < N; a++) {
        for (size_t b = 0U; b <= a; b++) {
            double sum = 0.0;
            for (size_t k = 0U; k < N; k++) {
                const double wtd = ((w_dev * ramp(cal, k)) + cont_weight(cal, pb, k)) * DT;
                sum += wtd * w->md[k][a] * w->md[k][b];
                if (w_vel > 0.0) {
                    sum += (w_vel * DT) * w->mv[k][a] * w->mv[k][b];
                }
                if (w_acc > 0.0) {
                    sum += (w_acc * DT) * w->ma[k][a] * w->ma[k][b];
                }
            }
            sum += (w_td * w->md[N - 1U][a] * w->md[N - 1U][b])
                   + ((double)cal->qp_w_term_v * w->mv[N - 1U][a] * w->mv[N - 1U][b])
                   + ((double)cal->qp_w_term_a * w->ma[N - 1U][a] * w->ma[N - 1U][b])
                   + ((a == b) ? w_j : 0.0);
            w->p[a][b] = sum;
            w->p[b][a] = sum;
        }
    }
}

static bool factor(qp_work_t *w, double rho)
{
    const double ra = rho_block[0] + rho_block[1] + rho_block[2];
    const double rd = rho_block[5] + rho_block[6];
    for (size_t a = 0U; a < N; a++) {
        for (size_t b = 0U; b <= a; b++) {
            double ata = 0.0;
            for (size_t k = 0U; k < N; k++) {
                ata += (ra * w->ma[k][a] * w->ma[k][b]) + (rd * w->md[k][a] * w->md[k][b]);
            }
            double sum = w->p[a][b] + (rho * ata) + ((a == b) ? (QP_SIGMA + (rho_block[7] * rho)) : 0.0);
            for (size_t c = 0U; c < b; c++) {
                sum -= w->l[a][c] * w->l[b][c];
            }
            if (a == b) {
                if (!(sum > 0.0)) {
                    return false;
                }
                w->l[a][a] = sqrt(sum);
            } else {
                w->l[a][b] = sum / w->l[b][b];
            }
        }
        for (size_t b = a + 1U; b < N; b++) {
            w->l[a][b] = 0.0;
        }
    }
    return true;
}

static void chol_solve(const qp_work_t *w, double r[N])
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

/* z = A x. Thứ tự nhóm hàng là a, a-sc, a+sc, sc, e, d-e, d+e, j. */
static void mul_a(const qp_work_t *w, const double x[PP_QP_VARS], double z[PP_QP_ROWS])
{
    const double *j = &x[0];
    const double *sc = &x[N];
    const double *e = &x[2U * N];
    for (size_t k = 0U; k < N; k++) {
        double a = 0.0;
        double d = 0.0;
        for (size_t i = 0U; i <= k; i++) {
            a += w->ma[k][i] * j[i];
            d += w->md[k][i] * j[i];
        }
        z[k] = a;
        z[N + k] = a - sc[k];
        z[(2U * N) + k] = a + sc[k];
        z[(3U * N) + k] = sc[k];
        z[(4U * N) + k] = e[k];
        z[(5U * N) + k] = d - e[k];
        z[(6U * N) + k] = d + e[k];
        z[(7U * N) + k] = j[k];
    }
}

static void mul_at(const qp_work_t *w, const double y[PP_QP_ROWS], double out[PP_QP_VARS])
{
    for (size_t i = 0U; i < N; i++) {
        double sum = 0.0;
        for (size_t k = i; k < N; k++) {
            sum += w->ma[k][i] * (y[k] + y[N + k] + y[(2U * N) + k]);
            sum += w->md[k][i] * (y[(5U * N) + k] + y[(6U * N) + k]);
        }
        out[i] = sum + y[(7U * N) + i];
        out[N + i] = -y[N + i] + y[(2U * N) + i] + y[(3U * N) + i];
        out[(2U * N) + i] = y[(4U * N) + i] - y[(5U * N) + i] + y[(6U * N) + i];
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

static void bounds(const qp_work_t *w, double d_target_before, bool warm_before,
                   const pp_calibration_t *cal, const pp_qp_problem_t *pb, qp_data_t *data)
{
    const double d0 = pb->start.d;
    const double v0 = pb->start.d_dot;
    const double a0 = pb->start.d_ddot;
    const double scale = (pb->recentering || pb->follow) ? (double)cal->qp_recenter_scale : 1.0;
    const double w_dev = (double)cal->qp_w_dev * scale;
    const double w_td = (double)cal->qp_w_term_d * scale;
    const double w_jtot = pb->follow ? 0.0 : (double)cal->qp_w_jerk_tot;
    const double ac_soft = pb->recentering ? fmin((double)cal->qp_a_comfort, 0.35)
                                           : (double)cal->qp_a_comfort;
    const double eps = 0.5 * (double)cal->epsilon_ay;
    const double keep = pb->ay_limit - eps;
    /* Dịch path cũ cùng lượng đổi offset T8 để continuity ngắn hạn không ghìm về mục tiêu cũ. */
    const double shift = warm_before ? (pb->d_target - d_target_before) : 0.0;
    double rd[N];
    double rv[N];
    double ra[N];
    double j_ref[N];
    double f_lo = 0.0;
    double f_hi = 0.0;
    double prev_d_bar = d0;
    double prev_v_bar = v0;
    bool had_old = false;

    for (size_t k = 0U; k < N; k++) {
        const double t = (double)(k + 1U) * DT;
        const double d_free = d0 + (v0 * t) + (0.5 * a0 * t * t);
        const double v_free = v0 + (a0 * t);
        data->d_free[k] = d_free;
        data->v_free[k] = v_free;
        data->a_free[k] = a0;

        double d_bar = d_free;
        double v_bar = v_free;
        if (pb->has_old[k]) {
            d_bar = pb->d_old[k];
            v_bar = (d_bar - prev_d_bar) / DT;
            had_old = true;
        } else if (had_old) {
            v_bar = prev_v_bar;
            d_bar = prev_d_bar + (v_bar * DT);
        }
        prev_d_bar = d_bar;
        prev_v_bar = v_bar;

        const double s_dot = fmax(pb->v[k], QP_MIN_SPEED_MPS);
        const double need = s_dot * s_dot * pb->kappa[k];
        rd[k] = ((w_dev * ramp(cal, k) * (d_free - pb->d_target))
                 + (cont_weight(cal, pb, k) * (d_free - (pb->d_old[k] + shift)))) * DT;
        rv[k] = (double)cal->qp_w_vel * DT * v_free;
        ra[k] = (double)cal->qp_w_acc * DT * a0;

        /* Jerk ngang của path gồm thành phần hình học v³ dkappa/ds + 2 v ax kappa + j. */
        j_ref[k] = (pb->v[k] * pb->v[k] * pb->v[k] * pb->dkappa[k])
                   + (2.0 * pb->v[k] * pb->ax[k] * pb->kappa[k]);
        const double lo_j = -pb->jerk_limit - j_ref[k];
        const double hi_j = pb->jerk_limit - j_ref[k];
        data->lo[(7U * N) + k] = lo_j;
        data->hi[(7U * N) + k] = hi_j;

        /* Đảo chính xác công thức Frenet trong output.c tại (d_bar, v_bar):
         * a_y = v^2 * (((((d2 + extra) * c^2) / q) + kappa) * c / q), d2 = (d'' - d1 * ax) / v^2. */
        const double d1 = clamp(v_bar / s_dot, -QP_MAX_D1, QP_MAX_D1);
        const double q = fmax(1.0 - (pb->kappa[k] * d_bar), QP_MIN_Q);
        const double t_theta = d1 / q;
        const double c = 1.0 / sqrt(1.0 + (t_theta * t_theta));
        const double c3 = fmax(c * c * c, QP_MIN_COS3);
        const double extra = ((pb->dkappa[k] * d_bar) + (pb->kappa[k] * d1)) * t_theta;
        const double a_offset = (d1 * pb->ax[k]) - (s_dot * s_dot * extra);
        const double scale_ay = (q * q) / c3;
        const double ref_ay = (c / q) * need;
        const double lo_ay = (need > keep) ? (fmin(need, pb->ay_limit) - eps) : -pb->ay_limit;
        const double hi_ay = (need < -keep) ? (fmax(need, -pb->ay_limit) + eps) : pb->ay_limit;
        double lo_a = a_offset + (scale_ay * (lo_ay - ref_ay)) - a0;
        double hi_a = a_offset + (scale_ay * (hi_ay - ref_ay)) - a0;
        data->raw_lo_a[k] = lo_a;
        data->raw_hi_a[k] = hi_a;

        /* Chiếu lên tập đạt được dưới ràng buộc jerk cứng để bài toán luôn khả thi đồng thời. */
        const double r_lo = f_lo + (fmin(lo_j, hi_j) * DT);
        const double r_hi = f_hi + (fmax(lo_j, hi_j) * DT);
        if (lo_a > r_hi) {
            lo_a = r_hi;
        }
        if (hi_a < r_lo) {
            hi_a = r_lo;
        }
        if (lo_a > hi_a) {
            const double mid = clamp(0.5 * (lo_a + hi_a), r_lo, r_hi);
            lo_a = mid;
            hi_a = mid;
        }
        f_lo = fmax(lo_a, r_lo);
        f_hi = fmin(hi_a, r_hi);
        data->lo[k] = lo_a;
        data->hi[k] = hi_a;

        const bool beyond = (need > keep) || (need < -keep);
        data->lo[N + k] = -QP_INF;
        data->hi[N + k] = beyond ? QP_INF : (ac_soft - a0);
        data->lo[(2U * N) + k] = beyond ? -QP_INF : (-ac_soft - a0);
        data->hi[(2U * N) + k] = QP_INF;
        data->lo[(3U * N) + k] = 0.0;
        data->hi[(3U * N) + k] = QP_INF;
        data->lo[(4U * N) + k] = 0.0;
        data->hi[(4U * N) + k] = QP_INF;
        data->lo[(5U * N) + k] = -QP_INF;
        data->hi[(5U * N) + k] = pb->d_max[k] - d_free;
        data->lo[(6U * N) + k] = pb->d_min[k] - d_free;
        data->hi[(6U * N) + k] = QP_INF;
    }

    for (size_t i = 0U; i < N; i++) {
        double sum = 0.0;
        for (size_t k = i; k < N; k++) {
            sum += (w->md[k][i] * rd[k]) + (w->mv[k][i] * rv[k]) + (w->ma[k][i] * ra[k]);
        }
        data->q[i] = sum
            + (w_td * w->md[N - 1U][i] * (data->d_free[N - 1U] - pb->d_target))
            + ((double)cal->qp_w_term_v * w->mv[N - 1U][i] * data->v_free[N - 1U])
            + ((double)cal->qp_w_term_a * w->ma[N - 1U][i] * data->a_free[N - 1U])
            + (w_jtot * DT * j_ref[i]);
        data->q[N + i] = 0.0;
        data->q[(2U * N) + i] = 0.0;
    }
}

static double next_rho(const qp_work_t *w, const pp_qp_ws_t *ws, const pp_calibration_t *cal,
                       const qp_data_t *data)
{
    double ax[PP_QP_ROWS];
    double px[PP_QP_VARS];
    double aty[PP_QP_VARS];
    double rp[PP_QP_ROWS];
    double rdual[PP_QP_VARS];
    mul_a(w, ws->x, ax);
    mul_at(w, ws->y, aty);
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

static void iterate(const qp_work_t *w, pp_qp_ws_t *ws, const pp_calibration_t *cal, const qp_data_t *data)
{
    double rhs[PP_QP_VARS];
    double at[PP_QP_VARS];
    double xt[PP_QP_VARS];
    double zt[PP_QP_ROWS];
    double tmp[PP_QP_ROWS];
    for (size_t r = 0U; r < PP_QP_ROWS; r++) {
        tmp[r] = (rho_row(ws, r) * ws->z[r]) - ws->y[r];
    }
    mul_at(w, tmp, at);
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
    mul_a(w, xt, zt);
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

static void compute_stats(const qp_work_t *w, pp_qp_ws_t *ws)
{
    double ax[PP_QP_ROWS];
    double diff[PP_QP_ROWS];
    mul_a(w, ws->x, ax);
    for (size_t r = 0U; r < PP_QP_ROWS; r++) {
        diff[r] = ax[r] - ws->z[r];
    }
    ws->residual = max_abs(diff, PP_QP_ROWS)
        / fmax(fmax(max_abs(ax, PP_QP_ROWS), max_abs(ws->z, PP_QP_ROWS)), 1.0e-6);
    double sum = 0.0;
    for (size_t i = N; i < PP_QP_VARS; i++) {
        sum += fabs(ws->x[i]);
    }
    ws->slack = sum;
}

void pp_qp_stats(const pp_qp_ws_t *ws, double *residual, double *slack)
{
    *residual = ws->residual;
    *slack = ws->slack;
}

void pp_qp_check(const pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                 double d_target_before, bool warm_before, double *dual, double *viol_ay, double *viol_jerk)
{
    qp_work_t w;
    qp_data_t data;
    double ax[PP_QP_ROWS];
    double px[PP_QP_VARS];
    double aty[PP_QP_VARS];
    double rdual[PP_QP_VARS];
    integrators(&w);
    jerk_cost(&w, cal, pb);
    bounds(&w, d_target_before, warm_before, cal, pb, &data);
    mul_a(&w, ws->x, ax);
    mul_at(&w, ws->y, aty);
    double vay = 0.0;
    double vj = 0.0;
    for (size_t k = 0U; k < N; k++) {
        vay = fmax(vay, fmax(data.raw_lo_a[k] - ax[k], ax[k] - data.raw_hi_a[k]));
        const double jk = ws->x[k];
        vj = fmax(vj, fmax(data.lo[(7U * N) + k] - jk, jk - data.hi[(7U * N) + k]));
        double sum = 0.0;
        for (size_t b = 0U; b < N; b++) {
            sum += w.p[k][b] * ws->x[b];
        }
        px[k] = sum;
        px[N + k] = (double)cal->qp_w_comfort * ws->x[N + k];
        px[(2U * N) + k] = (double)cal->qp_w_corridor * ws->x[(2U * N) + k];
    }
    for (size_t i = 0U; i < PP_QP_VARS; i++) {
        rdual[i] = px[i] + data.q[i] + aty[i];
    }
    *viol_ay = vay;
    *viol_jerk = vj;
    *dual = max_abs(rdual, PP_QP_VARS)
        / fmax(fmax(max_abs(px, PP_QP_VARS), max_abs(aty, PP_QP_VARS)), fmax(max_abs(data.q, PP_QP_VARS), 1.0e-9));
}

static bool should_adapt_rho(uint32_t it, uint32_t iters)
{
    if (it == iters) {
        return true;
    }
    if (iters <= 60U) {
        const uint32_t every = (iters / QP_RHO_ADAPTS) + (((iters % QP_RHO_ADAPTS) != 0U) ? 1U : 0U);
        return (it % every) == 0U;
    }
    return (it == 12U) || (it == 30U) || (it == 75U) || (it == 180U) || (it == 400U) || (it == 750U);
}

static double cand_score(const qp_work_t *w, const qp_data_t *data, const pp_calibration_t *cal,
                         const double j[PP_QP_N])
{
    double x[PP_QP_VARS];
    double ax[PP_QP_ROWS];
    (void)memcpy(x, j, sizeof(double) * N);
    for (size_t k = 0U; k < N; k++) {
        double a = 0.0;
        double d = 0.0;
        for (size_t i = 0U; i <= k; i++) {
            a += w->ma[k][i] * j[i];
            d += w->md[k][i] * j[i];
        }
        x[N + k] = fmax(0.0, fmax(a - data->hi[N + k], data->lo[(2U * N) + k] - a));
        x[(2U * N) + k] = fmax(0.0, fmax(d - data->hi[(5U * N) + k], data->lo[(6U * N) + k] - d));
    }
    mul_a(w, x, ax);
    double cost = 0.0;
    for (size_t a = 0U; a < N; a++) {
        double px_a = 0.0;
        for (size_t b = 0U; b < N; b++) {
            px_a += w->p[a][b] * x[b];
        }
        cost += (0.5 * x[a] * px_a) + (data->q[a] * x[a])
                + (0.5 * (double)cal->qp_w_comfort * x[N + a] * x[N + a])
                + (0.5 * (double)cal->qp_w_corridor * x[(2U * N) + a] * x[(2U * N) + a]);
    }
    double viol = 0.0;
    for (size_t r = 0U; r < PP_QP_ROWS; r++) {
        const double over = fmax(0.0, ax[r] - data->hi[r]);
        const double under = fmax(0.0, data->lo[r] - ax[r]);
        viol += (over * over) + (under * under);
    }
    return cost + (1000.0 * viol);
}

bool pp_qp_prefer_seed(const pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                       const double seed[PP_QP_N])
{
    if ((ws == NULL) || (cal == NULL) || (pb == NULL) || (seed == NULL) || !ws->warm) {
        return true;
    }
    qp_work_t w;
    qp_data_t data;
    integrators(&w);
    jerk_cost(&w, cal, pb);
    bounds(&w, ws->d_target, ws->warm, cal, pb, &data);
    return cand_score(&w, &data, cal, seed) < cand_score(&w, &data, cal, ws->x);
}

bool pp_generate_qp(pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                    pp_lateral_path_t *out)
{
    return pp_generate_qp_seeded(ws, cal, pb, NULL, out);
}

bool pp_generate_qp_seeded(pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                           const double seed[PP_QP_N], pp_lateral_path_t *out)
{
    bool ok = (ws != NULL) && (cal != NULL) && (pb != NULL) && (out != NULL);
    if (ok) {
        qp_work_t w;
        qp_data_t data;
        integrators(&w);
        jerk_cost(&w, cal, pb);
        if (!ws->warm || !(ws->rho > 0.0)) {
            (void)memset(ws->x, 0, sizeof(ws->x));
            (void)memset(ws->y, 0, sizeof(ws->y));
            ws->rho = (double)cal->qp_rho0;
        }
        bounds(&w, ws->d_target, ws->warm, cal, pb, &data);
        if (seed != NULL) {
            (void)memcpy(ws->x, seed, sizeof(double) * N);
            for (size_t k = 0U; k < N; k++) {
                double a = 0.0;
                double d = 0.0;
                for (size_t i = 0U; i <= k; i++) {
                    a += w.ma[k][i] * seed[i];
                    d += w.md[k][i] * seed[i];
                }
                ws->x[N + k] = fmax(0.0, fmax(a - data.hi[N + k], data.lo[(2U * N) + k] - a));
                ws->x[(2U * N) + k] = fmax(0.0, fmax(d - data.hi[(5U * N) + k], data.lo[(6U * N) + k] - d));
            }
        }
        /* Warm start dùng z và y cũ (hoặc slack nhất quán nếu có seed), kẹp z vào giới hạn chu kỳ này. */
        double ax[PP_QP_ROWS];
        mul_a(&w, ws->x, ax);
        for (size_t r = 0U; r < PP_QP_ROWS; r++) {
            ws->z[r] = clamp(ax[r], data.lo[r], data.hi[r]);
        }
        ok = factor(&w, ws->rho);
        const uint32_t iters = (uint32_t)fmax(1.0, (double)cal->qp_iters);
        ws->iterations = iters;
        for (uint32_t it = 1U; ok && (it <= iters); it++) {
            iterate(&w, ws, cal, &data);
            if (should_adapt_rho(it, iters)) {
                const double rho = next_rho(&w, ws, cal, &data);
                if ((rho > (QP_RHO_CHANGE * ws->rho)) || (rho < (ws->rho / QP_RHO_CHANGE))) {
                    ws->rho = rho;
                    if (it < iters) {
                        ok = factor(&w, ws->rho);
                    }
                }
            }
        }
        compute_stats(&w, ws);
        out->d[0] = pb->start.d;
        out->d_dot[0] = pb->start.d_dot;
        out->d_ddot[0] = pb->start.d_ddot;
        for (size_t k = 0U; ok && (k < N); k++) {
            const double j = ws->x[k];
            out->d[k + 1U] = out->d[k] + (out->d_dot[k] * DT) + (0.5 * out->d_ddot[k] * DT * DT)
                             + ((j * DT * DT * DT) / 6.0);
            out->d_dot[k + 1U] = out->d_dot[k] + (out->d_ddot[k] * DT) + (0.5 * j * DT * DT);
            out->d_ddot[k + 1U] = out->d_ddot[k] + (j * DT);
            ok = isfinite(out->d[k + 1U]) && isfinite(out->d_dot[k + 1U]) && isfinite(out->d_ddot[k + 1U]);
        }
        ws->warm = ok;
        ws->d_target = pb->d_target;
    }
    return ok;
}
