#include "association.h"

#include <math.h>
#include <string.h>

#include "ref_geometry.h"

enum { SPLIT_SAMPLES = 24, SPLIT_REFINEMENTS = 8 };

static bool measured(const pp_boundary_t *b, double confidence)
{
    return b->present && b->status == PP_LINE_STATUS_MEASURED && b->confidence >= confidence;
}

bool pp_associated_at(const pp_associated_line_t *line, double x)
{
    return line->role != PP_ROLE_REJECTED && line->geometry.view_start <= x
           && x <= line->geometry.view_end;
}

double pp_boundary_gap(const pp_boundary_t *left, const pp_boundary_t *right, double x)
{
    const double slope = 0.5 * (pp_cubic_slope(&left->poly, x) + pp_cubic_slope(&right->poly, x));
    return (pp_cubic_value(&left->poly, x) - pp_cubic_value(&right->poly, x)) / hypot(1.0, slope);
}

static void move_boundary(pp_boundary_t *b, const pp_motion_t *motion)
{
    if (b->present) {
        const pp_cubic_t before = b->poly;
        b->present = pp_cubic_move(&before, b->view_start, b->view_end, motion, &b->poly,
                                  &b->view_start, &b->view_end) && (b->view_end > 0.0);
    }
}

static void move_common_error(pp_association_state_t *state, const pp_motion_t *motion)
{
    const pp_cubic_t zero = {0};
    if (memcmp(&state->common_error, &zero, sizeof(zero)) == 0) {
        return;
    }
    for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
        pp_boundary_t corrected = state->track[i].accepted;
        if (!corrected.present) {
            continue;
        }
        pp_boundary_t raw = corrected;
        for (size_t k = 0U; k < PP_CUBIC_TERMS; ++k) {
            raw.poly.c[k] += state->common_error.c[k];
        }
        move_boundary(&raw, motion);
        move_boundary(&corrected, motion);
        if (raw.present && corrected.present) {
            for (size_t k = 0U; k < PP_CUBIC_TERMS; ++k) {
                state->common_error.c[k] = raw.poly.c[k] - corrected.poly.c[k];
            }
            return;
        }
    }
}

static void move_tracks(pp_association_state_t *state, const pp_motion_t *motion)
{
    move_common_error(state, motion);
    move_boundary(&state->split_anchor[0], motion);
    move_boundary(&state->split_anchor[1], motion);
    for (size_t i = 0U; i < PP_BOUNDARIES; i++) {
        pp_association_track_t *t = &state->track[i];
        move_boundary(&t->accepted, motion);
        move_boundary(&t->candidate, motion);
        move_boundary(&t->previous, motion);
    }
}

static double normalized_error(const pp_boundary_t *now, const pp_boundary_t *before, double x,
                               const pp_calibration_t *cal)
{
    const double residual = pp_cubic_value(&now->poly, x) - pp_cubic_value(&before->poly, x);
    double variance = (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
    double power = 1.0;
    for (size_t k = 0U; k < PP_CUBIC_TERMS; k++) {
        variance += (now->variance[k] + before->variance[k]) * power;
        power *= x * x;
    }
    return fabs(residual) / sqrt(variance);
}

static double track_error(const pp_boundary_t *b, const pp_boundary_t *old,
                          const pp_calibration_t *cal)
{
    const double lo = fmax(0.0, fmax(b->view_start, old->view_start));
    const double hi = fmin(b->view_end, old->view_end);
    if (!old->present || hi < lo) {
        return INFINITY;
    }
    const double mid = lo + 0.5 * (hi - lo);
    const double far = lo + 0.75 * (hi - lo);
    return fmax(normalized_error(b, old, lo, cal),
                fmax(normalized_error(b, old, mid, cal), normalized_error(b, old, far, cal)));
}

static bool common_support(const pp_boundary_t *now, const pp_boundary_t *old,
                           const pp_calibration_t *cal)
{
    const double overlap = fmin(now->view_end, old->view_end) - fmax(now->view_start, old->view_start);
    return old->present && measured(now, cal->conf_ego) && overlap >= 3.0 && now->type == old->type;
}

/* Hai vạch ego đủ để nhận ra bước dịch chung khi còn cùng kiểu và cùng bề rộng.
 * Giới hạn dưới nửa làn để một lần đổi cả hai slot không thành lỗi camera. */
static bool common_ego_translation(bool both_ego, size_t coefficient, double width, double delta)
{
    return both_ego && coefficient == 0U && fabs(delta) < 0.5 * width;
}

/* Trên đoạn quan sát đang dịch, một cua thật làm nhiều hệ số cùng đổi.
 * Chỉ khử bước nhảy bậc cao nếu độ dời của hệ số đó nổi bật tại giữa đoạn chung. */
static bool isolated_shape_jump(const pp_boundary_t lines[PP_BOUNDARIES],
                                const pp_association_state_t *state,
                                const pp_calibration_t *cal, size_t k, double span, double delta)
{
    if (k < 2U || k >= PP_CUBIC_TERMS) {
        return true;
    }
    const double x = 0.5 * span;
    const double shift = fabs(delta - state->common_error.c[k]) * pow(x, (double)k);
    double other = 0.0;
    for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
        const pp_boundary_t *old = &state->track[i].accepted;
        if (!common_support(&lines[i], old, cal)) {
            continue;
        }
        double sum = 0.0;
        for (size_t j = 0U; j < PP_CUBIC_TERMS; ++j) {
            const double change = lines[i].poly.c[j] - old->poly.c[j] - state->common_error.c[j];
            sum += j != k ? fabs(change) * pow(x, (double)j) : 0.0;
        }
        other = fmax(other, sum);
    }
    return shift > other + (double)cal->k_jump * (double)cal->sigma_mem0;
}

