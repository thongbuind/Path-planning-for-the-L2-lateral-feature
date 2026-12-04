#include <string.h>

#include "instance.h"
#include "path_control.h"
#include "pp_test.h"
#include "road.h"

#define START_US (1000000ULL)

static pp_boundary_t boundary(double y, pp_line_type_t type)
{
    return (pp_boundary_t){
        .present = true, .poly = {{y}}, .view_end = 60.0,
        .confidence = 0.95, .terms = 2U, .type = type, .status = PP_LINE_STATUS_MEASURED
    };
}

static pp_input_frame_t frame(pp_lane_model_t *message)
{
    pp_input_frame_t in = {
        .t0_us = START_US, .usable.lane_model = message,
        .lane_ok = true, .forward = true, .moved = true, .chassis_valid = true, .dt = 0.025
    };
    pp_lane_empty(&in.lane);
    in.lane.boundary[PP_LINE_L1] = boundary(1.75, PP_LINE_TYPE_UNKNOWN);
    in.lane.boundary[PP_LINE_R1] = boundary(-1.75, PP_LINE_TYPE_UNKNOWN);
    message->header.stamp_us = START_US;
    return in;
}

static void advance(pp_input_frame_t *in, pp_lane_model_t *message)
{
    in->t0_us += PP_PLANNER_PERIOD_US;
    message->header.stamp_us = in->t0_us;
}

/* Contract: lỗi chung của camera và nhảy một vạch được xử lý trong liên kết. */
static void test_common_and_single_jump(void)
{
    pp_association_state_t state = {0};
    pp_association_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    in.lane.boundary[PP_LINE_L2] = boundary(5.25, PP_LINE_TYPE_UNKNOWN);
    in.lane.boundary[PP_LINE_R2] = boundary(-5.25, PP_LINE_TYPE_UNKNOWN);
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK_NEAR(out.near_width, 3.5, 1e-9);

    advance(&in, &message);
    for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
        in.lane.boundary[i].poly.c[0] += 0.6;
    }
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(out.line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT);
    PP_CHECK(out.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
    PP_CHECK_NEAR(out.common_error.c[0], 0.6, 1e-8);
    PP_CHECK_NEAR(out.line[PP_LINE_L1].geometry.poly.c[0], 1.75, 1e-8);
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(!out.new_frame);

    advance(&in, &message);
    in.lane.boundary[PP_LINE_L1].poly.c[0] += 0.45;
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(out.line[PP_LINE_L1].reason == PP_ASSOC_JUMP);
    PP_CHECK(out.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
    advance(&in, &message);
    in.lane.boundary[PP_LINE_L1] = in.lane.boundary[PP_LINE_L2];
    in.lane.boundary[PP_LINE_L2].present = false;
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(out.line[PP_LINE_L1].reason == PP_ASSOC_ALIAS);
}

static void test_common_recovery(void)
{
    for (size_t loss = 0U; loss <= 2U; ++loss) {
        pp_association_state_t state = {0};
        pp_association_t out;
        pp_lane_model_t message = {0};
        pp_input_frame_t in = frame(&message);
        in.lane.boundary[PP_LINE_L2] = boundary(5.25, PP_LINE_TYPE_UNKNOWN);
        in.lane.boundary[PP_LINE_R2] = boundary(-5.25, PP_LINE_TYPE_UNKNOWN);
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);

        advance(&in, &message);
        for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
            in.lane.boundary[i].poly.c[0] += 0.6;
            in.lane.boundary[i].poly.c[1] = 0.01;
        }
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        PP_CHECK_NEAR(out.common_error.c[1], 0.01, 1e-9);

        /* Giữ frame trong chu kỳ kế tiếp. Hệ số bậc một dời vào c0. */
        in.since_last.dx = 1.0;
        in.t0_us += PP_PLANNER_PERIOD_US;
        for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
            in.lane.boundary[i].poly.c[0] += 0.01;
        }
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        PP_CHECK(!out.new_frame);
        PP_CHECK_NEAR(out.common_error.c[0], 0.61, 1e-9);
        PP_CHECK_NEAR(out.line[PP_LINE_R1].geometry.poly.c[0], -1.75, 1e-9);

        advance(&in, &message);
        for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
            in.lane.boundary[i].poly.c[0] -= 0.61;
            in.lane.boundary[i].poly.c[1] = 0.0;
        }
        in.lane.boundary[PP_LINE_L2].present = loss < 1U;
        in.lane.boundary[PP_LINE_R2].present = loss < 2U;
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        PP_CHECK_NEAR(out.common_error.c[0], 0.0, 1e-9);
        PP_CHECK_NEAR(out.common_error.c[1], 0.0, 1e-9);
        PP_CHECK(out.line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT);
        PP_CHECK(out.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
        PP_CHECK_NEAR(out.line[PP_LINE_L1].geometry.poly.c[0], 1.75, 1e-9);
    }
}

/* Contract: khi đủ bằng chứng chỉ cắt vạch tách, khi mơ hồ cắt cả hai. */
static void test_split(void)
{
    pp_association_state_t state = {0};
    pp_association_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    advance(&in, &message);
    in.lane.boundary[PP_LINE_L1].poly.c[2] = 0.004;
    in.lane.boundary[PP_LINE_L1].terms = 3U;
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(out.event == PP_LANE_EVENT_SPLIT);
    PP_CHECK(out.event_side == PP_SIDE_LEFT);
    PP_CHECK(!out.ambiguous && out.split_x > 10.0 && out.split_x < 20.0);
    PP_CHECK_NEAR(out.line[PP_LINE_L1].geometry.view_end, out.split_x, 1e-8);
    PP_CHECK_NEAR(out.line[PP_LINE_R1].geometry.view_end, 60.0, 1e-8);

    (void)memset(&state, 0, sizeof(state));
    in.lane.boundary[PP_LINE_R1].poly.c[2] = -0.004;
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(out.event == PP_LANE_EVENT_SPLIT && out.ambiguous);
    PP_CHECK_NEAR(out.line[PP_LINE_L1].geometry.view_end, out.split_x, 1e-8);
    PP_CHECK_NEAR(out.line[PP_LINE_R1].geometry.view_end, out.split_x, 1e-8);
}

