#include "input.h"

#include <math.h>
#include <string.h>

static bool longitudinal_plan_in_range(const pp_longitudinal_plan_t *plan)
{
    bool ok = true;
    for (uint32_t i = 0U; ok && (i < PP_LONGITUDINAL_PLAN_POINTS); i++) {
        const float v = plan->points[i].v;
        const float a = plan->points[i].a;
        ok = isfinite(v) && (v >= 0.0F) && (v <= PP_LONGITUDINAL_PLAN_V_MAX_MPS)
             && isfinite(a) && (fabsf(a) <= PP_LONGITUDINAL_PLAN_A_MAX_MPS2);
    }
    return ok;
}

static bool timed_out(const bool *present, uint64_t rx_us, uint64_t t0_us, uint64_t timeout_us)
{
    return !*present || ((rx_us <= t0_us) && ((t0_us - rx_us) > timeout_us));
}

static void hold_inputs(pp_input_state_t *state, const pp_common_inputs_t *in)
{
    pp_held_inputs_t *h = &state->held;
    const uint64_t t0 = in->t0_us;
    if ((in->lane_model != NULL)
        && pp_counter_accept(&h->lane_model_check, in->lane_model->present, in->lane_model->rx_us,
                             in->lane_model->message.header.counter,
                             in->lane_model->message.header.valid, PP_LANE_MODEL_MAX_DELTA_COUNTER,
                             timed_out(&h->lane_model.present, h->lane_model.rx_us, t0,
                                       PP_LANE_MODEL_TIMEOUT_US))) {
        h->lane_model = *in->lane_model;
    }
    if ((in->object_list != NULL)
        && pp_counter_accept(&h->object_list_check, in->object_list->present, in->object_list->rx_us,
                             in->object_list->message.header.counter,
                             in->object_list->message.header.valid, PP_OBJECT_LIST_MAX_DELTA_COUNTER,
                             timed_out(&h->object_list.present, h->object_list.rx_us, t0,
                                       PP_OBJECT_LIST_TIMEOUT_US))) {
        h->object_list = *in->object_list;
    }
    if ((in->lead_target != NULL)
        && pp_counter_accept(&h->lead_target_check, in->lead_target->present, in->lead_target->rx_us,
                             in->lead_target->message.header.counter,
                             true, PP_LEAD_TARGET_MAX_DELTA_COUNTER,
                             timed_out(&h->lead_target.present, h->lead_target.rx_us, t0,
                                       PP_LEAD_TARGET_TIMEOUT_US))) {
        /* An ordered invalid LeadTarget revokes the previously held target (PP-SWR-176). */
        h->lead_target = *in->lead_target;
    }
}

static void hold_control_inputs(pp_held_inputs_t *h, const pp_common_inputs_t *in)
{
    const uint64_t t0 = in->t0_us;
    if ((in->vehicle_state != NULL)
        && pp_counter_accept(&h->vehicle_state_check, in->vehicle_state->present,
                             in->vehicle_state->rx_us, in->vehicle_state->message.header.counter,
                             in->vehicle_state->message.header.valid,
                             PP_VEHICLE_STATE_MAX_DELTA_COUNTER,
                             timed_out(&h->vehicle_state.present, h->vehicle_state.rx_us, t0,
                                       PP_VEHICLE_STATE_TIMEOUT_US))) {
        h->vehicle_state = *in->vehicle_state;
    }
    if ((in->function_requests != NULL)
        && pp_counter_accept(&h->function_requests_check, in->function_requests->present,
                             in->function_requests->rx_us,
                             in->function_requests->message.header.counter,
                             in->function_requests->message.header.valid,
                             PP_FUNCTION_REQUESTS_MAX_DELTA_COUNTER,
                             timed_out(&h->function_requests.present, h->function_requests.rx_us, t0,
                                       PP_FUNCTION_REQUESTS_TIMEOUT_US))) {
        h->function_requests = *in->function_requests;
    }
    if ((in->longitudinal_plan != NULL)
        && pp_counter_accept(&h->longitudinal_plan_check, in->longitudinal_plan->present,
                             in->longitudinal_plan->rx_us,
                             in->longitudinal_plan->message.header.counter,
                             in->longitudinal_plan->message.header.valid,
                             PP_LONGITUDINAL_PLAN_MAX_DELTA_COUNTER,
                             timed_out(&h->longitudinal_plan.present, h->longitudinal_plan.rx_us, t0,
                                       PP_LONGITUDINAL_PLAN_TIMEOUT_US))) {
        h->longitudinal_plan = *in->longitudinal_plan;
    }
}

