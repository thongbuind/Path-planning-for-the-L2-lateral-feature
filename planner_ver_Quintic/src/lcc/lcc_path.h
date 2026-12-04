#ifndef PP_LCC_PATH_H
#define PP_LCC_PATH_H

#include "lcc_cycle.h"

typedef struct {
    pp_cont_feas_state_t continuity;
} pp_lcc_path_state_t;

void pp_lcc_plan(pp_lcc_path_state_t *state, const pp_lcc_cycle_t *cycle,
                 pp_source_t *source, pp_lateral_target_t *target, pp_lcc_path_t *path);

void pp_lcc_generate(const pp_source_state_t *source_state, pp_source_t *source,
                      const pp_input_frame_t *in, const pp_old_path_t *old,
                      const pp_lateral_target_t *target, double bias,
                      const pp_core_state_t *config, pp_lcc_path_t *out);
void pp_lcc_constrain(pp_cont_feas_state_t *state, const pp_source_state_t *source_state,
                       const pp_source_t *source, const pp_lateral_target_t *target,
                       const pp_old_path_t *old, const pp_input_frame_t *in,
                       const pp_core_state_t *config, pp_lcc_path_t *path);

#endif
