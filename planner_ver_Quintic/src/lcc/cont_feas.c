#include "lcc_path.h"

void pp_lcc_constrain(pp_cont_feas_state_t *state, const pp_source_state_t *source_state,
                       const pp_source_t *source, const pp_lateral_target_t *target,
                       const pp_old_path_t *old, const pp_input_frame_t *in,
                       const pp_core_state_t *config, pp_lcc_path_t *path)
{
    if (path->valid) {
        const pp_function_limits_t limits = pp_hwa_path_limits(config->cal, false);
        const bool coasting = source->mode == PP_LCC_MODE_COAST;
        (void)pp_constrain_path(path->points, &path->samples,
            target->hold || coasting ? NULL : old, &limits, &config->vehicle, config->cal,
            pp_continuity_limit(&source->ref, in->reported_view_end),
            coasting ? 0.0 : target->reserve_speed, target->support);
        pp_limit_flag_update(&state->limit, target->ay_need, PP_AYSMAX, config->cal, in->dt);
        path->valid = pp_source_accept_follow(source_state, source, path->points,
                                              config->cal, &config->vehicle);
    }
    if (!path->valid) {
        pp_limit_flag_reset(&state->limit);
    }
    pp_stitch_remember(&state->previous, in->t0_us, path->valid, path->points);
}

void pp_lcc_plan(pp_lcc_path_state_t *state, const pp_lcc_cycle_t *cycle,
                 pp_source_t *source, pp_lateral_target_t *target, pp_lcc_path_t *path)
{
    pp_lcc_generate(cycle->source_state, source, cycle->in, cycle->old, target,
                    cycle->bias, cycle->config, path);
    pp_lateral_target_limits(source, target);
    pp_lcc_constrain(&state->continuity, cycle->source_state, source, target, cycle->old,
                     cycle->in, cycle->config, path);
}
