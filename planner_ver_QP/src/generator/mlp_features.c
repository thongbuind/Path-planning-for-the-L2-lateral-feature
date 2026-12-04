#include <stddef.h>

#include "mlp_features.h"

#define N PP_QP_N

static void old_path_features(const pp_qp_problem_t *pb, double out[7])
{
    /* Tỉ lệ có path cũ, năm bước trong vùng continuity và độ lệch cuối. */
    double share = 0.0;
    double last = 0.0;
    for (size_t k = 0U; k < N; k++) {
        if (pb->has_old[k]) {
            last = pp_qp_continuity_target(pb, k);
            share += 1.0;
        }
    }
    out[0] = share / (double)N;
    for (size_t k = 0U; k < 5U; k++) {
        out[1U + k] = pb->has_old[k] ? pp_qp_continuity_target(pb, k) : 0.0;
    }
    out[6] = last;
}

void mlp_features(const pp_qp_problem_t *pb, double out[MLP_FEATURES])
{
    static const size_t knots4[4] = {0U, 9U, 19U, N - 1U};
    static const size_t knots7[7] = {0U, 2U, 5U, 9U, 14U, 21U, N - 1U};
    out[0] = pb->start.d;
    out[1] = pb->start.d_dot;
    out[2] = pb->start.d_ddot;
    out[3] = pb->d_target;
    out[4] = pb->d_min[0];
    out[5] = pb->d_max[0];
    old_path_features(pb, &out[6]);
    for (size_t i = 0U; i < 4U; i++) {
        const size_t k = knots4[i];
        out[13U + i] = pb->v[k];
        out[17U + i] = pb->ax[k];
    }
    for (size_t i = 0U; i < 7U; i++) {
        const size_t k = knots7[i];
        const double v = pb->v[k];
        out[21U + i] = v * v * pb->kappa[k];
        out[28U + i] = pp_qp_reference_jerk(pb, k);
    }
    for (size_t i = 1U; i < 4U; i++) {
        const size_t k = knots4[i];
        out[33U + (2U * i)] = pb->d_min[k];
        out[34U + (2U * i)] = pb->d_max[k];
    }
    out[41] = pb->ay_limit;
    out[42] = pb->recentering ? 1.0 : 0.0;
    out[43] = pb->follow ? 1.0 : 0.0;
    out[44] = pb->from_old ? 1.0 : 0.0;
}
