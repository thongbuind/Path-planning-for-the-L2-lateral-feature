#include "path_control.h"

#include <math.h>
#include <string.h>

void pp_start_path(const pp_reference_line_t *ref, const pp_input_frame_t *in,
                   const pp_old_path_t *old, double bias, bool from_vehicle,
                   const pp_calibration_t *cal, pp_path_start_t *out)
{
    pp_ref_walker_t walker;
    pp_ref_point_t foot;
    pp_ref_walk_begin(&walker, ref, &foot);
    const double yaw_rate = in->usable.imu != NULL ? in->yaw_rate - bias : 0.0;
    pp_lateral_state(&foot, in->v, in->v_y, yaw_rate, &out->measured);
    out->initial = out->measured;
    out->from_vehicle = from_vehicle || !pp_stitch_start(old, ref, &out->measured, cal, &out->initial);
}

void pp_previous_at_t0(const pp_previous_path_t *prev, const pp_input_frame_t *in,
                       double bias, pp_old_path_t *out)
{
    (void)memset(out, 0, sizeof(*out));
    if (!prev->valid || !in->moved || in->t0_us <= prev->t0_us
        || in->t0_us - prev->t0_us > PP_TRAJECTORY_TIMEOUT_US) {
        return;
    }
    const double age = (double)(in->t0_us - prev->t0_us) / PP_US_PER_S;
    const double yaw = in->since_last.dyaw - bias * age;
    const double c = cos(yaw);
    const double s = sin(yaw);
    out->shift_s = age;
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        const pp_trajectory_point_t *p = &prev->points[k];
        const double x = (double)p->pose.x - in->since_last.dx;
        const double y = (double)p->pose.y - in->since_last.dy;
        out->x[k] = c * x + s * y;
        out->y[k] = -s * x + c * y;
        out->yaw[k] = atan2(sin((double)p->pose.yaw - yaw), cos((double)p->pose.yaw - yaw));
        out->kappa[k] = p->curvature;
        out->v[k] = p->longitudinal_velocity_mps;
        out->a[k] = p->acceleration_mps2;
        out->d_dot[k] = p->lateral_velocity_mps;
    }
    out->valid = true;
}

double pp_continuity_limit(const pp_reference_line_t *ref, double reported_view_end)
{
    return ref->valid && !ref->coasting ? fmax(ref->view_end, reported_view_end) : INFINITY;
}

pp_constraint_result_t pp_constrain_path(pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                       const pp_ref_samples_t *samples, const pp_old_path_t *old,
                       const pp_function_limits_t *limits, const pp_vehicle_config_t *vehicle,
                       const pp_calibration_t *cal, double x_limit, double reserve_speed,
                       const double support[PP_TRAJECTORY_POINTS])
{
    const bool clipped = pp_feasibility_limit_candidate(points, samples, limits, vehicle,
                                                       reserve_speed, support);
    if (old == NULL || pp_stitch_blend(old, cal, vehicle->wheelbase, x_limit, points) >= 1.0) {
        return clipped ? PP_PATH_CLIPPED : PP_PATH_UNCHANGED;
    }
    if (pp_feasibility_limit(points, samples, limits, vehicle)) {
        return PP_PATH_CLIPPED_AFTER_BLEND;
    }
    return clipped ? PP_PATH_CLIPPED : PP_PATH_UNCHANGED;
}