static void test_slow_split_and_two_line_yaw(void)
{
    for (int direction = -1; direction <= 1; ++direction) {
        pp_association_state_t state = {0};
        pp_association_t out;
        pp_lane_model_t message = {0};
        pp_input_frame_t in = frame(&message);
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        in.since_last.dx = 0.25;
        in.since_last.dyaw = 0.0004;
        for (unsigned i = 1U; i <= 40U; ++i) {
            advance(&in, &message);
            const double bend = (double)i * 0.00001;
            in.lane.boundary[PP_LINE_L1].poly.c[2] = direction >= 0 ? bend : 0.0;
            in.lane.boundary[PP_LINE_R1].poly.c[2] = direction <= 0 ? -bend : 0.0;
            pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        }
        const pp_side_t expected = direction > 0 ? PP_SIDE_LEFT
                                  : (direction < 0 ? PP_SIDE_RIGHT : PP_SIDE_NONE);
        PP_CHECK(out.event == PP_LANE_EVENT_SPLIT);
        PP_CHECK(out.event_side == expected);
        PP_CHECK(out.ambiguous == (direction == 0));
    }

    pp_association_state_t state = {0};
    pp_association_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    for (unsigned i = 0U; i < 120U; ++i) {
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        PP_CHECK(out.event == PP_LANE_EVENT_NONE && !out.ambiguous);
        PP_CHECK(out.line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT);
        PP_CHECK(out.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
        advance(&in, &message);
        in.since_last.dyaw = 0.001;
        in.since_last.dx = 0.5;
    }
}

static void test_long_split(void)
{
    pp_association_state_t state = {0};
    pp_association_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    in.since_last.dx = 0.75;
    in.lane.boundary[PP_LINE_L1].poly.c[2] = 0.003;
    for (unsigned i = 0U; i < 120U; ++i) {
        advance(&in, &message);
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        PP_CHECK(out.event_side == PP_SIDE_LEFT && !out.ambiguous);
        PP_CHECK(out.line[PP_LINE_L1].geometry.view_end < 60.0);
        PP_CHECK(out.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
    }

    /* Qua mũi tách, vạch loe song song và xa hơn. Giữ riêng vạch ổn định. */
    in.lane.boundary[PP_LINE_L1] = boundary(5.25, PP_LINE_TYPE_UNKNOWN);
    for (unsigned i = 0U; i < 80U; ++i) {
        advance(&in, &message);
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        PP_CHECK(out.line[PP_LINE_L1].role == PP_ROLE_REJECTED);
        PP_CHECK(out.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
        PP_CHECK_NEAR(out.width, 3.5, 1e-9);
    }

    in.lane.boundary[PP_LINE_L1] = boundary(1.75, PP_LINE_TYPE_UNKNOWN);
    advance(&in, &message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(out.event == PP_LANE_EVENT_NONE);
    PP_CHECK(out.line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT);
}

/* Contract: một cặp mép có thể suy tâm khi bề rộng khớp làn ego. */
static void test_edge_pair(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    in.lane.boundary[PP_LINE_L1].present = false;
    in.lane.boundary[PP_LINE_R1].present = false;
    in.lane.boundary[PP_EDGE_LEFT] = boundary(1.75, PP_LINE_TYPE_UNKNOWN);
    in.lane.boundary[PP_EDGE_RIGHT] = boundary(-1.75, PP_LINE_TYPE_UNKNOWN);
    in.lane.lane_width_measured = true;
    in.lane.lane_width = 3.5;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    PP_CHECK(a.line[PP_EDGE_LEFT].offset_known && a.line[PP_EDGE_RIGHT].offset_known);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && out.ref.inferred);
    PP_CHECK_NEAR(out.ref.centre.c[0], 0.0, 1e-6);
}

/* Contract: trong thời gian mất phép đo, P tăng và x chỉ dự báo. */
static void test_predict_only_and_gate(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.initialized && out.ref.valid && out.ref.sampled);
    PP_CHECK_NEAR(road.x[PP_ROAD_E], 0.0, 1e-7);
    const double previous = road.p[PP_ROAD_E][PP_ROAD_E];

    advance(&in, &message);
    pp_association_t outlier = a;
    outlier.stamp_us = in.t0_us;
    outlier.line[PP_LINE_L1].geometry.poly.c[0] += 2.0;
    outlier.line[PP_LINE_R1].geometry.poly.c[0] += 2.0;
    pp_road_t predicted = road;
    pp_road_step(&road, &in, &outlier, &pp_calibration, &out);
    const pp_association_t absent = {0};
    pp_road_step(&predicted, &in, &absent, &pp_calibration, &out);
    PP_CHECK(road.nis_mean > 0.0);
    PP_CHECK(road.p[PP_ROAD_E][PP_ROAD_E] > previous);
    PP_CHECK_NEAR(road.p[PP_ROAD_E][PP_ROAD_E], predicted.p[PP_ROAD_E][PP_ROAD_E], 1e-12);
    PP_CHECK_NEAR(road.x[PP_ROAD_E], predicted.x[PP_ROAD_E], 1e-12);
}

static void test_lane_change_guard(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);

    advance(&in, &message);
    in.lane.lane_change = PP_SIDE_LEFT;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted);
    PP_CHECK_NEAR(road.x[PP_ROAD_E], 0.0, 1e-7);

    /* Ego đã ở biên làn cũ, gần tâm làn sang trái. */
    road.x[PP_ROAD_E] = -2.0;
    advance(&in, &message);
    in.lane.boundary[PP_LINE_L1].poly.c[0] = 3.25;
    in.lane.boundary[PP_LINE_R1].poly.c[0] = -0.25;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted);
    PP_CHECK_NEAR(road.x[PP_ROAD_E], 1.5, 1e-7);
}

