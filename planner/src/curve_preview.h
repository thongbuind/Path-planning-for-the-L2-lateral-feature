#ifndef PP_CURVE_PREVIEW_H
#define PP_CURVE_PREVIEW_H

#include "pp_path.h"
#include "reference_line.h"

#define PP_PREVIEW_N (38U)

typedef struct {
    double curvature[PP_PREVIEW_N];
    double covariance[PP_PREVIEW_N][PP_PREVIEW_N];
    double view_length_m;
    double phase_m;
    double distance_m;
    uint64_t stamp_us;
    bool ready;
} pp_curve_preview_t;

void pp_curve_preview_update(pp_curve_preview_t *state, const pp_reference_line_t *camera,
                             uint64_t stamp_us, double advance_m, const pp_calibration_t *cal);
double pp_curve_preview_at(const pp_curve_preview_t *state, double distance_m);

/* False when the car sits inside the bend, further off than recenter_done, and the
 * bend needs no more than aysmax: a curvature floor would then stop the path from
 * returning to the lane centre. lateral_error and kappa are positive to the left. */
bool pp_curve_preview_may_support(double lateral_error, double kappa, double speed_mps,
                                  const pp_calibration_t *cal);

/* Caller supplies a zero-filled array. Signed support is in m/s². The floor stops at
 * aysmax - epsilon_ay/2, as in pp_lcc, so the path can still stop an inward drift. */
void pp_curve_preview_support(const pp_curve_preview_t *state, const pp_speed_profile_t *speed,
                              const pp_ref_samples_t *samples, const pp_calibration_t *cal,
                              double assistance[PP_TRAJECTORY_POINTS]);

#endif
