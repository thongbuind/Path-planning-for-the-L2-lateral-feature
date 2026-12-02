#include <math.h>
#include <string.h>

#include "curve_preview.h"
#include "lane_history.h"
#include "pp_test.h"

static void stationary(void *context, const pp_ego_motion_request_t *request,
                       pp_ego_motion_response_t *out)
{
    (void)context;
    (void)request;
    *out = (pp_ego_motion_response_t){.valid = true};
}

static pp_lane_model_t exposure(uint64_t stamp, float offset, float quadratic)
{
    pp_lane_model_t lane = {0};
    lane.header.stamp_us = stamp;
    for (unsigned i = 0; i < PP_LANE_LINES; ++i) {
        lane.lines[i] = (pp_lane_line_t){.c0 = 5.25F - 3.5F * (float)i + offset,
            .c2 = quadratic, .confidence = 1.0F, .view_range_end = 80.0F,
            .status = PP_LINE_STATUS_MEASURED};
    }
    return lane;
}

static void test_camera_jump(double sign)
{
    pp_lane_history_t memory = {0};
    pp_lane_model_t raw = exposure(0U, 0.0F, 0.0F);
    pp_lane_history_correct(&memory, &raw, stationary, NULL, &pp_calibration);
    for (uint64_t i = 1; i <= 5; ++i) {
        const float error = i < 4 ? (float)sign : 0.0F;
        raw = exposure(i * 50000U, 0.6F * error, 0.0005F * error);
        pp_lane_history_correct(&memory, &raw, stationary, NULL, &pp_calibration);
        PP_CHECK_NEAR(raw.lines[PP_LINE_L1].c0, 1.75, 2e-6);
        PP_CHECK_NEAR(raw.lines[PP_LINE_L1].c2, 0, 1e-8);
    }
    raw = exposure(300000U, 0, 0);
    raw.lines[PP_LINE_L1].c0 += 0.8F;
    pp_lane_history_correct(&memory, &raw, stationary, NULL, &pp_calibration);
    PP_CHECK_NEAR(raw.lines[PP_LINE_L1].c0, 2.55, 1e-6);
    raw = exposure(350000U, 0.7F, 0);
    raw.lane_change = PP_SIDE_RIGHT;
    pp_lane_history_correct(&memory, &raw, stationary, NULL, &pp_calibration);
    PP_CHECK(!memory.valid);
    PP_CHECK_NEAR(raw.lines[PP_LINE_L1].c0, 2.45, 1e-6);
}

static void test_cubic_displacement(double sign)
{
    pp_lane_history_t memory = {0};
    for (uint64_t i = 0; i < 7; ++i) {
        pp_lane_model_t raw = exposure(i * 50000U, 0.0F, 0.0F);
        for (unsigned j = 0; j < PP_LANE_LINES; ++j) {
            raw.lines[j].c3 = (i >= 2 && i < 5) ? (float)(sign * 4e-6) : 0.0F;
        }
        pp_lane_history_correct(&memory, &raw, stationary, NULL, &pp_calibration);
        PP_CHECK_NEAR(raw.lines[PP_LINE_R1].c3, 0.0, 1e-9);
    }
    pp_lane_model_t partial = exposure(350000U, 0, 0);
    partial.lines[PP_LINE_R1].c3 = (float)(sign * 4e-6);
    pp_lane_history_correct(&memory, &partial, stationary, NULL, &pp_calibration);
    PP_CHECK_NEAR(partial.lines[PP_LINE_R1].c3, sign * 4e-6, 1e-9);
}

static void test_spatial_preview(double sign)
{
    pp_curve_preview_t state = {0};
    pp_reference_line_t camera = {.valid = true, .view_end = 80.0};
    /* A quadratic with its tangent horizontal at the middle of the camera window. */
    camera.centre.c[2] = 0.001 * sign;
    camera.centre.c[1] = -80.0 * camera.centre.c[2];
    for (uint64_t i = 1; i <= 120; ++i) {
        pp_curve_preview_update(&state, &camera, i * 50000U, 1.25, &pp_calibration);
    }
    PP_CHECK_NEAR(pp_curve_preview_at(&state, 28.0), 0.002 * sign, 0.0001);
    const double before = pp_curve_preview_at(&state, 28.0);
    camera.centre.c[2] *= -1.0;
    pp_curve_preview_update(&state, &camera, state.stamp_us, 0.0, &pp_calibration);
    PP_CHECK_NEAR(pp_curve_preview_at(&state, 28.0), before, 0.0);
    camera.view_end = 120.0;
    pp_curve_preview_update(&state, &camera, state.stamp_us + 50000U, 1.0, &pp_calibration);
    PP_CHECK(state.distance_m < camera.view_end);
    camera.coasting = true;
    pp_curve_preview_update(&state, &camera, state.stamp_us + 50000U, 1.0, &pp_calibration);
    PP_CHECK(!state.ready);
    PP_CHECK_NEAR(pp_curve_preview_at(&state, 28.0), 0.0, 0.0);
}