static bool chassis_field_usable(bool present, const pp_basic_header_t *header, uint64_t rx_us,
                                 uint64_t t0, uint64_t timeout_us, double value)
{
    return pp_input_usable(present, header->valid, rx_us, header->stamp_us, t0, timeout_us,
                           PP_NO_AGE_LIMIT) && (isfinite(value) != 0);
}

static void check_chassis(const pp_common_inputs_t *in, pp_usable_inputs_t *out)
{
    const uint64_t t0 = in->t0_us;
    if ((in->speed != NULL)
        && chassis_field_usable(in->speed->present, &in->speed->message.header, in->speed->rx_us,
                                t0, PP_SPEED_TIMEOUT_US, in->speed->message.speed_mps)) {
        out->speed = &in->speed->message;
    }
    if ((in->imu != NULL)
        && chassis_field_usable(in->imu->present, &in->imu->message.header, in->imu->rx_us,
                                t0, PP_IMU_TIMEOUT_US, in->imu->message.yaw_rate_rps)) {
        out->imu = &in->imu->message;
    }
    if ((in->steering != NULL)
        && chassis_field_usable(in->steering->present, &in->steering->message.header,
                                in->steering->rx_us, t0, PP_STEERING_TIMEOUT_US,
                                in->steering->message.steering_wheel_angle_rad)) {
        out->steering = &in->steering->message;
    }
}

static void check_inputs(const pp_input_state_t *state, const pp_common_inputs_t *in,
                          pp_usable_inputs_t *out)
{
    const uint64_t t0 = in->t0_us;
    const pp_held_inputs_t *h = &state->held;
    (void)memset(out, 0, sizeof(*out));

    if (pp_input_usable(h->lane_model.present, h->lane_model.message.header.valid,
                        h->lane_model.rx_us, h->lane_model.message.header.stamp_us, t0,
                        PP_LANE_MODEL_TIMEOUT_US, PP_LANE_MODEL_MAX_AGE_US)) {
        out->lane_model = &h->lane_model.message;
    }
    if ((in->object_list != NULL)
        && pp_input_usable(h->object_list.present, h->object_list.message.header.valid,
                           h->object_list.rx_us, h->object_list.message.header.stamp_us, t0,
                           PP_OBJECT_LIST_TIMEOUT_US, PP_OBJECT_LIST_MAX_AGE_US)) {
        out->object_list = &h->object_list.message;
    }
    if ((in->lead_target != NULL)
        && pp_input_usable(h->lead_target.present, h->lead_target.message.header.valid,
                           h->lead_target.rx_us, h->lead_target.message.header.stamp_us, t0,
                           PP_LEAD_TARGET_TIMEOUT_US, PP_LEAD_TARGET_MAX_AGE_US)) {
        out->lead_target = &h->lead_target.message;
    }
    check_chassis(in, out);
}

