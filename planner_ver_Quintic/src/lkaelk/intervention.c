#include "intervention.h"

#include <math.h>
#include <string.h>

#define PP_ELK_LATE_M (0.3)

static double intervention_vy_at_t0(pp_lateral_velocity_history_t *history,
                                const pp_vehicle_state_estimate_t *state, uint64_t t0_us)
{
    if (state == NULL) {
        history->valid = false;
        return 0.0;
    }
    const uint64_t stamp_us = state->header.stamp_us;
    const double value = state->lateral_velocity;
    if (stamp_us > t0_us) {
        return value;
    }
    if (!history->valid || (stamp_us < history->stamp_us)) {
        *history = (pp_lateral_velocity_history_t){true, stamp_us, value, 0.0};
    } else if (stamp_us > history->stamp_us) {
        const uint64_t elapsed = stamp_us - history->stamp_us;
        history->rate = (elapsed <= PP_VEHICLE_STATE_TIMEOUT_US)
                        ? (value - history->value) * PP_US_PER_S / (double)elapsed : 0.0;
        history->stamp_us = stamp_us;
        history->value = value;
    } else {
    }
    return history->value + history->rate * (double)(t0_us - stamp_us) / PP_US_PER_S;
}

static double normal_scale(const pp_cubic_t *p, double x)
{
    return 1.0 / hypot(1.0, pp_cubic_slope(p, x));
}

static bool remembered_edge(const pp_boundary_t *before, const pp_boundary_t *now,
                            const pp_motion_t *motion, double front, double k_sigma)
{
    pp_cubic_t moved;
    double lo = 0.0;
    double hi = 0.0;
    if (!before->present || (motion == NULL)
        || !pp_cubic_move(&before->poly, before->view_start, before->view_end, motion, &moved, &lo, &hi)
        || (front < lo) || (front > hi)) {
        return false;
    }
    const double a = pp_cubic_value(&moved, front);
    const double b = pp_cubic_value(&now->poly, front);
    const double variance = before->variance[0] + now->variance[0]
                            + (front * front * (before->variance[1] + now->variance[1]));
    return fabs(a - b) <= (k_sigma * sqrt(fmax(0.0, variance))) + 1.0e-6;
}

static bool intervention_settled(const pp_reference_line_t *ref, const pp_lateral_state_t *ego,
                             const pp_old_path_t *old, double v, double v_y, double yaw_rate,
                             const pp_vehicle_config_t *vehicle, const pp_calibration_t *cal)
{
    if (!ref->valid || ref->coasting || !old->valid) {
        return false;
    }
    pp_ref_point_t front;
    double d_front = 0.0;
    const double x = (double)vehicle->wheelbase;
    pp_ref_project(ref, x, 0.0, &front, &d_front);
    const double v_lat = ((v_y + yaw_rate * x) * cos(front.theta)) - (v * sin(front.theta));
    pp_path_sample_t applied;
    (void)pp_stitch_sample_old(old, 0.0, &applied);
    pp_ref_point_t ref_at_path;
    double d_path;
    pp_ref_project(ref, applied.x, applied.y, &ref_at_path, &d_path);
    const double ay_add = applied.v * applied.v * (applied.kappa - ref_at_path.kappa);
    /* Hướng chuyển động của cầu sau so với làn. Trong cua thân xe lệch đúng bằng góc trượt (PP-PR-093). */
    const double course = ego->heading + atan2(v_y, v);
    return fabs(d_front) <= 0.5 * (ref->width - (double)vehicle->vehicle_width)
           && fabs(ego->d) <= (double)cal->d_end
           && fabs(v_lat) <= (double)cal->v_lat_end && fabs(course) <= (double)cal->heading_end
           && fabs(ay_add) <= (double)cal->ay_add_end;
}

static void edge_pair(pp_reference_line_t *ref, const pp_boundary_t *edge,
                       const pp_boundary_t *other, double front, double sign)
{
    for (size_t k = 0U; k < PP_CUBIC_TERMS; ++k) {
        ref->centre.c[k] = 0.5 * (edge->poly.c[k] + other->poly.c[k]);
    }
    const double gap = pp_cubic_value(&edge->poly, front) - pp_cubic_value(&other->poly, front);
    ref->width = sign * gap * normal_scale(&ref->centre, front);
    ref->view_start = fmax(edge->view_start, other->view_start);
    ref->view_end = fmin(edge->view_end, other->view_end);
}