static void test_two_line_common_translation(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    advance(&in, &message);
    in.lane.boundary[PP_LINE_L1].poly.c[0] += 0.3;
    in.lane.boundary[PP_LINE_R1].poly.c[0] += 0.3;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    PP_CHECK(a.line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT);
    PP_CHECK(a.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
    PP_CHECK_NEAR(a.common_error.c[0], 0.3, 1e-8);
    PP_CHECK_NEAR(a.line[PP_LINE_L1].geometry.poly.c[0], 1.75, 1e-8);
}

static void test_common_shape_change_follows_curve(void)
{
    pp_association_state_t state = {0};
    pp_association_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    in.lane.boundary[PP_LINE_L2] = boundary(5.25, PP_LINE_TYPE_UNKNOWN);
    in.lane.boundary[PP_LINE_R2] = boundary(-5.25, PP_LINE_TYPE_UNKNOWN);
    for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
        in.lane.boundary[i].view_end = 80.0;
    }
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    for (unsigned k = 1U; k <= 8U; ++k) {
        advance(&in, &message);
        for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
            in.lane.boundary[i].poly.c[2] = -2.6e-5 * (double)k;
            in.lane.boundary[i].poly.c[3] = 2.0e-7 * (double)k;
        }
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        PP_CHECK(out.line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT);
        PP_CHECK(out.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
        PP_CHECK_NEAR(out.common_error.c[2], 0.0, 1e-12);
        PP_CHECK_NEAR(out.common_error.c[3], 0.0, 1e-12);
        PP_CHECK_NEAR(out.line[PP_LINE_L1].geometry.poly.c[2], -2.6e-5 * (double)k, 1e-12);
    }
    advance(&in, &message);
    const double fault = 4.0e-4;
    for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
        in.lane.boundary[i].poly.c[2] += fault;
    }
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(out.line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT);
    PP_CHECK(out.line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT);
    PP_CHECK_NEAR(out.common_error.c[2], fault, 1e-12);
}

static void test_prediction_expiry(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);

    const pp_association_t good = a;

    /* Tại 20 Hz, chu kỳ planner giữa hai ảnh chưa có phép đo mới. */
    in.t0_us += PP_PLANNER_PERIOD_US;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(!a.new_frame && out.ref.valid && !out.predicted);

    advance(&in, &message);
    for (size_t i = PP_LINE_L1; i <= PP_LINE_R1; ++i) {
        in.lane.boundary[i].poly.c[0] += 2.0;
    }
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    PP_CHECK(a.line[PP_LINE_L1].reason == PP_ASSOC_JUMP && a.line[PP_LINE_R1].reason == PP_ASSOC_JUMP);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && out.predicted);
    PP_CHECK_NEAR(out.ref.centre.c[0], 0.0, 1e-6);

    in.t0_us += PP_PLANNER_PERIOD_US;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(!a.new_frame && out.ref.valid && out.predicted);
    advance(&in, &message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(a.new_frame && !out.ref.valid);

    /* Cô lập cổng NIS với geometry đã qua liên kết. */
    a = good;
    a.line[PP_LINE_L1].geometry.poly.c[0] += 3.0;
    a.line[PP_LINE_R1].geometry.poly.c[0] += 3.0;
    for (unsigned i = 5U; i <= 45U; ++i) {
        advance(&in, &message);
        a.stamp_us = in.t0_us;
        pp_road_step(&road, &in, &a, &pp_calibration, &out);
        PP_CHECK(out.predicted);
        PP_CHECK(out.ref.valid && out.has_associated_lane); /* Chọn nguồn LCC sở hữu thời hạn COAST. */
        PP_CHECK_NEAR(out.blind_s, (double)i * in.dt, 1e-9);
    }

    advance(&in, &message);
    a = good;
    a.stamp_us = in.t0_us;
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted);
    PP_CHECK_NEAR(out.blind_s, 0.0, 1e-9);
}

/* Contract: tuổi offset không xóa một biên vẫn được quan sát liên tục. */
static void test_continuous_outer_boundary(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    in.lane.boundary[PP_LINE_L2] = boundary(5.25, PP_LINE_TYPE_UNKNOWN);
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(a.line[PP_LINE_L2].offset_known);

    in.lane.boundary[PP_LINE_L1].present = false;
    in.lane.boundary[PP_LINE_R1].present = false;
    for (double elapsed = 0.0; elapsed <= 2.0 * (double)pp_calibration.tau_mem; elapsed += in.dt) {
        advance(&in, &message);
        pp_associate(&state, &in, &pp_calibration, 1.85, &a);
        pp_road_step(&road, &in, &a, &pp_calibration, &out);
        PP_CHECK(out.ref.valid && out.ref.inferred && !out.predicted);
    }
    PP_CHECK(a.line[PP_LINE_L2].offset_known);
    PP_CHECK(a.line[PP_LINE_L2].offset_variance > (double)pp_calibration.sigma_mem0 * pp_calibration.sigma_mem0);
}

