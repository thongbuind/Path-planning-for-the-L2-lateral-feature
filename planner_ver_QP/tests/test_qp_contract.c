#include <float.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "lcc_path.h"
#include "output.h"
#include "pp_test.h"
#include "shift.h"
#include "weights.h"

static const pp_vehicle_config_t VEHICLE = {
    .wheelbase = 2.8F, .vehicle_width = 1.85F,
    .steering_ratio = 15.0F, .max_wheel_angle = 0.4F, .max_steering_wheel_rate = 2.0F
};

static pp_qp_problem_t straight(void)
{
    pp_qp_problem_t pb = {.start.d = 0.4, .ay_limit = 2.6, .jerk_limit = 4.5};
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        pb.v[k] = 25.0;
        pb.d_min[k] = -0.5;
        pb.d_max[k] = 0.5;
    }
    return pb;
}

static void test_solver_status(pp_qp_scratch_t *scratch)
{
    pp_qp_ws_t solver = {0};
    pp_lateral_path_t path;
    pp_qp_problem_t pb = straight();
    const pp_qp_request_t req = {&pb, &pp_calibration, NULL};
    /* A finite fixed-budget solution can still violate an internal jerk row. */
    const pp_qp_status_t status = pp_qp_solve(&solver, scratch, &req, &path);
    PP_CHECK(status != PP_QP_NUMERIC_FAILURE);
    PP_CHECK_NEAR(path.d[0], 0.4, 1e-12);
    PP_CHECK(isfinite(path.d[PP_QP_N]));
    PP_CHECK(fabs(path.d[PP_QP_N]) < 0.1);

    pp_qp_ws_t repeat = {0};
    pp_lateral_path_t repeated;
    PP_CHECK(pp_qp_solve(&repeat, scratch, &req, &repeated) == status);
    PP_CHECK(memcmp(&path, &repeated, sizeof(path)) == 0);

    pb.start.d = 0.0;
    pp_qp_reset(&repeat);
    PP_CHECK(pp_qp_solve(&repeat, scratch, &req, &repeated) == PP_QP_CONSTRAINTS_MET);

    /* Cua ép a_y và jerk theo hai hướng ngược nhau: nghiệm hữu hạn vẫn chỉ là candidate. */
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        pb.v[k] = 32.0;
        pb.kappa[k] = 0.0035;
        pb.dkappa[k] = 0.0002;
    }
    pp_qp_reset(&repeat);
    PP_CHECK(pp_qp_solve(&repeat, scratch, &req, &repeated) == PP_QP_APPROXIMATE);

    pb.start.d_ddot = NAN;
    PP_CHECK(pp_qp_solve(&repeat, scratch, &req, &repeated) == PP_QP_NUMERIC_FAILURE);
    PP_CHECK(!repeat.warm);
}