static const pp_associated_line_t *opposite_edge_boundary(const pp_association_t *a,
                                                          size_t side, double front)
{
    const size_t opposite = 1U - side;
    const size_t opposite_outer = side == 0U ? PP_LINE_R2 : PP_LINE_L2;
    const pp_associated_line_t *marking = &a->line[PP_LINE_L1 + opposite];
    if (!pp_associated_at(marking, front) && !pp_associated_at(&a->line[opposite_outer], front)) {
        return &a->line[PP_EDGE_LEFT + opposite];
    }
    return marking;
}

static void edge_reference(pp_edge_memory_t *mem, size_t side, const pp_association_t *a,
                            const pp_input_frame_t *in, const pp_vehicle_config_t *vehicle,
                            const pp_calibration_t *cal, pp_reference_line_t *ref)
{
    const pp_associated_line_t *edge = &a->line[PP_EDGE_LEFT + side];
    const size_t outer = side == 0U ? PP_LINE_L2 : PP_LINE_R2;
    const double front = vehicle->wheelbase;
    if (!pp_associated_at(edge, front) || pp_associated_at(&a->line[outer], front)) {
        return;
    }
    const pp_associated_line_t *other = opposite_edge_boundary(a, side, front);
    const double sign = side == 0U ? 1.0 : -1.0;
    const pp_boundary_t *b = &edge->geometry;
    if (pp_associated_at(other, front)) {
        edge_pair(ref, b, &other->geometry, front, sign);
    } else if (remembered_edge(&mem->edge[side], b, in->moved ? &in->since_last : NULL,
                                front, cal->k_jump)) {
        ref->width = mem->width[side];
        ref->centre = b->poly;
        ref->centre.c[0] -= sign * ref->width / (2.0 * normal_scale(&b->poly, front));
        ref->view_start = b->view_start;
        ref->view_end = b->view_end;
    }
    ref->valid = ref->width >= vehicle->vehicle_width && ref->width <= PP_LANE_WIDTH_MAX_M;
    if (ref->valid) {
        mem->edge[side] = *b;
        mem->width[side] = ref->width;
        pp_ref_sample_cubic(ref);
    } else {
        mem->edge[side].present = false;
    }
}

typedef struct {
    pp_side_t side;
    bool edge;
    bool active;
    const pp_reference_line_t *ref;
    const pp_reference_line_t *corridor;
} pp_intervention_option_t;

static pp_intervention_option_t option_for(const pp_intervention_request_t *prior,
                                          const pp_function_request_t *request, bool elk,
                                          const pp_reference_line_t *road,
                                          const pp_reference_line_t edges[PP_ROAD_EDGES])
{
    pp_intervention_option_t result = {0};
    result.active = prior->phase == PP_INTERVENTION_PHASE_ACTIVE;
    result.side = prior->requested ? prior->side : request->side;
    const pp_elk_reason_t reason = prior->requested ? prior->reason : request->elk_reason;
    result.edge = elk && reason == PP_ELK_REASON_ROAD_EDGE;
    result.ref = result.edge ? &edges[result.side == PP_SIDE_LEFT ? 0U : 1U] : road;
    return result;
}

static bool past_marking(const pp_association_t *a, pp_side_t side,
                          const pp_vehicle_config_t *vehicle)
{
    if (side != PP_SIDE_LEFT && side != PP_SIDE_RIGHT) {
        return false;
    }
    const bool left = side == PP_SIDE_LEFT;
    const pp_associated_line_t *line = &a->line[left ? PP_LINE_L1 : PP_LINE_R1];
    const double x = vehicle->wheelbase;
    if (!pp_associated_at(line, x)) {
        return false;
    }
    const double sign = left ? 1.0 : -1.0;
    const pp_cubic_t *poly = &line->geometry.poly;
    const double dlc = sign * pp_cubic_value(poly, x) * normal_scale(poly, x)
                       - 0.5 * (double)vehicle->vehicle_width;
    return dlc < -PP_ELK_LATE_M;
}

