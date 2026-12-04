#include "corridor.h"
#include "intervention.h"
#include "intervention_path.h"
#include "output.h"
#include "pp_test.h"

static void test_selection_latch(void)
{
    pp_function_requests_t requests = {0};
    requests.requests[PP_FUNCTION_LKA] = (pp_function_request_t){
        .state = PP_REQUEST_STATE_REQUEST, .side = PP_SIDE_LEFT
    };
    requests.requests[PP_FUNCTION_ELK] = (pp_function_request_t){
        .state = PP_REQUEST_STATE_REQUEST, .side = PP_SIDE_RIGHT, .elk_reason = PP_ELK_REASON_ROAD_EDGE
    };
    pp_selection_input_t in = {.requests = &requests, .requests_rx_us = 1200000ULL, .t0_us = 1000000ULL,
        .path_available = true, .can_start = {true, true}, .can_continue = {true, true}, .hold_s = 0.05};
    pp_selection_memory_t mem = {0};
    pp_selection_t out;
    pp_select(&mem, &in, &out);
    PP_CHECK(out.starting && out.active_function == PP_INTERVENTION_FUNCTION_ELK);
    PP_CHECK(mem.intervention[1].received_us == in.t0_us);
    in.t0_us += 25000ULL;
    in.can_finish[1] = true;
    pp_select(&mem, &in, &out);
    PP_CHECK(!out.starting && out.elk_phase == PP_INTERVENTION_PHASE_ACTIVE);
    in.t0_us += 75000ULL;
    pp_select(&mem, &in, &out);
    PP_CHECK(out.elk_phase == PP_INTERVENTION_PHASE_COMPLETED);
    PP_CHECK(out.starting && out.active_function == PP_INTERVENTION_FUNCTION_LKA);
    in.requests = NULL;
    pp_select(&mem, &in, &out);
    PP_CHECK(out.cancelled && out.active_function == PP_INTERVENTION_FUNCTION_NONE);

    in.requests = &requests;
    requests.requests[PP_FUNCTION_ELK].state = PP_REQUEST_STATE_OFF;
    requests.driver_override = true;
    pp_select(&mem, &in, &out);
    PP_CHECK(out.active_function == PP_INTERVENTION_FUNCTION_NONE);
    requests.driver_override = false;
    pp_select(&mem, &in, &out);
    PP_CHECK(out.starting && out.active_function == PP_INTERVENTION_FUNCTION_LKA);
    in.path_available = false;
    pp_select(&mem, &in, &out);
    PP_CHECK(out.lka_phase == PP_INTERVENTION_PHASE_NONE);
    in.path_available = true;
    pp_select(&mem, &in, &out);
    PP_CHECK(out.active_function == PP_INTERVENTION_FUNCTION_NONE);
    requests.requests[PP_FUNCTION_LKA].state = PP_REQUEST_STATE_OFF;
    requests.requests[PP_FUNCTION_ELK].state = PP_REQUEST_STATE_REQUEST;
    in.elk_too_late = true;
    pp_select(&mem, &in, &out);
    PP_CHECK(out.active_function == PP_INTERVENTION_FUNCTION_NONE);
    PP_CHECK(mem.intervention[1].blocked);
}

