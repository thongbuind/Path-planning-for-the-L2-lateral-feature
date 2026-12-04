#include "lcc_path.h"

#include <math.h>

#define PP_HANDOVER_LATERAL_M (0.05)  /* PP-SWR-039, PP-SWR-040. */

static bool finite_point(const pp_trajectory_point_t *point)
{
    return isfinite(point->pose.x) && isfinite(point->pose.y) && isfinite(point->pose.yaw)
           && isfinite(point->longitudinal_velocity_mps) && isfinite(point->lateral_velocity_mps)
           && isfinite(point->curvature) && isfinite(point->heading_rate_rps)
           && isfinite(point->front_wheel_angle_rad) && isfinite(point->acceleration_mps2);
}

static bool physical_limits(const pp_lcc_path_t *path, const pp_function_limits_t *limits,
                            const pp_vehicle_config_t *vehicle)
{
    const double max_rate_step = (double)vehicle->max_steering_wheel_rate
                                  / (double)vehicle->steering_ratio * PP_GRID_STEP_S;
    const double max_jerk_step = limits->jerk_max * PP_GRID_STEP_S;
    double previous_ay = 0.0;
    double previous_angle = 0.0;
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        const pp_trajectory_point_t *p = &path->points[k];
        const double speed = (double)p->longitudinal_velocity_mps;
        const double ay = speed * speed * (double)p->curvature;
        const double angle = (double)p->front_wheel_angle_rad;
        if (!finite_point(p) || fabs(ay) > limits->ay_max || fabs(angle) > (double)vehicle->max_wheel_angle) {
            return false;
        }
        if (k > 0U && (fabs(ay - previous_ay) > max_jerk_step || fabs(angle - previous_angle) > max_rate_step)) {
            return false;
        }
        previous_ay = ay;
        previous_angle = angle;
    }
    return true;
}

static bool within_handover_limit(const pp_lateral_target_t *target, const pp_source_t *source,
                                  const pp_lcc_path_t *path)
{
    const bool check = target->hold || (target->force_start && source->requested);
    return !check || fabs((double)path->points[0].pose.y) <= PP_HANDOVER_LATERAL_M;
}

static bool accept_path(const pp_lcc_cycle_t *cycle, const pp_source_t *source,
                        const pp_lateral_target_t *target, const pp_function_limits_t *limits,
                        pp_lcc_path_t *path, pp_constraint_result_t *result)
{
    const bool coasting = source->mode == PP_LCC_MODE_COAST;
    const pp_old_path_t *old = target->hold ? NULL : cycle->old;
    const pp_core_state_t *cfg = cycle->config;
    const double x_limit = coasting ? cycle->in->reported_view_end
                                    : pp_continuity_limit(&source->ref, cycle->in->reported_view_end);
    /* COAST thông thường đã lấy mẫu path cũ. Khi vừa nhả lái, QP dựng path mới từ xe. */
    const pp_old_path_t *blend = coasting && !target->force_start ? NULL : old;
    *result = pp_constrain_path(path->points, &path->samples, blend, limits,
                            &cfg->vehicle, cfg->cal,
                            x_limit, target->support);
    /* Ưu tiên biên vật lý khi phép chiếu khả thi và continuity xung đột. */
    return physical_limits(path, limits, &cfg->vehicle)
           && within_handover_limit(target, source, path)
           && (old == NULL || pp_stitch_within(old, x_limit, path->points))
           && pp_source_accept_follow(cycle->source_state, source, path->points, cfg->cal, &cfg->vehicle);
}

static bool generate_candidate(pp_qp_generator_t *generator, const pp_lcc_cycle_t *cycle,
                               const pp_source_t *source, const pp_lateral_target_t *target,
                               const pp_function_limits_t *limits, pp_lcc_path_t *path)
{
    if (target->stationary) {
        pp_lcc_stationary_path(cycle->old, target, cycle->config->vehicle.wheelbase, path);
        return true;
    }
    return pp_qp_candidate(generator, cycle, source, target, limits, path) != PP_QP_NUMERIC_FAILURE;
}

static bool plan_coast(pp_qp_generator_t *generator, const pp_lcc_cycle_t *cycle,
                       const pp_source_t *source, const pp_lateral_target_t *target,
                       const pp_function_limits_t *limits, pp_lcc_path_t *path)
{
    if (!source->ref.valid) {
        return false;
    }
    if (target->stationary) {
        pp_lcc_stationary_path(cycle->old, target, cycle->config->vehicle.wheelbase, path);
        return true;
    }
    if (!target->force_start) {
        if (!cycle->old->valid) {
            return false;
        }
        pp_lcc_coast_path(cycle->old, target, (double)cycle->config->vehicle.wheelbase, path);
        return path->valid;
    }
    pp_lateral_target_t hold = *target;
    pp_path_start_t start;
    pp_start_path(&source->ref, cycle->in, cycle->old, cycle->bias, true, cycle->config->cal, &start);
    hold.d_target = target->hold ? start.measured.d : 0.0;
    return pp_qp_candidate(generator, cycle, source, &hold, limits, path) != PP_QP_NUMERIC_FAILURE;
}

static void update_limit(pp_cont_feas_state_t *state, const pp_lcc_cycle_t *cycle,
                         const pp_lateral_target_t *target, bool valid, pp_constraint_result_t result)
{
    if (valid) {
        pp_limit_flag_update(&state->limit, target->ay_need, PP_AYSMAX, cycle->config->cal, cycle->in->dt);
        if (result == PP_PATH_CLIPPED_AFTER_BLEND) {
            state->limit.reached = true;
            state->limit.off_cycles = 0U;
        }
    } else {
        pp_limit_flag_reset(&state->limit);
    }
}

void pp_lcc_plan(pp_lcc_path_state_t *state, const pp_lcc_cycle_t *cycle,
                 pp_source_t *source, pp_lateral_target_t *target, pp_lcc_path_t *path)
{
    *path = (pp_lcc_path_t){0};
    const pp_function_limits_t limits = pp_hwa_path_limits(cycle->config->cal, state->continuity.limit.reached);
    bool accept_trial = false;
    pp_constraint_result_t result = PP_PATH_UNCHANGED;
    if (source->ref.valid && source->mode != PP_LCC_MODE_COAST) {
        path->valid = generate_candidate(&state->generator, cycle, source, target, &limits, path)
                      && accept_path(cycle, source, target, &limits, path, &result);
        accept_trial = path->valid && !target->stationary;
        if (!path->valid && source->mode == PP_LCC_MODE_FOLLOW) {
            pp_source_fallback(source);
        }
    }
    if (source->mode == PP_LCC_MODE_COAST) {
        path->valid = plan_coast(&state->generator, cycle, source, target, &limits, path)
                      && accept_path(cycle, source, target, &limits, path, &result);
    }
    pp_qp_finish(&state->generator, accept_trial);
    pp_lateral_target_limits(source, target);
    update_limit(&state->continuity, cycle, target, path->valid, result);
    pp_stitch_remember(&state->continuity.previous, cycle->in->t0_us, path->valid, path->points);
}