static void test_inference_domain(void)
{
    double features[MLP_FEATURES];
    double mirrored[MLP_FEATURES];
    double jerk[MLP_OUTPUTS];
    double mirror[MLP_OUTPUTS];
    pp_qp_problem_t pb = straight();
    pb.start = (pp_lateral_state_t){.d = 0.2, .d_dot = -0.04, .d_ddot = 0.1};
    pb.d_target = 0.04;
    pb.d_target_shift = -0.03;
    pb.from_old = pb.follow = pb.recentering = true;
    pp_qp_problem_t other = pb;
    other.start.d = -pb.start.d;
    other.start.d_dot = -pb.start.d_dot;
    other.start.d_ddot = -pb.start.d_ddot;
    other.d_target = -pb.d_target;
    other.d_target_shift = -pb.d_target_shift;
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        const double i = (double)k;
        pb.v[k] = other.v[k] = 18.0 + 0.1 * i;
        pb.ax[k] = other.ax[k] = -0.08 + 0.001 * i;
        pb.kappa[k] = 0.0005 + 0.00001 * i;
        other.kappa[k] = -pb.kappa[k];
        pb.dkappa[k] = -0.000015 + 0.0000001 * i;
        other.dkappa[k] = -pb.dkappa[k];
        pb.d_old[k] = 0.2 - 0.004 * i;
        other.d_old[k] = -pb.d_old[k];
        pb.has_old[k] = other.has_old[k] = k != 2U;
        pb.d_min[k] = -0.52 - 0.005 * i;
        pb.d_max[k] = 0.81 + 0.001 * i;
        other.d_min[k] = -pb.d_max[k];
        other.d_max[k] = -pb.d_min[k];
    }
    mlp_features(&pb, features);
    mlp_features(&other, mirrored);
    PP_CHECK_NEAR(features[7], 0.17, 1e-15);
    PP_CHECK_NEAR(features[9], 0.0, 0.0);
    PP_CHECK_NEAR(features[12], 0.054, 1e-15);
    for (size_t i = 0U; i < MLP_FEATURES; ++i) {
        if (i < 4U || (i >= 7U && i <= 12U) || (i >= 21U && i <= 34U)) {
            PP_CHECK_NEAR(mirrored[i], -features[i], 1e-14);
        } else if (i == 4U || (i >= 35U && i <= 40U && i % 2U == 1U)) {
            PP_CHECK_NEAR(mirrored[i], -features[i + 1U], 1e-14);
            PP_CHECK_NEAR(mirrored[i + 1U], -features[i], 1e-14);
        } else if (i == 6U || (i >= 13U && i <= 20U) || i >= 41U) {
            PP_CHECK_NEAR(mirrored[i], features[i], 1e-14);
        }
    }
    const double limit = (double)pp_calibration.qp_ood_sigma;
    PP_CHECK(mlp_jerk(&MLP_MODEL, features, jerk, limit) == MLP_OK);
    PP_CHECK(mlp_jerk(&MLP_MODEL, mirrored, mirror, limit) == MLP_OK);
    for (size_t k = 0U; k < MLP_OUTPUTS; ++k) {
        PP_CHECK_NEAR(jerk[k], -mirror[k], 1e-7);
    }
    features[41] = 2.5;
    PP_CHECK(mlp_jerk(&MLP_MODEL, features, jerk, limit) == MLP_FIXED_FEATURE_MISMATCH);
    features[41] = 2.6;
    features[0] = (limit + 1.0) * (double)MLP_MODEL.sigma[0];
    PP_CHECK(mlp_jerk(&MLP_MODEL, features, jerk, limit) == MLP_OUT_OF_DOMAIN);
    features[0] = NAN;
    PP_CHECK(mlp_jerk(&MLP_MODEL, features, jerk, limit) == MLP_NOT_FINITE);
}

static void test_shift(void)
{
    const double input[] = {0.0, 2.0, 4.0, 6.0};
    double result[4];
    (void)memcpy(result, input, sizeof(result));
    PP_CHECK(sws_shift_hold(result, result, 4U, 0.5, 0.75));
    PP_CHECK(result[0] == 3.0 && result[1] == 5.0 && result[2] == 6.0 && result[3] == 6.0);
    PP_CHECK(sws_shift_hold(input, result, 4U, 0.5, 50.0));
    PP_CHECK(result[0] == 6.0 && result[1] == 6.0 && result[2] == 6.0 && result[3] == 6.0);
    PP_CHECK(sws_shift_hold(input, result, 4U, 0.5, 0.0));
    PP_CHECK(memcmp(result, input, sizeof(result)) == 0);
    PP_CHECK(sws_shift_hold(input, result, 1U, 0.5, 0.2) && result[0] == input[0]);
    PP_CHECK(!sws_shift_hold(input, result, 4U, 0.5, -0.1));
    PP_CHECK(!sws_shift_hold(input, result, 4U, 0.5, NAN));
    PP_CHECK(!sws_shift_hold(input, result, 4U, 0.0, 0.1));
    PP_CHECK(!sws_shift_hold(input, result, 4U, NAN, 0.1));
    PP_CHECK(!sws_shift_hold(input, result, 0U, 0.5, 0.1));
    PP_CHECK(!sws_shift_hold(NULL, result, 4U, 0.5, 0.1));
    PP_CHECK(!sws_shift_hold(input, NULL, 4U, 0.5, 0.1));
}

