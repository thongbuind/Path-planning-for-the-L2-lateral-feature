#ifndef PP_LATERAL_TARGET_H
#define PP_LATERAL_TARGET_H

#include "offset.h"
#include "path_control.h"
#include "source_mode.h"

typedef struct {
    pp_offset_state_t offset;
    double unimpeded_speed;
    bool driving;
    bool recentering;
    bool held;
    bool override_last;
    bool intervention_last;
} pp_lateral_target_state_t;

typedef struct {
    pp_speed_profile_t speed;
    pp_curve_limit_t curve;
    double support[PP_TRAJECTORY_POINTS];
    double ay_need;
    double reserve_speed;
    double d_target;
    bool recentering;
    bool hold;
    bool force_start;
} pp_lateral_target_t;

void pp_lateral_target(pp_lateral_target_state_t *state, const pp_input_frame_t *in,
                       const pp_road_estimate_t *road, const pp_source_t *source, bool limited,
                       const pp_vehicle_config_t *vehicle, const pp_calibration_t *cal,
                       pp_lateral_target_t *out);

void pp_lateral_target_limits(const pp_source_t *source, pp_lateral_target_t *out);

#endif
