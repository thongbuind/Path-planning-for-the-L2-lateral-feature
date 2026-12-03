#include <math.h>
#include <string.h>

#include "feasibility.h"
#include "generators/t7_qp_problem.h"

void pp_t7_qp_problem(const pp_calibration_t *cal, const pp_t7_input_t *in, pp_qp_problem_t *pb)
{
    const pp_reference_line_t *ref = in->ref;
    const pp_speed_profile_t *speed = in->speed;
    const pp_old_path_t *old = in->old;
    pp_ref_walker_t walker;
    pp_ref_point_t r;
    (void)memset(pb, 0, sizeof(*pb));
    pb->start = *in->start;
    pb->d_target = in->d_target;
    pb->ay_limit = (PP_AYSMAX + (double)cal->ay_margin_hwa) * (double)cal->qp_ay_margin;
    pb->jerk_limit = 0.9 * PP_JERK_MAX_HWA;
    pb->recentering = in->recentering;
    pb->follow = in->follow;
    pb->from_old = in->from_old;
    const double half_raw = 0.5 * (ref->width - (double)in->vehicle->vehicle_width);
    const double half = fmax(0.0, half_raw - (double)cal->qp_corridor_margin);
    const double real_half = fmax(0.0, half_raw - (double)cal->free_space_min);
    const double lo_d = fmax(-real_half, fmin(-half, pb->d_target - 0.05));
    const double hi_d = fmin(real_half, fmax(half, pb->d_target + 0.05));
    const double d_min_val = fmin(lo_d, hi_d);
    const double d_max_val = fmax(lo_d, hi_d);
    pp_ref_walk_begin(&walker, ref, &r);
    for (size_t k = 0U; k < PP_QP_N; k++) {
        const size_t idx = k + 1U;
        pp_ref_walk_to(&walker, speed->s[idx], &r);
        pb->v[k] = speed->v[idx];
        pb->ax[k] = speed->a[idx];
        pb->kappa[k] = r.kappa;
        pb->dkappa[k] = r.dkappa;
        pb->d_max[k] = d_max_val;
        pb->d_min[k] = d_min_val;
        pp_path_sample_t sample;
        if (in->from_old && old->valid && pp_stitch_sample_old(old, (double)idx * PP_GRID_STEP_S, &sample)
            && (sample.x <= ref->view_end)) {
            pp_ref_point_t foot;
            pp_ref_project(ref, sample.x, sample.y, &foot, &pb->d_old[k]);
            pb->has_old[k] = isfinite(pb->d_old[k]);
        }
    }
}