/* PP-PR-132: R = 25 m seen over 0-19 m, the line turns about 50 degrees. The cubic's y''' is
 * large only because the line tilts; the preview must still read a constant bend. */
static void test_tilted_circle_is_not_tightening(double sign)
{
    const double radius = 25.0;
    const double end = 19.0;
    pp_cubic_fit_t fit;
    pp_cubic_fit_begin(&fit, 0.0, end);
    for (int i = 0; i <= 190; ++i) {
        const double x = 0.1 * (double)i;
        pp_cubic_fit_add(&fit, x, sign * (radius - sqrt(radius * radius - x * x)));
    }
    pp_curve_preview_t state = {0};
    pp_reference_line_t camera = {.valid = true, .view_end = end};
    PP_CHECK(pp_cubic_fit_solve(&fit, &camera.centre));
    for (uint64_t i = 1; i <= 120; ++i) {
        pp_curve_preview_update(&state, &camera, i * 50000U, 0.28, &pp_calibration);
    }
    for (int k = 0; k <= 4; ++k) {
        PP_CHECK_NEAR(pp_curve_preview_at(&state, 5.0 * k), sign / radius, 0.1 / radius);
    }
}

static void test_width_at_capture(void)
{
    pp_width_history_t history = {0};
    pp_lane_model_t lane = {.lane_width = 4.35F, .lane_width_source = PP_LANE_WIDTH_SOURCE_MEASURED};
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 0U, 2.7, 0.3, &pp_calibration));
    lane.header.stamp_us = 50000U;
    lane.lane_width = 2.95F;
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 50000U, 2.7, 0.3, &pp_calibration));

    history = (pp_width_history_t){0};
    lane.header.stamp_us = 0U;
    lane.lane_width = 4.5003F;
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 0U, 2.7, 0.3, &pp_calibration));
    lane.header.stamp_us = 50000U;
    lane.lane_width = 4.5002F;
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 50000U, 2.7, 0.3, &pp_calibration));
    lane.header.stamp_us = 100000U;
    lane.lane_width = 3.1F;
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 100000U, 2.7, 0.3, &pp_calibration));

    history = (pp_width_history_t){0};
    lane.header.stamp_us = 0U;
    lane.lane_width = 2.78F;
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 0U, 2.7, 0.0, &pp_calibration));
    lane.header.stamp_us = 50000U;
    lane.lane_width = 2.75F;
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 50000U, 2.7, 0.05, &pp_calibration));
    lane.header.stamp_us = 100000U;
    lane.lane_width = 2.72F;
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 100000U, 2.7, 0.0, &pp_calibration));
    PP_CHECK(pp_measured_lane_narrow(&history, &lane, 100000U, 2.7, 0.05, &pp_calibration));
    lane.header.stamp_us = 150000U;
    lane.lane_width = 2.05F;
    PP_CHECK(pp_measured_lane_narrow(&history, &lane, 150000U, 2.1, 0.0, &pp_calibration));
    lane.header.stamp_us = 200000U;
    lane.lane_width = 0.0F;
    PP_CHECK(pp_measured_lane_narrow(&history, &lane, 200000U, 2.1, 0.0, &pp_calibration));
    lane.lane_width_source = PP_LANE_WIDTH_SOURCE_REMEMBERED;
    PP_CHECK(!pp_measured_lane_narrow(&history, &lane, 200000U, 2.1, 0.0, &pp_calibration));
}