static void test_solver_problem(pp_qp_scratch_t *scratch)
{
    pp_qp_problem_t pb = straight();
    pp_qp_ws_t solver = {0};
    pp_calibration_t cal = pp_calibration;
    const pp_qp_request_t request = {&pb, &cal, NULL};
    pp_lateral_path_t normal;
    pp_lateral_path_t path;
    PP_CHECK(pp_qp_solve(&solver, scratch, &request, &normal) != PP_QP_NUMERIC_FAILURE);
    for (size_t a = 0U; a < PP_QP_N; ++a) {
        for (size_t b = 0U; b <= a; ++b) {
            double dense = 0.0;
            for (size_t k = a; k < PP_QP_N; ++k) {
                const double ta = (double)(k + 1U - a) * PP_GRID_STEP_S;
                const double tb = (double)(k + 1U - b) * PP_GRID_STEP_S;
                const double u = ta - PP_GRID_STEP_S;
                const double v = tb - PP_GRID_STEP_S;
                dense += (12.0 * PP_GRID_STEP_S * PP_GRID_STEP_S)
                         + 2.0 * ((ta * ta * ta - u * u * u) / 6.0)
                               * ((tb * tb * tb - v * v * v) / 6.0);
            }
            PP_CHECK_NEAR(scratch->matrices.gram[a * (a + 1U) / 2U + b], dense, 5e-14);
        }
    }
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        pb.d_old[k] = NAN;
    }
    pp_qp_reset(&solver);
    PP_CHECK(pp_qp_solve(&solver, scratch, &request, &path) != PP_QP_NUMERIC_FAILURE);
    PP_CHECK(memcmp(&normal, &path, sizeof(path)) == 0);

    pb.has_old[0] = true;
    pb.d_old[0] = 0.3;
    pb.d_target_shift = 0.1;
    pp_qp_reset(&solver);
    PP_CHECK(pp_qp_solve(&solver, scratch, &request, &path) != PP_QP_NUMERIC_FAILURE);
    double cost[PP_QP_VARS];
    (void)memcpy(cost, scratch->bounds.q, sizeof(cost));
    solver.d_target = 0.25;
    PP_CHECK(pp_qp_solve(&solver, scratch, &request, &path) != PP_QP_NUMERIC_FAILURE);
    PP_CHECK(memcmp(cost, scratch->bounds.q, sizeof(cost)) == 0);
}

static void test_ay_bounds(pp_qp_scratch_t *scratch)
{
    pp_qp_problem_t pb = straight();
    pp_qp_ws_t solver = {0};
    pp_lateral_path_t path;
    pp_calibration_t cal = pp_calibration;
    const pp_qp_request_t request = {&pb, &cal, NULL};
    pb.start.d = 0.0;
    pb.ay_limit = 0.2;
    cal.epsilon_ay = 2.5F;
    PP_CHECK(pp_qp_solve(&solver, scratch, &request, &path) == PP_QP_CONSTRAINTS_MET);
    PP_CHECK_NEAR(scratch->bounds.raw_lo_a[0], -0.2, 1e-12);
    PP_CHECK_NEAR(scratch->bounds.raw_hi_a[0], 0.2, 1e-12);

    pb.ay_limit = 2.6;
    pb.wheel_curvature_max = 0.02;
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        pb.v[k] = 5.0;
    }
    PP_CHECK(pp_qp_solve(&solver, scratch, &request, &path) == PP_QP_CONSTRAINTS_MET);
    PP_CHECK_NEAR(scratch->bounds.raw_lo_a[0], -0.5, 1e-12);
    PP_CHECK_NEAR(scratch->bounds.raw_hi_a[0], 0.5, 1e-12);

    pb.wheel_curvature_max = 0.0;
    pb.start.d_ddot = 3.0;
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        pb.v[k] = 10.0;
        pb.dkappa[k] = 0.001;
    }
    pp_qp_reset(&solver);
    PP_CHECK(pp_qp_solve(&solver, scratch, &request, &path) != PP_QP_NUMERIC_FAILURE);
    const double t = (double)PP_QP_N * PP_GRID_STEP_S;
    const double tangent = pb.start.d_ddot * t / 10.0;
    const double scale = pow(1.0 + tangent * tangent, 1.5);
    const double hi = -100.0 * pb.dkappa[PP_QP_N - 1U] * pb.d_max[PP_QP_N - 1U] * tangent
                      + scale * pb.ay_limit - pb.start.d_ddot;
    PP_CHECK_NEAR(scratch->bounds.raw_hi_a[PP_QP_N - 1U], hi, 1e-12);
}

