#include "source_mode.h"

#include <math.h>
#include <string.h>

static void coast_reference(const pp_old_path_t *old, double width, double max_view_end,
                            pp_reference_line_t *out)
{
    if (!old->valid || width <= 0.0) {
        return;
    }
    pp_path_sample_t first;
    (void)pp_stitch_sample_old(old, 0.0, &first);
    const double end = old->x[PP_TRAJECTORY_POINTS - 1U];
    out->valid = true;
    out->coasting = true;
    out->width = width;
    out->view_start = first.x;
    out->view_end = fmax(first.x, end);
    pp_cubic_fit_t fit;
    pp_cubic_fit_begin(&fit, first.x, end);
    pp_cubic_fit_add(&fit, first.x, first.y);
    for (size_t i = 1U; i < PP_TRAJECTORY_POINTS; ++i) {
        pp_cubic_fit_add(&fit, old->x[i], old->y[i]);
    }
    if (!pp_cubic_fit_solve(&fit, &out->centre)) {
        out->centre.c[1] = tan(first.yaw);
        out->centre.c[0] = first.y - first.x * out->centre.c[1];
    }
    pp_ref_sample_cubic(out);
    if (max_view_end >= 0.0) {
        out->view_end = fmin(out->view_end, max_view_end);
    }
}

static pp_follow_input_t follow_input(const pp_input_frame_t *in, const pp_association_t *a,
                                      const pp_road_estimate_t *road, double ds)
{
    const bool live = road->ref.valid && !road->ref.inferred && !road->predicted && !a->ambiguous;
    return (pp_follow_input_t){
        .t0_us = in->t0_us, .lane_trusted = live,
        .own_lines_trusted = live && a->line[PP_LINE_L1].role == PP_ROLE_EGO_LEFT
                            && a->line[PP_LINE_R1].role == PP_ROLE_EGO_RIGHT,
        .lane_ref = &road->ref, .moved = in->moved, .since_last = in->since_last,
        .ds = ds, .v = in->v, .v_y = in->v_y, .lead = in->usable.lead_target,
        .lead_moved = in->lead_moved, .lead_motion = in->lead_motion,
        .plan = in->usable.longitudinal_plan, .steering = in->usable.steering
    };
}

static bool live_reference(pp_source_state_t *state, const pp_input_frame_t *in,
                           const pp_association_t *a, const pp_road_estimate_t *road,
                           const pp_calibration_t *cal, pp_source_t *out)
{
    const bool short_split = a->ambiguous && a->split_x < (double)cal->ambiguous_view_min;
    state->ambiguous_s = short_split ? state->ambiguous_s + in->dt : 0.0;
    if (!road->ref.valid || road->predicted || (short_split && state->ambiguous_s >= (double)cal->T_amb)) {
        return false;
    }
    out->mode = road->ref.inferred ? PP_LCC_MODE_INFERRED : PP_LCC_MODE_LANE;
    out->ref = road->ref;
    if (a->ambiguous) {
        out->ref.view_end = fmin(out->ref.view_end, a->split_x);
    }
    state->last_width = out->ref.width;
    state->last_view_end = fmin(out->ref.view_end, in->reported_view_end);
    state->coast_s = 0.0;
    state->lost_s = 0.0;
    return true;
}

static void degraded_reference(pp_source_state_t *state, const pp_input_frame_t *in,
                               const pp_association_t *a, const pp_road_estimate_t *road,
                               const pp_old_path_t *old, const pp_follow_input_t *fin, const pp_calibration_t *cal,
                               const pp_vehicle_config_t *vehicle, pp_source_t *out)
{
    /* COAST có thể bắt đầu khi còn vạch đang chờ xác nhận. Khi vạch cuối biến mất,
     * PP-SWR-124 lấy mốc mất vạch. Mục 10.7 vẫn áp thời hạn từ lúc mơ hồ. */
    state->coast_s += in->dt;
    state->lost_s = a->measured_boundary ? 0.0 : state->lost_s + in->dt;
    state->last_view_end = fmax(0.0, state->last_view_end - out->travel_m);
    const double elapsed = a->ambiguous || state->lost_s == 0.0 ? state->coast_s : state->lost_s;
    if (elapsed <= (double)cal->T_coast + 1.0e-9) {
        coast_reference(old, state->last_width, state->last_view_end, &out->coast);
    }
    if (out->requested && !a->ambiguous && !a->measured_boundary && !road->has_associated_lane
        && pp_follow_candidate(&state->follow, fin, cal, vehicle, &out->ref)) {
        out->mode = PP_LCC_MODE_FOLLOW;
        state->last_width = out->ref.width;
    } else {
        pp_source_fallback(out);
    }
}

void pp_source_choose(pp_source_state_t *state, const pp_input_frame_t *in,
                      const pp_association_t *a, const pp_road_estimate_t *road,
                      const pp_old_path_t *old, const pp_calibration_t *cal,
                      const pp_vehicle_config_t *vehicle, pp_source_t *out)
{
    (void)memset(out, 0, sizeof(*out));
    if (!in->forward) {
        (void)memset(state, 0, sizeof(*state));
        return;
    }
    const pp_function_requests_t *req = in->usable.function_requests;
    out->requested = req != NULL && req->requests[PP_FUNCTION_LCC].state == PP_REQUEST_STATE_REQUEST;
    out->travel_m = in->moved ? fmax(0.0, in->since_last.dx) : in->v * in->dt;
    const pp_follow_input_t fin = follow_input(in, a, road, out->travel_m);
    pp_follow_observe(&state->follow, &fin, cal);
    if (!live_reference(state, in, a, road, cal, out)) {
        degraded_reference(state, in, a, road, old, &fin, cal, vehicle, out);
    }
    /* Bề rộng làn do Liên kết vạch cấp, kể cả khi khâu chọn nguồn dùng path cũ. */
    out->lane_too_narrow = out->mode != PP_LCC_MODE_FOLLOW && a->width_observed
        && a->near_width < (double)vehicle->vehicle_width + 2.0 * (double)cal->free_space_min;
    out->ref.valid = out->ref.valid && in->chassis_valid && !in->usable.requests_timed_out;
}

bool pp_source_accept_follow(const pp_source_state_t *state, const pp_source_t *source,
                             const pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                             const pp_calibration_t *cal, const pp_vehicle_config_t *vehicle)
{
    return source->mode != PP_LCC_MODE_FOLLOW || pp_follow_path_within(&state->follow, points, cal, vehicle);
}

void pp_source_fallback(pp_source_t *source)
{
    source->ref = source->coast;
    source->mode = source->coast.valid ? PP_LCC_MODE_COAST : PP_LCC_MODE_NONE;
}

float pp_source_commit(pp_source_state_t *state, const pp_source_t *source, bool valid,
                       const pp_lead_target_t *lead)
{
    const bool follow = valid && source->mode == PP_LCC_MODE_FOLLOW;
    pp_follow_commit(&state->follow, follow, lead, source->travel_m);
    state->mode = valid ? source->mode : PP_LCC_MODE_NONE;
    if (follow) {
        state->coast_s = 0.0;
        state->lost_s = 0.0;
    }
    return follow ? (float)state->follow.distance_m : 0.0F;
}