static void test_corridor_hazard_edge(void)
{
    pp_corridor_t corridor;
    pp_corridor_reset(&corridor);
    pp_calibration_t cal = pp_calibration;
    cal.T_confirm = 0.1F;
    const double dt = 0.025;
    const pp_motion_t motion = {.dx = 0.25};
    pp_reference_line_t live = {.valid = true, .width = 3.5, .view_end = 60.0};
    const pp_reference_line_t *ref = pp_corridor_begin(&corridor, &live);
    PP_CHECK(ref->valid && ref->width == live.width);
    live.valid = false;
    ref = pp_corridor_update(&corridor, &live, &motion, PP_SIDE_LEFT, 3.0, false, &cal, dt);
    PP_CHECK(ref->coasting && ref->valid && ref->view_end < live.view_end);
    live.valid = true;
    live.width = 4.5;
    live.centre.c[0] = 0.5;
    ref = pp_corridor_update(&corridor, &live, &motion, PP_SIDE_LEFT, 3.0, false, &cal, dt);
    PP_CHECK(corridor.pending && ref->width == 3.5);
    for (size_t i = 0U; i < 6U; ++i) {
        ref = pp_corridor_update(&corridor, &live, &motion, PP_SIDE_LEFT, 3.0, false, &cal, dt);
    }
    PP_CHECK(ref->width > 3.5 && ref->width < live.width);
    PP_CHECK_NEAR(ref->centre.c[0] - 0.5 * ref->width, -1.75, 1e-8);
    live.centre.c[0] = -1.0;
    for (size_t i = 0U; i < 8U; ++i) {
        ref = pp_corridor_update(&corridor, &live, &motion, PP_SIDE_LEFT, 3.0, false, &cal, dt);
    }
    PP_CHECK(ref->centre.c[0] < 0.0 && !corridor.pending);

    live.centre.c[0] = 0.0;
    live.width = 3.5;
    ref = pp_corridor_begin(&corridor, &live);
    const double width = ref->width;
    live.width = 4.5;
    live.centre.c[0] = 0.5;
    for (size_t i = 0U; i < 8U; ++i) {
        ref = pp_corridor_update(&corridor, &live, &motion, PP_SIDE_LEFT, 3.0, true, &cal, dt);
    }
    PP_CHECK(ref->width == width && !corridor.pending);
    PP_CHECK_NEAR(ref->centre.c[0], 0.0, 1e-8);
}

static void test_intervention_return(void)
{
    const pp_vehicle_config_t vehicle = {.wheelbase = 2.8F, .vehicle_width = 1.85F,
        .steering_ratio = 15.0F, .max_wheel_angle = 0.4F, .max_steering_wheel_rate = 1.0F};
    const pp_function_limits_t limits = {PP_AY_MAX_ELK, PP_JERK_MAX_ELK, PP_AY_ADD_MAX_ELK, 0.0};
    pp_reference_line_t ref = {.valid = true, .width = 3.5, .view_end = 80.0};
    pp_ref_sample_cubic(&ref);
    const uint64_t stamp = 2000000ULL;
    pp_speed_profile_t speed;
    pp_speed_profile(NULL, stamp, 10.0, &speed);
    const pp_intervention_request_t req = {.side = PP_SIDE_RIGHT, .reason = PP_ELK_REASON_ONCOMING};
    pp_lateral_state_t start = {.d = -0.7, .d_dot = 0.1};
    pp_intervention_path_t path = {0};
    pp_lateral_path_t sample;
    pp_intervention_begin(&path, &req, NAN, stamp, &ref, &start, &speed, &limits, &vehicle,
                          &pp_calibration, true);
    PP_CHECK(!path.two_phase);
    pp_intervention_sample(&path, stamp - 1U, &sample);
    PP_CHECK_NEAR(sample.d[0], start.d, 1e-12);
    PP_CHECK_NEAR(sample.d_dot[0], start.d_dot, 1e-12);
    start.d_dot = -0.15;
    pp_intervention_begin(&path, &req, 0.6, stamp, &ref, &start, &speed, &limits, &vehicle,
                          &pp_calibration, true);
    PP_CHECK(path.two_phase && path.two_speed);
    const uint64_t handover = stamp + (uint64_t)((path.profile.duration + path.fast_reversed.duration) * 1e6);
    pp_intervention_sample(&path, handover, &sample);
    PP_CHECK_NEAR(sample.d[0], -(double)pp_calibration.d_return_object, 1e-5);
    PP_CHECK(sample.d_dot[0] > 0.0);
    pp_intervention_sample(&path, handover + 20000000ULL, &sample);
    PP_CHECK_NEAR(sample.d[0], 0.0, 1e-12);
    pp_intervention_begin(&path, &req, 0.6, stamp, &ref, &start, &speed, &limits, &vehicle,
                          &pp_calibration, false);
    PP_CHECK(path.two_phase && !path.two_speed);
    pp_intervention_sample(&path, stamp + 20000000ULL, &sample);
    PP_CHECK_NEAR(sample.d[0], 0.0, 1e-12);
}

