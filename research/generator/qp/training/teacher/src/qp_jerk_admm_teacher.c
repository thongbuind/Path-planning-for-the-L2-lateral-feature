/* Teacher của luồng C: lái như qp_jerk_admm, ghi đặc trưng và nhãn 1000 vòng. Chỉ sửa trong thư mục này. */

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "generators/pp_t7.h"
#include "generators/qp.h"
#include "generators/t7_common.h"
#include "generators/t7_qp_problem.h"
#include "mlp_features.h"
#include "output.h"

#define N PP_QP_N

void pp_t7_reset(pp_t7_ws_t *ws)
{
    if (ws != NULL) {
        pp_qp_reset(&ws->qp);
        ws->ref.warm = false;
        ws->ref.rho = 0.0;
    }
}

void teacher_pack_problem(const pp_qp_problem_t *pb, double out[TR_PROBLEM_SIZE])
{
    out[0] = pb->start.d;
    out[1] = pb->start.d_dot;
    out[2] = pb->start.d_ddot;
    out[3] = pb->start.heading;
    out[4] = pb->d_target;
    for (size_t k = 0U; k < N; k++) {
        out[5U + k] = pb->v[k];
        out[5U + N + k] = pb->kappa[k];
        out[5U + (2U * N) + k] = pb->dkappa[k];
        out[5U + (3U * N) + k] = pb->d_max[k];
        out[5U + (4U * N) + k] = pb->d_min[k];
        out[5U + (5U * N) + k] = pb->d_old[k];
        out[5U + (6U * N) + k] = pb->has_old[k] ? 1.0 : 0.0;
        out[5U + (7U * N) + k] = pb->ax[k];
    }
    out[5U + (8U * N)] = pb->ay_limit;
    out[6U + (8U * N)] = pb->jerk_limit;
    out[7U + (8U * N)] = pb->recentering ? 1.0 : 0.0;
    out[8U + (8U * N)] = pb->follow ? 1.0 : 0.0;
    out[9U + (8U * N)] = pb->from_old ? 1.0 : 0.0;
}

void teacher_check(const pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                   double d_target_before, bool warm_before, double *dual, double *viol_ay, double *viol_jerk)
{
    pp_qp_check(ws, cal, pb, d_target_before, warm_before, dual, viol_ay, viol_jerk);
}

#ifndef PP_TEACHER_DRIVE_ONLY
/* Nghiệm nhãn: chuỗi warm start riêng, TEACHER_REF_ITERS vòng, cùng bài toán và trọng số. */
static void label(pp_t7_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb)
{
    double *rec = ws->record;
    teacher_chain_t *chain = &ws->ref;
    pp_qp_ws_t solver;
    (void)memset(&solver, 0, sizeof(solver));
    (void)memcpy(solver.x, chain->x, sizeof(solver.x));
    (void)memcpy(solver.z, chain->z, sizeof(solver.z));
    (void)memcpy(solver.y, chain->y, sizeof(solver.y));
    solver.rho = chain->rho;
    solver.d_target = chain->d_target;
    solver.warm = chain->warm;
    pp_calibration_t ref_cal = *cal;
    ref_cal.qp_iters = (float)TEACHER_REF_ITERS;
    const bool warm_flag = chain->warm;  /* bounds() của qp.c dời path cũ theo cờ này. */
    rec[TR_REF_WARM] = (warm_flag && (chain->rho > 0.0)) ? 1.0 : 0.0;
    rec[TR_REF_DTARGET] = chain->d_target;
    pp_lateral_path_t lateral;
    const bool ok = pp_generate_qp(&solver, &ref_cal, pb, &lateral);
    rec[TR_LABEL_OK] = ok ? 1.0 : 0.0;
    if (ok) {
        double dual = NAN;
        double viol_ay = NAN;
        double viol_jerk = NAN;
        pp_qp_stats(&solver, &rec[TR_PRIMAL], &rec[TR_SLACK]);
        teacher_check(&solver, &ref_cal, pb, chain->d_target, warm_flag, &dual, &viol_ay, &viol_jerk);
        rec[TR_DUAL] = dual;
        rec[TR_VIOL_AY] = viol_ay;
        rec[TR_VIOL_JERK] = viol_jerk;
        rec[TR_VIOLATION] = fmax(viol_ay, viol_jerk);
        (void)memcpy(&rec[TR_LABEL], solver.x, sizeof(double) * N);
        (void)memcpy(chain->x, solver.x, sizeof(chain->x));
        (void)memcpy(chain->z, solver.z, sizeof(chain->z));
        (void)memcpy(chain->y, solver.y, sizeof(chain->y));
        chain->rho = solver.rho;
        chain->d_target = solver.d_target;
        chain->warm = solver.warm;
    } else {
        chain->warm = false;
        chain->rho = 0.0;
        rec[TR_PRIMAL] = NAN;
        rec[TR_DUAL] = NAN;
        rec[TR_VIOLATION] = NAN;
        rec[TR_VIOL_AY] = NAN;
        rec[TR_VIOL_JERK] = NAN;
        rec[TR_SLACK] = NAN;
        for (size_t k = 0U; k < N; k++) {
            rec[TR_LABEL + k] = NAN;
        }
    }
}
#endif