static void test_seed_selection(pp_qp_scratch_t *scratch)
{
    pp_qp_problem_t pb = straight();
    pp_calibration_t cal = pp_calibration;
    cal.qp_iters = 1U;
    cal.qp_w_dev = 80.0F;
    double seed[PP_QP_N] = {0};
    pp_qp_request_t request = {&pb, &cal, seed};
    pp_lateral_path_t expected;
    pp_lateral_path_t actual;
    pp_qp_ws_t shifted = {.warm = true, .rho = 10.0};
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        shifted.x[k] = 4.0;
        shifted.y[k] = 3.0;
    }
    const pp_qp_ws_t previous = shifted;
    pp_qp_ws_t cold = {0};
    /* Seed MLP tốt hơn dãy jerk dịch từ chu kỳ cũ. */
    PP_CHECK(pp_qp_solve(&cold, scratch, &request, &expected) != PP_QP_NUMERIC_FAILURE);
    PP_CHECK(pp_qp_solve(&shifted, scratch, &request, &actual) != PP_QP_NUMERIC_FAILURE);
    PP_CHECK(memcmp(&expected, &actual, sizeof(actual)) == 0);

    /* Dãy jerk dịch tốt hơn seed MLP. */
    for (size_t k = 0U; k < PP_QP_N; ++k) {
        seed[k] = 10.0;
    }
    shifted = previous;
    PP_CHECK(pp_qp_solve(&shifted, scratch, &request, &actual) != PP_QP_NUMERIC_FAILURE);
    request.seed = NULL;
    shifted = previous;
    PP_CHECK(pp_qp_solve(&shifted, scratch, &request, &expected) != PP_QP_NUMERIC_FAILURE);
    PP_CHECK(memcmp(&expected, &actual, sizeof(actual)) == 0);

    /* MLP không có seed và target đổi: giữ primal, xóa y và đưa rho về mặc định. */
    pb.d_target = 0.2;
    shifted = previous;
    PP_CHECK(pp_qp_solve(&shifted, scratch, &request, &actual) != PP_QP_NUMERIC_FAILURE);
    pp_qp_ws_t reset = previous;
    (void)memset(reset.y, 0, sizeof(reset.y));
    reset.rho = (double)cal.qp_rho0;
    PP_CHECK(pp_qp_solve(&reset, scratch, &request, &expected) != PP_QP_NUMERIC_FAILURE);
    PP_CHECK(memcmp(&expected, &actual, sizeof(actual)) == 0);
    reset = previous;
    reset.d_target = pb.d_target - 0.01;
    PP_CHECK(pp_qp_solve(&reset, scratch, &request, &expected) != PP_QP_NUMERIC_FAILURE);
    PP_CHECK(memcmp(&expected, &actual, sizeof(actual)) != 0);
}

static void test_iteration_calibration(void)
{
    pp_calibration_t cal = pp_calibration;
    PP_CHECK(cal.qp_iters == 50U);
    cal.qp_iters = 0U;
    PP_CHECK(!pp_calibration_check(&cal));
    cal.qp_iters = 150U;
    PP_CHECK(pp_calibration_check(&cal));
    cal.qp_iters = 151U;
    PP_CHECK(!pp_calibration_check(&cal));
}