static void test_intervention_availability(void)
{
    const pp_vehicle_config_t vehicle = {.wheelbase = 2.8F, .vehicle_width = 1.85F};
    pp_vehicle_state_estimate_t estimate = {.header.stamp_us = 1000000ULL};
    pp_function_requests_t requests = {0};
    requests.requests[PP_FUNCTION_ELK] = (pp_function_request_t){
        .state = PP_REQUEST_STATE_REQUEST, .side = PP_SIDE_LEFT, .elk_reason = PP_ELK_REASON_ROAD_EDGE
    };
    pp_input_frame_t in = {.t0_us = 1000000ULL, .forward = true, .moved = true, .chassis_valid = true,
        .v = 10.0, .dt = 0.025, .usable = {.vehicle_state = &estimate, .function_requests = &requests}};
    pp_association_t assoc = {0};
    assoc.line[PP_EDGE_LEFT] = (pp_associated_line_t){.role = PP_ROLE_EDGE,
        .geometry = {.present = true, .poly = {{1.75}}, .view_end = 60.0}};
    assoc.line[PP_LINE_R1] = (pp_associated_line_t){.role = PP_ROLE_EGO_RIGHT,
        .geometry = {.present = true, .poly = {{-1.75}}, .view_end = 60.0}};
    pp_road_estimate_t road = {0};
    pp_old_path_t old = {0};
    pp_intervention_state_t state = {0};
    pp_intervention_target_t target;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(target.selection.starting && target.selection.active_function == PP_INTERVENTION_FUNCTION_ELK);
    PP_CHECK(state.edges.edge[0].present);
    old.valid = true;
    assoc.line[PP_LINE_R1].role = PP_ROLE_REJECTED;
    in.t0_us += PP_PLANNER_PERIOD_US;
    estimate.header.stamp_us = in.t0_us - 1000ULL;
    estimate.lateral_velocity = 0.1F;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(!target.selection.starting && target.path_available && target.ref->valid);
    PP_CHECK(state.end_velocity.rate > 0.0);

    assoc.line[PP_LINE_L2] = assoc.line[PP_EDGE_LEFT];
    assoc.line[PP_LINE_L2].role = PP_ROLE_OUTER;
    in.t0_us += PP_PLANNER_PERIOD_US;
    estimate.header.stamp_us = in.t0_us + 1000ULL;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(target.path_available && target.ref->coasting);
    in.moved = false;
    in.usable.vehicle_state = NULL;
    in.usable.requests_timed_out = true;
    in.forward = false;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(!target.path_available && !state.corridor.valid && !state.end_velocity.valid);
}

static void test_marking_intervention_guards(void)
{
    const pp_vehicle_config_t vehicle = {.wheelbase = 2.8F, .vehicle_width = 1.85F};
    pp_vehicle_state_estimate_t estimate = {0};
    pp_function_requests_t requests = {0};
    requests.requests[PP_FUNCTION_ELK] = (pp_function_request_t){
        .state = PP_REQUEST_STATE_REQUEST, .side = PP_SIDE_RIGHT, .elk_reason = PP_ELK_REASON_ONCOMING
    };
    pp_input_frame_t in = {.t0_us = 1000000ULL, .forward = true, .moved = true, .chassis_valid = true,
        .v = 10.0, .dt = 0.025, .usable = {.vehicle_state = &estimate, .function_requests = &requests}};
    pp_association_t assoc = {.split_x = 2.0};
    assoc.line[PP_LINE_R1] = (pp_associated_line_t){.role = PP_ROLE_EGO_RIGHT,
        .geometry = {.present = true, .poly = {{-0.4}}, .view_end = 60.0}};
    pp_road_estimate_t road = {.ref = {.valid = true, .width = 3.5, .view_end = 60.0}};
    pp_old_path_t old = {0};
    pp_intervention_state_t state = {0};
    pp_intervention_target_t target;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(target.path_available && target.selection.elk_phase == PP_INTERVENTION_PHASE_NONE);
    PP_CHECK(state.selection.intervention[1].blocked);
    assoc.line[PP_LINE_R1].geometry.poly.c[0] = -1.75;
    requests.requests[PP_FUNCTION_ELK].state = PP_REQUEST_STATE_OFF;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    requests.requests[PP_FUNCTION_ELK].state = PP_REQUEST_STATE_REQUEST;
    assoc.ambiguous = true;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(!target.selection.starting);
    assoc.ambiguous = false;
    road.ref.width = 1.0;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(!target.selection.starting);
    road.ref.width = 3.5;
    road.ref.inferred = true;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(!target.path_available);
    requests.requests[PP_FUNCTION_ELK].state = PP_REQUEST_STATE_OFF;
    road.ref.inferred = false;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    requests.requests[PP_FUNCTION_ELK].state = PP_REQUEST_STATE_REQUEST;
    pp_choose_intervention(&state, &in, &assoc, &road, &old, &vehicle, &pp_calibration, &target);
    PP_CHECK(target.selection.starting);
    pp_intervention_failed(&state, &target);
    PP_CHECK(!target.path_available && !state.corridor.valid);
}