static void test_rejected_pair_keeps_good_measurement(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    for (unsigned k = 0U; k < 10U; ++k) {
        pp_road_step(&road, &in, &a, &pp_calibration, &out);
        advance(&in, &message);
        a.stamp_us = message.header.stamp_us;
    }
    a.line[PP_LINE_L1].geometry.poly.c[0] += 3.0;
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted);
    PP_CHECK_NEAR(out.blind_s, 0.0, 1e-12);
    PP_CHECK_NEAR(out.ref.centre.c[0], 0.0, 1e-6);
}

static void query_motion(void *context, const pp_ego_motion_request_t *request,
                          pp_ego_motion_response_t *out)
{
    (void)context;
    (void)request;
    *out = (pp_ego_motion_response_t){.valid = true};
}

static void test_input_time_gap(void)
{
    pp_input_state_t state = {0};
    pp_input_frame_t out;
    pp_common_inputs_t in = {.t0_us = START_US};
    pp_input_step(&state, &in, query_motion, NULL, &out);
    in.t0_us += 2U * PP_PLANNER_PERIOD_US;
    pp_input_step(&state, &in, query_motion, NULL, &out);
    PP_CHECK(out.moved);
    PP_CHECK_NEAR(out.dt, 0.05, 1e-9);
    in.t0_us += 5U * PP_EGO_MOTION_WINDOW_US;
    pp_input_step(&state, &in, query_motion, NULL, &out);
    PP_CHECK(!out.moved);
    PP_CHECK_NEAR(out.dt, 0.025, 1e-9);
}

static void test_instance_validation(void)
{
    const uint32_t magic = 0x50505445U;
    _Alignas(PP_STATE_ALIGNMENT) pp_core_state_t storage;
    unsigned char *unaligned = (unsigned char *)&storage + 1U;
    pp_vehicle_config_t config = {.wheelbase = 2.8F, .vehicle_width = 1.85F, .rear_axle_to_cg = 1.2F,
        .steering_ratio = 15.0F, .max_wheel_angle = 0.4F, .max_steering_wheel_rate = 2.0F};
    PP_CHECK(pp_core_init(NULL, sizeof(storage), sizeof(pp_core_state_t), magic, &config)
             == PP_INIT_RESULT_BAD_ARGUMENT);
    PP_CHECK(pp_core_init(unaligned, sizeof(storage) - 1U, sizeof(pp_core_state_t), magic, &config)
             == PP_INIT_RESULT_BAD_ARGUMENT);
    PP_CHECK(pp_core_init(&storage, 1U, sizeof(pp_core_state_t), magic, &config)
             == PP_INIT_RESULT_BAD_ARGUMENT);
    PP_CHECK(pp_core_init(&storage, sizeof(storage), sizeof(pp_core_state_t), magic, NULL)
             == PP_INIT_RESULT_BAD_VEHICLE_CONFIG);
    PP_CHECK(pp_core_init(&storage, sizeof(storage), sizeof(pp_core_state_t), magic, &config)
             == PP_INIT_RESULT_OK);
    PP_CHECK(pp_core_prepared(NULL, magic) == NULL);
    PP_CHECK(pp_core_prepared(unaligned, magic) == NULL);
    PP_CHECK(pp_core_prepared(&storage, magic + 1U) == NULL);
    PP_CHECK(pp_core_prepared(&storage, magic) != NULL);

    float *fields[] = {&config.wheelbase, &config.vehicle_width, &config.steering_ratio,
        &config.max_wheel_angle, &config.max_steering_wheel_rate, &config.rear_axle_to_cg, &config.actuator_delay};
    for (size_t i = 0U; i < sizeof(fields) / sizeof(fields[0]); ++i) {
        const float original = *fields[i];
        *fields[i] = NAN;
        PP_CHECK(!pp_core_vehicle_config_valid(&config));
        *fields[i] = -1.0F;
        PP_CHECK(!pp_core_vehicle_config_valid(&config));
        *fields[i] = original;
    }
    config.rear_axle_to_cg = config.wheelbase + 0.01F;
    PP_CHECK(!pp_core_vehicle_config_valid(&config));
    config.rear_axle_to_cg = config.wheelbase;
    config.vehicle_width = (float)PP_MAX_VEHICLE_WIDTH_M + 0.01F;
    PP_CHECK(!pp_core_vehicle_config_valid(&config));
    config.vehicle_width = (float)PP_MAX_VEHICLE_WIDTH_M;
    PP_CHECK(pp_core_vehicle_config_valid(&config));
}

static void invalid_motion(void *context, const pp_ego_motion_request_t *request,
                           pp_ego_motion_response_t *out)
{
    (void)context;
    (void)request;
    *out = (pp_ego_motion_response_t){.valid = true, .dy = NAN};
}

