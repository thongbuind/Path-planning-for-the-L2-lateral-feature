#ifndef PP_LANE_HISTORY_H
#define PP_LANE_HISTORY_H

#include "pp_core.h"

typedef struct {
    pp_lane_model_t previous;
    double offset;
    double quadratic;
    double cubic;
    bool valid;
} pp_lane_history_t;

/* Reject a simultaneous camera-frame displacement of all four measured markings
 * across their common view. Compare capture frames before latency compensation. */
void pp_lane_history_correct(pp_lane_history_t *history, pp_lane_model_t *current,
                             pp_ego_motion_fn ego_motion, void *context,
                             const pp_calibration_t *cal);

typedef struct {
    pp_cubic_t anchor;
    double view_start;
    double view_end;
    pp_motion_t motion;
    uint64_t stamp_us;
    uint64_t capture_us;
    double rate;
    bool valid;
} pp_lane_yaw_t;

void pp_lane_correct_stitch_heading(pp_lane_yaw_t *state, pp_frame_t *f, uint64_t now_us, uint64_t capture_us,
                                const pp_calibration_t *cal);

typedef struct {
    bool valid;
    uint64_t stamp_us;
    double width;
    double rate;
    double projected_rate;
} pp_width_history_t;

bool pp_measured_lane_narrow(pp_width_history_t *history, const pp_lane_model_t *lane,
                             uint64_t now_us, double min_width, double lookahead_s,
                             const pp_calibration_t *cal);

#endif
