#ifndef PP_LCC_PATH_H
#define PP_LCC_PATH_H

#include "lcc_cycle.h"
#include "qp_candidate.h"

typedef struct {
    pp_cont_feas_state_t continuity;
    pp_qp_generator_t generator;
} pp_lcc_path_state_t;

void pp_lcc_plan(pp_lcc_path_state_t *state, const pp_lcc_cycle_t *cycle,
                 pp_source_t *source, pp_lateral_target_t *target, pp_lcc_path_t *path);

#endif
