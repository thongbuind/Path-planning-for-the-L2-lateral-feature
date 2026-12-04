#include "lcc_cycle.h"

#include <math.h>

#include "output.h"

void pp_lcc_stationary_path(const pp_old_path_t *old, const pp_lateral_target_t *target,
                            double wheelbase, pp_lcc_path_t *path)
{
    if (old->valid) {
        /* Reuse the steering profile already in effect to avoid a step at standstill. */
        pp_lcc_coast_path(old, target, wheelbase, path);
    } else {
        pp_output_empty_points(path->points);
    }
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        path->points[k].pose = (pp_pose2d_t){0};
        path->points[k].lateral_velocity_mps = 0.0F;
        path->points[k].acceleration_mps2 = (float)target->speed.a[k];
    }
    path->valid = true;
}

void pp_lcc_coast_path(const pp_old_path_t *old, const pp_lateral_target_t *target,
                        double wheelbase, pp_lcc_path_t *out)
{
    double observed_end = 0.0;
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        pp_path_sample_t p;
        const double t = (double)k * PP_GRID_STEP_S;
        const bool observed = pp_stitch_sample_old(old, t, &p);
        const double v = target->speed.v[k];
        out->samples.kappa[k] = p.kappa;
        out->samples.theta[k] = p.yaw;
        out->samples.in_view[k] = observed;
        out->points[k] = (pp_trajectory_point_t){
            .pose = {(float)p.x, (float)p.y, (float)p.yaw},
            .time_from_start = (float)t,
            .longitudinal_velocity_mps = (float)v,
            .lateral_velocity_mps = (float)p.d_dot,
            .acceleration_mps2 = (float)target->speed.a[k],
            .curvature = (float)p.kappa,
            .heading_rate_rps = (float)(v * p.kappa),
            .front_wheel_angle_rad = (float)atan(wheelbase * p.kappa)
        };
        observed_end = observed ? t : observed_end;
    }
    out->valid = observed_end > 0.0;
}