static void test_yaw_recovery(double sign)
{
    pp_lane_yaw_t state = {0};
    pp_frame_t frame = {.lane_ok = true, .moved = true,
                        .camera_ref = {.valid = true, .view_end = 80.0}};
    frame.lane.boundary[PP_LINE_L1] = (pp_boundary_t){.present = true, .confidence = 1.0,
                                                     .status = PP_LINE_STATUS_MEASURED};
    frame.lane.boundary[PP_LINE_R1] = frame.lane.boundary[PP_LINE_L1];
    frame.old.valid = true;
    frame.old.shift_s = 0.025;
    for (uint64_t i = 0; i < 1000; ++i) {
        frame.since_last.dyaw = (i < 500 ? sign * 0.02 : 0.0) * 0.025;
        frame.old.x[1] = 1.0;
        frame.old.y[1] = frame.old.yaw[1] = 0.0;
        pp_lane_correct_stitch_heading(&state, &frame, i * 25000U, (i / 2) * 50000U, &pp_calibration);
        if (i == 499) {
            PP_CHECK_NEAR(state.rate, sign * 0.02, 0.0005);
            PP_CHECK_NEAR(frame.old.y[1], sign * 0.0005, 0.00002);
        }
    }
    PP_CHECK(fabs(state.rate) < pp_calibration.sigma_r);
    frame.lane.boundary[PP_LINE_L1].present = false;
    state.rate = sign * 0.02;
    pp_lane_correct_stitch_heading(&state, &frame, 25000000U, 25000000U, &pp_calibration);
    PP_CHECK(!state.valid);
    PP_CHECK_NEAR(state.rate, 0.0, 0.0);
    PP_CHECK_NEAR(frame.old.y[1], 0.0, 0.0);
}

static void test_support_leaves_room_to_recover(double sign)
{
    const double kappa = 0.003 * sign;  /* 1.875 m/s² at 25 m/s */
    const double off = 2.0 * pp_calibration.recenter_done;
    const double near = 0.5 * pp_calibration.recenter_done;
    PP_CHECK(!pp_curve_preview_may_support(off * sign, kappa, 25.0, &pp_calibration));
    PP_CHECK(pp_curve_preview_may_support(-off * sign, kappa, 25.0, &pp_calibration));
    PP_CHECK(pp_curve_preview_may_support(near * sign, kappa, 25.0, &pp_calibration));
    /* Above aysmax the bend cannot be followed anyway, so assistance stays. */
    PP_CHECK(pp_curve_preview_may_support(off * sign, kappa, 35.0, &pp_calibration));
}

/* The floor must stay below the lateral acceleration of the bend, so the path can still stop an
 * inward drift, and above the level required by PP-SWR-006. */
static void test_support_floor_leaves_room_at_the_limit(double sign)
{
    const double v = 25.0;
    const double cap = PP_AYSMAX - (0.5 * (double)pp_calibration.epsilon_ay);
    const double needs[] = {1.5, 0.99 * PP_AYSMAX, PP_AYSMAX, 1.2 * PP_AYSMAX};
    pp_speed_profile_t speed = {0};
    pp_ref_samples_t samples = {0};
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        speed.v[k] = v;
        speed.s[k] = v * PP_GRID_STEP_S * (double)k;
        samples.in_view[k] = speed.s[k] < 60.0;
    }
    for (size_t n = 0U; n < sizeof(needs) / sizeof(needs[0]); ++n) {
        double assistance[PP_TRAJECTORY_POINTS] = {0};
        pp_curve_preview_t state = {.ready = true};
        for (size_t i = 0U; i < PP_PREVIEW_N; ++i) {
            state.curvature[i] = sign * needs[n] / (v * v);
        }
        pp_curve_preview_support(&state, &speed, &samples, &pp_calibration, assistance);
        PP_CHECK_NEAR(assistance[0], sign * fmin((2.0 * needs[n]) - PP_AYSMAX, cap), 1e-9);
        PP_CHECK(fabs(assistance[0]) < needs[n]);
    }
    PP_CHECK(cap >= PP_AYSMAX - (double)pp_calibration.epsilon_ay);
}

int main(void)
{
    test_support_leaves_room_to_recover(1.0);
    test_support_leaves_room_to_recover(-1.0);
    test_support_floor_leaves_room_at_the_limit(1.0);
    test_support_floor_leaves_room_at_the_limit(-1.0);
    test_camera_jump(1.0);
    test_camera_jump(-1.0);
    test_cubic_displacement(1.0);
    test_cubic_displacement(-1.0);
    test_spatial_preview(1.0);
    test_spatial_preview(-1.0);
    test_tilted_circle_is_not_tightening(1.0);
    test_tilted_circle_is_not_tightening(-1.0);
    test_width_at_capture();
    test_yaw_recovery(1.0);
    test_yaw_recovery(-1.0);
    return PP_TEST_RESULT();
}
