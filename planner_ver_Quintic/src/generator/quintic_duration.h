#ifndef PP_QUINTIC_DURATION_H
#define PP_QUINTIC_DURATION_H

#include "feasibility.h"
#include "lateral_state.h"

typedef struct {
    const pp_reference_line_t *ref;
    const pp_lateral_state_t *start;
    const pp_speed_profile_t *speed;
    const pp_vehicle_config_t *vehicle;
    double d_target;
    bool recentering;
} pp_quintic_request_t;

bool pp_quintic_duration(const pp_quintic_request_t *in, const pp_calibration_t *cal,
                         pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                         pp_ref_samples_t *samples);

#endif
