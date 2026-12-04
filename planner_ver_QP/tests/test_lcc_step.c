#include <stdlib.h>
#include <string.h>

#include "lateral_target.h"
#include "output.h"
#include "pp_calibration.h"
#include "pp_planner.h"
#include "pp_test.h"
#ifdef PP_TEST_QUINTIC_DURATION
#include "quintic_duration.h"
#endif

#define START_US (1000000ULL)

static const pp_vehicle_config_t VEHICLE = {
    .wheelbase = 2.8F, .vehicle_width = 1.85F, .rear_axle_to_cg = 1.2F,
    .steering_ratio = 15.0F, .max_wheel_angle = 0.4F, .max_steering_wheel_rate = 2.0F
};

static void ego_motion(void *context, const pp_ego_motion_request_t *req,
                        pp_ego_motion_response_t *out)
{
    (void)context;
    *out = (pp_ego_motion_response_t){.valid = true, .dx = (float)((double)(req->t2_us - req->t1_us) * 1e-5)};
}

static pp_lane_line_t marking(float y)
{
    return (pp_lane_line_t){.c0 = y, .view_range_end = 60.0F, .confidence = 0.95F,
        .type = PP_LINE_TYPE_UNKNOWN, .status = PP_LINE_STATUS_MEASURED};
}

static pp_lcc_inputs_t lcc_input(uint8_t cycle, float centre, bool visible)
{
    const uint64_t t0 = START_US + (uint64_t)cycle * PP_PLANNER_PERIOD_US;
    pp_lcc_inputs_t in = {.t0_us = t0};
    in.lane_model.present = true;
    in.lane_model.rx_us = t0;
    in.lane_model.message.header = (pp_header_t){t0, cycle, true, PP_FRAME_ID_BASE_LINK};
    for (size_t k = 0U; k < PP_LANE_LINES; ++k) {
        in.lane_model.message.lines[k].status = PP_LINE_STATUS_LOST;
    }
    for (size_t k = 0U; k < PP_ROAD_EDGES; ++k) {
        in.lane_model.message.road_edges[k].status = PP_LINE_STATUS_LOST;
    }
    if (visible) {
        in.lane_model.message.lines[1] = marking(centre + 1.75F);
        in.lane_model.message.lines[2] = marking(centre - 1.75F);
    }
    const pp_basic_header_t header = {t0, cycle, true};
    in.imu.present = in.steering.present = in.speed.present = in.vehicle_state.present = true;
    in.imu.rx_us = in.steering.rx_us = in.speed.rx_us = in.vehicle_state.rx_us = t0;
    in.imu.message.header = in.steering.message.header = in.speed.message.header = header;
    in.speed.message.direction = PP_DIRECTION_FORWARD;
    in.speed.message.speed_mps = 10.0F;
    in.vehicle_state.message.header = in.lane_model.message.header;
    in.function_requests.present = true;
    in.function_requests.rx_us = t0;
    in.function_requests.message.header.stamp_us = t0;
    in.function_requests.message.header.counter = cycle;
    in.function_requests.message.header.valid = true;
    in.function_requests.message.requests[0].state = PP_REQUEST_STATE_REQUEST;
    return in;
}

static pp_lka_elk_inputs_t lka_input(const pp_lcc_inputs_t *in)
{
    pp_lka_elk_inputs_t out = {
        .t0_us = in->t0_us, .lane_model = in->lane_model, .imu = in->imu, .steering = in->steering,
        .speed = in->speed, .vehicle_state = in->vehicle_state, .function_requests = in->function_requests
    };
    out.function_requests.message.requests[1].state = PP_REQUEST_STATE_REQUEST;
    out.function_requests.message.requests[1].side = PP_SIDE_LEFT;
    out.function_requests.message.requests[1].tlc = 0.6F;
    return out;
}

