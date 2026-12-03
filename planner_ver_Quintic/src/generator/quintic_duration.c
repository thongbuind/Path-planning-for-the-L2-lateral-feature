#include "quintic_duration.h"

#include "output.h"
#include "quintic.h"

#define PP_T_STEP_S (0.25)    /* Bước tìm thời lượng theo PP-TS-003. */
#define PP_T_MAX_STEPS (32U)

bool pp_quintic_duration(const pp_quintic_request_t *in, const pp_calibration_t *cal,
                         pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                         pp_ref_samples_t *samples)
{
    double duration = in->recentering ? (double)cal->T_recenter : (double)cal->T_hwa;
    for (unsigned i = 0U; i < PP_T_MAX_STEPS; ++i) {
        pp_lateral_path_t path;
        if (!pp_generate_quintic(in->start, in->d_target, duration, &path)
            || !pp_output_points(in->ref, &path, in->speed, in->vehicle->wheelbase, points, samples)) {
            return false;
        }
        pp_path_check_t check;
        pp_feasibility_check(points, samples, &check);
        const bool targets_met = check.ay_add_max <= (double)cal->ay_add_max_hwa
                                 && check.jerk_max <= (double)cal->jerk_target_hwa;
        duration += PP_T_STEP_S;
        if (targets_met || duration > (double)cal->T_max || i + 1U == PP_T_MAX_STEPS) {
            return true;
        }
    }
    return false;
}