static unsigned collect_common_delta(const pp_boundary_t lines[PP_BOUNDARIES],
                                     const pp_association_state_t *state,
                                     const pp_calibration_t *cal, size_t k,
                                     double *low, double *high, double *variance, double *span)
{
    unsigned support = 0U;
    *low = INFINITY;
    *high = -INFINITY;
    *variance = 0.0;
    *span = INFINITY;
    for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
        const pp_boundary_t *old = &state->track[i].accepted;
        if (!common_support(&lines[i], old, cal)) {
            continue;
        }
        const double delta = lines[i].poly.c[k] - old->poly.c[k];
        *low = fmin(*low, delta);
        *high = fmax(*high, delta);
        *variance = fmax(*variance, lines[i].variance[k] + old->variance[k]);
        *span = fmin(*span, fmin(lines[i].view_end, old->view_end)
                            - fmax(lines[i].view_start, old->view_start));
        ++support;
    }
    return support;
}

static bool consistent_delta(double low, double high, double threshold)
{
    return high - low <= threshold && fmin(fabs(low), fabs(high)) > threshold
        && low * high > 0.0;
}

static bool stable_common_delta(unsigned support, bool both_ego, double low, double high,
                                double threshold)
{
    return (support >= 3U || (support == 2U && both_ego))
        && fmax(fabs(low), fabs(high)) <= threshold;
}

static double common_coefficient(const pp_boundary_t lines[PP_BOUNDARIES],
                                 const pp_association_state_t *state,
                                 const pp_calibration_t *cal, size_t k)
{
    double low = 0.0;
    double high = 0.0;
    double variance = 0.0;
    double span = 0.0;
    const unsigned support = collect_common_delta(lines, state, cal, k,
                                                  &low, &high, &variance, &span);
    const double active = state->common_error.c[k];
    const double sigma = fmax(sqrt(variance), (double)cal->sigma_mem0 / pow(span, (double)k));
    const double threshold = (double)cal->k_jump * sigma;
    const bool both_ego = common_support(&lines[PP_LINE_L1], &state->track[PP_LINE_L1].accepted, cal)
                       && common_support(&lines[PP_LINE_R1], &state->track[PP_LINE_R1].accepted, cal);
    if (stable_common_delta(support, both_ego, low, high, threshold)) {
        return 0.0;
    }
    const double delta = 0.5 * (low + high);
    const bool corroborated = support == PP_LANE_LINES || (active != 0.0 && support == 3U)
                           || common_ego_translation(both_ego, k, state->width, delta);
    if (corroborated && consistent_delta(low, high, threshold)
        && isolated_shape_jump(lines, state, cal, k, span, delta)) {
        return delta;
    }
    return active;
}

static void correct_common(pp_association_state_t *state, bool fresh, pp_boundary_t lines[PP_BOUNDARIES],
                           const pp_calibration_t *cal)
{
    if (fresh) {
        pp_cubic_t correction = {0};
        for (size_t k = 0U; k < PP_CUBIC_TERMS; ++k) {
            correction.c[k] = common_coefficient(lines, state, cal, k);
        }
        state->common_error = correction;
    }
    for (size_t i = 0U; i < PP_LANE_LINES; ++i) {
        for (size_t k = 0U; k < PP_CUBIC_TERMS; ++k) {
            lines[i].poly.c[k] -= state->common_error.c[k];
        }
    }
}

static void accept(pp_association_track_t *t, const pp_boundary_t *b)
{
    t->accepted = *b;
    t->candidate.present = false;
}

static pp_association_reason_t unmeasured_reason(const pp_boundary_t *line)
{
    return line->present ? PP_ASSOC_CONFIDENCE : PP_ASSOC_ABSENT;
}

static pp_association_reason_t observe(pp_association_track_t *t, const pp_boundary_t *b,
                                       const pp_calibration_t *cal, double confidence, double dt,
                                       bool *changed)
{
    *changed = false;
    if (!measured(b, confidence)) {
        t->absent_s += dt;
        t->candidate.present = false;
        if (t->absent_s >= (double)cal->T_confirm) {
            t->accepted.present = false;
            t->previous.present = false;
            t->offset_known = false;
        }
        return unmeasured_reason(b);
    }
    t->absent_s = 0.0;
    if (!t->accepted.present || track_error(b, &t->accepted, cal) <= cal->k_jump) {
        t->offset_known = t->offset_known && t->accepted.present && b->type == t->accepted.type;
        accept(t, b);
        return PP_ASSOC_ACCEPTED;
    }
    if (track_error(b, &t->previous, cal) <= cal->k_jump) {
        t->previous = t->accepted;
        accept(t, b);
        *changed = true;
        return PP_ASSOC_ACCEPTED;
    }
    t->candidate_s = (track_error(b, &t->candidate, cal) <= cal->k_jump) ? t->candidate_s + dt : 0.0;
    t->candidate = *b;
    if (t->candidate_s >= (double)cal->T_confirm) {
        t->previous = t->accepted;
        t->offset_known = false;
        accept(t, b);
        *changed = true;
        return PP_ASSOC_ACCEPTED;
    }
    return PP_ASSOC_JUMP;
}