static void perturb_intervention(void *lka, const pp_lcc_inputs_t *base)
{
    pp_lka_elk_inputs_t in = lka_input(base);
    pp_lka_elk_outputs_t out;
    pp_lkaelk_step(lka, &in, ego_motion, NULL, &out);
    if (base->lane_model.message.header.counter == 0U) {
        PP_CHECK(out.intervention_status.active_function == PP_INTERVENTION_FUNCTION_LKA);
        PP_CHECK(out.trajectory.header.valid);
    }
    pp_lkaelk_step(lka, NULL, ego_motion, NULL, &out);
    PP_CHECK(!out.trajectory_sent && !out.intervention_status_sent);
    pp_lkaelk_step(NULL, &in, ego_motion, NULL, &out);
    PP_CHECK(!out.trajectory_sent && !out.intervention_status_sent);
    pp_lkaelk_step(lka, &in, ego_motion, NULL, NULL);
    in.speed.message.speed_mps = NAN;
    in.imu.message.yaw_rate_rps = NAN;
    in.lane_model.message.lines[1].c2 = NAN;
    pp_lkaelk_step(lka, &in, NULL, NULL, &out);
    PP_CHECK(!out.trajectory.header.valid);
}

static void test_ffi_isolation(void *lcc, void *lka)
{
    enum { CYCLES = 12 };
    pp_lcc_outputs_t solo[CYCLES];
    PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
    for (uint8_t i = 0U; i < CYCLES; ++i) {
        const pp_lcc_inputs_t in = lcc_input(i, 0.2F, i < 4U || i >= 8U);
        pp_lcc_step(lcc, &in, ego_motion, NULL, &solo[i]);
        PP_CHECK(solo[i].trajectory.header.valid && solo[i].trajectory.header.counter == i);
    }

    PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
    PP_CHECK(pp_lkaelk_init(lka, pp_lkaelk_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
    for (uint8_t i = 0U; i < CYCLES; ++i) {
        const pp_lcc_inputs_t in = lcc_input(i, 0.2F, i < 4U || i >= 8U);
        pp_lcc_outputs_t mixed;
        perturb_intervention(lka, &in);
        pp_lcc_step(lka, &in, ego_motion, NULL, &mixed);
        PP_CHECK(!mixed.lcc_status_sent && !mixed.trajectory_sent);
        (void)memset(&mixed, 0xa5, sizeof(mixed));
        pp_lcc_step(lcc, &in, ego_motion, NULL, &mixed);
        PP_CHECK(memcmp(&mixed, &solo[i], sizeof(mixed)) == 0);
    }
}

static double offset_after(pp_offset_state_t *state, const pp_object_list_t *list, double width)
{
    const pp_reference_line_t r = {.valid = true, .width = width, .view_end = 80.0};
    return pp_offset_update(state, list, &r, 25.0, 1.9, 3.9, -1.0, &pp_calibration, 0.025);
}

static void test_truck_offset(void)
{
    const double rate_step = (double)pp_calibration.ref_rate * 0.025;
    const pp_object_t truck = {.x = 1.0F, .y = -3.5F, .vx = 25.0F, .length = 12.0F, .width = 2.5F};
    pp_object_list_t objects = {.num_objects = 1U, .objects = {truck}};
    pp_offset_state_t state;
    pp_offset_reset(NULL);
    pp_offset_reset(&state);
    PP_CHECK_NEAR(offset_after(&state, &objects, 3.5), rate_step, 1e-12);
    objects.num_objects = 0U;
    PP_CHECK_NEAR(offset_after(&state, &objects, 3.5), 2.0 * rate_step, 1e-12);
    PP_CHECK_NEAR(offset_after(&state, NULL, 3.5), rate_step, 1e-12);
    PP_CHECK_NEAR(offset_after(&state, &objects, 3.5), 0.0, 1e-12);

    /* Vị trí, tốc độ dọc, bề rộng xe bên cạnh và hướng offset. */
    const struct {
        float x, y, vx, width;
        double direction;
    } cases[] = {
        {1.0F, 3.5F, 25.0F, 2.5F, -1.0},
        {15.0F, -3.5F, 10.0F, 2.5F, 1.0},
        {15.0F, -3.5F, 30.0F, 2.5F, 0.0},
        {70.0F, -3.5F, 24.0F, 2.5F, 0.0},
        {-12.0F, -3.5F, 35.0F, 2.5F, 1.0},
        {-12.0F, -3.5F, 20.0F, 2.5F, 0.0},
        {-70.0F, -3.5F, 26.0F, 2.5F, 0.0},
        {1.0F, 0.0F, 25.0F, 2.5F, 0.0},
        {1.0F, -8.0F, 25.0F, 2.5F, 0.0},
        {1.0F, -3.5F, 25.0F, 1.8F, 0.0},
        {1.0F, 3.5F, 25.0F, 1.8F, 0.0},
    };
    objects.num_objects = 1U;
    for (size_t i = 0U; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        pp_offset_reset(&state);
        objects.objects[0] = truck;
        objects.objects[0].x = cases[i].x;
        objects.objects[0].y = cases[i].y;
        objects.objects[0].vx = cases[i].vx;
        objects.objects[0].width = cases[i].width;
        PP_CHECK_NEAR(offset_after(&state, &objects, 3.5), cases[i].direction * rate_step, 1e-12);
    }
}

static void test_offset_other_lane(void)
{
    const pp_object_t truck = {.x = 1.0F, .y = -3.5F, .vx = 25.0F, .length = 12.0F, .width = 2.5F};
    pp_object_list_t objects = {.num_objects = UINT8_MAX, .objects = {truck, truck}};
    pp_offset_state_t state = {0};
    objects.objects[1].y = 3.5F;
    objects.objects[1].width = 1.8F;
    PP_CHECK_NEAR(offset_after(&state, &objects, 3.5), 0.0, 1e-12);
    objects.objects[1].x = 75.0F;
    PP_CHECK_NEAR(offset_after(&state, &objects, 3.5), 0.0, 1e-12);

    pp_offset_reset(&state);
    objects.objects[1] = truck;
    objects.objects[1].y = 3.25F;
    PP_CHECK(offset_after(&state, &objects, 3.5) < 0.0);
    pp_offset_reset(&state);
    objects.objects[1].y = 3.5F;
    PP_CHECK_NEAR(offset_after(&state, &objects, 4.4), 0.0, 1e-12);

    pp_offset_reset(&state);
    objects.objects[0].width = 1.8F;
    PP_CHECK_NEAR(offset_after(&state, &objects, 3.5), 0.0, 1e-12);
    objects.objects[0].x = 75.0F;
    PP_CHECK_NEAR(offset_after(&state, &objects, 3.5), 0.0, 1e-12);
    pp_offset_reset(&state);
    objects.num_objects = 1U;
    objects.objects[0] = truck;
    objects.objects[0].y = -4.4F;
    PP_CHECK(offset_after(&state, &objects, 4.4) == 0.0);
    objects.objects[0].y = -2.6F;
    for (size_t i = 0U; i < 300U; ++i) {
        (void)offset_after(&state, &objects, 2.6);
    }
    const double limit = fmax(0.0, 0.5 * (2.6 - 1.9) - (double)pp_calibration.dlc_offset_min);
    PP_CHECK_NEAR(state.offset, fmin(limit, pp_calibration.offset_truck), 1e-12);
}

static void test_lateral_target_transitions(void)
{
    pp_lateral_target_state_t state = {0};
    pp_function_requests_t requests = {.driver_override = true};
    pp_longitudinal_plan_t plan = {.target_id = 20U};
    for (size_t i = 0U; i < PP_LONGITUDINAL_PLAN_POINTS; ++i) {
        plan.points[i].v = 23.0F;
    }
    pp_input_frame_t in = {.forward = true, .v = 25.0, .dt = 0.025,
        .usable = {.function_requests = &requests, .longitudinal_plan = &plan}};
    pp_source_t source = {.requested = true, .mode = PP_LCC_MODE_LANE,
        .ref = {.valid = true, .width = 3.5, .view_end = 50.0, .centre = {{0.4, 0.0, 0.008}}}};
    pp_ref_sample_cubic(&source.ref);
    pp_road_estimate_t road = {.ref = source.ref};
    pp_lateral_target_t out;
    pp_lateral_target(&state, &in, &road, &source, &VEHICLE, &pp_calibration, &out);
    PP_CHECK(out.hold && out.force_start && out.recentering);
    PP_CHECK_NEAR(out.d_target, -0.4, 1e-3);

    requests.driver_override = false;
    in.v = 23.0;
    pp_lateral_target(&state, &in, &road, &source, &VEHICLE, &pp_calibration, &out);
    PP_CHECK(!out.hold && out.force_start && out.recentering);
    pp_lateral_target_limits(&source, &out);
    PP_CHECK(out.ay_need > PP_AYSMAX && out.curve.v_max < in.v);
    PP_CHECK(out.support[0] > 0.0);

    pp_lateral_target(&state, &in, &road, &source, &VEHICLE, &pp_calibration, &out);
    PP_CHECK(!out.force_start);
    requests.requests[PP_FUNCTION_ELK].state = PP_REQUEST_STATE_REQUEST;
    pp_lateral_target(&state, &in, &road, &source, &VEHICLE, &pp_calibration, &out);
    PP_CHECK(out.hold && out.force_start);
    in.forward = false;
    pp_lateral_target(&state, &in, &road, &source, &VEHICLE, &pp_calibration, &out);
    PP_CHECK(!state.driving && !state.held && !out.hold);
}

#ifdef PP_TEST_QUINTIC_DURATION
static void test_quintic_duration(void)
{
    pp_reference_line_t ref = {.valid = true, .width = 3.5, .view_end = 80.0};
    pp_ref_sample_cubic(&ref);
    pp_lateral_state_t start = {0};
    pp_speed_profile_t speed;
    pp_speed_profile(NULL, START_US, 10.0, &speed);
    pp_quintic_request_t in = {
        .ref = &ref, .start = &start, .speed = &speed, .vehicle = &VEHICLE,
        .d_target = 0.25, .recentering = true
    };
    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS];
    pp_ref_samples_t samples;
    pp_calibration_t cal = pp_calibration;
    PP_CHECK(pp_quintic_duration(&in, &cal, points, &samples));
    const float final_y = points[PP_TRAJECTORY_POINTS - 1U].pose.y;
    PP_CHECK(final_y > 0.0F);
    cal.jerk_target_hwa = 0.0F;
    PP_CHECK(pp_quintic_duration(&in, &cal, points, &samples));
    PP_CHECK(points[PP_TRAJECTORY_POINTS - 1U].pose.y < final_y);
    cal.T_max = 100.0F;
    PP_CHECK(pp_quintic_duration(&in, &cal, points, &samples));

    speed.v[0] = NAN;
    PP_CHECK(!pp_quintic_duration(&in, &cal, points, &samples));
    speed.v[0] = 10.0;
    cal.T_recenter = 0.0F;
    PP_CHECK(!pp_quintic_duration(&in, &cal, points, &samples));
}
#endif

static void test_modes_and_isolation(void *lcc, void *lka)
{
    const pp_lcc_inputs_t observed = lcc_input(0U, 0.2F, true);
    pp_lcc_outputs_t out;
    pp_lcc_step(lcc, &observed, ego_motion, NULL, &out);
    PP_CHECK(out.trajectory_sent && out.trajectory.header.valid && out.lateral_limits_sent);
    PP_CHECK(out.lcc_status.lcc_mode == PP_LCC_MODE_LANE);
    PP_CHECK_NEAR(out.trajectory.points[0].pose.y, 0.0, 1e-5);
    PP_CHECK(out.trajectory.points[PP_TRAJECTORY_POINTS - 1U].pose.y > 0.1F);

    pp_lka_elk_outputs_t intervention;
    const pp_lka_elk_inputs_t lka_start = lka_input(&observed);
    pp_lkaelk_step(lka, &lka_start, ego_motion, NULL, &intervention);
    PP_CHECK(intervention.trajectory.header.valid);
    PP_CHECK(intervention.intervention_status.active_function == PP_INTERVENTION_FUNCTION_LKA);

    for (uint8_t k = 1U; k <= 45U; ++k) {
        const pp_lcc_inputs_t lost = lcc_input(k, 0.0F, false);
        pp_lcc_step(lcc, &lost, ego_motion, NULL, &out);
        const bool within = (double)k * 0.025 <= (double)pp_calibration.T_coast;
        PP_CHECK(out.trajectory.header.valid == within);
        PP_CHECK(out.lcc_status.lcc_mode == (within ? PP_LCC_MODE_COAST : PP_LCC_MODE_NONE));
        PP_CHECK(out.trajectory.header.counter == k);
    }

    const pp_lcc_inputs_t next = lcc_input(1U, 0.2F, true);
    const pp_lka_elk_inputs_t lka_next = lka_input(&next);
    pp_lkaelk_step(lka, &lka_next, ego_motion, NULL, &intervention);
    PP_CHECK(intervention.trajectory.header.valid && intervention.trajectory.header.counter == 1U);
}

static void lead_and_plan(pp_lcc_inputs_t *in, uint8_t cycle, uint32_t id)
{
    const pp_header_t header = {in->t0_us, cycle, true, PP_FRAME_ID_BASE_LINK};
    in->lead_target.present = true;
    in->lead_target.rx_us = in->t0_us;
    in->lead_target.message = (pp_lead_target_t){
        .header = header, .id = id, .classification = PP_LEAD_CLASS_CAR,
        .x = 25.0F, .y = 0.3F, .gap = 20.0F, .existence_probability = 0.95F
    };
    in->longitudinal_plan.present = true;
    in->longitudinal_plan.rx_us = in->t0_us;
    in->longitudinal_plan.message.header = header;
    in->longitudinal_plan.message.mode = PP_LONGITUDINAL_MODE_CRUISE;
    in->longitudinal_plan.message.target_id = id;
    for (size_t k = 0U; k < PP_LONGITUDINAL_PLAN_POINTS; ++k) {
        in->longitudinal_plan.message.points[k].v = in->speed.message.speed_mps;
    }
}

static void stopped_ego_motion(void *context, const pp_ego_motion_request_t *req,
                                pp_ego_motion_response_t *out)
{
    (void)context;
    (void)req;
    *out = (pp_ego_motion_response_t){.valid = true};
}

/* Hợp đồng: Direction xác định standstill, kể cả khi tốc độ CAN khác 0. */
static void test_standstill(void *lcc)
{
    pp_lcc_outputs_t out;
    pp_lcc_inputs_t in = lcc_input(0U, 0.25F, true);
    pp_lcc_step(lcc, &in, stopped_ego_motion, NULL, &out);
    PP_CHECK(out.lcc_status.path_valid);
    const double shift = (double)PP_PLANNER_PERIOD_US / PP_US_PER_S / PP_GRID_STEP_S;
    const double expected_kappa = ((1.0 - shift) * out.trajectory.points[0].curvature)
                                  + (shift * out.trajectory.points[1].curvature);
    in = lcc_input(1U, 0.3F, true);
    in.speed.message.speed_mps = 0.01F / 3.6F;
    in.speed.message.direction = PP_DIRECTION_STANDSTILL;
    pp_lcc_step(lcc, &in, stopped_ego_motion, NULL, &out);
    PP_CHECK(out.lcc_status.path_valid && out.lcc_status.lcc_mode == PP_LCC_MODE_LANE);
    PP_CHECK_NEAR(out.trajectory.points[0].curvature, expected_kappa, 0.0003);
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        const pp_trajectory_point_t *point = &out.trajectory.points[k];
        PP_CHECK(point->pose.x == 0.0F && point->pose.y == 0.0F && point->pose.yaw == 0.0F);
        PP_CHECK(point->longitudinal_velocity_mps == 0.0F && point->lateral_velocity_mps == 0.0F);
    }
    in = lcc_input(2U, 0.3F, true);
    in.speed.message.direction = PP_DIRECTION_STANDSTILL;
    in.speed.message.speed_mps = 0.01F / 3.6F;
    lead_and_plan(&in, 2U, 0U);
    for (size_t k = 0U; k < PP_LONGITUDINAL_PLAN_POINTS; ++k) {
        in.longitudinal_plan.message.points[k].v = 0.1F * (float)k;
        in.longitudinal_plan.message.points[k].a = 1.0F;
    }
    pp_lcc_step(lcc, &in, stopped_ego_motion, NULL, &out);
    PP_CHECK(out.lcc_status.path_valid && out.lcc_status.lcc_mode == PP_LCC_MODE_LANE);
    PP_CHECK_NEAR(out.trajectory.points[0].longitudinal_velocity_mps, 0.0, 1e-6);
    PP_CHECK(out.trajectory.points[PP_TRAJECTORY_POINTS - 1U].pose.x > 0.0F);

    in = lcc_input(3U, 0.0F, true);
    pp_lcc_step(lcc, &in, stopped_ego_motion, NULL, &out);
    PP_CHECK(out.lcc_status.path_valid && out.lcc_status.lcc_mode == PP_LCC_MODE_LANE);
    in = lcc_input(4U, 0.0F, true);
    in.speed.message.direction = PP_DIRECTION_REVERSE;
    pp_lcc_step(lcc, &in, stopped_ego_motion, NULL, &out);
    PP_CHECK(!out.lcc_status.path_valid && out.lcc_status.lcc_mode == PP_LCC_MODE_NONE);
}

