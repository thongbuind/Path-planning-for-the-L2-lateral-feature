#include "lcc_path.h"

#include <math.h>

#include "quintic_duration.h"

static void generate_normal(const pp_source_t *source, const pp_input_frame_t *in,
                             const pp_old_path_t *old, const pp_lateral_target_t *target, double bias,
                             const pp_core_state_t *config, pp_lcc_path_t *out)
{
    if (target->stationary) {
        pp_lcc_stationary_path(old, target, config->vehicle.wheelbase, out);
        return;
    }
    pp_path_start_t start;
    pp_start_path(&source->ref, in, old, bias, target->force_start, config->cal, &start);
    const pp_quintic_request_t request = {
        .ref = &source->ref, .start = &start.initial, .speed = &target->speed,
        .vehicle = &config->vehicle, .d_target = target->d_target, .recentering = target->recentering
    };
    out->valid = pp_quintic_duration(&request, config->cal, out->points, &out->samples);
}

void pp_lcc_generate(const pp_source_state_t *source_state, pp_source_t *source,
                      const pp_input_frame_t *in, const pp_old_path_t *old,
                      const pp_lateral_target_t *target, double bias,
                      const pp_core_state_t *config, pp_lcc_path_t *out)
{
    *out = (pp_lcc_path_t){0};
    if (!source->ref.valid) {
        return;
    }
    if (source->mode != PP_LCC_MODE_COAST) {
        generate_normal(source, in, old, target, bias, config, out);
        if (source->mode == PP_LCC_MODE_FOLLOW
            && (!out->valid || !pp_source_accept_follow(source_state, source, out->points,
                                                        config->cal, &config->vehicle))) {
            pp_source_fallback(source);
            out->valid = false;
        }
    }
    if (source->mode == PP_LCC_MODE_COAST) {
        if (target->force_start) {
            pp_lateral_target_t hold = *target;
            pp_path_start_t start;
            pp_start_path(&source->ref, in, old, bias, true, config->cal, &start);
            hold.d_target = target->hold ? start.measured.d : 0.0;
            generate_normal(source, in, old, &hold, bias, config, out);
        } else {
            pp_lcc_coast_path(old, target, config->vehicle.wheelbase, out);
        }
    }
}
