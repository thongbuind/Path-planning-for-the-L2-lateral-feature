#include "lateral_target.h"

#include <math.h>
#include <string.h>

#include "output.h"
#include "pp_math.h"

static void update_hold(pp_lateral_target_state_t *state, const pp_function_requests_t *req,
                        pp_lateral_target_t *out)
{
    if (req != NULL) {
        state->override_last = req->driver_override;
        state->intervention_last = req->requests[PP_FUNCTION_LKA].state == PP_REQUEST_STATE_REQUEST
                                   || req->requests[PP_FUNCTION_ELK].state == PP_REQUEST_STATE_REQUEST;
    }
    out->hold = state->override_last || state->intervention_last;
    out->force_start = out->hold || state->held;
    state->held = out->hold;
}

static void update_reserve(pp_lateral_target_state_t *state, const pp_input_frame_t *in,
                           const pp_calibration_t *cal, bool assist, bool limited,
                           pp_lateral_target_t *out)
{
    const pp_longitudinal_plan_t *plan = in->usable.longitudinal_plan;
    if (plan == NULL) {
        state->unimpeded_speed = 0.0;
    } else if (state->unimpeded_speed <= in->v) {
        state->unimpeded_speed = in->v;
    } else if (plan->target_id == 0U) {
        state->unimpeded_speed += in->dt / (in->dt + (double)cal->tau_mem)
                                  * (in->v - state->unimpeded_speed);
    }
    if (assist) {
        out->reserve_speed = plan != NULL && plan->target_id != 0U ? state->unimpeded_speed : 0.0;
        if (limited) {
            out->reserve_speed = fmax(out->reserve_speed, out->speed.v[0]);
        }
    }
}

static void ramp_support_backward(double support[PP_TRAJECTORY_POINTS])
{
    const double step = PP_JERK_MAX_HWA * PP_GRID_STEP_S;
    for (size_t k = PP_TRAJECTORY_POINTS - 1U; k > 0U; --k) {
        const double prev = support[k - 1U];
        if (support[k] > step && prev >= 0.0) {
            support[k - 1U] = fmax(prev, support[k] - step);
        } else if (support[k] < -step && prev <= 0.0) {
            support[k - 1U] = fmin(prev, support[k] + step);
        } else {
        }
    }
}

/* Trợ giúp vào cua mượt trên toàn tầm nhìn quan sát, chỉ kích hoạt khi vượt a_y và không đẩy ngược. */
static void support_curve(const pp_road_estimate_t *road, const pp_calibration_t *cal,
                          pp_lateral_target_t *out)
{
    const pp_reference_line_t *ref = &road->ref;
    pp_ref_walker_t walker;
    pp_ref_point_t p;
    pp_ref_walk_begin(&walker, ref, &p);
    const double d = p.x * sin(p.theta) - p.y * cos(p.theta);
    const double d_err = d - out->d_target;
    const bool inside = fabs(d_err) > (double)cal->recenter_done && (d_err * p.kappa > 0.0);
    if (inside && fabs(p.kappa) * out->speed.v[0] * out->speed.v[0] <= PP_AYSMAX) {
        return;
    }
    const double cap = PP_AYSMAX - 0.5 * (double)cal->epsilon_ay;
    size_t node = ref->nodes.origin;
    for (size_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        pp_ref_walk_to(&walker, out->speed.s[k], &p);
        if (walker.on_arc) {
            break;
        }
        while (node + 1U < ref->nodes.n && ref->nodes.s[node + 1U] <= out->speed.s[k]) {
            ++node;
        }
        const size_t next = node + 1U < ref->nodes.n ? node + 1U : node;
        const double sigma = sqrt(fmax(road->curvature_variance[node], road->curvature_variance[next]));
        const double bend = fabs(p.kappa);
        if (bend > (double)cal->k_jump * sigma) {
            const double demand = bend * out->speed.v[k] * out->speed.v[k];
            out->support[k] = copysign(pp_clamp((2.0 * demand) - PP_AYSMAX, 0.0, cap), p.kappa);
        }
    }
    ramp_support_backward(out->support);
}

static void update_offset(pp_lateral_target_state_t *state, const pp_input_frame_t *in,
                          const pp_source_t *source, const pp_vehicle_config_t *vehicle,
                          const pp_calibration_t *cal, pp_lateral_target_t *out)
{
    pp_ref_walker_t walker;
    pp_ref_point_t foot;
    pp_ref_walk_begin(&walker, &source->ref, &foot);
    const double d = foot.x * sin(foot.theta) - foot.y * cos(foot.theta);
    state->recentering = out->hold || (source->requested && (!state->driving || state->recentering)
                                      && fabs(d) > (double)cal->recenter_done);
    out->recentering = state->recentering;
    const double offset = pp_offset_update(&state->offset, in->usable.object_list, &source->ref,
                                           in->v, vehicle->vehicle_width, vehicle->wheelbase + 1.0,
                                           -1.0, cal, in->dt);
    out->d_target = out->hold ? d : (source->mode == PP_LCC_MODE_FOLLOW ? 0.0 : offset);
}

void pp_lateral_target(pp_lateral_target_state_t *state, const pp_input_frame_t *in,
                       const pp_road_estimate_t *road, const pp_source_t *source, bool limited,
                       const pp_vehicle_config_t *vehicle, const pp_calibration_t *cal,
                       pp_lateral_target_t *out)
{
    (void)memset(out, 0, sizeof(*out));
    if (!in->forward) {
        (void)memset(state, 0, sizeof(*state));
        return;
    }
    update_hold(state, in->usable.function_requests, out);
    pp_speed_profile(in->usable.longitudinal_plan, in->t0_us, in->v, &out->speed);
    const bool assist = source->requested && !out->hold && source->mode == PP_LCC_MODE_LANE;
    update_reserve(state, in, cal, assist, limited, out);
    if (source->ref.valid) {
        update_offset(state, in, source, vehicle, cal, out);
    }
    if (assist && road->ref.valid && !road->predicted) {
        support_curve(road, cal, out);
    }
    state->driving = source->requested && source->ref.valid;
}

void pp_lateral_target_limits(const pp_source_t *source, pp_lateral_target_t *out)
{
    if (source->ref.valid) {
        pp_curve_limit(&source->ref, PP_AYSMAX, &out->curve);
        out->ay_need = pp_ay_need_max(&source->ref, &out->speed);
    }
}