bool pp_t7_generate(pp_t7_ws_t *ws, const pp_calibration_t *cal, const pp_t7_input_t *in,
                    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS], pp_ref_samples_t *samples)
{
    pp_qp_problem_t pb;
    pp_lateral_path_t lateral;
    double *rec = ws->record;
    pp_t7_qp_problem(cal, in, &pb);
    rec[TR_LAYOUT] = TEACHER_LAYOUT;
    rec[TR_SIZE] = (double)TR_DOUBLES;
    rec[TR_COUNT] += 1.0;
    rec[TR_FROM_OLD] = in->from_old ? 1.0 : 0.0;
    rec[TR_RECENTERING] = in->recentering ? 1.0 : 0.0;
    rec[TR_FOLLOW] = in->follow ? 1.0 : 0.0;
    rec[TR_FROM_CAR] = in->start_from_car ? 1.0 : 0.0;
    rec[TR_SHIFT_S] = (in->old != NULL && in->old->valid) ? in->old->shift_s : NAN;
    rec[TR_DRIVE_WARM] = (ws->qp.warm && (ws->qp.rho > 0.0)) ? 1.0 : 0.0;
    mlp_features(&pb, &rec[TR_FEATURES]);
    teacher_pack_problem(&pb, &rec[TR_PROBLEM]);
#ifdef PP_TEACHER_DRIVE_ONLY
    const bool warm_drive = ws->qp.warm;
    const double d_target_drive = ws->qp.d_target;
    rec[TR_REF_WARM] = (warm_drive && (ws->qp.rho > 0.0)) ? 1.0 : 0.0;
    rec[TR_REF_DTARGET] = d_target_drive;
    const bool solved = pp_generate_qp(&ws->qp, cal, &pb, &lateral);
    rec[TR_LABEL_OK] = solved ? 1.0 : 0.0;
    if (solved) {
        double dual = NAN;
        double viol_ay = NAN;
        double viol_jerk = NAN;
        pp_qp_stats(&ws->qp, &rec[TR_PRIMAL], &rec[TR_SLACK]);
        teacher_check(&ws->qp, cal, &pb, d_target_drive, warm_drive, &dual, &viol_ay, &viol_jerk);
        rec[TR_DUAL] = dual;
        rec[TR_VIOL_AY] = viol_ay;
        rec[TR_VIOL_JERK] = viol_jerk;
        rec[TR_VIOLATION] = fmax(viol_ay, viol_jerk);
    }
#else
    label(ws, cal, &pb);

    /* Lái: giống hệt qp_jerk_admm. */
    const bool solved = pp_generate_qp(&ws->qp, cal, &pb, &lateral);
#endif
    rec[TR_DRIVE_OK] = solved ? 1.0 : 0.0;
    rec[TR_DRIVE_ITERS] = (double)ws->qp.iterations;
    for (size_t k = 0U; k < N; k++) {
        rec[TR_DRIVE + k] = solved ? ws->qp.x[k] : NAN;
    }
    const bool ok = solved && pp_output_points(in->ref, &lateral, in->speed, (double)in->vehicle->wheelbase,
                                               points, samples);
    if (!ok) {
        pp_qp_reset(&ws->qp);
    }
    return ok;
}

#ifdef PP_T7_TELEMETRY
void pp_t7_report(const pp_t7_ws_t *ws, pp_t7_telemetry_t *out)
{
    out->work = ws->qp.iterations;
    out->fallback = 0U;
    out->infer_ops = 0U;
    pp_qp_stats(&ws->qp, &out->residual, &out->slack);
}
#endif