static void test_input_staleness_and_numbers(void)
{
    pp_input_state_t state = {0};
    pp_input_frame_t out;
    pp_received_speed_signals_t speed = {.present = true, .rx_us = START_US,
        .message = {.header = {START_US, 0U, true}, .direction = PP_DIRECTION_FORWARD, .speed_mps = 10.0F}};
    pp_received_imu_signals_t imu = {.present = true, .rx_us = START_US,
        .message = {.header = {START_US, 0U, true}, .yaw_rate_rps = 0.1F}};
    pp_received_steering_signals_t steering = {.present = true, .rx_us = START_US,
        .message = {.header = {START_US, 0U, true}}};
    pp_received_longitudinal_plan_t plan = {.present = true, .rx_us = START_US,
        .message.header = {START_US, 0U, true, PP_FRAME_ID_BASE_LINK}};
    pp_received_lead_target_t lead = {.present = true, .rx_us = START_US,
        .message.header = {START_US, 0U, true, PP_FRAME_ID_BASE_LINK}};
    pp_received_object_list_t objects = {.present = true, .rx_us = START_US,
        .message.header = {START_US, 0U, true, PP_FRAME_ID_BASE_LINK}};
    pp_received_vehicle_state_estimate_t vehicle = {.present = true, .rx_us = START_US,
        .message.header = {START_US, 0U, true, PP_FRAME_ID_BASE_LINK}};
    pp_received_function_requests_t requests = {.present = true, .rx_us = START_US,
        .message = {.header = {START_US, 0U, true}}};
    pp_common_inputs_t in = {.t0_us = START_US, .speed = &speed, .imu = &imu, .steering = &steering,
        .longitudinal_plan = &plan, .lead_target = &lead, .object_list = &objects,
        .vehicle_state = &vehicle, .function_requests = &requests, .yaw_bias = 0.01};
    pp_input_step(&state, &in, query_motion, NULL, &out);
    PP_CHECK(out.chassis_valid && out.lead_moved && out.usable.longitudinal_plan != NULL);
    PP_CHECK(out.usable.object_list != NULL && out.usable.vehicle_state != NULL);

    in.t0_us += PP_PLANNER_PERIOD_US;
    pp_input_step(&state, &in, query_motion, NULL, &out);
    PP_CHECK(out.moved && out.lead_moved);
    PP_CHECK_NEAR(out.lead_motion.dyaw, -0.00025, 1e-12);
    pp_input_step(&state, &in, invalid_motion, NULL, &out);
    PP_CHECK(!out.moved && !out.lead_moved);
    pp_input_step(&state, &in, NULL, NULL, &out);
    PP_CHECK(!out.lead_moved);

    const struct { float v, a; } invalid[] = {
        {NAN, 0.0F}, {-1.0F, 0.0F}, {PP_LONGITUDINAL_PLAN_V_MAX_MPS + 1.0F, 0.0F},
        {10.0F, NAN}, {10.0F, PP_LONGITUDINAL_PLAN_A_MAX_MPS2 + 1.0F}
    };
    for (size_t i = 0U; i < sizeof(invalid) / sizeof(invalid[0]); ++i) {
        state = (pp_input_state_t){0};
        plan.message.points[0].v = invalid[i].v;
        plan.message.points[0].a = invalid[i].a;
        vehicle.message.lateral_velocity = NAN;
        pp_input_step(&state, &in, NULL, NULL, &out);
        PP_CHECK(out.usable.longitudinal_plan == NULL && out.usable.vehicle_state == NULL);
    }
    imu.message.yaw_rate_rps = NAN;
    steering.message.steering_wheel_angle_rad = NAN;
    pp_input_step(&state, &in, NULL, NULL, &out);
    PP_CHECK(out.forward && !out.chassis_valid);
    speed.message.speed_mps = -1.0F;
    pp_input_step(&state, &in, NULL, NULL, &out);
    PP_CHECK(!out.forward);
    in.t0_us += 1000000ULL;
    pp_input_step(&state, &in, NULL, NULL, &out);
    PP_CHECK(out.usable.requests_timed_out && out.usable.function_requests == NULL);
}

static void test_input_counter_recovery(void)
{
    const uint64_t near_future = START_US + PP_FUTURE_STAMP_TOLERANCE_US;
    PP_CHECK(pp_input_usable(true, true, START_US + 1U, near_future, START_US, 0U, 0U));
    PP_CHECK(!pp_input_usable(true, true, START_US, near_future + 1U, START_US, 0U, 0U));
    PP_CHECK(!pp_input_usable(true, true, START_US, START_US - 1U, START_US, 0U, 0U));
    PP_CHECK(!pp_input_usable(true, false, START_US, START_US, START_US, 0U, 0U));
    pp_counter_check_t state = {0};
    PP_CHECK(pp_counter_accept(&state, true, START_US, 255U, true, 2U, false));
    PP_CHECK(!pp_counter_accept(&state, true, START_US, 255U, true, 2U, false));
    PP_CHECK(pp_counter_accept(&state, true, START_US + 1U, 0U, true, 2U, false));
    PP_CHECK(!pp_counter_accept(&state, true, START_US + 2U, 10U, true, 2U, false));
    PP_CHECK(!pp_counter_accept(&state, true, START_US + 3U, 11U, false, 2U, true));
    PP_CHECK(pp_counter_accept(&state, true, START_US + 4U, 21U, true, 2U, true));
}

static void test_feasibility_support(void)
{
    const pp_vehicle_config_t vehicle = {.wheelbase = 2.8F, .steering_ratio = 15.0F,
        .max_wheel_angle = 0.4F, .max_steering_wheel_rate = 2.0F};
    const pp_function_limits_t assist = {2.5, 5.0, 0.0, 1.5};
    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS] = {0};
    pp_ref_samples_t ref = {0};
    double support[PP_TRAJECTORY_POINTS] = {0};
    PP_CHECK(!pp_feasibility_limit(points, &ref, &assist, &vehicle));
    for (size_t i = 0U; i < PP_TRAJECTORY_POINTS; ++i) {
        points[i].time_from_start = (float)((double)i * PP_GRID_STEP_S);
        points[i].longitudinal_velocity_mps = 10.0F;
        ref.kappa[i] = -0.05;
        ref.in_view[i] = i < 12U;
        support[i] = i == 0U ? -1.0 : 0.5;
    }
    PP_CHECK(pp_feasibility_limit_candidate(points, &ref, &assist, &vehicle, support));
    PP_CHECK(points[0].curvature < 0.0F && points[0].pose.y == 0.0F);
    pp_path_check_t check;
    pp_feasibility_check(points, &ref, &check);
    PP_CHECK_NEAR(check.ay_need_max, 5.0, 1e-12);
    PP_CHECK(check.ay_max <= assist.ay_max && check.jerk_max <= assist.jerk_max);
    ref.kappa[0] = 0.05;
    const pp_function_limits_t elk = {4.0, 10.0, 1.5, 0.0};
    PP_CHECK(pp_feasibility_limit(points, &ref, &elk, &vehicle));
    PP_CHECK(points[0].curvature > 0.0F);
    ref.kappa[0] = 0.2;
    PP_CHECK(pp_feasibility_limit(points, &ref, &elk, &vehicle));
    PP_CHECK_NEAR(points[0].curvature, 0.04, 1e-5);
}