static void test_follow_candidate_rejected(pp_lcc_path_state_t *state)
{
    pp_core_state_t config = {.cal = &pp_calibration, .vehicle = VEHICLE};
    const pp_association_t association = {0};
    const pp_input_frame_t in = {.t0_us = 1000000U, .dt = 0.025, .v = 10.0};
    const pp_old_path_t old = {0};
    const pp_source_state_t source_state = {0};  /* No valid FOLLOW corridor. */
    const pp_lcc_cycle_t cycle = {
        .source_state = &source_state, .in = &in, .old = &old, .config = &config,
        .association = &association
    };
    pp_source_t source = {
        .ref = {.valid = true, .width = 3.5, .view_end = 60.0},
        .requested = true, .mode = PP_LCC_MODE_FOLLOW
    };
    pp_ref_sample_cubic(&source.ref);
    pp_lateral_target_t target = {0};
    pp_speed_profile(NULL, in.t0_us, in.v, &target.speed);
    pp_lcc_path_t path;

    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(source.mode == PP_LCC_MODE_NONE);
    PP_CHECK(!path.valid);
    PP_CHECK(!state->generator.accepted.solution.warm);
    PP_CHECK(!state->generator.trial.solution.warm);
    PP_CHECK(!state->continuity.previous.valid);

    source = (pp_source_t){.ref = {.valid = true, .width = 3.5, .view_end = 60.0},
                           .requested = true, .mode = PP_LCC_MODE_LANE};
    pp_ref_sample_cubic(&source.ref);
    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(path.valid && state->continuity.previous.valid);
    PP_CHECK(state->generator.accepted.solution.warm);
    PP_CHECK(state->generator.accepted.mode == PP_LCC_MODE_LANE);
    PP_CHECK(state->generator.accepted.stamp_us == in.t0_us);
    PP_CHECK(!state->generator.trial.solution.warm);
}

static void old_straight(pp_old_path_t *old, double y, double speed)
{
    *old = (pp_old_path_t){.valid = true, .shift_s = 0.025};
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        old->x[k] = speed * ((double)k * PP_GRID_STEP_S - old->shift_s);
        old->y[k] = y;
        old->v[k] = speed;
    }
}

