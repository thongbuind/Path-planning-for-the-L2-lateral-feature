#ifndef PP_LCC_CYCLE_H
#define PP_LCC_CYCLE_H

#include "instance.h"
#include "lateral_target.h"

typedef struct {
    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS];
    pp_ref_samples_t samples;
    bool valid;
} pp_lcc_path_t;

typedef struct {
    const pp_source_state_t *source_state;
    const pp_input_frame_t *in;
    const pp_old_path_t *old;
    const pp_core_state_t *config;
    const pp_association_t *association;
    double bias;
    uint64_t previous_stamp_us;
} pp_lcc_cycle_t;

void pp_lcc_stationary_path(const pp_old_path_t *old, const pp_lateral_target_t *target,
                            double wheelbase, pp_lcc_path_t *path);

void pp_lcc_coast_path(const pp_old_path_t *old, const pp_lateral_target_t *target,
                        double wheelbase, pp_lcc_path_t *out);

#endif
