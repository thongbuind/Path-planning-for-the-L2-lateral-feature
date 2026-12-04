/* qp_jerk_admm với warm start do MLP dự đoán. Chỉ sửa trong thư mục này (research/generator/README.md). */

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "generators/pp_t7.h"
#include "generators/qp.h"
#include "generators/t7_common.h"
#include "generators/t7_qp_problem.h"
#include "mlp_features.h"
#include "mlp_infer.h"
#include "output.h"
#include "weights.h"
/* Hàm dịch của luồng A, dùng nguyên; nguồn shift.c có trong generator.cmake. */
#include "shift.h"

#define N PP_QP_N

void pp_t7_reset(pp_t7_ws_t *ws)
{
    if (ws != NULL) {
        pp_qp_reset(&ws->qp);
        ws->follow_last = false;
        ws->fallback = 0U;
        ws->infer_ops = 0U;
        ws->shifted = false;
    }
}

/* Nghiệm trước dịch được khi đó là lần giải của chu kỳ trước trên cùng đường tham chiếu và điểm đầu nằm trên
 * path cũ: cùng điều kiện với qp_jerk_admm_shift_warmstart. */
static bool can_shift(const pp_t7_ws_t *ws, const pp_t7_input_t *in)
{
    return ws->qp.warm && (ws->qp.rho > 0.0) && !in->start_from_car && in->from_old && (in->old != NULL)
           && in->old->valid && (in->follow == ws->follow_last) && isfinite(in->old->shift_s)
           && (in->old->shift_s > 0.0);
}

/* Dịch các khối N phần tử của x (jerk và các biến nới). Chỉ dịch biến gốc:
 * luồng A đo được dịch cả biến đối ngẫu y làm warm start tệ hơn, nên y giữ nguyên như qp_jerk_admm. */
static void shift(pp_qp_ws_t *qp, double dt)
{
    for (size_t b = 0U; b < PP_QP_BLOCKS; b++) {
        (void)sws_shift_hold(&qp->x[b * N], &qp->x[b * N], N, PP_GRID_STEP_S, dt);
    }
}

static void reset_dual(pp_qp_ws_t *qp, const pp_calibration_t *cal)
{
    (void)memset(qp->y, 0, sizeof(qp->y));
    qp->rho = (double)cal->qp_rho0;
}

bool pp_t7_generate(pp_t7_ws_t *ws, const pp_calibration_t *cal, const pp_t7_input_t *in,
                    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS], pp_ref_samples_t *samples)
{
    pp_qp_problem_t pb;
    pp_lateral_path_t lateral;
    double features[MLP_FEATURES];
    double seed[N];
    pp_t7_qp_problem(cal, in, &pb);
    const bool shiftable = can_shift(ws, in);
    mlp_features(&pb, features);
    ws->fallback = mlp_jerk(&MLP_MODEL, features, seed, &ws->infer_ops);
    bool solved = false;
    if (ws->fallback == MLP_OK) {
        (void)mlp_clamp_jerk(&pb, seed);
        if (!shiftable || (fabs(pb.d_target - ws->qp.d_target) > 0.05)) {
            reset_dual(&ws->qp, cal);
            ws->shifted = false;
            solved = pp_generate_qp_seeded(&ws->qp, cal, &pb, seed, &lateral);
        } else {
            shift(&ws->qp, in->old->shift_s);
            if (pp_qp_prefer_seed(&ws->qp, cal, &pb, seed)) {
                reset_dual(&ws->qp, cal);
                ws->shifted = false;
                solved = pp_generate_qp_seeded(&ws->qp, cal, &pb, seed, &lateral);
            } else {
                ws->shifted = true;
                solved = pp_generate_qp(&ws->qp, cal, &pb, &lateral);
            }
        }
    } else {
        /* Ngoài miền: warm start dịch thời gian của luồng A (ba khối x, không dịch y), hoặc warm start của
         * qp_jerk_admm khi không dịch được. */
        ws->shifted = shiftable;
        if (shiftable) {
            shift(&ws->qp, in->old->shift_s);
        }
        solved = pp_generate_qp(&ws->qp, cal, &pb, &lateral);
    }
    const bool ok = solved && pp_output_points(in->ref, &lateral, in->speed, (double)in->vehicle->wheelbase,
                                               points, samples);
    if (!ok) {
        pp_qp_reset(&ws->qp);
    }
    ws->follow_last = in->follow;
    return ok;
}

#ifdef PP_T7_TELEMETRY
void pp_t7_report(const pp_t7_ws_t *ws, pp_t7_telemetry_t *out)
{
    out->work = ws->qp.iterations;
    out->fallback = ws->fallback;
    out->infer_ops = ws->infer_ops;
    pp_qp_stats(&ws->qp, &out->residual, &out->slack);
}
#endif