static bool width_confirmed(const pp_lane_at_t0_t *lane, double width, const pp_calibration_t *cal);

static bool alias_recovered(const pp_association_state_t *state, const pp_boundary_t lines[PP_BOUNDARIES],
                            size_t side, const pp_calibration_t *cal)
{
    const size_t slot = PP_LINE_L1 + side;
    const size_t other = PP_LINE_R1 - side;
    const pp_boundary_t *b = &lines[slot];
    if (track_error(b, &state->track[slot].accepted, cal) <= cal->k_jump) {
        return true;
    }
    if (!measured(&lines[other], cal->conf_ego) || state->width <= 0.0) {
        return false;
    }
    const double x = fmax(0.0, fmax(b->view_start, lines[other].view_start));
    if (x > fmin(b->view_end, lines[other].view_end)) {
        return false;
    }
    const double width = fabs(pp_boundary_gap(b, &lines[other], x));
    const double noise = sqrt(b->variance[0] + lines[other].variance[0]
                              + (double)cal->sigma_mem0 * (double)cal->sigma_mem0);
    return fabs(width - state->width) <= (double)cal->k_jump * noise;
}

static bool outward_alias_jump(const pp_association_state_t *state, const pp_boundary_t lines[PP_BOUNDARIES],
                               size_t side, const pp_calibration_t *cal, const pp_lane_at_t0_t *lane,
                               double width, double x)
{
    const size_t slot = PP_LINE_L1 + side;
    const size_t other = PP_LINE_R1 - side;
    const pp_boundary_t *b = &lines[slot];
    const double sign = side == 0U ? 1.0 : -1.0;
    const double thresh = fmax((double)cal->split_width_m,
                               (double)cal->split_width_fraction * state->width);
    return state->width > 0.0 && state->track[slot].accepted.present
        && state->track[other].accepted.present
        && track_error(b, &state->track[slot].accepted, cal) > cal->k_jump
        && track_error(&lines[other], &state->track[other].accepted, cal) <= cal->k_jump
        && sign * (pp_cubic_value(&b->poly, x) - pp_cubic_value(&state->track[slot].accepted.poly, x)) > 0.0
        && width > state->width + thresh && !width_confirmed(lane, width, cal);
}

static bool keep_alias(pp_association_state_t *state, const pp_boundary_t lines[PP_BOUNDARIES],
                       size_t side, const pp_calibration_t *cal)
{
    if (!measured(&lines[PP_LINE_L1 + side], cal->conf_ego)) {
        return false;
    }
    if (alias_recovered(state, lines, side, cal)) {
        state->alias[side] = false;
    }
    return state->alias[side];
}

static bool update_alias(pp_association_state_t *state, const pp_boundary_t lines[PP_BOUNDARIES],
                         size_t side, const pp_calibration_t *cal, const pp_lane_at_t0_t *lane)
{
    const size_t slot = PP_LINE_L1 + side;
    const size_t outer = side == 0U ? PP_LINE_L2 : PP_LINE_R2;
    const size_t other = PP_LINE_R1 - side;
    const pp_boundary_t *b = &lines[slot];
    if (state->alias[side]) {
        return keep_alias(state, lines, side, cal);
    }
    if (!measured(b, cal->conf_ego) || !measured(&lines[other], cal->conf_ego)) {
        return false;
    }
    const double x = fmax(0.0, fmax(b->view_start, lines[other].view_start));
    if (x > fmin(b->view_end, lines[other].view_end)) {
        return false;
    }
    const double width = fabs(pp_boundary_gap(b, &lines[other], x));
    const pp_association_track_t *o = &state->track[outer];
    const bool matched_outer = o->offset_known && track_error(b, &o->accepted, cal) <= cal->k_jump
                            && width > state->width + (double)cal->split_width_m;
    state->alias[side] = matched_outer || outward_alias_jump(state, lines, side, cal, lane, width, x);
    return state->alias[side];
}

static void set_line(pp_associated_line_t *line, const pp_boundary_t *b, size_t index,
                     pp_association_reason_t reason)
{
    *line = (pp_associated_line_t){.geometry = *b, .reason = reason};
    if (reason == PP_ASSOC_ACCEPTED) {
        static const pp_boundary_role_t roles[PP_BOUNDARIES] = {
            PP_ROLE_OUTER, PP_ROLE_EGO_LEFT, PP_ROLE_EGO_RIGHT, PP_ROLE_OUTER, PP_ROLE_EDGE, PP_ROLE_EDGE
        };
        line->role = roles[index];
    }
}