static void test_coast_release(pp_lcc_path_state_t *state)
{
    const pp_core_state_t config = {.cal = &pp_calibration, .vehicle = VEHICLE};
    const pp_association_t association = {0};
    pp_function_requests_t requests = {0};
    pp_input_frame_t in = {
        .t0_us = 2000000U, .dt = 0.025, .v = 10.0, .forward = true, .reported_view_end = INFINITY
    };
    in.usable.function_requests = &requests;
    const pp_source_state_t source_state = {0};
    pp_old_path_t old;
    old_straight(&old, 0.02, in.v);
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        old.y[k] += old.x[k] * 0.02;
        old.yaw[k] = atan(0.02);
    }
    pp_source_t source = {
        .ref = {.valid = true, .coasting = true, .width = 3.5, .view_end = 29.0},
        .requested = true, .mode = PP_LCC_MODE_COAST
    };
    pp_ref_sample_cubic(&source.ref);
    const pp_lcc_cycle_t cycle = {
        .source_state = &source_state, .in = &in, .old = &old, .config = &config,
        .association = &association
    };
    const pp_road_estimate_t road = {0};
    for (size_t intervention = 0U; intervention < 3U; ++intervention) {
        pp_lateral_target_state_t target_state = {0};
        pp_lateral_target_t target;
        pp_lcc_path_t path;
        requests = (pp_function_requests_t){0};
        requests.driver_override = intervention == 0U;
        requests.requests[PP_FUNCTION_LKA].state = intervention == 1U
            ? PP_REQUEST_STATE_REQUEST : PP_REQUEST_STATE_OFF;
        requests.requests[PP_FUNCTION_ELK].state = intervention == 2U
            ? PP_REQUEST_STATE_REQUEST : PP_REQUEST_STATE_OFF;
        pp_lateral_target(&target_state, &in, &road, &source, false, &VEHICLE, &pp_calibration, &target);
        PP_CHECK(target.hold && target.force_start);
        pp_lcc_plan(state, &cycle, &source, &target, &path);
        PP_CHECK(path.valid && fabs((double)path.points[0].pose.y) <= 0.05);
        requests = (pp_function_requests_t){0};
        ++in.t0_us;
        pp_lateral_target(&target_state, &in, &road, &source, false, &VEHICLE, &pp_calibration, &target);
        PP_CHECK(!target.hold && target.force_start);
        pp_lcc_plan(state, &cycle, &source, &target, &path);
        PP_CHECK(path.valid && state->continuity.previous.valid);
        PP_CHECK(fabs((double)path.points[0].pose.y) <= 0.05);
        PP_CHECK(pp_stitch_within(&old, in.reported_view_end, path.points));
        PP_CHECK(!state->generator.accepted.solution.warm);
    }
    /* Không có vị trí đầu path nào thỏa đồng thời PP-SWR-040 và PP-SWR-100. */
    old_straight(&old, 0.3, in.v);
    pp_lateral_target_t target = {.force_start = true};
    pp_speed_profile(NULL, in.t0_us, in.v, &target.speed);
    pp_lcc_path_t path;
    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(!path.valid && !state->continuity.previous.valid);
}

static void test_reclip_and_limits(pp_lcc_path_state_t *state)
{
    pp_calibration_t cal = pp_calibration;
    const pp_core_state_t config = {.cal = &cal, .vehicle = VEHICLE};
    const pp_association_t association = {0};
    const pp_source_state_t source_state = {0};
    const pp_input_frame_t in = {
        .t0_us = 3000000U, .dt = 0.025, .v = 10.0, .reported_view_end = INFINITY
    };
    pp_old_path_t old;
    old_straight(&old, 0.0, in.v);
    const pp_lcc_cycle_t cycle = {
        .source_state = &source_state, .in = &in, .old = &old, .config = &config,
        .association = &association
    };
    pp_source_t source = {
        .ref = {.valid = true, .coasting = true, .width = 3.5, .view_end = 29.0},
        .requested = true, .mode = PP_LCC_MODE_COAST
    };
    pp_ref_sample_cubic(&source.ref);
    /* Path cũ gần trần ở một tốc độ thấp hơn. Ở tốc độ mới, blend cần clip lại. */
    const double curvature = 0.026285;
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        const double yaw = curvature * old.x[k];
        old.x[k] = sin(yaw) / curvature;
        old.y[k] = (1.0 - cos(yaw)) / curvature;
        old.yaw[k] = yaw;
        old.kappa[k] = curvature;
        old.v[k] = 9.9;
    }
    pp_lateral_target_t target = {.force_start = true};
    pp_speed_profile(NULL, in.t0_us, in.v, &target.speed);
    pp_lcc_path_t path;
    pp_limit_flag_reset(&state->continuity.limit);
    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(path.valid && state->continuity.limit.reached && state->continuity.limit.off_cycles == 0U);

    old.valid = false;
    source.mode = PP_LCC_MODE_LANE;
    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(path.valid);
    PP_CHECK_NEAR(state->generator.scratch.bounds.raw_hi_a[0], 2.5, 1e-12);
    cal.qp_ay_margin = 0.8F;
    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(path.valid);
    PP_CHECK_NEAR(state->generator.scratch.bounds.raw_hi_a[0], 2.0, 1e-6);
    pp_limit_flag_reset(&state->continuity.limit);
    cal.ay_margin_hwa = 0.2F;
    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(path.valid);
    PP_CHECK_NEAR(state->generator.scratch.bounds.raw_hi_a[0], 2.16, 1e-6);
}