static bool can_start(const pp_intervention_option_t *option, const pp_association_t *a,
                       const pp_input_frame_t *in, const pp_vehicle_config_t *vehicle)
{
    const bool left = option->side == PP_SIDE_LEFT;
    if ((!left && option->side != PP_SIDE_RIGHT) || a->ambiguous
        || in->usable.vehicle_state == NULL || !option->ref->valid
        || option->ref->inferred || option->ref->width < vehicle->vehicle_width) {
        return false;
    }
    const size_t index = (option->edge ? PP_EDGE_LEFT : PP_LINE_L1) + (left ? 0U : 1U);
    return pp_associated_at(&a->line[index], vehicle->wheelbase);
}

static bool near_ambiguity(const pp_association_t *a, const pp_calibration_t *cal)
{
    return a->ambiguous && (a->split_x < (double)cal->ambiguous_view_min);
}

static bool hold_reference(const pp_intervention_option_t *option, const pp_association_t *a,
                           bool predicted, double front, const pp_calibration_t *cal)
{
    return predicted || option->ref->inferred || near_ambiguity(a, cal)
        || (a->event != PP_LANE_EVENT_NONE && option->side == a->event_side && a->split_x <= front);
}

static void update_option(pp_intervention_state_t *state, pp_intervention_option_t *option,
                           const pp_input_frame_t *in, const pp_association_t *a, bool predicted,
                           const pp_vehicle_config_t *vehicle, const pp_calibration_t *cal)
{
    if (!option->active) {
        return;
    }
    const pp_reference_line_t unavailable = {0};
    const double front = (double)vehicle->wheelbase;
    const bool hold = hold_reference(option, a, predicted, front, cal);
    const size_t side = option->side == PP_SIDE_LEFT ? 0U : 1U;
    const bool opposite_observed = option->edge && pp_associated_at(opposite_edge_boundary(a, side, front), front);
    option->corridor = pp_corridor_update(&state->corridor, hold ? &unavailable : option->ref,
        in->moved ? &in->since_last : NULL, option->side, front, opposite_observed, cal, in->dt);
}

static bool can_finish(const pp_intervention_option_t *option, const pp_input_frame_t *in,
                        const pp_old_path_t *old, const pp_vehicle_config_t *vehicle,
                        const pp_calibration_t *cal, double end_v_y, double bias, bool pending)
{
    if (option->corridor == NULL || pending || in->usable.vehicle_state == NULL) {
        return false;
    }
    pp_input_frame_t at_end = *in;
    at_end.v_y = end_v_y;
    pp_path_start_t ego;
    pp_start_path(option->corridor, &at_end, old, bias, true, cal, &ego);
    return intervention_settled(option->corridor, &ego.measured, old, in->v, end_v_y,
                                in->yaw_rate - bias, vehicle, cal);
}

static bool can_continue(const pp_intervention_option_t *option, bool coast)
{
    return option->active && option->corridor != NULL && option->corridor->valid
        && (option->ref->valid || coast);
}

static void check_options(pp_intervention_state_t *state, const pp_input_frame_t *in,
                          const pp_association_t *a, const pp_road_estimate_t *road,
                          const pp_reference_line_t edges[PP_ROAD_EDGES], const pp_old_path_t *old,
                          const pp_vehicle_config_t *vehicle, const pp_calibration_t *cal,
                          pp_intervention_option_t options[PP_INTERVENTIONS], bool coast,
                          pp_selection_input_t *sel)
{
    const double end_v_y = intervention_vy_at_t0(&state->end_velocity, in->usable.vehicle_state,
                                                  in->t0_us);
    const pp_function_requests_t *req = sel->requests;
    for (size_t i = 0U; req != NULL && i < PP_INTERVENTIONS; ++i) {
        const bool elk = i == PP_FUNCTION_ELK - 1U;
        pp_intervention_option_t *option = &options[i];
        *option = option_for(&state->selection.intervention[i], &req->requests[i + 1U],
                             elk, &road->ref, edges);
        update_option(state, option, in, a, !option->edge && road->predicted, vehicle, cal);
        const bool observed = option->edge || !road->predicted;
        sel->can_start[i] = observed && can_start(option, a, in, vehicle);
        sel->can_continue[i] = can_continue(option, coast);
        sel->can_finish[i] = sel->can_continue[i] && !near_ambiguity(a, cal) && observed
            && can_finish(option, in, old, vehicle, cal, end_v_y, road->bias, state->corridor.pending);
        if (elk) {
            sel->elk_too_late = past_marking(a, option->side, vehicle);
        }
    }
}

