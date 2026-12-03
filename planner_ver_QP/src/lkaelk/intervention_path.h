#ifndef PP_INTERVENTION_PATH_H
#define PP_INTERVENTION_PATH_H

#include "feasibility.h"
#include "quintic.h"
#include "selection.h"

typedef struct {
    pp_quintic_t profile;
    pp_quintic_t back;
    bool two_phase;
    /* PP-TS-030 V2: đoạn về nhanh lưu dạng đảo thời gian, rồi `back` là đoạn về chậm. */
    pp_quintic_t fast_reversed;
    bool two_speed;
    uint64_t start_us;
} pp_intervention_path_t;

void pp_intervention_begin(pp_intervention_path_t *path, const pp_intervention_request_t *req,
                           double tlc, uint64_t t0_us, const pp_reference_line_t *ref,
                           const pp_lateral_state_t *start, const pp_speed_profile_t *speed,
                           const pp_function_limits_t *limits, const pp_vehicle_config_t *vehicle,
                           const pp_calibration_t *cal, bool elk);
void pp_intervention_sample(const pp_intervention_path_t *path, uint64_t t0_us,
                            pp_lateral_path_t *out);

#endif