static void test_low_speed_steering_rate(pp_lcc_path_state_t *state)
{
    pp_core_state_t config = {.cal = &pp_calibration, .vehicle = VEHICLE};
    config.vehicle.max_steering_wheel_rate = 1.2F;
    const pp_association_t association = {0};
    const pp_source_state_t source_state = {0};
    const pp_input_frame_t in = {.t0_us = 3500000U, .dt = 0.025, .v = 5.0};
    const pp_old_path_t old = {0};
    const pp_lcc_cycle_t cycle = {
        .source_state = &source_state, .in = &in, .old = &old, .config = &config,
        .association = &association
    };
    pp_source_t source = {
        .ref = {.valid = true, .width = 3.5, .view_end = 60.0},
        .requested = true, .mode = PP_LCC_MODE_LANE
    };
    pp_ref_sample_cubic(&source.ref);
    pp_lateral_target_t target = {.d_target = 0.5};
    pp_speed_profile(NULL, in.t0_us, in.v, &target.speed);
    pp_lcc_path_t path;
    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(path.valid);
    const double step = (double)config.vehicle.max_steering_wheel_rate
                        / (double)config.vehicle.steering_ratio * PP_GRID_STEP_S;
    double measured = 0.0;
    for (size_t k = 1U; k < PP_TRAJECTORY_POINTS; ++k) {
        const double delta = (double)path.points[k].front_wheel_angle_rad
                             - (double)path.points[k - 1U].front_wheel_angle_rad;
        measured = fmax(measured, fabs(delta));
    }
    PP_CHECK(measured <= step);
    PP_CHECK(measured >= 0.99 * step);
}

static void test_candidate_history(pp_qp_generator_t *generator)
{
    pp_calibration_t cal = pp_calibration;
    cal.qp_iters = 1U;
    const pp_core_state_t cfg = {.cal = &cal, .vehicle = VEHICLE};
    pp_association_t association = {0};
    pp_lead_target_t lead = {.id = 7U};
    pp_input_frame_t in = {.t0_us = 4025000U, .dt = 0.025, .v = 10.0};
    in.usable.lead_target = &lead;
    pp_old_path_t old;
    old_straight(&old, 0.0, in.v);
    pp_lcc_cycle_t cycle = {
        .in = &in, .old = &old, .config = &cfg, .association = &association, .previous_stamp_us = 4000000U
    };
    pp_source_t source = {.ref = {.valid = true, .width = 3.5, .view_end = 60.0}, .mode = PP_LCC_MODE_FOLLOW};
    pp_ref_sample_cubic(&source.ref);
    pp_lateral_target_t target = {.d_target = 0.02};
    pp_speed_profile(NULL, in.t0_us, in.v, &target.speed);
    /* a_y = 2.5 ngoài miền hằng của model, chỉ còn shift hoặc cold. */
    const pp_function_limits_t limits = pp_hwa_path_limits(&cal, true);
    const pp_qp_history_t history = {
        .valid = true, .mode = PP_LCC_MODE_FOLLOW, .lead_id = 7U, .stamp_us = cycle.previous_stamp_us,
        .solution = {.warm = true, .rho = 2.0, .x = {1.0, 0.5}, .y = {0.5}},
    };
    pp_lcc_path_t warm;
    pp_lcc_path_t cold;
    enum { REUSE, ZERO_AGE, NEGATIVE_AGE, NAN_AGE, LANE_CHANGE, AMBIGUOUS, NEW_LEAD, NEW_MODE, STALE_STAMP, CASES };
    const double ages[CASES] = {
        [REUSE] = 0.025, [ZERO_AGE] = 0.0, [NEGATIVE_AGE] = -0.025, [NAN_AGE] = NAN,
        [LANE_CHANGE] = 0.025, [AMBIGUOUS] = 0.025, [NEW_LEAD] = 0.025, [NEW_MODE] = 0.025, [STALE_STAMP] = 0.025
    };
    double unchanged_cost[PP_QP_VARS];
    for (size_t test = 0U; test < CASES; ++test) {
        old.shift_s = ages[test];
        association.lane_change = test == LANE_CHANGE ? PP_SIDE_LEFT : PP_SIDE_NONE;
        association.ambiguous = test == AMBIGUOUS;
        lead.id = test == NEW_LEAD ? 8U : 7U;
        source.mode = test == NEW_MODE ? PP_LCC_MODE_INFERRED : PP_LCC_MODE_FOLLOW;
        cycle.previous_stamp_us = test == STALE_STAMP ? history.stamp_us - 1U : history.stamp_us;
        generator->accepted = history;
        PP_CHECK(pp_qp_candidate(generator, &cycle, &source, &target, &limits, &warm) != PP_QP_NUMERIC_FAILURE);
        generator->accepted.solution.warm = false;
        PP_CHECK(pp_qp_candidate(generator, &cycle, &source, &target, &limits, &cold) != PP_QP_NUMERIC_FAILURE);
        const bool matches_cold = memcmp(warm.points, cold.points, sizeof(warm.points)) == 0;
        PP_CHECK(matches_cold == (test != REUSE));
        if (test == REUSE) {
            (void)memcpy(unchanged_cost, generator->scratch.bounds.q, sizeof(unchanged_cost));
        } else if (test == AMBIGUOUS) {
            PP_CHECK(memcmp(unchanged_cost, generator->scratch.bounds.q, sizeof(unchanged_cost)) == 0);
        }
    }
}