static void test_follow_to_coast(void *lcc, bool lost_target)
{
    pp_lcc_outputs_t out;
    for (uint8_t cycle = 0U; cycle < 40U; ++cycle) {
        pp_lcc_inputs_t in = lcc_input(cycle, 0.0F, true);
        lead_and_plan(&in, cycle, 7U);
        pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
        PP_CHECK(out.lcc_status.lcc_mode == PP_LCC_MODE_LANE);
    }
    pp_lcc_inputs_t in = lcc_input(40U, 0.0F, false);
    lead_and_plan(&in, 40U, 7U);
    pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
    PP_CHECK(out.trajectory.header.valid && out.lcc_status.lcc_mode == PP_LCC_MODE_FOLLOW);

    in = lcc_input(41U, 0.0F, false);
    lead_and_plan(&in, 41U, lost_target ? 7U : 8U);
    if (lost_target) {
        in.lead_target.message.header.valid = false;
    }
    pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
    PP_CHECK(out.trajectory.header.valid && out.lcc_status.lcc_mode == PP_LCC_MODE_COAST);
    PP_CHECK_NEAR(out.lcc_status.follow_distance, 0.0, 1e-6);
}

static void test_follow_limits(void)
{
    pp_follow_state_t state = {0};
    pp_follow_reset(&state);
    pp_reference_line_t ref = {.valid = true, .width = 3.5, .view_end = 80.0};
    pp_steering_signals_t steering = {0};
    pp_longitudinal_plan_t plan = {.target_id = 7U};
    pp_lead_target_t lead = {.id = 7U, .classification = PP_LEAD_CLASS_CAR, .x = 25.0F,
        .gap = 20.0F, .existence_probability = 0.95F};
    pp_follow_input_t in = {.t0_us = START_US, .v = 10.0, .ds = 0.25, .lead = &lead,
        .lead_moved = true, .moved = true, .lane_trusted = true, .own_lines_trusted = true,
        .lane_ref = &ref, .plan = &plan, .steering = &steering, .since_last.dx = 0.25};
    for (size_t i = 0U; i < 40U; ++i) {
        lead.header.stamp_us = in.t0_us;
        pp_follow_observe(&state, &in, &pp_calibration);
        in.t0_us += PP_PLANNER_PERIOD_US;
    }
    pp_reference_line_t candidate;
    PP_CHECK(pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    lead.gap = 1.0F;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    lead.gap = 60.0F;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    lead.gap = 20.0F;
    plan.target_id = 0U;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    plan.target_id = 17U;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    plan.target_id = 7U;
    steering.steering_wheel_angle_rad = 1.0F;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    steering.steering_wheel_angle_rad = 0.0F;
    state.vn_filt = 1.0;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    state.vn_filt = 0.0;
    lead.vy_rel = NAN;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    lead.vy_rel = 0.0F;
    lead.classification = PP_LEAD_CLASS_TRUCK;
    PP_CHECK(pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    pp_follow_commit(&state, true, &lead, in.ds);
    pp_follow_commit(&state, true, &lead, in.ds);
    PP_CHECK_NEAR(state.distance_m, in.ds, 1e-12);

    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS] = {0};
    PP_CHECK(pp_follow_path_within(&state, points, &pp_calibration, &VEHICLE));
    points[PP_FOLLOW_M1_LAST_POINT].pose.y = 2.0F;
    PP_CHECK(!pp_follow_path_within(&state, points, &pp_calibration, &VEHICLE));
    lead.id = 8U;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    lead.id = 7U;
    in.v = PP_FOLLOW_SPEED_MAX_MPS;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    in.v = 10.0;
    state.loss_m = PP_FOLLOW_DISTANCE_MAX_M;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    state.loss_m = 0.0;
    in.lead_moved = false;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    in.lead_moved = true;
    in.steering = NULL;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    in.steering = &steering;
    in.plan = NULL;
    PP_CHECK(!pp_follow_candidate(&state, &in, &pp_calibration, &VEHICLE, &candidate));
    pp_follow_commit(&state, false, NULL, 0.0);
    PP_CHECK(!state.active && state.distance_m == 0.0);
}

static void test_follow_trail_identity(void)
{
    pp_follow_state_t state = {0};
    pp_calibration_t cal = pp_calibration;
    cal.trail_n = 4.0F;
    pp_reference_line_t origin = {.valid = true, .width = 3.5, .view_end = 60.0};
    pp_longitudinal_plan_t plan = {.target_id = 7U};
    pp_lead_target_t lead = {.id = 7U, .classification = PP_LEAD_CLASS_CAR,
        .x = 25.0F, .gap = 20.0F, .existence_probability = 0.95F};
    pp_follow_input_t in = {.v = 10.0, .lead = &lead, .lead_moved = true, .moved = true,
        .lane_trusted = true, .lane_ref = &origin, .plan = &plan, .since_last.dx = 1.0};
    for (size_t i = 0U; i < 8U; ++i) {
        lead.header.stamp_us += PP_PLANNER_PERIOD_US;
        pp_follow_observe(&state, &in, &cal);
    }
    PP_CHECK(state.n == 4U && state.trail_id == lead.id);
    PP_CHECK_NEAR(state.x[state.n - 1U], 25.0, 1e-12);
    lead.id = 8U;
    in.plan = NULL;
    pp_follow_observe(&state, &in, &cal);
    PP_CHECK(state.n == 4U && state.trail_id == 7U);
    plan.target_id = lead.id;
    in.plan = &plan;
    lead.header.stamp_us += PP_PLANNER_PERIOD_US;
    pp_follow_observe(&state, &in, &cal);
    PP_CHECK(state.n == 1U && state.trail_id == lead.id);

    in.moved = false;
    in.lane_trusted = false;
    lead.x = -1.0F;
    pp_follow_observe(&state, &in, &cal);
    PP_CHECK(!state.origin_valid && state.n == 0U);
}

static void test_dual_jump_coasts(void *lcc)
{
    pp_lcc_outputs_t out;
    pp_lcc_inputs_t in = lcc_input(0U, 0.0F, true);
    pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
    PP_CHECK(out.trajectory.header.valid && out.lcc_status.lcc_mode == PP_LCC_MODE_LANE);

    in = lcc_input(1U, 2.0F, true);
    pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
    PP_CHECK(out.trajectory.header.valid && out.lcc_status.lcc_mode == PP_LCC_MODE_COAST);
    PP_CHECK_NEAR(out.trajectory.points[PP_TRAJECTORY_POINTS - 1U].pose.y, 0.0, 1e-5);

    in = lcc_input(2U, 0.0F, true);
    pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
    PP_CHECK(out.trajectory.header.valid && out.lcc_status.lcc_mode == PP_LCC_MODE_LANE);
}

static void test_elk_road_edge(void *lka)
{
    pp_lcc_inputs_t base = lcc_input(0U, 0.0F, false);
    pp_lka_elk_inputs_t in = lka_input(&base);
    in.function_requests.message.requests[2] = (pp_function_request_t){
        .state = PP_REQUEST_STATE_REQUEST, .side = PP_SIDE_RIGHT,
        .elk_reason = PP_ELK_REASON_ROAD_EDGE, .tlc = 0.6F
    };
    in.function_requests.message.requests[1] = (pp_function_request_t){0};
    in.vehicle_state.message.lateral_velocity = -0.2F;
    for (size_t i = 0U; i < PP_ROAD_EDGES; ++i) {
        in.lane_model.message.road_edges[i] = (pp_road_edge_t){
            .c0 = i == 0U ? 2.05F : -1.45F, .view_range_end = 60.0F,
            .variance = {0.0009F}, .confidence = 0.95F, .status = PP_LINE_STATUS_MEASURED
        };
    }
    pp_lka_elk_outputs_t out;
    pp_lkaelk_step(lka, &in, ego_motion, NULL, &out);
    PP_CHECK(out.trajectory.header.valid);
    PP_CHECK(out.intervention_status.active_function == PP_INTERVENTION_FUNCTION_ELK);

    base = lcc_input(1U, 0.0F, false);
    const pp_lka_elk_inputs_t fresh = lka_input(&base);
    in.t0_us = fresh.t0_us;
    in.lane_model.rx_us = fresh.t0_us;
    in.lane_model.message.header = fresh.lane_model.message.header;
    in.imu = fresh.imu;
    in.speed = fresh.speed;
    in.steering = fresh.steering;
    in.vehicle_state = fresh.vehicle_state;
    in.function_requests = base.function_requests;
    pp_lkaelk_step(lka, &in, ego_motion, NULL, &out);
    PP_CHECK(out.intervention_status.active_function == PP_INTERVENTION_FUNCTION_NONE);
    PP_CHECK(out.intervention_status.path_valid && !out.trajectory.header.valid);
}

static void set_split(pp_lcc_inputs_t *in)
{
    in->lane_model.message.lines[1].c2 = 0.007F;
    in->lane_model.message.lines[2].c2 = -0.007F;
}

static void test_ambiguity(void *lcc, void *lka)
{
    pp_lcc_inputs_t in = lcc_input(0U, 0.0F, true);
    set_split(&in);
    pp_lcc_outputs_t out;
    pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
    PP_CHECK(out.trajectory.header.valid);
    PP_CHECK(out.trajectory.observed_horizon_s < 1.0F);
    const pp_lka_elk_inputs_t ambiguous = lka_input(&in);
    pp_lka_elk_outputs_t intervention;
    pp_lkaelk_step(lka, &ambiguous, ego_motion, NULL, &intervention);
    PP_CHECK(!intervention.trajectory.header.valid);
    PP_CHECK(intervention.intervention_status.active_function == PP_INTERVENTION_FUNCTION_NONE);

    bool coast_seen = false;
    for (uint8_t k = 1U; k <= 65U; ++k) {
        in = lcc_input(k, 0.0F, true);
        set_split(&in);
        pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
        coast_seen = coast_seen || out.lcc_status.lcc_mode == PP_LCC_MODE_COAST;
    }
    PP_CHECK(coast_seen);
    PP_CHECK(!out.trajectory.header.valid);
}

static void test_coast_observed_horizon_shrinks(void *lcc)
{
    pp_lcc_outputs_t out;
    for (uint8_t k = 0U; k < 5U; ++k) {
        pp_lcc_inputs_t in = lcc_input(k, 0.0F, true);
        in.lane_model.message.lines[1].view_range_end = 20.0F;
        in.lane_model.message.lines[2].view_range_end = 20.0F;
        pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
        PP_CHECK(out.trajectory.header.valid && out.lcc_status.lcc_mode == PP_LCC_MODE_LANE);
        PP_CHECK(out.trajectory.observed_horizon_s <= 2.05F);
    }

    float previous = 2.05F;
    for (uint8_t k = 5U; k < 25U; ++k) {
        pp_lcc_inputs_t in = lcc_input(k, 0.0F, false);
        in.lane_model.present = false;
        pp_lcc_step(lcc, &in, ego_motion, NULL, &out);
        PP_CHECK(out.trajectory.header.valid);
        PP_CHECK(out.trajectory.observed_horizon_s <= previous + 1e-4F);
        previous = out.trajectory.observed_horizon_s;
    }
    PP_CHECK(out.lcc_status.lcc_mode == PP_LCC_MODE_COAST);
    PP_CHECK(out.trajectory.observed_horizon_s < 1.65F);
}

int main(void)
{
    test_truck_offset();
    test_offset_other_lane();
    test_lateral_target_transitions();
    test_follow_limits();
    test_follow_trail_identity();
#ifdef PP_TEST_QUINTIC_DURATION
    test_quintic_duration();
#endif
    void *lcc = calloc(1U, pp_lcc_state_size());
    void *lka = calloc(1U, pp_lkaelk_state_size());
    PP_CHECK(lcc != NULL && lka != NULL);
    if (lcc != NULL && lka != NULL) {
        test_ffi_isolation(lcc, lka);
        PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        PP_CHECK(pp_lkaelk_init(lka, pp_lkaelk_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        test_modes_and_isolation(lcc, lka);
        PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        PP_CHECK(pp_lkaelk_init(lka, pp_lkaelk_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        test_ambiguity(lcc, lka);
        PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        test_follow_to_coast(lcc, false);
        PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        test_follow_to_coast(lcc, true);
        PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        test_standstill(lcc);
        PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        test_dual_jump_coasts(lcc);
        PP_CHECK(pp_lcc_init(lcc, pp_lcc_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        test_coast_observed_horizon_shrinks(lcc);
        PP_CHECK(pp_lkaelk_init(lka, pp_lkaelk_state_size(), &VEHICLE) == PP_INIT_RESULT_OK);
        test_elk_road_edge(lka);
        PP_CHECK(strstr(pp_lcc_version(), "t7 " PP_TEST_T7_NAME) != NULL);
    }
    free(lcc);
    free(lka);
    return PP_TEST_RESULT();
}
