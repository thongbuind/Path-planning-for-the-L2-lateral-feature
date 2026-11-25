#ifndef PP_CURVE_PREVIEW_H
#define PP_CURVE_PREVIEW_H

#include "pp_path.h"
#include "reference_line.h"

#define PP_PREVIEW_N (38U)

typedef struct {
    double curvature[PP_PREVIEW_N];
    double covariance[PP_PREVIEW_N][PP_PREVIEW_N];
    double phase_m;
    double distance_m;
    uint64_t stamp_us;
    bool ready;
} pp_curve_preview_t;

void pp_curve_preview_update(pp_curve_preview_t *state, const pp_reference_line_t *camera,
                             uint64_t stamp_us, double advance_m, const pp_calibration_t *cal);
double pp_curve_preview_at(const pp_curve_preview_t *state, double distance_m);

/* Caller supplies a zero-filled array. Signed support is in m/s². */
void pp_curve_preview_support(const pp_curve_preview_t *state, const pp_speed_profile_t *speed,
                              const pp_ref_samples_t *samples, double assistance[PP_TRAJECTORY_POINTS]);

#endif
