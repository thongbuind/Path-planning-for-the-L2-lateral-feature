#include "lane_history.h"

#include <math.h>
#include <string.h>

static bool has_complete_view(const pp_lane_model_t *lane, const pp_calibration_t *cal)
{
    for (size_t i = 0; i < PP_LANE_LINES; ++i) {
        const pp_lane_line_t *line = &lane->lines[i];
        if (line->status != PP_LINE_STATUS_MEASURED || !(line->confidence >= cal->conf_ego)
            || !isfinite(line->c0) || !isfinite(line->c1) || !isfinite(line->c2)
            || !isfinite(line->c3) || !(line->view_range_end > line->view_range_start)) {
            return false;
        }
    }
    return lane->lane_change == PP_SIDE_NONE;
}

static bool observe_jump(pp_lane_history_t *history, const pp_lane_model_t *current,
                         const pp_motion_t *motion, const pp_calibration_t *cal)
{
    double low[3] = {INFINITY, INFINITY, INFINITY};
    double high[3] = {-INFINITY, -INFINITY, -INFINITY};
    double threshold[3] = {cal->k_jump * cal->sigma_mem0,
                           cal->k_jump * cal->sigma_kappa_min * 0.5, 0.0};
    double shape_error = 0.0;
    double lower_order_error = 0.0;
    double shortest = INFINITY;
    for (size_t i = 0; i < PP_LANE_LINES; ++i) {
        const pp_lane_line_t *old = &history->previous.lines[i];
        const pp_lane_line_t *line = &current->lines[i];
        const pp_cubic_t source = {{old->c0, old->c1, old->c2, old->c3}};
        pp_cubic_t moved;
        double start, end;
        if (old->type != line->type || !pp_cubic_move(&source, old->view_range_start,
                old->view_range_end, motion, &moved, &start, &end)) {
            return false;
        }
        const double length = fmin(end, line->view_range_end) - fmax(start, line->view_range_start);
        if (length < 0.8 * fmax(old->view_range_end - old->view_range_start,
                                line->view_range_end - line->view_range_start)) {
            return false;
        }
        const double x = 0.5 * length;
        shortest = fmin(shortest, x);
        shape_error = fmax(shape_error, fabs(line->c1 - moved.c[1]) * x
                                       + fabs(line->c3 - moved.c[3]) * x * x * x);
        const double delta[3] = {line->c0 - moved.c[0], line->c2 - moved.c[2], line->c3 - moved.c[3]};
        lower_order_error = fmax(lower_order_error, fabs(delta[0]) + fabs(line->c1 - moved.c[1]) * x
                                                    + fabs(delta[1]) * x * x);
        for (size_t j = 0; j < 3; ++j) {
            low[j] = fmin(low[j], delta[j]);
            high[j] = fmax(high[j], delta[j]);
            const size_t k = j == 0U ? 0U : j + 1U;
            threshold[j] = fmax(threshold[j], cal->k_jump * sqrt(line->variance[k] + old->variance[k]));
        }
    }
    /* A cubic displacement changes curvature by 6*c3*x. Compare its
     * observable displacement against the lower-order residuals over the overlap. */
    threshold[2] = fmax(threshold[2], cal->k_jump * cal->sigma_kappa_min / (6.0 * shortest));
    const double gain[3] = {1.0, shortest * shortest, shortest * shortest * shortest};
    double *bias[3] = {&history->offset, &history->quadratic, &history->cubic};
    for (size_t j = 0; j < 3; ++j) {
        const double jump = 0.5 * (low[j] + high[j]);
        const double other_terms = j == 2U ? lower_order_error : shape_error;
        if (low[j] * high[j] > 0.0 && high[j] - low[j] < threshold[j]
            && fabs(jump) > threshold[j] && fabs(jump) * gain[j] > other_terms + threshold[0]) {
            *bias[j] += jump;
            if (fabs(*bias[j]) < threshold[j] || fabs(*bias[j]) * gain[j] > PP_LANE_WIDTH_MIN_M / 2.0) {
                *bias[j] = 0.0;
            }
        }
    }
    return true;
}

void pp_lane_history_correct(pp_lane_history_t *history, pp_lane_model_t *current,
                             pp_ego_motion_fn ego_motion, void *context,
                             const pp_calibration_t *cal)
{
    if (!has_complete_view(current, cal)) {
        (void)memset(history, 0, sizeof(*history));
        return;
    }
    const uint64_t stamp = current->header.stamp_us;
    const uint64_t prev = history->previous.header.stamp_us;
    if (!history->valid || stamp != prev) {
        pp_motion_t motion;
        const bool comparable = history->valid && stamp > prev && stamp - prev <= PP_LANE_MODEL_TIMEOUT_US
            && pp_core_motion_to_t0(prev, stamp, ego_motion, context, &motion)
            && observe_jump(history, current, &motion, cal);
        if (!comparable) {
            history->offset = 0.0;
            history->quadratic = 0.0;
            history->cubic = 0.0;
        }
        history->previous = *current;
        history->valid = true;
    }
    for (size_t i = 0; i < PP_LANE_LINES; ++i) {
        current->lines[i].c0 -= (float)history->offset;
        current->lines[i].c2 -= (float)history->quadratic;
        current->lines[i].c3 -= (float)history->cubic;
    }
}

/* Compare headings at the same road stations across a camera interval. A
 * constant angular discrepancy across the overlap is observable as yaw drift.
 * Curvature errors from fitting a changing bend vary by station instead. */