static bool ego_line(size_t index)
{
    return index == PP_LINE_L1 || index == PP_LINE_R1;
}

static pp_association_reason_t update_line_track(pp_association_state_t *state,
                                                  const pp_boundary_t *line, size_t i, double dt,
                                                  const pp_calibration_t *cal, double confidence,
                                                  bool *changed)
{
    pp_association_track_t *track = &state->track[i];
    const pp_association_reason_t reason = observe(track, line, cal, confidence, dt, changed);
    if (ego_line(i) && !track->accepted.present) {
        state->alias[i - PP_LINE_L1] = false;
    }
    return reason;
}

static void publish_track_line(pp_association_state_t *state, const pp_boundary_t *line, size_t i,
                               bool aliased, double dt, const pp_calibration_t *cal,
                               pp_association_t *out)
{
    const double confidence = (i >= PP_LANE_LINES) ? cal->conf_edge : cal->conf_ego;
    pp_association_reason_t reason = state->reasons[i];
    bool changed = false;
    if (aliased && measured(line, confidence)) {
        reason = PP_ASSOC_ALIAS;
    } else if (out->new_frame) {
        reason = update_line_track(state, line, i, dt, cal, confidence, &changed);
    } else if (!measured(line, confidence)) {
        reason = unmeasured_reason(line);
    } else {
    }
    if (out->new_frame) {
        state->reasons[i] = reason;
        out->line_changed = out->line_changed || (ego_line(i) && changed);
    }
    set_line(&out->line[i], line, i, reason);
}

static void publish_tracks(pp_association_state_t *state, const pp_boundary_t lines[PP_BOUNDARIES],
                           const pp_lane_at_t0_t *lane, double dt, const pp_calibration_t *cal,
                           pp_association_t *out)
{
    const bool aliases[2] = {
        out->new_frame ? update_alias(state, lines, 0U, cal, lane) : state->alias[0],
        out->new_frame ? update_alias(state, lines, 1U, cal, lane) : state->alias[1]
    };
    for (size_t i = 0U; i < PP_BOUNDARIES; ++i) {
        const bool aliased = ego_line(i) && aliases[i - PP_LINE_L1];
        publish_track_line(state, &lines[i], i, aliased, dt, cal, out);
    }
}

static double deviation(const pp_boundary_t *left, const pp_boundary_t *right, double x,
                        double width, double direction)
{
    return direction * (pp_boundary_gap(left, right, x) - width);
}

static double find_split(const pp_boundary_t *left, const pp_boundary_t *right, double lo, double hi,
                         double width, double threshold, double direction)
{
    double before = lo;
    for (unsigned i = 0U; i <= SPLIT_SAMPLES; ++i) {
        double after = lo + (hi - lo) * (double)i / (double)SPLIT_SAMPLES;
        if (deviation(left, right, after, width, direction) >= threshold) {
            for (unsigned k = 0U; k < SPLIT_REFINEMENTS; ++k) {
                const double mid = 0.5 * (before + after);
                if (deviation(left, right, mid, width, direction) >= threshold) {
                    after = mid;
                } else {
                    before = mid;
                }
            }
            return after;
        }
        before = after;
    }
    return hi;
}

static int marking_rank(const pp_boundary_t *line)
{
    if (line->type == PP_LINE_TYPE_UNKNOWN) {
        return 0;
    }
    if (line->crossable || line->type == PP_LINE_TYPE_DASHED) {
        return 1;
    }
    return line->type == PP_LINE_TYPE_DOUBLE ? 3 : 2;
}

static pp_side_t divergent_side(const double residual[2], double direction,
                                double change_min, double stable_max)
{
    if (direction * residual[0] >= change_min && fabs(residual[1]) <= stable_max) {
        return PP_SIDE_LEFT;
    }
    if (-direction * residual[1] >= change_min && fabs(residual[0]) <= stable_max) {
        return PP_SIDE_RIGHT;
    }
    return PP_SIDE_NONE;
}

static pp_side_t shape_side(const pp_boundary_t *left, const pp_boundary_t *right,
                            double lo, double hi, double direction, const pp_calibration_t *cal)
{
    const pp_boundary_t *lines[2] = {left, right};
    double bend[2];
    double slope[2];
    double travel[2];
    for (size_t i = 0U; i < 2U; ++i) {
        const pp_cubic_t *poly = &lines[i]->poly;
        slope[i] = pp_cubic_slope(poly, lo);
        travel[i] = pp_cubic_value(poly, hi) - pp_cubic_value(poly, lo);
        bend[i] = travel[i] - slope[i] * (hi - lo);
    }
    /* Dùng tiếp tuyến của phía ổn định làm trục chung. Điều này giữ được dấu loe khi vạch
     * cong ngược ở đầu đoạn hoặc cả cặp cùng bị lệch yaw. */
    const double noise = (double)cal->k_jump * (double)cal->sigma_mem0;
    const double change_min = (double)cal->split_width_m;
    if (fabs(bend[1]) <= noise && fabs(bend[0]) > noise
        && direction * (travel[0] - slope[1] * (hi - lo)) >= change_min) {
        return PP_SIDE_LEFT;
    }
    if (fabs(bend[0]) <= noise && fabs(bend[1]) > noise
        && -direction * (travel[1] - slope[0] * (hi - lo)) >= change_min) {
        return PP_SIDE_RIGHT;
    }
    /* Độ lệch khỏi tiếp tuyến cũng cho thấy đoạn cong trở lại sau khi bắt đầu loe. */
    return divergent_side(bend, direction, change_min, noise);
}