static void collect_edge_references(pp_edge_memory_t *mem, const pp_association_t *a,
                                    const pp_input_frame_t *in, const pp_vehicle_config_t *vehicle,
                                    const pp_calibration_t *cal,
                                    pp_reference_line_t edges[PP_ROAD_EDGES])
{
    if (a->lane_change != PP_SIDE_NONE) {
        *mem = (pp_edge_memory_t){0};
    }
    for (size_t i = 0U; i < PP_ROAD_EDGES; ++i) {
        edge_reference(mem, i, a, in, vehicle, cal, &edges[i]);
    }
}

static bool live_intervention_reference(const pp_road_estimate_t *road,
                                        const pp_reference_line_t edges[PP_ROAD_EDGES])
{
    return (road->ref.valid && !road->ref.inferred && !road->predicted)
        || edges[0].valid || edges[1].valid;
}

static void choose_available(pp_intervention_state_t *state, const pp_input_frame_t *in,
                              const pp_association_t *a, const pp_road_estimate_t *road,
                              const pp_old_path_t *old, const pp_vehicle_config_t *vehicle,
                              const pp_calibration_t *cal, pp_intervention_target_t *out)
{
    pp_reference_line_t edges[PP_ROAD_EDGES] = {0};
    pp_intervention_option_t options[PP_INTERVENTIONS];
    const pp_function_requests_t *req = in->usable.function_requests;
    collect_edge_references(&state->edges, a, in, vehicle, cal, edges);
    const bool live = live_intervention_reference(road, edges);
    state->blind_s = live ? 0.0 : state->blind_s + in->dt;
    const bool coast = state->corridor.valid && old->valid && state->blind_s <= (double)cal->T_coast + 1.0e-9;
    pp_selection_input_t sel = {
        .requests = req, .t0_us = in->t0_us, .requests_rx_us = in->usable.requests_rx_us,
        .hold_s = (double)cal->T_end_hold + (double)cal->T_end_margin,
        .path_available = live || coast
    };
    check_options(state, in, a, road, edges, old, vehicle, cal, options, coast, &sel);
    pp_select(&state->selection, &sel, &out->selection);
    out->path_available = sel.path_available;
    if (out->selection.active_function == PP_INTERVENTION_FUNCTION_NONE) {
        pp_corridor_reset(&state->corridor);
        return;
    }
    const size_t index = (size_t)(out->selection.active_function - PP_INTERVENTION_FUNCTION_LKA);
    const pp_intervention_option_t *selected = &options[index];
    out->request = state->selection.intervention[index];
    out->tlc = (double)req->requests[index + 1U].tlc;
    out->ref = out->selection.starting
        ? pp_corridor_begin(&state->corridor, selected->ref)
        : selected->corridor;
}

void pp_choose_intervention(pp_intervention_state_t *state, const pp_input_frame_t *in,
                             const pp_association_t *a, const pp_road_estimate_t *road,
                             const pp_old_path_t *old, const pp_vehicle_config_t *vehicle,
                             const pp_calibration_t *cal, pp_intervention_target_t *out)
{
    *out = (pp_intervention_target_t){0};
    if (!in->forward) {
        state->edges = (pp_edge_memory_t){0};
        state->end_velocity.valid = false;
    }
    if (!in->chassis_valid || in->usable.requests_timed_out) {
        const pp_selection_input_t sel = {.requests = in->usable.function_requests, .t0_us = in->t0_us};
        pp_select(&state->selection, &sel, &out->selection);
        pp_corridor_reset(&state->corridor);
        return;
    }
    choose_available(state, in, a, road, old, vehicle, cal, out);
}

void pp_intervention_failed(pp_intervention_state_t *state, pp_intervention_target_t *target)
{
    pp_selection_invalidate(&state->selection, &target->selection);
    pp_corridor_reset(&state->corridor);
    target->path_available = false;
}