static void check_control_inputs(const pp_held_inputs_t *h, uint64_t t0, pp_usable_inputs_t *out)
{
    if (pp_input_usable(h->vehicle_state.present, h->vehicle_state.message.header.valid,
                        h->vehicle_state.rx_us, h->vehicle_state.message.header.stamp_us, t0,
                        PP_VEHICLE_STATE_TIMEOUT_US, PP_VEHICLE_STATE_MAX_AGE_US)
        && (isfinite(h->vehicle_state.message.lateral_velocity) != 0)) {
        out->vehicle_state = &h->vehicle_state.message;
    }
    if (pp_input_usable(h->function_requests.present, h->function_requests.message.header.valid,
                        h->function_requests.rx_us, h->function_requests.message.header.stamp_us, t0,
                        PP_FUNCTION_REQUESTS_TIMEOUT_US, PP_FUNCTION_REQUESTS_MAX_AGE_US)) {
        out->function_requests = &h->function_requests.message;
        out->requests_rx_us = h->function_requests.rx_us;
    }
    if (pp_input_usable(h->longitudinal_plan.present, h->longitudinal_plan.message.header.valid,
                        h->longitudinal_plan.rx_us, h->longitudinal_plan.message.header.stamp_us, t0,
                        PP_LONGITUDINAL_PLAN_TIMEOUT_US, PP_LONGITUDINAL_PLAN_MAX_AGE_US)
        && longitudinal_plan_in_range(&h->longitudinal_plan.message)) {
        out->longitudinal_plan = &h->longitudinal_plan.message;
    }
}

static void check_requests_timeout(pp_input_state_t *state, uint64_t t0_us, pp_usable_inputs_t *out)
{
    if (!state->requests_clock_set) {
        state->requests_clock_set = true;
        state->last_requests_us = t0_us;
        if (state->held.function_requests.present && (state->held.function_requests.rx_us <= t0_us)) {
            state->last_requests_us = state->held.function_requests.rx_us;
        }
    }
    if ((out->function_requests != NULL) && (out->requests_rx_us <= t0_us)
        && (out->requests_rx_us >= state->last_requests_us)) {
        state->last_requests_us = out->requests_rx_us;
    }
    out->requests_timed_out = (t0_us >= state->last_requests_us)
        && ((t0_us - state->last_requests_us) > PP_FUNCTION_REQUESTS_TIMEOUT_US);
}

static bool motion_to_t0(uint64_t capture_us, uint64_t t0_us, pp_ego_motion_fn ego_motion,
                          void *context, pp_motion_t *motion)
{
    bool ok = true;
    (void)memset(motion, 0, sizeof(*motion));
    if (capture_us < t0_us) {
        const pp_ego_motion_request_t request = {capture_us, t0_us};
        pp_ego_motion_response_t response;
        (void)memset(&response, 0, sizeof(response));
        ok = (ego_motion != NULL);
        if (ok) {
            ego_motion(context, &request, &response);
            ok = response.valid && (isfinite(response.dx) != 0) && (isfinite(response.dy) != 0)
                 && (isfinite(response.dyaw) != 0);
        }
        if (ok) {
            motion->dx = (double)response.dx;
            motion->dy = (double)response.dy;
            motion->dyaw = (double)response.dyaw;
        }
    }
    /* Stamp hơi vượt t0 nhưng còn trong dung sai được dùng trực tiếp, không bù ngược. */
    return ok;
}

static bool cycle_motion(pp_input_state_t *s, uint64_t t0_us, pp_ego_motion_fn ego_motion,
                         void *context, pp_motion_t *motion)
{
    bool ok = s->has_prev_t0 && (s->prev_t0_us < t0_us)
              && ((t0_us - s->prev_t0_us) <= PP_EGO_MOTION_WINDOW_US);
    if (ok) {
        ok = motion_to_t0(s->prev_t0_us, t0_us, ego_motion, context, motion);
    }
    s->prev_t0_us = t0_us;
    s->has_prev_t0 = true;
    return ok;
}

static double reported_lane_view_end(const pp_lane_at_t0_t *lane)
{
    double end = INFINITY;
    bool ego_seen = false;
    for (size_t i = PP_LINE_L1; i <= PP_LINE_R1; i++) {
        const pp_boundary_t *line = &lane->boundary[i];
        if (line->status != PP_LINE_STATUS_LOST) {
            ego_seen = true;
            end = fmin(end, line->present ? line->view_end : 0.0);
        }
    }
    if (ego_seen) {
        return end;
    }
    for (size_t i = 0U; i < PP_BOUNDARIES; i++) {
        const pp_boundary_t *line = &lane->boundary[i];
        if (line->status == PP_LINE_STATUS_MEASURED) {
            end = fmin(end, line->present ? line->view_end : 0.0);
        }
    }
    return end;
}