/* Hợp đồng T10: giữ độ cong khả thi và giới hạn a_y khi profile dọc tăng tốc. */
static void test_feasibility_uses_planned_speed(void)
{
    const pp_vehicle_config_t vehicle = {.wheelbase = 2.8F, .steering_ratio = 15.0F,
        .max_wheel_angle = 0.4F, .max_steering_wheel_rate = 2.0F};
    const pp_function_limits_t assist = {2.5, 5.0, 0.0, 1.5};
    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS] = {0};
    pp_ref_samples_t ref = {0};
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        points[k].time_from_start = (float)((double)k * PP_GRID_STEP_S);
        points[k].longitudinal_velocity_mps = 12.0F + (0.2F * (float)k);
        points[k].curvature = 0.01F;
        ref.kappa[k] = 0.01;
        ref.in_view[k] = true;
    }
    const size_t last = PP_TRAJECTORY_POINTS - 1U;
    PP_CHECK(pp_feasibility_limit(points, &ref, &assist, &vehicle));
    PP_CHECK_NEAR(points[5].curvature, 0.01, 1e-6);
    PP_CHECK(points[last].curvature < points[5].curvature);
    pp_path_check_t check;
    pp_feasibility_check(points, &ref, &check);
    PP_CHECK(check.ay_max <= assist.ay_max && check.jerk_max <= assist.jerk_max);
}

static void test_continuity_limit(void)
{
    pp_reference_line_t ref = {.valid = true, .view_end = 12.0};
    PP_CHECK_NEAR(pp_continuity_limit(&ref, 40.0), 40.0, 1e-9);
    PP_CHECK_NEAR(pp_continuity_limit(&ref, 10.0), 12.0, 1e-9);

    pp_old_path_t old = {.valid = true};
    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS] = {0};
    for (size_t i = 0U; i < PP_TRAJECTORY_POINTS; ++i) {
        old.x[i] = (double)i;
        points[i].pose.x = (float)i;
    }
    points[20].pose.y = 0.5F;
    PP_CHECK_NEAR(pp_stitch_blend(&old, &pp_calibration, 2.8, ref.view_end, points), 1.0, 1e-9);
    PP_CHECK(pp_stitch_blend(&old, &pp_calibration, 2.8,
                             pp_continuity_limit(&ref, 40.0), points) < 1.0);
    PP_CHECK(points[20].pose.y < 0.5F);
    ref.coasting = true;
    PP_CHECK(isinf(pp_continuity_limit(&ref, 40.0)));
}

/* Contract: cắt cuối phải chịu được đổi profile tốc độ và giữ các giới hạn cứng. */
static void test_safety_after_blend(void)
{
    const pp_vehicle_config_t vehicle = {
        .wheelbase = 2.8F, .steering_ratio = 15.0F,
        .max_wheel_angle = 0.4F, .max_steering_wheel_rate = 1.2F
    };
    const pp_function_limits_t limits = {2.5, 5.0, 0.0, 0.0};
    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS] = {0};
    pp_ref_samples_t samples = {0};
    pp_old_path_t old = {.valid = true};
    for (size_t i = 0U; i < PP_TRAJECTORY_POINTS; ++i) {
        points[i].time_from_start = (float)((double)i * PP_GRID_STEP_S);
        points[i].longitudinal_velocity_mps = i % 2U == 0U ? 30.0F : 2.0F;
        old.x[i] = (double)i;
        old.kappa[i] = 0.04;
        old.y[i] = 0.5;
    }
    const pp_constraint_result_t result = pp_constrain_path(points, &samples, &old, &limits,
                                                            &vehicle, &pp_calibration, INFINITY, NULL);
    PP_CHECK(result == PP_PATH_CLIPPED_AFTER_BLEND);
    double previous_ay = 0.0;
    double previous_angle = 0.0;
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        const double v = points[k].longitudinal_velocity_mps;
        const double ay = v * v * (double)points[k].curvature;
        const double angle = points[k].front_wheel_angle_rad;
        PP_CHECK(fabs(ay) <= limits.ay_max + 1e-6);
        PP_CHECK(fabs(angle) <= (double)vehicle.max_wheel_angle + 1e-6);
        if (k > 0U) {
            PP_CHECK(fabs(ay - previous_ay) <= limits.jerk_max * PP_GRID_STEP_S + 1e-6);
            PP_CHECK(fabs(angle - previous_angle) <= (double)vehicle.max_steering_wheel_rate
                     / (double)vehicle.steering_ratio * PP_GRID_STEP_S + 1e-6);
        }
        previous_ay = ay;
        previous_angle = angle;
    }
}

static void test_sharp_curve_soft_gate(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    for (unsigned k = 0U; k < 5U; ++k) {
        pp_associate(&state, &in, &pp_calibration, 1.85, &a);
        pp_road_step(&road, &in, &a, &pp_calibration, &out);
        advance(&in, &message);
    }
    /* Lệch 0,12 m tạo NIS ~ 36: vượt cổng 3 sigma (~13,5) nhưng dưới ngưỡng cứng 16x. */
    a.stamp_us = in.t0_us;
    a.line[PP_LINE_L1].geometry.poly.c[0] += 0.12;
    a.line[PP_LINE_R1].geometry.poly.c[0] += 0.12;
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted);
    PP_CHECK_NEAR(out.blind_s, 0.0, 1e-12);
    PP_CHECK(road.x[PP_ROAD_E] > 0.01 && road.x[PP_ROAD_E] < 0.12);
}