static void test_float_output_overflow(pp_lcc_path_state_t *state)
{
    const pp_core_state_t config = {.cal = &pp_calibration, .vehicle = VEHICLE};
    const pp_association_t association = {0};
    const pp_source_state_t source_state = {0};
    const pp_input_frame_t in = {.t0_us = 5000000U, .dt = 0.025, .v = 10.0, .v_y = (double)FLT_MAX};
    const pp_old_path_t old = {0};
    const pp_lcc_cycle_t cycle = {
        .source_state = &source_state, .in = &in, .old = &old, .config = &config,
        .association = &association
    };
    pp_source_t source = {
        .ref = {.valid = true, .width = 3.5, .view_end = 60.0},
        .requested = true, .mode = PP_LCC_MODE_LANE
    };
    pp_ref_sample_cubic(&source.ref);
    pp_lateral_target_t target = {.force_start = true};
    pp_speed_profile(NULL, in.t0_us, in.v, &target.speed);
    pp_lcc_path_t path;
    const pp_lateral_path_t lateral = {.d_dot = {2.0 * (double)FLT_MAX}};
    PP_CHECK(!pp_output_points(&source.ref, &lateral, &target.speed, (double)VEHICLE.wheelbase, path.points, NULL));
    state->generator.accepted.solution.warm = state->generator.accepted.valid = true;
    pp_lcc_plan(state, &cycle, &source, &target, &path);
    PP_CHECK(!path.valid && !state->continuity.previous.valid);
    PP_CHECK(!state->generator.accepted.solution.warm && !state->generator.accepted.valid);
    PP_CHECK(!state->generator.trial.solution.warm && !state->generator.trial.valid);
}

int main(void)
{
    pp_lcc_path_state_t *state = calloc(1U, sizeof(*state));
    PP_CHECK(state != NULL);
    if (state != NULL) {
        test_solver_status(&state->generator.scratch);
        test_solver_problem(&state->generator.scratch);
        test_ay_bounds(&state->generator.scratch);
        test_seed_selection(&state->generator.scratch);
        test_iteration_calibration();
        test_inference_domain();
        test_shift();
        test_follow_candidate_rejected(state);
        test_coast_release(state);
        test_reclip_and_limits(state);
        test_low_speed_steering_rate(state);
        test_candidate_history(&state->generator);
        test_float_output_overflow(state);
    }
    free(state);
    return PP_TEST_RESULT();
}
