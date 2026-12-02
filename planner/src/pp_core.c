#include "pp_core.h"

#include <math.h>
#include <string.h>

#include "latency.h"
#include "output.h"
#include "pp_math.h"

#define PP_FUSE_ANCHOR_SPAN_M (15.0)  /* Điểm neo y, y' nằm giữa 15 m đầu của vùng quan sát. */
#ifndef PP_AB_ANCHOR
#define PP_AB_ANCHOR (0)
#endif

static bool positive_finite(float value)
{
    return isfinite(value) && (value > 0.0F);
}

bool pp_core_vehicle_config_valid(const pp_vehicle_config_t *cfg)
{
    bool ok = positive_finite(cfg->wheelbase)
           && positive_finite(cfg->vehicle_width)
           && positive_finite(cfg->steering_ratio)
           && positive_finite(cfg->max_wheel_angle)
           && positive_finite(cfg->max_steering_wheel_rate);
    ok = ok && isfinite(cfg->rear_axle_to_cg)
            && (cfg->rear_axle_to_cg >= 0.0F)
            && (cfg->rear_axle_to_cg <= cfg->wheelbase);
    ok = ok && (cfg->vehicle_width <= PP_MAX_VEHICLE_WIDTH_M);
    ok = ok && isfinite(cfg->actuator_delay) && (cfg->actuator_delay >= 0.0F);
    return ok;
}

pp_init_result_t pp_core_init(void *state, size_t state_size, size_t needed, uint32_t magic,
                              const pp_vehicle_config_t *vehicle_config)
{
    pp_init_result_t result = PP_INIT_RESULT_OK;
    if ((state == NULL) || (state_size < needed)
        || (((uintptr_t)state % PP_STATE_ALIGNMENT) != 0U)) {
        result = PP_INIT_RESULT_BAD_ARGUMENT;
    } else {
        (void)memset(state, 0, needed);
        pp_core_state_t *core = (pp_core_state_t *)state;
        core->magic = magic;
        core->cal = &pp_calibration;
        pp_reference_memory_reset(&core->ref_mem);

        if ((vehicle_config == NULL) || !pp_core_vehicle_config_valid(vehicle_config)) {
            result = PP_INIT_RESULT_BAD_VEHICLE_CONFIG;
        } else if (!pp_calibration_check(core->cal)) {
            result = PP_INIT_RESULT_BAD_CALIBRATION;
        } else {
            core->vehicle = *vehicle_config;
            core->initialized = true;
        }
    }
    return result;
}

pp_core_state_t *pp_core_prepared(void *state, uint32_t magic)
{
    pp_core_state_t *result = NULL;
    if (state != NULL) {
        pp_core_state_t *core = (pp_core_state_t *)state;
        if (core->magic == magic) {
            result = core;
        }
    }
    return result;
}

uint8_t pp_core_next_counter(uint8_t *counter)
{
    const uint8_t value = *counter;
    *counter = (uint8_t)((value + 1U) % PP_COUNTER_MODULO);
    return value;
}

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

void pp_core_hold_inputs(pp_core_state_t *core, const pp_common_inputs_t *in)
{
    pp_held_inputs_t *h = &core->held;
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
                             in->lead_target->message.header.valid, PP_LEAD_TARGET_MAX_DELTA_COUNTER,
                             timed_out(&h->lead_target.present, h->lead_target.rx_us, t0,
                                       PP_LEAD_TARGET_TIMEOUT_US))) {
        h->lead_target = *in->lead_target;
    }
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

