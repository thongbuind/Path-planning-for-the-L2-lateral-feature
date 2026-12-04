#include "selection.h"

#include <stddef.h>
#include <string.h>

#include "input.h"

static void publish_phases(const pp_selection_memory_t *mem, pp_selection_t *out)
{
    out->lka_phase = mem->intervention[PP_FUNCTION_LKA - 1U].phase;
    out->elk_phase = mem->intervention[PP_FUNCTION_ELK - 1U].phase;
}

void pp_selection_invalidate(pp_selection_memory_t *mem, pp_selection_t *out)
{
    for (size_t i = 0U; i < PP_INTERVENTIONS; i++) {
        pp_intervention_request_t *state = &mem->intervention[i];
        state->blocked = state->requested;
        if (state->phase == PP_INTERVENTION_PHASE_ACTIVE) {
            state->phase = PP_INTERVENTION_PHASE_NONE;
        }
        state->holding = false;
    }
    out->active_function = PP_INTERVENTION_FUNCTION_NONE;
    out->starting = false;
    publish_phases(mem, out);
}

static void check_completion(pp_intervention_request_t *state, bool settled,
                             uint64_t t0_us, double hold_s)
{
    if (!settled) {
        state->holding = false;
        return;
    }
    if (!state->holding || (t0_us < state->hold_since_us)) {
        state->holding = true;
        state->hold_since_us = t0_us;
    }
    if ((double)(t0_us - state->hold_since_us) >= hold_s * 1.0e6) {
        state->phase = PP_INTERVENTION_PHASE_COMPLETED;
        state->holding = false;
    }
}

static bool check_request_present(pp_intervention_request_t *state,
                                  const pp_function_request_t *req, bool active,
                                  pp_selection_t *out)
{
    if (req == NULL) {
        out->cancelled |= active;
        return false;
    }
    if (req->state != PP_REQUEST_STATE_REQUEST) {
        out->cancelled |= active;
        (void)memset(state, 0, sizeof(*state));
        return false;
    }
    return true;
}

static bool register_new_request(pp_intervention_request_t *state, const pp_selection_input_t *in,
                                 const pp_function_request_t *req)
{
    const bool new_request = !state->requested;
    if (new_request) {
        state->requested = true;
        state->received_us = (in->requests_rx_us <= in->t0_us) ? in->requests_rx_us : in->t0_us;
        state->side = req->side;
        state->reason = req->elk_reason;
    }
    return new_request;
}

static bool may_check_completion(const pp_selection_input_t *in, size_t i, bool active, bool override)
{
    return active && !override && in->path_available && in->can_continue[i];
}

static bool request_has_authority(const pp_selection_input_t *in,
                                  const pp_intervention_request_t *state,
                                  size_t i, bool active, bool override)
{
    return !state->blocked && !override && (active ? in->can_continue[i] : in->can_start[i]);
}

static bool request_allowed(pp_intervention_request_t *state, const pp_selection_input_t *in,
                            pp_selection_t *out, size_t i, bool override)
{
    const pp_function_request_t *req = (in->requests == NULL) ? NULL : &in->requests->requests[i + 1U];
    const bool active = state->phase == PP_INTERVENTION_PHASE_ACTIVE;
    if (!check_request_present(state, req, active, out)) {
        return false;
    }
    const bool new_request = register_new_request(state, in, req);
    if (may_check_completion(in, i, active, override)) {
        check_completion(state, in->can_finish[i], in->t0_us, in->hold_s);
    }
    if (state->phase == PP_INTERVENTION_PHASE_COMPLETED) {
        return false;
    }

    /* Kết thúc theo COMPLETED, khi REQUEST rời hoặc khi mất điều kiện duy trì. Không cắt theo
     * thời lượng (PP-TS-016). */
    state->blocked |= (i == PP_FUNCTION_ELK - 1U) && new_request && in->elk_too_late;
    const bool allowed = request_has_authority(in, state, i, active, override);
    out->cancelled |= active && !allowed;
    return allowed;
}

void pp_select(pp_selection_memory_t *mem, const pp_selection_input_t *in, pp_selection_t *out)
{
    (void)memset(out, 0, sizeof(*out));
    bool allowed[PP_INTERVENTIONS] = {false, false};
    const bool override = (in->requests != NULL) && in->requests->driver_override;
    for (size_t i = 0U; i < PP_INTERVENTIONS; i++) {
        allowed[i] = request_allowed(&mem->intervention[i], in, out, i, override);
    }

    if (!in->path_available) {
        pp_selection_invalidate(mem, out);
        return;
    }
    if (allowed[PP_FUNCTION_ELK - 1U]) {
        out->active_function = PP_INTERVENTION_FUNCTION_ELK;
    } else if (allowed[PP_FUNCTION_LKA - 1U]) {
        out->active_function = PP_INTERVENTION_FUNCTION_LKA;
    } else {
    }

    for (size_t i = 0U; i < PP_INTERVENTIONS; i++) {
        pp_intervention_request_t *state = &mem->intervention[i];
        if (out->active_function == (pp_intervention_function_t)(PP_INTERVENTION_FUNCTION_LKA + i)) {
            out->starting = state->phase != PP_INTERVENTION_PHASE_ACTIVE;
            state->phase = PP_INTERVENTION_PHASE_ACTIVE;
        } else if (state->phase == PP_INTERVENTION_PHASE_ACTIVE) {
            state->phase = PP_INTERVENTION_PHASE_NONE;
            state->holding = false;
        } else {
            /* Giữ COMPLETED của một chức năng trong khi chức năng khác ACTIVE. */
        }
    }
    publish_phases(mem, out);
}