static pp_side_t history_side(const pp_boundary_t *left, const pp_boundary_t *right,
                              const pp_boundary_t anchor[2], double direction,
                              const pp_calibration_t *cal)
{
    const double lo = fmax(0.0, fmax(fmax(left->view_start, right->view_start),
                                   fmax(anchor[0].view_start, anchor[1].view_start)));
    const double hi = fmin(fmin(left->view_end, right->view_end),
                           fmin(anchor[0].view_end, anchor[1].view_end));
    if (!anchor[0].present || !anchor[1].present || hi <= lo) {
        return PP_SIDE_NONE;
    }
    const pp_boundary_t *lines[2] = {left, right};
    double slope[2];
    double growth[2];
    for (size_t i = 0U; i < 2U; ++i) {
        const pp_cubic_t *now = &lines[i]->poly;
        const pp_cubic_t *old = &anchor[i].poly;
        slope[i] = pp_cubic_slope(now, lo) - pp_cubic_slope(old, lo);
        growth[i] = (pp_cubic_value(now, hi) - pp_cubic_value(now, lo))
                    - (pp_cubic_value(old, hi) - pp_cubic_value(old, lo));
    }
    /* Lấy phần quay chung từ độ đổi hướng ở gần nếu hai biên đồng thuận. Phần dịch mất khi lấy
     * chênh gần-xa. Giữ mốc trước khi bề rộng bắt đầu đổi để thấy cả loe chậm. */
    const double tolerance = (double)cal->k_jump * (double)cal->sigma_mem0;
    if (fabs(slope[0] - slope[1]) * (hi - lo) <= tolerance) {
        const double common = 0.5 * (slope[0] + slope[1]) * (hi - lo);
        growth[0] -= common;
        growth[1] -= common;
    }
    return divergent_side(growth, direction, (double)cal->split_width_m, tolerance);
}

static pp_side_t marking_side(const pp_boundary_t *left, const pp_boundary_t *right)
{
    const int l = marking_rank(left);
    const int r = marking_rank(right);
    if (l > 0 && r > 0 && l != r) {
        return l < r ? PP_SIDE_LEFT : PP_SIDE_RIGHT;
    }
    return PP_SIDE_NONE;
}

static void restrict_segment(pp_associated_line_t *line, pp_boundary_role_t role, double split_x)
{
    line->reason = PP_ASSOC_SPLIT;
    line->geometry.view_end = split_x;
    line->role = split_x > fmax(0.0, line->geometry.view_start) ? role : PP_ROLE_REJECTED;
}

static void learn_offsets(pp_association_state_t *state, const pp_association_t *out, double dt,
                          const pp_calibration_t *cal, double x)
{
    const pp_boundary_t *left = &out->line[PP_LINE_L1].geometry;
    const pp_boundary_t *right = &out->line[PP_LINE_R1].geometry;
    const double y = 0.5 * (pp_cubic_value(&left->poly, x) + pp_cubic_value(&right->poly, x));
    const double slope = 0.5 * (pp_cubic_slope(&left->poly, x) + pp_cubic_slope(&right->poly, x));
    const double alpha = dt / (dt + (double)cal->tau_mem);
    state->width = state->width > 0.0 ? state->width + alpha * (out->near_width - state->width)
                                      : out->near_width;
    for (size_t i = 0U; i < PP_BOUNDARIES; ++i) {
        const pp_associated_line_t *line = &out->line[i];
        if ((line->role == PP_ROLE_EDGE || line->role == PP_ROLE_OUTER) && pp_associated_at(line, x)
            && line->geometry.confidence >= (double)cal->conf_inferred) {
            pp_association_track_t *t = &state->track[i];
            const double offset = (pp_cubic_value(&line->geometry.poly, x) - y) / hypot(1.0, slope);
            t->offset = t->offset_known ? t->offset + alpha * (offset - t->offset) : offset;
            t->offset_known = true;
            t->offset_age_s = 0.0;
        }
    }
}

static bool compatible_near(const pp_associated_line_t *line, const pp_boundary_t *old,
                             double lo, const pp_calibration_t *cal)
{
    return line->role != PP_ROLE_REJECTED || (line->reason == PP_ASSOC_JUMP && old->present
        && old->view_start <= lo && lo <= old->view_end
        && normalized_error(&line->geometry, old, lo, cal) <= cal->k_jump);
}

/* Chỉ cập nhật baseline bằng phần được phép dùng trước điểm tách. */
static void keep_split_segment(pp_association_track_t *track, const pp_associated_line_t *line,
                                const pp_boundary_t *prior, bool fresh)
{
    if (fresh) {
        const pp_boundary_t *baseline = line->role != PP_ROLE_REJECTED ? &line->geometry : prior;
        accept(track, baseline);
    }
}

