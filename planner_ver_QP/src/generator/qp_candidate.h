#ifndef PP_QP_CANDIDATE_H
#define PP_QP_CANDIDATE_H

#include "lcc_cycle.h"
#include "qp.h"

typedef struct {
    pp_qp_ws_t solution;
    uint64_t stamp_us;
    pp_lcc_mode_t mode;
    uint32_t lead_id;
    double d_target;
    bool valid;
} pp_qp_history_t;

typedef struct {
    pp_qp_history_t accepted;
    pp_qp_history_t trial;
    pp_qp_scratch_t scratch;
} pp_qp_generator_t;

pp_qp_status_t pp_qp_candidate(pp_qp_generator_t *state, const pp_lcc_cycle_t *cycle,
                                 const pp_source_t *source, const pp_lateral_target_t *target,
                                 const pp_function_limits_t *limits, pp_lcc_path_t *path);
void pp_qp_finish(pp_qp_generator_t *state, bool accept_trial);

#endif
