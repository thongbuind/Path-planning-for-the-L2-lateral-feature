#include <math.h>
#include <string.h>

#include "lcc_path.h"
#include "output.h"
#include "pp_build_info.h"

#define PP_LCC_MAGIC (0x50504C43UL)

typedef struct {
    pp_core_state_t core;
    pp_input_state_t input;
    pp_association_state_t association;
    pp_road_t road;
    pp_source_state_t source;
    pp_lateral_target_state_t target;
    pp_lcc_path_state_t path;
    uint8_t trajectory_counter;
    uint8_t status_counter;
    uint8_t limits_counter;
} pp_lcc_state_t;

_Static_assert(_Alignof(pp_lcc_state_t) <= PP_STATE_ALIGNMENT, "LCC state alignment");

size_t pp_lcc_state_size(void)
{
    return sizeof(pp_lcc_state_t);
}

const char *pp_lcc_version(void)
{
    return PP_BUILD_INFO_LCC;
}

pp_init_result_t pp_lcc_init(void *state, size_t state_size, const pp_vehicle_config_t *vehicle)
{
    pp_init_result_t result = pp_core_init(state, state_size, sizeof(pp_lcc_state_t), PP_LCC_MAGIC,
                                          vehicle);
    if (result == PP_INIT_RESULT_OK
        && pp_calibration.trail_n * pp_calibration.trail_spacing < (float)PP_FOLLOW_TRAIL_COVER_M) {
        ((pp_lcc_state_t *)state)->core.initialized = false;
        result = PP_INIT_RESULT_BAD_CALIBRATION;
    }
    return result;
}

static void publish(pp_lcc_state_t *s, const pp_input_frame_t *in, const pp_source_t *source,
                     const pp_lateral_target_t *target, const pp_lcc_path_t *path,
                     float follow_distance, pp_lcc_outputs_t *out)
{
    const bool limited = s->path.continuity.limit.reached;
    out->trajectory_sent = true;
    pp_publish_trajectory(&s->trajectory_counter, in->t0_us, path->valid, path->points,
                          fmin(source->ref.view_end, in->reported_view_end),
                          PP_PLANNER_ID_LCC, &out->trajectory);
    out->lateral_limits_sent = true;
    out->lateral_limits.header.stamp_us = in->t0_us;
    out->lateral_limits.header.counter = pp_core_next_counter(&s->limits_counter);
    out->lateral_limits.header.valid = path->valid;
    out->lateral_limits.v_max = path->valid ? (float)target->curve.v_max : 0.0F;
    out->lateral_limits.distance = path->valid ? (float)target->curve.distance : 0.0F;
    out->lateral_limits.lateral_limit_reached = limited;
    out->lcc_status.path_valid = path->valid;
    out->lcc_status.lcc_mode = path->valid && source->requested ? source->mode : PP_LCC_MODE_NONE;
    out->lcc_status.follow_distance = follow_distance;
    out->lcc_status.lane_too_narrow = source->lane_too_narrow;
    out->lcc_status.lateral_limit_reached = limited;
}

static void cycle(pp_lcc_state_t *s, const pp_common_inputs_t *common, pp_ego_motion_fn ego_motion,
                   void *context, pp_lcc_outputs_t *out)
{
    pp_input_frame_t in;
    pp_association_t association;
    pp_road_estimate_t road;
    pp_old_path_t old;
    pp_source_t source;
    pp_lateral_target_t target;
    pp_lcc_path_t path;
    const pp_calibration_t *cal = s->core.cal;
    const pp_vehicle_config_t *vehicle = &s->core.vehicle;

    pp_input_step(&s->input, common, ego_motion, context, &in);
    pp_associate(&s->association, &in, cal, vehicle->vehicle_width, &association);
    pp_road_step(&s->road, &in, &association, cal, &road);
    pp_previous_at_t0(&s->path.continuity.previous, &in, road.bias, &old);
    pp_source_choose(&s->source, &in, &association, &road, &old, cal, vehicle, &source);
    pp_lateral_target(&s->target, &in, &road, &source, s->path.continuity.limit.reached,
                      vehicle, cal, &target);
    const pp_lcc_cycle_t cycle_inputs = {
        .source_state = &s->source, .in = &in, .old = &old, .config = &s->core,
        .association = &association, .bias = road.bias,
        .previous_stamp_us = s->path.continuity.previous.t0_us
    };
    pp_lcc_plan(&s->path, &cycle_inputs, &source, &target, &path);
    const float follow_distance = pp_source_commit(&s->source, &source, path.valid,
                                                   in.usable.lead_target);
    publish(s, &in, &source, &target, &path, follow_distance, out);
}

void pp_lcc_step(void *state, const pp_lcc_inputs_t *inputs, pp_ego_motion_fn ego_motion,
                 void *ego_motion_context, pp_lcc_outputs_t *outputs)
{
    if (outputs == NULL) {
        return;
    }
    (void)memset(outputs, 0, sizeof(*outputs));
    pp_lcc_state_t *s = (pp_lcc_state_t *)pp_core_prepared(state, PP_LCC_MAGIC);
    if (s == NULL || inputs == NULL) {
        return;
    }
    if (s->core.initialized) {
        const pp_common_inputs_t common = {
            .t0_us = inputs->t0_us, .lane_model = &inputs->lane_model,
            .object_list = &inputs->object_list, .lead_target = &inputs->lead_target,
            .imu = &inputs->imu, .steering = &inputs->steering, .speed = &inputs->speed,
            .vehicle_state = &inputs->vehicle_state, .function_requests = &inputs->function_requests,
            .longitudinal_plan = &inputs->longitudinal_plan,
            .yaw_bias = s->road.valid ? s->road.x[PP_ROAD_BIAS] : 0.0
        };
        cycle(s, &common, ego_motion, ego_motion_context, outputs);
    }
    outputs->lcc_status_sent = true;
    outputs->lcc_status.header.stamp_us = inputs->t0_us;
    outputs->lcc_status.header.counter = pp_core_next_counter(&s->status_counter);
    outputs->lcc_status.header.valid = true;
}