void pp_core_check_inputs(const pp_core_state_t *core, const pp_common_inputs_t *in,
                          pp_usable_inputs_t *out)
{
    const uint64_t t0 = in->t0_us;
    const pp_held_inputs_t *h = &core->held;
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
    if ((in->speed != NULL)
        && pp_input_usable(in->speed->present, in->speed->message.header.valid, in->speed->rx_us,
                           in->speed->message.header.stamp_us, t0, PP_SPEED_TIMEOUT_US,
                           PP_NO_AGE_LIMIT)
        && (isfinite(in->speed->message.speed_mps) != 0)) {
        out->speed = &in->speed->message;
    }
    if ((in->imu != NULL)
        && pp_input_usable(in->imu->present, in->imu->message.header.valid, in->imu->rx_us,
                           in->imu->message.header.stamp_us, t0, PP_IMU_TIMEOUT_US,
                           PP_NO_AGE_LIMIT)
        && (isfinite(in->imu->message.yaw_rate_rps) != 0)) {
        out->imu = &in->imu->message;
    }
    if ((in->steering != NULL)
        && pp_input_usable(in->steering->present, in->steering->message.header.valid,
                           in->steering->rx_us, in->steering->message.header.stamp_us, t0,
                           PP_STEERING_TIMEOUT_US, PP_NO_AGE_LIMIT)
        && isfinite(in->steering->message.steering_wheel_angle_rad)) {
        out->steering = &in->steering->message;
    }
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

void pp_core_check_requests_timeout(pp_core_state_t *core, uint64_t t0_us, pp_usable_inputs_t *out)
{
    if (!core->requests_clock_set) {
        core->requests_clock_set = true;
        core->last_requests_us = t0_us;
        if (core->held.function_requests.present && (core->held.function_requests.rx_us <= t0_us)) {
            core->last_requests_us = core->held.function_requests.rx_us;
        }
    }
    if ((out->function_requests != NULL) && (out->requests_rx_us <= t0_us)
        && (out->requests_rx_us >= core->last_requests_us)) {
        core->last_requests_us = out->requests_rx_us;
    }
    out->requests_timed_out = (t0_us >= core->last_requests_us)
        && ((t0_us - core->last_requests_us) > PP_FUNCTION_REQUESTS_TIMEOUT_US);
}

bool pp_core_motion_to_t0(uint64_t capture_us, uint64_t t0_us, pp_ego_motion_fn ego_motion,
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

static bool cycle_motion(pp_core_state_t *s, uint64_t t0_us, pp_ego_motion_fn ego_motion,
                         void *context, pp_motion_t *motion)
{
    bool ok = s->has_prev_t0 && (s->prev_t0_us < t0_us)
              && ((t0_us - s->prev_t0_us) <= PP_EGO_MOTION_WINDOW_US);
    if (ok) {
        ok = pp_core_motion_to_t0(s->prev_t0_us, t0_us, ego_motion, context, motion);
    }
    s->prev_t0_us = t0_us;
    s->has_prev_t0 = true;
    return ok;
}

#if !PP_USE_ROAD_ESTIMATOR
/* T5 thay c2, c3 của đường T2 khi chưa vào COAST. */
static void fuse_curvature(pp_core_state_t *s, const pp_usable_inputs_t *in, double ds, double v,
                           pp_reference_line_t *ref)
{
    const pp_calibration_t *cal = s->cal;
    pp_curvature_predict(&s->curv, ds, cal);
    const uint64_t stamp = in->lane_model->header.stamp_us;
    if (!s->t5_has_stamp || (stamp != s->t5_stamp_us)) {
        pp_curvature_update_camera(&s->curv, &ref->centre, ref->var_c2, ref->var_c3,
                                   fmax(ref->view_start, 0.0), ref->view_end, cal);
        s->t5_stamp_us = stamp;
        s->t5_has_stamp = true;
    }
    if ((in->imu != NULL) && pp_curvature_uses_yaw(ref->view_start)) {
        pp_curvature_update_yaw(&s->curv, (double)in->imu->yaw_rate_rps, v, cal);
    }
    double c2 = 0.0;
    double c3 = 0.0;
    if (pp_curvature_fit(&s->curv, ref->view_end, &c2, &c3)) {
        /* Khi vùng quan sát bắt đầu xa xe, c0, c1 của camera chỉ đúng trong đoạn đã thấy. Đổi c2, c3
         * mà giữ nguyên c0, c1 làm lệch vị trí và hướng ở đoạn đó; bù để giữ y, y' tại điểm neo. */
        double dc0 = 0.0;
        double dc1 = 0.0;
        if (PP_AB_ANCHOR && (ref->view_start > 0.0) && (ref->view_end > ref->view_start)) {
            const double x = 0.5 * (ref->view_start
                                    + fmin(ref->view_end, ref->view_start + PP_FUSE_ANCHOR_SPAN_M));
            const double d2 = c2 - ref->centre.c[2];
            const double d3 = c3 - ref->centre.c[3];
            dc1 = -((2.0 * d2 * x) + (3.0 * d3 * x * x));
            dc0 = (d2 * x * x) + (2.0 * d3 * x * x * x);
        }
        ref->centre.c[0] += dc0;
        ref->centre.c[1] += dc1;
        ref->centre.c[2] = c2;
        ref->centre.c[3] = c3;
        s->ref_mem.ref_centre.c[0] += dc0;
        s->ref_mem.ref_centre.c[1] += dc1;
        s->ref_mem.ref_centre.c[2] = c2;  /* Giữ đường đã fusion để COAST tiếp tục với cùng hình học. */
        s->ref_mem.ref_centre.c[3] = c3;
#ifdef PP_REF_SAMPLED
        pp_ref_sample_cubic(ref);
#endif
    }
}

#else
/* PP-TS-037 V1 giữ ba giả thuyết bên cạnh road; road luôn là bản chép của giả thuyết thắng. */
static void road_start(pp_core_state_t *s, const pp_reference_line_t *ref)
{
    pp_road_start(&s->road, ref);
#if PP_ROAD_SELECT_MODE == PP_ROAD_SELECT_HYPOTHESIS
    pp_road_hyps_seed(&s->road_hyps, &s->road, s->cal);
#endif
}

static void road_update(pp_core_state_t *s, const pp_road_frame_t *frame)
{
#if PP_ROAD_SELECT_MODE == PP_ROAD_SELECT_HYPOTHESIS
    pp_road_hyps_update(&s->road_hyps, &s->road, frame, s->cal);
#else
    pp_road_update(&s->road, frame, s->cal);
#endif
}

/* Sau khi đổi làn, mọi giả thuyết lấy trạng thái của giả thuyết thắng. */
static bool road_change_lane(pp_core_state_t *s, bool leftward)
{
    const bool changed = pp_road_change_lane(&s->road, leftward, s->cal);
#if PP_ROAD_SELECT_MODE == PP_ROAD_SELECT_HYPOTHESIS
    if (changed) {
        pp_road_hyps_seed(&s->road_hyps, &s->road, s->cal);
    }
#endif
    return changed;
}

/* PP-TS-036 V6: T2 quyết định vạch nào tin được và mode; hình học đường lấy từ bộ ước lượng. */
static void predict_road(pp_core_state_t *s, double elapsed, pp_frame_t *f)
{
    s->road.valid = s->road.valid && f->moved;
#if PP_ROAD_SELECT_MODE == PP_ROAD_SELECT_HYPOTHESIS
    pp_road_hyps_predict(&s->road_hyps, &s->road, &f->since_last, elapsed, s->cal);
#else
    pp_road_predict(&s->road, &f->since_last, elapsed, s->cal);
#endif
    pp_road_compare(&s->road, &f->lane.boundary[PP_LINE_L1]);
    pp_road_compare(&s->road, &f->lane.boundary[PP_LINE_R1]);
}

/* Bắt đầu lại có thể dời cả tâm làn tại xe. Một vạch chỉ thấy ở xa, ngoại suy về xe, không đủ căn cứ
 * cho việc đó: một gờ cong trông giống làn dịch sang bên. */
static bool can_restart(const pp_core_state_t *s, const pp_lane_at_t0_t *lane, const pp_reference_line_t *ref)
{
    bool both = ref->line_ok[0] && ref->line_ok[1] && !ref->line_flaring[0] && !ref->line_flaring[1];
    if (both) {
        /* Hai gờ loe về hai phía cũng là hai vạch, nhưng không phải hai bên của một làn. Cờ loe không
         * đủ: khi đường bị bỏ, T2 nhớ tâm của chính hai gờ đó nên cờ tắt ngay. */
        const pp_boundary_t *left = &lane->boundary[PP_LINE_L1];
        const pp_boundary_t *right = &lane->boundary[PP_LINE_R1];
        const double ends[] = {fmax(0.0, fmax(left->view_start, right->view_start)),
                               fmin(left->view_end, right->view_end)};
        for (size_t i = 0U; i < (sizeof(ends) / sizeof(ends[0])); i++) {
            const double width = pp_line_gap(left, right, ends[i]);
            both = both && pp_lines_parallel(left, right, ends[i])
                   && (width >= PP_LANE_WIDTH_MIN_M) && (width <= PP_LANE_WIDTH_MAX_M);
        }
    }
    return both || (ref->view_start <= (double)s->vehicle.wheelbase)
           || pp_road_agrees(&s->road, ref, s->cal);
}

static void estimate_road(pp_core_state_t *s, const pp_usable_inputs_t *in, pp_frame_t *f)
{
    pp_road_t *road = &s->road;
    pp_reference_line_t *ref = &f->ref;
    const pp_calibration_t *cal = s->cal;
    if (!ref->valid || !f->moved) {
        road->valid = false;
        s->road_line_changed = false;
    }
    if (!ref->valid) {
        s->road_lost = false;
        return;
    }
    if ((f->lane.lane_change != PP_SIDE_NONE) && (in->lane_model->header.stamp_us != s->road_change_us)) {
        s->road_change = f->lane.lane_change;
        s->road_change_us = in->lane_model->header.stamp_us;
    }
    if ((s->road_change != PP_SIDE_NONE)
        && (!road->valid || road_change_lane(s, s->road_change == PP_SIDE_LEFT))) {
        s->road_change = PP_SIDE_NONE;
    }
    s->road_line_changed = s->road_line_changed || ref->line_changed;

    const bool measured = f->lane_ok && !ref->coasting && !ref->flare_hold;
    if (measured) {
        const bool fresh = !s->t5_has_stamp || (in->lane_model->header.stamp_us != s->t5_stamp_us);
        /* Vạch đổi thật (T2 đã chờ T_confirm), hoặc đường và camera lệch nhau quá lâu, thì bắt đầu
         * lại từ T2 thay vì kéo dần. */
        const bool lost = road->valid && ((road->conflict_s > (double)cal->T_confirm)
                                          || (road->blind_s > (double)cal->T_coast));
        const bool started = !road->valid || lost;
        s->road_lost = (lost || s->road_lost) && !can_restart(s, &f->lane, ref);
        if (started && !s->road_lost) {
            road_start(s, ref);
            s->road_inferred = true;
        }
        if ((fresh || started) && !s->road_lost) {
            pp_boundary_t centre;
            pp_road_frame_t frame;
            (void)memset(&frame, 0, sizeof(frame));
            /* T2 suy tâm từ biên ngoài khi không tin vạch làn mình, kể cả vạch còn line_ok vì cờ loe;
             * bộ ước lượng chỉ dùng tâm đó (PP-PR-129). */
            frame.side[0] = (ref->line_ok[0] && !ref->inferred) ? &f->lane.boundary[PP_LINE_L1] : NULL;
            frame.side[1] = (ref->line_ok[1] && !ref->inferred) ? &f->lane.boundary[PP_LINE_R1] : NULL;
            frame.flaring[0] = ref->line_flaring[0];
            frame.flaring[1] = ref->line_flaring[1];
            frame.width = s->ref_mem.width_valid ? s->ref_mem.width : ref->width;
            if (ref->inferred) {
                (void)memset(&centre, 0, sizeof(centre));
                centre.present = true;
                centre.poly = ref->centre;
                centre.variance[0] = ref->var_c0;
                centre.variance[1] = ref->var_c1;
                centre.variance[2] = ref->var_c2;
                centre.variance[3] = ref->var_c3;
                centre.view_start = ref->view_start;
                centre.view_end = ref->view_end;
                centre.terms = 3U;  /* Trung bình nhiều biên có thể khác bậc khớp. */
                frame.centre = &centre;
            }
            road_update(s, &frame);
            /* Vạch làn mình đáng tin hơn tâm suy, nên không chờ khi đường mới chỉ dựa vào tâm suy. */
            const bool replace = s->road_line_changed || (s->road_inferred && !ref->inferred);
            if (road->valid && replace && (road->conflict_s > 0.0)
                && can_restart(s, &f->lane, ref)) {
                road_start(s, ref);
                road_update(s, &frame);
            }
            if (started || !(road->conflict_s > 0.0)) {
                s->road_change = PP_SIDE_NONE;  /* Vạch khớp với làn đang theo, nên không đổi làn. */
            }
            s->road_inferred = s->road_inferred && ref->inferred;
            s->road_line_changed = false;
            s->t5_stamp_us = in->lane_model->header.stamp_us;
            s->t5_has_stamp = true;
        }
    }
    if (s->road_lost) {
        /* Kể cả khi T2 COAST theo vạch đã bị loại. */
        road->valid = false;
        ref->valid = false;
    }
    if (road->valid) {
        pp_road_write(road, ref);
        s->ref_mem.ref_centre = ref->centre;
    }
}
#endif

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

void pp_core_frame(pp_core_state_t *core, const pp_usable_inputs_t *in, uint64_t t0_us, bool use_edge_pair,
                   pp_ego_motion_fn ego_motion, void *context, pp_frame_t *f)
{
    pp_motion_t to_t0;
    (void)memset(f, 0, sizeof(*f));
    f->lane_view_end = INFINITY;
    const uint64_t last_t0_us = core->has_prev_t0 ? core->prev_t0_us : t0_us;
    f->moved = cycle_motion(core, t0_us, ego_motion, context, &f->since_last);
    pp_stitch_move_old(&core->prev_path, t0_us, ego_motion, context, &f->old);

    /* Chỉ phát path hợp lệ khi cả ba tín hiệu chassis dùng được (PP-SWR-142). */
    f->forward = (in->speed != NULL) && (in->speed->direction == PP_DIRECTION_FORWARD);
    f->chassis_valid = f->forward && (in->imu != NULL) && (in->steering != NULL);
    if (!f->forward) {
        pp_reference_memory_reset(&core->ref_mem);
        pp_curvature_reset(&core->curv);
#if PP_USE_ROAD_ESTIMATOR
        pp_road_reset(&core->road);
#if PP_ROAD_SELECT_MODE == PP_ROAD_SELECT_HYPOTHESIS
        pp_road_hyps_reset(&core->road_hyps);
#endif
#endif
        return;
    }
    f->dt = (double)PP_PLANNER_PERIOD_US / PP_US_PER_S;
    f->v = (double)in->speed->speed_mps;
    f->v_y = (in->vehicle_state != NULL) ? (double)in->vehicle_state->lateral_velocity : 0.0;
    f->yaw_rate = (in->imu != NULL) ? (double)in->imu->yaw_rate_rps : 0.0;

    f->lane_ok = (in->lane_model != NULL)
        && pp_core_motion_to_t0(in->lane_model->header.stamp_us, t0_us, ego_motion, context, &to_t0);
    if (f->lane_ok) {
        pp_latency_compensate(in->lane_model, &to_t0, &f->lane);
        f->lane_view_end = reported_lane_view_end(&f->lane);
    } else {
        pp_lane_empty(&f->lane);
    }
#if PP_USE_ROAD_ESTIMATOR
    predict_road(core, (t0_us > last_t0_us) ? ((double)(t0_us - last_t0_us) / PP_US_PER_S) : f->dt, f);
#endif
    const double edge_view_min = use_edge_pair ? (double)core->vehicle.wheelbase : 0.0;
    pp_reference_line_update(&core->ref_mem, &f->lane, f->moved ? &f->since_last : NULL, core->cal,
                             (double)core->vehicle.vehicle_width, edge_view_min, f->dt, &f->ref);
    f->camera_ref = f->ref;
#if PP_USE_ROAD_ESTIMATOR
    estimate_road(core, in, f);
#else
    (void)last_t0_us;
    const double ds = f->moved ? f->since_last.dx : (f->v * f->dt);
    if (f->ref.valid && !f->ref.coasting && !f->ref.flare_hold
        && !f->ref.tangent_extension && f->lane_ok) {
        fuse_curvature(core, in, ds, f->v, &f->ref);
    } else if (!f->ref.valid) {
        pp_curvature_reset(&core->curv);
    } else {
        pp_curvature_predict(&core->curv, ds, core->cal);
    }
#endif
}

pp_lateral_state_t pp_core_measure_lateral(const pp_reference_line_t *ref, double v, double v_y,
                                           double yaw_rate)
{
    pp_ref_walker_t walker;
    pp_ref_point_t foot;
    pp_lateral_state_t state;
    pp_ref_walk_begin(&walker, ref, &foot);
    pp_lateral_state(&foot, v, v_y, yaw_rate, &state);
    return state;
}

/* PP-SWR-100 đến 102 so path trong tầm nhìn lane model báo, kể cả phần reference line không tới. */
double pp_core_continuity_limit(const pp_reference_line_t *ref, double lane_view_end)
{
    return (ref->valid && !ref->coasting) ? fmax(ref->view_end, lane_view_end) : INFINITY;
}

float pp_core_observed_horizon(const pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                               const pp_reference_line_t *ref)
{
    double horizon = 0.0;
    if (ref->valid) {
        horizon = (double)points[PP_TRAJECTORY_POINTS - 1U].time_from_start;
        for (uint32_t k = 1U; k < PP_TRAJECTORY_POINTS; k++) {
            const double x0 = (double)points[k - 1U].pose.x;
            const double x1 = (double)points[k].pose.x;
            if (x1 > ref->view_end) {
                const double f = (x1 > x0) ? pp_clamp((ref->view_end - x0) / (x1 - x0), 0.0, 1.0) : 0.0;
                const double t0 = (double)points[k - 1U].time_from_start;
                horizon = (x0 > ref->view_end) ? t0
                          : t0 + (f * ((double)points[k].time_from_start - t0));
                break;
            }
        }
    }
    return (float)horizon;
}

void pp_core_publish_trajectory(pp_core_state_t *core, uint64_t t0_us, bool valid,
                                const pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                                const pp_reference_line_t *ref, pp_planner_id_t planner,
                                pp_trajectory_t *out)
{
    out->header.stamp_us = t0_us;
    out->header.counter = pp_core_next_counter(&core->trajectory_counter);
    out->header.valid = valid;
    out->header.frame_id = PP_FRAME_ID_BASE_LINK;
    out->planner_id = planner;
    if (valid) {
        (void)memcpy(out->points, points, sizeof(out->points));
        out->observed_horizon_s = pp_core_observed_horizon(points, ref);
    } else {
        pp_output_empty_points(out->points);
        out->observed_horizon_s = 0.0F;
    }
    pp_stitch_remember(&core->prev_path, t0_us, valid, out->points);
}