static pp_intervention_phase_t settled_road_edge(double bias)
{
    const pp_vehicle_config_t vehicle = {.wheelbase = 2.8F, .vehicle_width = 1.85F};
    pp_calibration_t cal = pp_calibration;
    cal.T_end_hold = 0.0F;
    cal.T_end_margin = 0.0F;

    pp_function_requests_t requests = {0};
    requests.requests[PP_FUNCTION_ELK] = (pp_function_request_t){
        .state = PP_REQUEST_STATE_REQUEST, .side = PP_SIDE_RIGHT,
        .elk_reason = PP_ELK_REASON_ROAD_EDGE, .tlc = 0.6F
    };
    pp_vehicle_state_estimate_t vehicle_state = {0};
    pp_imu_signals_t imu = {.yaw_rate_rps = 0.08F};
    pp_input_frame_t in = {
        .t0_us = 1000000ULL, .forward = true, .chassis_valid = true,
        .moved = true, .dt = 0.025, .v = 10.0, .yaw_rate = imu.yaw_rate_rps,
        .usable = {.function_requests = &requests, .vehicle_state = &vehicle_state, .imu = &imu}
    };
    pp_association_t association = {0};
    for (size_t side = 0U; side < PP_ROAD_EDGES; ++side) {
        association.line[PP_EDGE_LEFT + side] = (pp_associated_line_t){
            .geometry = {.present = true, .poly = {{side == 0U ? 1.75 : -1.75}}, .view_end = 60.0},
            .role = PP_ROLE_EDGE, .reason = PP_ASSOC_ACCEPTED
        };
    }
    pp_old_path_t old = {.valid = true};
    for (size_t i = 0U; i < PP_TRAJECTORY_POINTS; ++i) {
        old.x[i] = in.v * (double)i * PP_GRID_STEP_S;
        old.v[i] = in.v;
    }
    pp_intervention_state_t state = {0};
    pp_intervention_target_t target;
    const pp_road_estimate_t road = {.bias = bias};

    pp_choose_intervention(&state, &in, &association, &road, &old, &vehicle, &cal, &target);
    PP_CHECK(target.selection.starting && target.selection.elk_phase == PP_INTERVENTION_PHASE_ACTIVE);

    in.t0_us += PP_PLANNER_PERIOD_US;
    pp_choose_intervention(&state, &in, &association, &road, &old, &vehicle, &cal, &target);
    return target.selection.elk_phase;
}

int main(void)
{
    test_selection_latch();
    test_corridor_hazard_edge();
    test_intervention_return();
    test_intervention_availability();
    test_marking_intervention_guards();
    PP_CHECK(settled_road_edge(0.0) == PP_INTERVENTION_PHASE_ACTIVE);
    PP_CHECK(settled_road_edge(0.08) == PP_INTERVENTION_PHASE_COMPLETED);
    return PP_TEST_RESULT();
}