void pp_lane_correct_stitch_heading(pp_lane_yaw_t *state, pp_frame_t *f, uint64_t now_us, uint64_t capture_us,
                                const pp_calibration_t *cal)
{
    const pp_reference_line_t *ref = &f->camera_ref;
    const pp_boundary_t *left = &f->lane.boundary[PP_LINE_L1];
    const pp_boundary_t *right = &f->lane.boundary[PP_LINE_R1];
    if (!f->lane_ok || !f->moved || !ref->valid || ref->inferred || ref->coasting
        || !left->present || !right->present || left->status != PP_LINE_STATUS_MEASURED
        || right->status != PP_LINE_STATUS_MEASURED
        || left->confidence < cal->conf_ego || right->confidence < cal->conf_ego
        || ref->line_rejected[0] || ref->line_rejected[1] || f->lane.lane_change != PP_SIDE_NONE) {
        (void)memset(state, 0, sizeof(*state));
        return;
    }
    if (state->valid) {
        const double c = cos(state->motion.dyaw);
        const double s = sin(state->motion.dyaw);
        state->motion.dx += c * f->since_last.dx - s * f->since_last.dy;
        state->motion.dy += s * f->since_last.dx + c * f->since_last.dy;
        state->motion.dyaw += f->since_last.dyaw;
    }
    const double elapsed = state->valid && now_us > state->stamp_us
                           ? (double)(now_us - state->stamp_us) / PP_US_PER_S : 0.0;
    if (state->valid && capture_us != state->capture_us && elapsed >= 0.5) {
        const double c = cos(state->motion.dyaw);
        const double s = sin(state->motion.dyaw);
        const double end = fmin(ref->view_end, state->view_end - state->motion.dx);
        const double start = fmax(0.0, fmax(ref->view_start, state->view_start - state->motion.dx));
        const double overlap = end - start;
        double lower = INFINITY;
        double upper = -INFINITY;
        for (unsigned i = 1U; i <= 3U; ++i) {
            const double x = start + overlap * (0.25 * i);
            const double old_x = state->motion.dx + c * x - s * pp_cubic_value(&ref->centre, x);
            const double expected = atan(pp_cubic_slope(&state->anchor, old_x)) - state->motion.dyaw;
            const double difference = atan(pp_cubic_slope(&ref->centre, x)) - expected;
            const double residual = atan2(sin(difference), cos(difference));
            lower = fmin(lower, residual);
            upper = fmax(upper, residual);
        }
        const double noise = (double)cal->sigma_r * elapsed;
        if (overlap > 0.0 && upper - lower < 2.0 * noise) {
            const double measured = (0.5 * (lower + upper)) / elapsed;
            const double alpha = elapsed / ((double)cal->tau_mem + elapsed);
            state->rate += alpha * (measured - state->rate);
        }
        state->valid = false;
    }
    if (!state->valid) {
        state->stamp_us = now_us;
        state->capture_us = capture_us;
        state->anchor = ref->centre;
        state->view_start = ref->view_start;
        state->view_end = ref->view_end;
        state->motion = (pp_motion_t){0};
        state->valid = true;
    }
    if (f->old.valid && fabs(state->rate) > (double)cal->sigma_r) {
        const double correction = state->rate * f->old.shift_s;
        const double c = cos(correction);
        const double s = sin(correction);
        for (unsigned k = 0; k < PP_TRAJECTORY_POINTS; ++k) {
            const double x = f->old.x[k], y = f->old.y[k];
            f->old.x[k] = c * x - s * y;
            f->old.y[k] = s * x + c * y;
            f->old.yaw[k] += correction;
        }
    }
}

bool pp_measured_lane_narrow(pp_width_history_t *history, const pp_lane_model_t *lane,
                             uint64_t now_us, double min_width, double lookahead_s,
                             const pp_calibration_t *cal)
{
    if (lane == NULL || lane->lane_change != PP_SIDE_NONE
        || lane->lane_width_source != PP_LANE_WIDTH_SOURCE_MEASURED
        || !isfinite(lane->lane_width) || lane->lane_width < 0.0F
        || (lane->lane_width == 0.0F && (!history->valid || history->width >= min_width))
        || lane->lane_width > PP_LANE_WIDTH_MAX_M || lane->header.stamp_us > now_us) {
        history->valid = false;
        return false;
    }
    const double width = lane->lane_width;
    const uint64_t stamp = lane->header.stamp_us;
    if (!history->valid || stamp != history->stamp_us) {
        const double previous_rate = history->rate;
        history->rate = 0.0;
        history->projected_rate = 0.0;
        if (history->valid && stamp > history->stamp_us
            && stamp - history->stamp_us >= PP_PLANNER_PERIOD_US
            && stamp - history->stamp_us <= PP_LANE_MODEL_MAX_AGE_US) {
            const double interval = (double)(stamp - history->stamp_us) / PP_US_PER_S;
            history->rate = (width - history->width) / interval;
            /* Xác nhận hai lần giảm bằng ngưỡng nhảy vạch của T2. Không ngoại suy
             * một lần đổi vạch đột ngột thành tốc độ thu hẹp của làn. */
            const double expected = history->width + previous_rate * interval;
            const double jump = (double)cal->k_jump * (double)cal->sigma_mem0;
            if (previous_rate < 0.0 && history->rate < 0.0 && fabs(width - expected) <= jump) {
                /* Dùng tốc độ thu hẹp chậm hơn đã xác nhận ở cả hai khung để một khung nhiễu không bị ngoại suy. */
                history->projected_rate = fmax(previous_rate, history->rate);
            }
        }
        history->stamp_us = stamp;
        history->width = width;
        history->valid = true;
    }
    const double age = (double)(now_us - stamp + PP_PLANNER_PERIOD_US) / PP_US_PER_S + lookahead_s;
    return width + history->projected_rate * age < min_width;
}