static void apply_split(pp_association_state_t *state, pp_association_t *out,
                         const pp_boundary_t prior[2])
{
    for (size_t i = 0U; i < 2U; ++i) {
        const pp_side_t side = i == 0U ? PP_SIDE_LEFT : PP_SIDE_RIGHT;
        if (out->ambiguous || out->event_side == side) {
            const size_t slot = PP_LINE_L1 + i;
            const pp_boundary_role_t role = i == 0U ? PP_ROLE_EGO_LEFT : PP_ROLE_EGO_RIGHT;
            restrict_segment(&out->line[slot], role, out->split_x);
            keep_split_segment(&state->track[slot], &out->line[slot], &prior[i], out->new_frame);
        }
    }
}

static void keep_branch_rejected(pp_association_state_t *state, pp_association_t *out,
                                  const pp_boundary_t prior[2])
{
    if (state->split_side == PP_SIDE_NONE) {
        return;
    }
    const size_t index = state->split_side == PP_SIDE_LEFT ? 0U : 1U;
    const size_t slot = PP_LINE_L1 + index;
    if (out->line[slot].role != PP_ROLE_REJECTED) {
        out->line[slot].role = PP_ROLE_REJECTED;
        out->line[slot].reason = PP_ASSOC_SPLIT;
    }
    keep_split_segment(&state->track[slot], &out->line[slot], &prior[index], out->new_frame);
}

static void remember_pair(pp_association_state_t *state, const pp_association_t *out, double dt,
                          const pp_calibration_t *cal, double x, double change, double threshold)
{
    if (!out->new_frame || out->line[PP_LINE_L1].role != PP_ROLE_EGO_LEFT
        || out->line[PP_LINE_R1].role != PP_ROLE_EGO_RIGHT) {
        return;
    }
    state->split_side = PP_SIDE_NONE;
    const double noise = (double)cal->k_jump * (double)cal->sigma_mem0;
    if (fabs(change) <= fmin(noise, threshold) || !state->split_anchor[0].present
        || !state->split_anchor[1].present) {
        state->split_anchor[0] = out->line[PP_LINE_L1].geometry;
        state->split_anchor[1] = out->line[PP_LINE_R1].geometry;
        learn_offsets(state, out, dt, cal, x);
    }
}

static void publish_event(pp_association_state_t *state, pp_association_t *out,
                           const pp_boundary_t prior[2], pp_side_t evidence, double lo,
                           double hi, double direction, double cut)
{
    const pp_associated_line_t *l = &out->line[PP_LINE_L1];
    const pp_associated_line_t *r = &out->line[PP_LINE_R1];
    out->event = direction > 0.0 ? PP_LANE_EVENT_SPLIT : PP_LANE_EVENT_MERGE;
    out->event_side = evidence != PP_SIDE_NONE ? evidence : marking_side(&l->geometry, &r->geometry);
    out->ambiguous = out->event_side == PP_SIDE_NONE;
    out->split_x = find_split(&l->geometry, &r->geometry, lo, hi, out->near_width, cut, direction);
    if (out->new_frame && out->event == PP_LANE_EVENT_SPLIT && out->event_side != PP_SIDE_NONE) {
        state->split_side = out->event_side;
    }
    apply_split(state, out, prior);
}

static bool pair_available(const pp_associated_line_t *line)
{
    return line->role != PP_ROLE_REJECTED || line->reason == PP_ASSOC_JUMP;
}

typedef struct {
    double lo;
    double hi;
    double change;
    double threshold;
    double noise;
    bool near_compatible;
    bool beyond_split;
} pp_pair_observation_t;

static bool width_confirmed(const pp_lane_at_t0_t *lane, double width, const pp_calibration_t *cal)
{
    return lane->lane_width_measured && lane->lane_width <= PP_LANE_WIDTH_MAX_M
        && fabs(lane->lane_width - width) <= (double)cal->split_width_m;
}

static bool observe_pair(const pp_association_state_t *state, pp_association_t *out,
                          const pp_boundary_t prior[2], const pp_calibration_t *cal,
                          const pp_lane_at_t0_t *lane, pp_pair_observation_t *pair)
{
    const pp_associated_line_t *l = &out->line[PP_LINE_L1];
    const pp_associated_line_t *r = &out->line[PP_LINE_R1];
    pair->lo = fmax(0.0, fmax(l->geometry.view_start, r->geometry.view_start));
    pair->hi = fmin(l->geometry.view_end, r->geometry.view_end);
    if (pair->hi <= pair->lo || !pair_available(l) || !pair_available(r)) {
        return false;
    }
    pair->near_compatible = compatible_near(l, &prior[0], pair->lo, cal)
                         && compatible_near(r, &prior[1], pair->lo, cal);
    out->near_width = pp_boundary_gap(&l->geometry, &r->geometry, pair->lo);
    out->far_width = pp_boundary_gap(&l->geometry, &r->geometry, pair->hi);
    out->width_observed = pair->near_compatible && out->near_width > 0.0;
    const double width = state->width > 0.0 ? state->width : out->near_width;
    pair->change = out->far_width - out->near_width;
    pair->threshold = fmax((double)cal->split_width_m, (double)cal->split_width_fraction * width);
    pair->noise = (double)cal->k_jump * (double)cal->sigma_mem0;
    pair->beyond_split = state->split_side != PP_SIDE_NONE && out->near_width - width >= pair->threshold
                         && !width_confirmed(lane, out->near_width, cal);
    return true;
}

