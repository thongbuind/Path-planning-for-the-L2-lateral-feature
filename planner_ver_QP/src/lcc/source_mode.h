#ifndef PP_SOURCE_MODE_H
#define PP_SOURCE_MODE_H

#include "follow.h"
#include "road.h"
#include "stitching.h"

typedef struct {
    pp_follow_state_t follow;
    pp_lcc_mode_t mode;
    double coast_s;
    double lost_s;
    double ambiguous_s;
    double last_width;
    double last_view_end;
} pp_source_state_t;

typedef struct {
    pp_reference_line_t ref;
    /* Chỉ dùng nếu path FOLLOW không còn nằm trong hành lang M1. */
    pp_reference_line_t coast;
    pp_lcc_mode_t mode;
    bool requested;
    bool lane_too_narrow;
    double travel_m;
} pp_source_t;

void pp_source_choose(pp_source_state_t *state, const pp_input_frame_t *in,
                      const pp_association_t *a, const pp_road_estimate_t *road,
                      const pp_old_path_t *old, const pp_calibration_t *cal,
                      const pp_vehicle_config_t *vehicle, pp_source_t *out);
bool pp_source_accept_follow(const pp_source_state_t *state, const pp_source_t *source,
                             const pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                             const pp_calibration_t *cal, const pp_vehicle_config_t *vehicle);
void pp_source_fallback(pp_source_t *source);
float pp_source_commit(pp_source_state_t *state, const pp_source_t *source, bool valid,
                       const pp_lead_target_t *lead);

#endif