static void test_reacquire_with_view_start_and_single_line(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);

    for (unsigned i = 1U; i <= 45U; ++i) {
        advance(&in, &message);
        in.lane.boundary[PP_LINE_L1].present = false;
        in.lane.boundary[PP_LINE_R1].present = false;
        pp_associate(&state, &in, &pp_calibration, 1.85, &a);
        pp_road_step(&road, &in, &a, &pp_calibration, &out);
    }
    PP_CHECK(road.expired && !out.ref.valid);

    advance(&in, &message);
    in.lane.boundary[PP_LINE_L1] = boundary(1.75, PP_LINE_TYPE_UNKNOWN);
    in.lane.boundary[PP_LINE_L1].view_start = 4.0;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted);
    PP_CHECK_NEAR(out.blind_s, 0.0, 1e-12);

    /* Hết hạn lần hai và khôi phục bằng cặp mép suy tâm có view_start > 0. */
    for (unsigned i = 1U; i <= 45U; ++i) {
        advance(&in, &message);
        in.lane.boundary[PP_LINE_L1].present = false;
        in.lane.boundary[PP_LINE_R1].present = false;
        pp_associate(&state, &in, &pp_calibration, 1.85, &a);
        pp_road_step(&road, &in, &a, &pp_calibration, &out);
    }
    PP_CHECK(road.expired && !out.ref.valid);
    advance(&in, &message);
    in.lane.boundary[PP_EDGE_LEFT] = boundary(1.75, PP_LINE_TYPE_UNKNOWN);
    in.lane.boundary[PP_EDGE_RIGHT] = boundary(-1.75, PP_LINE_TYPE_UNKNOWN);
    in.lane.boundary[PP_EDGE_LEFT].view_start = 4.0;
    in.lane.boundary[PP_EDGE_RIGHT].view_start = 4.0;
    in.lane.lane_width_measured = true;
    in.lane.lane_width = 3.5;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && out.ref.inferred && !out.predicted);
    PP_CHECK_NEAR(out.blind_s, 0.0, 1e-12);
}

/* Contract: biên đang nhập làn không khôi phục được reference đã hết hạn. */
static void test_expired_reference_requires_confirmed_lane(void)
{
    pp_association_state_t state = {0};
    pp_association_t lane;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    pp_associate(&state, &in, &pp_calibration, 1.85, &lane);
    pp_road_step(&road, &in, &lane, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted);

    const pp_association_t absent = {0};
    for (unsigned i = 0U; i < 45U; ++i) {
        advance(&in, &message);
        pp_road_step(&road, &in, &absent, &pp_calibration, &out);
    }
    PP_CHECK(road.expired && !out.ref.valid);

    advance(&in, &message);
    lane.stamp_us = in.t0_us;
    lane.event = PP_LANE_EVENT_MERGE;
    lane.event_side = PP_SIDE_LEFT;
    lane.line[PP_LINE_L1].geometry.view_start = 4.0;
    lane.line[PP_LINE_R1].geometry.view_start = 4.0;
    pp_road_step(&road, &in, &lane, &pp_calibration, &out);
    PP_CHECK(road.expired && out.predicted && out.blind_s > (double)pp_calibration.T_coast);

    advance(&in, &message);
    lane.stamp_us = in.t0_us;
    lane.event = PP_LANE_EVENT_NONE;
    lane.event_side = PP_SIDE_NONE;
    pp_road_step(&road, &in, &lane, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted && !road.expired);
    PP_CHECK_NEAR(out.blind_s, 0.0, 1e-12);
}

/* Implementation: vạch còn lại ở xa không ghi độ cong loe vào prior. */
static void test_flare_hold_uses_observed_geometry(void)
{
    pp_association_state_t state = {0};
    pp_association_t a;
    pp_road_t road = {0};
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    in.lane.boundary[PP_LINE_L1].view_end = 24.0;
    in.lane.boundary[PP_LINE_R1].view_end = 24.0;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    const pp_association_t straight = a;

    a.line[PP_LINE_R1].role = PP_ROLE_REJECTED;
    a.line[PP_LINE_R1].geometry.present = false;
    a.line[PP_LINE_L1].geometry.view_start = 5.0;
    a.line[PP_LINE_L1].geometry.poly.c[2] = -0.002;
    a.line[PP_LINE_L1].geometry.terms = 3U;
    advance(&in, &message);
    a.stamp_us = in.t0_us;
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.predicted && out.blind_s > 0.0);
    PP_CHECK_NEAR(out.ref.nodes.kappa[out.ref.nodes.origin], 0.0, 1e-10);

    a = straight;
    road.flaring[1] = true;
    road.suspect[1] = true;
    a.line[PP_LINE_L1].geometry.view_start = 5.0;
    a.line[PP_LINE_L1].geometry.poly.c[2] = 0.002;
    a.line[PP_LINE_L1].geometry.terms = 3U;
    a.line[PP_LINE_R1].geometry.poly.c[2] = -0.002;
    a.line[PP_LINE_R1].geometry.terms = 3U;
    advance(&in, &message);
    a.stamp_us = in.t0_us;
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.blind_s > 0.0 && out.predicted);
    PP_CHECK_NEAR(out.ref.nodes.kappa[out.ref.nodes.origin], 0.0, 1e-10);

    a.line[PP_LINE_L1].role = PP_ROLE_REJECTED;
    advance(&in, &message);
    a.stamp_us = in.t0_us;
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted);
    PP_CHECK(out.blind_s > in.dt);
    PP_CHECK(out.ref.nodes.n > 0U);
    if (out.ref.nodes.n > 0U) {
        PP_CHECK_NEAR(out.ref.nodes.kappa[out.ref.nodes.n - 1U], 0.0, 1e-10);
    }

    a.line[PP_LINE_R1].role = PP_ROLE_REJECTED;
    a.line[PP_LINE_L1].offset_known = false;
    a.line[PP_LINE_R1].offset_known = false;
    for (unsigned i = 0U; i < 45U; ++i) {
        advance(&in, &message);
        a.stamp_us = in.t0_us;
        pp_road_step(&road, &in, &a, &pp_calibration, &out);
    }
    PP_CHECK(!road.flaring[1] && !road.suspect[1] && road.expired);
    PP_CHECK(!out.ref.valid);

    a = straight;
    a.line[PP_LINE_L1].geometry.view_start = 15.0;
    a.line[PP_LINE_R1].geometry.view_start = 15.0;
    advance(&in, &message);
    a.stamp_us = in.t0_us;
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK(out.ref.valid && !out.predicted && !road.expired);
}