static pp_side_t pair_evidence(const pp_association_state_t *state, const pp_association_t *out,
                               const pp_pair_observation_t *pair, const pp_calibration_t *cal,
                               double direction, bool full_split)
{
    const pp_boundary_t *l = &out->line[PP_LINE_L1].geometry;
    const pp_boundary_t *r = &out->line[PP_LINE_R1].geometry;
    pp_side_t side = shape_side(l, r, pair->lo, pair->hi, direction, cal);
    if (side == PP_SIDE_NONE && full_split) {
        side = history_side(l, r, state->split_anchor, direction, cal);
    }
    if (side == PP_SIDE_NONE && direction > 0.0) {
        side = state->split_side;
    }
    return side;
}

static bool pair_width_in_range(const pp_association_t *out, double vehicle_width)
{
    return out->width_observed && out->near_width >= fmin(vehicle_width, PP_LANE_WIDTH_MIN_M)
        && out->near_width <= PP_LANE_WIDTH_MAX_M;
}

static double split_cut_threshold(const pp_pair_observation_t *pair, double growth)
{
    if (pair->beyond_split || !pair->near_compatible) {
        return 0.0;
    }
    return growth < pair->threshold ? pair->noise : pair->threshold;
}

static bool event_supported(const pp_pair_observation_t *pair, pp_side_t evidence)
{
    return pair->near_compatible || evidence != PP_SIDE_NONE;
}

static void inspect_pair(pp_association_state_t *state, pp_association_t *out,
                         const pp_boundary_t prior[2], const pp_calibration_t *cal,
                         const pp_lane_at_t0_t *lane, double vehicle_width, double dt)
{
    pp_pair_observation_t pair;
    if (!observe_pair(state, out, prior, cal, lane, &pair)) {
        keep_branch_rejected(state, out, prior);
        return;
    }

    const double growth = fabs(pair.change);
    const bool full_split = growth >= pair.threshold || pair.beyond_split;
    const double direction = (pair.change >= 0.0 || pair.beyond_split) ? 1.0 : -1.0;
    const pp_side_t evidence = pair_evidence(state, out, &pair, cal, direction, full_split);
    const bool early = growth >= pair.noise && evidence != PP_SIDE_NONE;
    if (full_split || early) {
        if (event_supported(&pair, evidence)) {
            /* Nếu biên đã tách ngay đầu tầm nhìn thì chỉ biên đối diện còn đoạn dùng được. */
            publish_event(state, out, prior, evidence, pair.lo, pair.hi, direction,
                          split_cut_threshold(&pair, growth));
        }
    } else if (pair_width_in_range(out, vehicle_width)) {
        remember_pair(state, out, dt, cal, pair.lo, pair.change, pair.threshold);
    } else {
        keep_branch_rejected(state, out, prior);
    }
}

static void publish_offsets(pp_association_state_t *state, const pp_calibration_t *cal,
                            double dt, pp_association_t *out)
{
    const double variance = (double)cal->sigma_mem0 * (double)cal->sigma_mem0;
    for (size_t i = 0U; i < PP_BOUNDARIES; ++i) {
        pp_association_track_t *t = &state->track[i];
        pp_associated_line_t *line = &out->line[i];
        t->offset_age_s += dt;
        /* Tuổi offset làm tăng bất định, còn danh tính thuộc về track của biên. */
        line->offset_known = t->offset_known && t->accepted.present && line->role != PP_ROLE_REJECTED
                             && line->geometry.confidence >= (double)cal->conf_inferred;
        line->offset = t->offset;
        line->offset_variance = variance + t->offset_age_s * (double)cal->q_mem;
    }
    out->width = state->width;
}

static double prepare_tracks(pp_association_state_t *state, const pp_input_frame_t *in,
                             pp_association_t *out)
{
    if (!in->moved) {
        (void)memset(state->track, 0, sizeof(state->track));
        state->common_error = (pp_cubic_t){0};
        (void)memset(state->split_anchor, 0, sizeof(state->split_anchor));
        state->split_side = PP_SIDE_NONE;
        state->alias[0] = false;
        state->alias[1] = false;
    } else {
        move_tracks(state, &in->since_last);
    }
    if (!in->lane_ok) {
        return 0.0;
    }

    out->stamp_us = in->usable.lane_model->header.stamp_us;
    out->new_frame = !state->seen || out->stamp_us > state->stamp_us;
    if (!out->new_frame) {
        return 0.0;
    }
    const double dt = state->seen ? (double)(out->stamp_us - state->stamp_us) / PP_US_PER_S : 0.0;
    out->lane_change = in->lane.lane_change == PP_SIDE_LEFT || in->lane.lane_change == PP_SIDE_RIGHT
        ? in->lane.lane_change : PP_SIDE_NONE;
    if (out->lane_change != PP_SIDE_NONE) {
        const double width = state->width;
        (void)memset(state, 0, sizeof(*state));
        state->width = width;
    }
    state->seen = true;
    state->stamp_us = out->stamp_us;
    return dt;
}

