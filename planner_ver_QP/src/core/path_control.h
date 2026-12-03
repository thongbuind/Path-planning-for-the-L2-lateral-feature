#ifndef PP_PATH_CONTROL_H
#define PP_PATH_CONTROL_H

#include "feasibility.h"
#include "input.h"
#include "stitching.h"

typedef struct {
    pp_previous_path_t previous;
    pp_limit_flag_t limit;
} pp_cont_feas_state_t;

typedef struct {
    pp_lateral_state_t measured;
    pp_lateral_state_t initial;
    bool from_vehicle;
} pp_path_start_t;

void pp_start_path(const pp_reference_line_t *ref, const pp_input_frame_t *in,
                   const pp_old_path_t *old, double bias, bool from_vehicle,
                   const pp_calibration_t *cal, pp_path_start_t *out);
void pp_previous_at_t0(const pp_previous_path_t *prev, const pp_input_frame_t *in,
                       double bias, pp_old_path_t *out);
double pp_continuity_limit(const pp_reference_line_t *ref, double reported_view_end);

typedef enum { PP_PATH_UNCHANGED, PP_PATH_CLIPPED, PP_PATH_CLIPPED_AFTER_BLEND } pp_constraint_result_t;

pp_constraint_result_t pp_constrain_path(pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                       const pp_ref_samples_t *samples, const pp_old_path_t *old,
                       const pp_function_limits_t *limits, const pp_vehicle_config_t *vehicle,
                       const pp_calibration_t *cal, double x_limit, double reserve_speed,
                       const double support[PP_TRAJECTORY_POINTS]);

#endif