static void test_marking_split_persists_side(void)
{
    pp_association_state_t state = {0};
    pp_association_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    in.lane.boundary[PP_LINE_L1] = boundary(1.75, PP_LINE_TYPE_DASHED);
    in.lane.boundary[PP_LINE_L1].crossable = true;
    in.lane.boundary[PP_LINE_L1].poly.c[2] = 0.002;
    in.lane.boundary[PP_LINE_L1].terms = 3U;
    in.lane.boundary[PP_LINE_R1] = boundary(-1.75, PP_LINE_TYPE_SOLID);
    in.lane.boundary[PP_LINE_R1].poly.c[2] = -0.002;
    in.lane.boundary[PP_LINE_R1].terms = 3U;
    pp_associate(&state, &in, &pp_calibration, 1.85, &out);
    PP_CHECK(out.event == PP_LANE_EVENT_SPLIT);
    PP_CHECK(out.event_side == PP_SIDE_LEFT && !out.ambiguous);

    /* Sau frame tách dùng vạch kẻ, cặp vẫn đối xứng nên phải nhớ split_side = LEFT. */
    in.lane.boundary[PP_LINE_L1].type = PP_LINE_TYPE_SOLID;
    in.lane.boundary[PP_LINE_L1].crossable = false;
    for (unsigned i = 0U; i < 5U; ++i) {
        advance(&in, &message);
        pp_associate(&state, &in, &pp_calibration, 1.85, &out);
        PP_CHECK(out.event == PP_LANE_EVENT_SPLIT);
        PP_CHECK(out.event_side == PP_SIDE_LEFT && !out.ambiguous);
        PP_CHECK(out.line[PP_LINE_L1].geometry.view_end < in.lane.boundary[PP_LINE_L1].view_end);
        PP_CHECK_NEAR(out.line[PP_LINE_R1].geometry.view_end, in.lane.boundary[PP_LINE_R1].view_end, 1e-12);
    }
}

static void test_lane_change_preserves_width_for_single_line(void)
{
    pp_association_state_t state = {0};
    pp_road_t road = {0};
    pp_association_t a;
    pp_road_estimate_t out;
    pp_lane_model_t message = {0};
    pp_input_frame_t in = frame(&message);
    in.lane.boundary[PP_LINE_L1] = boundary(1.75, PP_LINE_TYPE_DASHED);
    in.lane.boundary[PP_LINE_R1] = boundary(-1.75, PP_LINE_TYPE_SOLID);
    for (unsigned i = 0U; i < 3U; ++i) {
        if (i > 0U) {
            advance(&in, &message);
        }
        pp_associate(&state, &in, &pp_calibration, 1.85, &a);
        pp_road_step(&road, &in, &a, &pp_calibration, &out);
        PP_CHECK(out.ref.valid);
    }

    advance(&in, &message);
    in.lane.lane_change = PP_SIDE_RIGHT;
    in.lane.boundary[PP_LINE_L1] = boundary(1.85, PP_LINE_TYPE_DASHED);
    in.lane.boundary[PP_LINE_R1].present = false;
    in.lane.lane_width_measured = false;
    pp_associate(&state, &in, &pp_calibration, 1.85, &a);
    pp_road_step(&road, &in, &a, &pp_calibration, &out);
    PP_CHECK_NEAR(a.width, 3.5, 1e-12);
    PP_CHECK(out.ref.valid && !out.predicted);
    PP_CHECK(out.ref.centre.c[0] > -1.0 && out.ref.centre.c[0] < 1.0);
}

int main(void)
{
    test_instance_validation();
    test_input_staleness_and_numbers();
    test_input_counter_recovery();
    test_feasibility_support();
    test_feasibility_uses_planned_speed();
    test_common_and_single_jump();
    test_common_recovery();
    test_split();
    test_slow_split_and_two_line_yaw();
    test_long_split();
    test_edge_pair();
    test_predict_only_and_gate();
    test_sharp_curve_soft_gate();
    test_reacquire_with_view_start_and_single_line();
    test_expired_reference_requires_confirmed_lane();
    test_flare_hold_uses_observed_geometry();
    test_marking_split_persists_side();
    test_lane_change_preserves_width_for_single_line();
    test_lane_change_guard();
    test_two_line_common_translation();
    test_common_shape_change_follows_curve();
    test_prediction_expiry();
    test_continuous_outer_boundary();
    test_rejected_pair_keeps_good_measurement();
    test_input_time_gap();
    test_continuity_limit();
    test_safety_after_blend();
    return PP_TEST_RESULT();
}