static bool both_ego_markings_absent(const pp_association_t *out)
{
    return out->line[PP_LINE_L1].role == PP_ROLE_REJECTED
        && out->line[PP_LINE_R1].role == PP_ROLE_REJECTED;
}

static bool outer_marking_present(const pp_association_t *out)
{
    return out->line[PP_LINE_L2].role == PP_ROLE_OUTER || out->line[PP_LINE_R2].role == PP_ROLE_OUTER;
}

static bool valid_camera_width(const pp_lane_at_t0_t *lane)
{
    return lane->lane_width_measured && lane->lane_width >= PP_LANE_WIDTH_MIN_M
        && !(lane->lane_width > PP_LANE_WIDTH_MAX_M);
}

/* Cặp mép chỉ đủ làm biên của một làn khi khoảng cách khớp bề rộng camera báo. */
static void infer_edge_offsets(const pp_input_frame_t *in, const pp_calibration_t *cal,
                                pp_association_t *out)
{
    pp_associated_line_t *l = &out->line[PP_EDGE_LEFT];
    pp_associated_line_t *r = &out->line[PP_EDGE_RIGHT];
    const double lo = fmax(l->geometry.view_start, r->geometry.view_start);
    const double hi = fmin(l->geometry.view_end, r->geometry.view_end);
    if (!both_ego_markings_absent(out) || l->role != PP_ROLE_EDGE || r->role != PP_ROLE_EDGE || hi <= fmax(0.0, lo)) {
        return;
    }
    const double camera_width = in->lane.lane_width;
    if (!valid_camera_width(&in->lane) || l->geometry.poly.c[0] <= 0.0
        || r->geometry.poly.c[0] >= 0.0 || outer_marking_present(out)) {
        return;
    }
    const double near = pp_boundary_gap(&l->geometry, &r->geometry, fmax(0.0, lo));
    const double far = pp_boundary_gap(&l->geometry, &r->geometry, hi);
    const double tolerance = fmin((double)cal->split_width_m, (double)cal->k_jump
        * sqrt(l->geometry.variance[0] + r->geometry.variance[0] + cal->sigma_mem0 * cal->sigma_mem0));
    if (fmax(fabs(near - camera_width), fabs(far - camera_width)) > tolerance) {
        return;
    }
    l->geometry.view_start = r->geometry.view_start = lo;
    l->geometry.view_end = r->geometry.view_end = hi;
    l->offset_known = r->offset_known = true;
    l->offset = 0.5 * camera_width;
    r->offset = -l->offset;
    out->near_width = near;
    out->far_width = far;
    out->width_observed = true;
    out->width = camera_width;
}

/* Cờ camera còn đo biên đủ tin. Vai trò có thể vẫn đang chờ xác nhận. */
static bool measured_boundary(const pp_boundary_t lines[PP_BOUNDARIES], const pp_calibration_t *cal)
{
    for (size_t i = 0U; i < PP_BOUNDARIES; ++i) {
        const bool ego = ego_line(i);
        const double confidence = ego ? cal->conf_ego : cal->conf_inferred;
        if (measured(&lines[i], confidence)) {
            return true;
        }
    }
    return false;
}

void pp_associate(pp_association_state_t *state, const pp_input_frame_t *in,
                  const pp_calibration_t *cal, double vehicle_width, pp_association_t *out)
{
    (void)memset(out, 0, sizeof(*out));
    out->split_x = INFINITY;
    if (!in->forward) {
        (void)memset(state, 0, sizeof(*state));
        return;
    }
    const double dt = prepare_tracks(state, in, out);
    pp_boundary_t lines[PP_BOUNDARIES];
    (void)memcpy(lines, in->lane.boundary, sizeof(lines));
    if (state->seen && out->stamp_us < state->stamp_us) {
        for (size_t i = 0U; i < PP_BOUNDARIES; ++i) {
            lines[i].present = false;
        }
    }
    correct_common(state, out->new_frame, lines, cal);
    const pp_boundary_t prior[2] = {
        state->track[PP_LINE_L1].accepted, state->track[PP_LINE_R1].accepted
    };
    publish_tracks(state, lines, &in->lane, dt, cal, out);
    inspect_pair(state, out, prior, cal, &in->lane, vehicle_width, dt);
    publish_offsets(state, cal, in->dt, out);
    if (out->width <= 0.0 && in->lane.lane_width_measured && isfinite(in->lane.lane_width)) {
        out->width = pp_clamp(in->lane.lane_width, PP_LANE_WIDTH_MIN_M, PP_LANE_WIDTH_MAX_M);
    }
    if (out->width <= 0.0 && out->width_observed) {
        out->width = out->near_width;
    }
    infer_edge_offsets(in, cal, out);
    out->measured_boundary = measured_boundary(lines, cal);
    out->common_error = state->common_error;
}
