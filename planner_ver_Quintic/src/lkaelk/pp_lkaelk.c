#include <math.h>
#include <string.h>

#include "instance.h"
#include "intervention.h"
#include "intervention_path.h"
#include "output.h"
#include "pp_build_info.h"

#define PP_LKAELK_MAGIC (0x50504C4BUL)

typedef struct {
    pp_core_state_t core;
    pp_input_state_t input;
    pp_association_state_t association;
    pp_road_t road;
    pp_intervention_state_t arbitration;
    pp_intervention_path_t intervention_path;
    pp_previous_path_t previous;
    uint8_t trajectory_counter;
    uint8_t status_counter;
} pp_lkaelk_state_t;

_Static_assert(_Alignof(pp_lkaelk_state_t) <= PP_STATE_ALIGNMENT, "LKA/ELK state alignment");

size_t pp_lkaelk_state_size(void)
{
    return sizeof(pp_lkaelk_state_t);
}

const char *pp_lkaelk_version(void)
{
    return PP_BUILD_INFO_LKAELK;
}

pp_init_result_t pp_lkaelk_init(void *state, size_t state_size, const pp_vehicle_config_t *vehicle)
{
    return pp_core_init(state, state_size, sizeof(pp_lkaelk_state_t), PP_LKAELK_MAGIC, vehicle);
}

typedef struct {
    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS];
    bool valid;
    bool limited;
} pp_intervention_result_t;

static void generate(pp_intervention_path_t *state, const pp_intervention_target_t *target,
                     const pp_input_frame_t *in, const pp_old_path_t *old, double bias,
                     const pp_core_state_t *cfg, pp_intervention_result_t *out)
{
    *out = (pp_intervention_result_t){0};
    if (target->ref == NULL || !target->ref->valid) {
        return;
    }
    const bool elk = target->selection.active_function == PP_INTERVENTION_FUNCTION_ELK;
    const pp_function_limits_t limits = elk
        ? (pp_function_limits_t){PP_AY_MAX_ELK, PP_JERK_MAX_ELK, PP_AY_ADD_MAX_ELK, 0.0}
        : (pp_function_limits_t){PP_AY_MAX_LKA, PP_JERK_MAX_LKA, PP_AY_ADD_MAX_LKA, 0.0};
    pp_speed_profile_t speed;
    pp_speed_profile(in->usable.longitudinal_plan, in->t0_us, in->v, &speed);
    if (target->selection.starting) {
        pp_path_start_t start;
        pp_start_path(target->ref, in, old, bias, true, cfg->cal, &start);
        pp_intervention_begin(state, &target->request, target->tlc, in->t0_us, target->ref,
                              &start.initial, &speed, &limits, &cfg->vehicle, cfg->cal, elk);
    }
    pp_lateral_path_t path;
    pp_ref_samples_t samples;
    pp_intervention_sample(state, in->t0_us, &path);
    out->valid = pp_output_points(target->ref, &path, &speed, cfg->vehicle.wheelbase,
                                  out->points, &samples);
    if (out->valid) {
        out->limited = pp_constrain_path(out->points, &samples, target->selection.starting ? NULL : old,
            &limits, &cfg->vehicle, cfg->cal, pp_continuity_limit(target->ref, in->reported_view_end),
            0.0, NULL) != PP_PATH_UNCHANGED;
    }
}

static void publish(pp_lkaelk_state_t *s, const pp_input_frame_t *in, pp_intervention_target_t *target,
                     const pp_intervention_result_t *result, pp_lka_elk_outputs_t *out)
{
    if (!result->valid && target->selection.active_function != PP_INTERVENTION_FUNCTION_NONE) {
        pp_intervention_failed(&s->arbitration, target);
    }
    out->trajectory_sent = true;
    pp_stitch_remember(&s->previous, in->t0_us, result->valid, result->points);
    pp_publish_trajectory(&s->trajectory_counter, in->t0_us, result->valid, result->points,
                          target->ref != NULL ? fmin(target->ref->view_end, in->reported_view_end) : 0.0, PP_PLANNER_ID_LKA_ELK,
                          &out->trajectory);
    out->intervention_status.path_valid = target->path_available;
    out->intervention_status.active_function = target->selection.active_function;
    out->intervention_status.lka_phase = target->selection.lka_phase;
    out->intervention_status.elk_phase = target->selection.elk_phase;
    out->intervention_status.lateral_limit_reached = result->limited;
}

static void cycle(pp_lkaelk_state_t *s, const pp_common_inputs_t *common, pp_ego_motion_fn ego_motion,
                   void *context, pp_lka_elk_outputs_t *out)
{
    pp_input_frame_t in;
    pp_association_t association;
    pp_road_estimate_t road;
    pp_old_path_t old;
    pp_intervention_target_t target;
    pp_intervention_result_t result;
    const pp_calibration_t *cal = s->core.cal;
    const pp_vehicle_config_t *vehicle = &s->core.vehicle;

    pp_input_step(&s->input, common, ego_motion, context, &in);
    pp_associate(&s->association, &in, cal, vehicle->vehicle_width, &association);
    pp_road_step(&s->road, &in, &association, cal, &road);
    pp_previous_at_t0(&s->previous, &in, road.bias, &old);
    pp_choose_intervention(&s->arbitration, &in, &association, &road, &old, vehicle, cal, &target);
    generate(&s->intervention_path, &target, &in, &old, road.bias, &s->core, &result);
    publish(s, &in, &target, &result, out);
}

void pp_lkaelk_step(void *state, const pp_lka_elk_inputs_t *inputs, pp_ego_motion_fn ego_motion,
                    void *ego_motion_context, pp_lka_elk_outputs_t *outputs)
{
    if (outputs == NULL) {
        return;
    }
    (void)memset(outputs, 0, sizeof(*outputs));
    pp_lkaelk_state_t *s = (pp_lkaelk_state_t *)pp_core_prepared(state, PP_LKAELK_MAGIC);
    if (s == NULL || inputs == NULL) {
        return;
    }
    if (s->core.initialized) {
        const pp_common_inputs_t common = {
            .t0_us = inputs->t0_us, .lane_model = &inputs->lane_model, .imu = &inputs->imu,
            .steering = &inputs->steering, .speed = &inputs->speed,
            .vehicle_state = &inputs->vehicle_state, .function_requests = &inputs->function_requests,
            .longitudinal_plan = &inputs->longitudinal_plan,
            .yaw_bias = s->road.valid ? s->road.x[PP_ROAD_BIAS] : 0.0
        };
        cycle(s, &common, ego_motion, ego_motion_context, outputs);
    }
    outputs->intervention_status_sent = true;
    outputs->intervention_status.header.stamp_us = inputs->t0_us;
    outputs->intervention_status.header.counter = pp_core_next_counter(&s->status_counter);
    outputs->intervention_status.header.valid = true;
}