static void debias_motion(pp_motion_t *motion, uint64_t capture_us, uint64_t t0_us, double yaw_bias)
{
    if (capture_us < t0_us && yaw_bias != 0.0) {
        const double dt = (double)(t0_us - capture_us) / PP_US_PER_S;
        const double err = yaw_bias * dt;
        motion->dy -= 0.5 * motion->dx * err;
        motion->dyaw -= err;
    }
}

static void prepare_chassis(pp_input_frame_t *out, bool allow_standstill)
{
    const pp_usable_inputs_t *in = &out->usable;
    pp_lane_empty(&out->lane);
    out->reported_view_end = INFINITY;
    if (in->speed == NULL) {
        return;
    }
    out->standstill = in->speed->direction == PP_DIRECTION_STANDSTILL;
    const bool forward = (in->speed->direction == PP_DIRECTION_FORWARD) && (in->speed->speed_mps >= 0.0F);
    out->forward = forward || (allow_standstill && out->standstill);
    if (!out->forward) {
        return;
    }

    out->chassis_valid = (in->imu != NULL) && (in->steering != NULL);
    out->v = out->standstill ? 0.0 : (double)in->speed->speed_mps;
    out->v_y = (in->vehicle_state != NULL) ? (double)in->vehicle_state->lateral_velocity : 0.0;
    out->yaw_rate = (in->imu != NULL) ? (double)in->imu->yaw_rate_rps : 0.0;
}

static void prepare_geometry(const pp_common_inputs_t *common, pp_ego_motion_fn ego_motion,
                             void *context, pp_input_frame_t *out)
{
    const pp_usable_inputs_t *in = &out->usable;
    pp_motion_t to_t0;
    out->lane_ok = (in->lane_model != NULL)
        && motion_to_t0(in->lane_model->header.stamp_us, common->t0_us, ego_motion, context, &to_t0);
    if (out->lane_ok) {
        debias_motion(&to_t0, in->lane_model->header.stamp_us, common->t0_us, common->yaw_bias);
        pp_latency_compensate(in->lane_model, &to_t0, &out->lane);
        out->reported_view_end = reported_lane_view_end(&out->lane);
    }
    out->lead_moved = (in->lead_target != NULL)
        && motion_to_t0(in->lead_target->header.stamp_us, common->t0_us, ego_motion, context,
                        &out->lead_motion);
    if (out->lead_moved) {
        debias_motion(&out->lead_motion, in->lead_target->header.stamp_us, common->t0_us, common->yaw_bias);
    }
}

void pp_input_step(pp_input_state_t *state, const pp_common_inputs_t *common,
                   pp_ego_motion_fn ego_motion, void *context, pp_input_frame_t *out)
{
    (void)memset(out, 0, sizeof(*out));
    out->t0_us = common->t0_us;
    out->dt = (double)PP_PLANNER_PERIOD_US / PP_US_PER_S;
    if (state->has_prev_t0 && common->t0_us > state->prev_t0_us) {
        const uint64_t elapsed = common->t0_us - state->prev_t0_us;
        if (elapsed <= PP_EGO_MOTION_WINDOW_US) {
            out->dt = (double)elapsed / PP_US_PER_S;
        }
    }
    hold_inputs(state, common);
    hold_control_inputs(&state->held, common);
    check_inputs(state, common, &out->usable);
    check_control_inputs(&state->held, common->t0_us, &out->usable);
    check_requests_timeout(state, common->t0_us, &out->usable);
    out->moved = cycle_motion(state, common->t0_us, ego_motion, context, &out->since_last);
    prepare_chassis(out, common->allow_standstill);
    if (out->forward) {
        prepare_geometry(common, ego_motion, context, out);
    }
}
