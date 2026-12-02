#include "curve_preview.h"

#include "feasibility.h"

#include <math.h>
#include <string.h>

/* A spatial grid rather than one global clothoid can represent a change of bend
 * inside the camera window. Keep a few cells behind the axle for latency. */
#define CELL_M (4.0)
#define BEHIND_M (12.0)
#define PRIOR_VARIANCE (1e-4)
#define CORRELATION (0.8)
#define SAMPLES (64U)

static void start_grid(pp_curve_preview_t *state)
{
    (void)memset(state, 0, sizeof(*state));
    const double rho2 = CORRELATION * CORRELATION;
    for (size_t i = 0U; i < PP_PREVIEW_N; ++i) {
        for (size_t j = 0U; j <= i; ++j) {
            const double lag = (double)(i - j);
            const double cov = PRIOR_VARIANCE * pow(CORRELATION, lag)
                               * (1.0 + lag * (1.0 - rho2) / (1.0 + rho2));
            state->covariance[i][j] = cov;
            state->covariance[j][i] = cov;
        }
    }
    state->ready = true;
}

static void shift_cell(pp_curve_preview_t *state)
{
    const size_t last = PP_PREVIEW_N - 1U;
    const double a = 2.0 * CORRELATION;
    const double b = -CORRELATION * CORRELATION;
    (void)memmove(state->curvature, state->curvature + 1, last * sizeof(double));
    state->curvature[last] = a * state->curvature[last - 1U] + b * state->curvature[last - 2U];
    for (size_t i = 0U; i < last; ++i) {
        (void)memcpy(state->covariance[i], &state->covariance[i + 1U][1], last * sizeof(double));
    }
    for (size_t i = 0U; i < last; ++i) {
        const double cov = a * state->covariance[i][last - 1U] + b * state->covariance[i][last - 2U];
        state->covariance[i][last] = cov;
        state->covariance[last][i] = cov;
    }
    const double innovation = PRIOR_VARIANCE * pow(1.0 + b, 3.0) / (1.0 - b);
    state->covariance[last][last] = a * state->covariance[last - 1U][last]
                                  + b * state->covariance[last - 2U][last] + innovation;
}

static void observe(pp_curve_preview_t *state, const double weights[PP_PREVIEW_N],
                    double value, double variance)
{
    double cov[PP_PREVIEW_N];
    double residual = value;
    double total = variance;
    for (size_t i = 0U; i < PP_PREVIEW_N; ++i) {
        residual -= weights[i] * state->curvature[i];
        cov[i] = 0.0;
        for (size_t j = 0U; j < PP_PREVIEW_N; ++j) {
            cov[i] += state->covariance[i][j] * weights[j];
        }
        total += weights[i] * cov[i];
    }
    if (!(total > 0.0) || !isfinite(residual)) {
        return;
    }
    for (size_t i = 0U; i < PP_PREVIEW_N; ++i) {
        const double gain = cov[i] / total;
        state->curvature[i] += gain * residual;
        for (size_t j = 0U; j < PP_PREVIEW_N; ++j) {
            state->covariance[i][j] -= gain * cov[j];
        }
    }
}

void pp_curve_preview_update(pp_curve_preview_t *state, const pp_reference_line_t *camera,
                             uint64_t stamp_us, double advance_m, const pp_calibration_t *cal)
{
    if (!camera->valid || camera->inferred || camera->coasting || camera->line_rejected[0]
        || camera->line_rejected[1] || !(advance_m >= 0.0 && advance_m < BEHIND_M)) {
        state->ready = false;
        return;
    }
    const double length = camera->view_end - camera->view_start;
    if (state->ready && stamp_us != state->stamp_us && fabs(length - state->view_length_m) > CELL_M) {
        state->ready = false;
    }
    const bool fresh = !state->ready || stamp_us != state->stamp_us;
    if (!state->ready) {
        start_grid(state);
    }
    state->phase_m += advance_m;
    state->distance_m = fmin(state->distance_m + advance_m, CELL_M * PP_PREVIEW_N);
    while (state->phase_m >= CELL_M) {
        shift_cell(state);
        state->phase_m -= CELL_M;
    }
    if (!fresh) {
        return;
    }
    state->stamp_us = stamp_us;
    state->view_length_m = length;
    const double mid = 0.5 * (camera->view_start + camera->view_end);
    const double half = 0.5 * (camera->view_end - camera->view_start);
    const unsigned samples = SAMPLES;
    const double dx = 2.0 * half / samples;
    /* The grid runs along the road, the camera fit along x. On a tilted line the two differ,
     * so place each sample at its arc length (PP-PR-132). */
    double s_start = 0.0;
    for (unsigned k = 0U; k < 8U; ++k) {
        const double x = camera->view_start * ((double)k + 0.5) / 8.0;
        const double y1 = pp_cubic_slope(&camera->centre, x);
        s_start += sqrt(1.0 + y1 * y1) * camera->view_start / 8.0;
    }
    double arc[SAMPLES];
    double tilt[SAMPLES];
    double s = s_start;
    for (unsigned j = 0U; j < samples; ++j) {
        const double u = (2.0 * ((double)j + 0.5) / samples) - 1.0;
        const double y1 = pp_cubic_slope(&camera->centre, mid + half * u);
        const double g = 1.0 + y1 * y1;
        arc[j] = s + 0.5 * sqrt(g) * dx;
        s += sqrt(g) * dx;
        tilt[j] = g * sqrt(g);
    }
    if (!(half >= 2.0 * CELL_M && camera->view_start >= -BEHIND_M
          && s < (PP_PREVIEW_N - 1U) * CELL_M - BEHIND_M - state->phase_m)) {
        state->ready = false;
        return;
    }
    /* For a cubic least-squares fit on [-1,1], integration by parts gives weights (1-u²)² and
     * u(1-u²)² on y'' for its centre bend and bend gradient. On the road y'' = kappa (1+y'²)^1.5,
     * so the tilt enters the weights: a circle seen at a large angle has a growing y'' but a
     * constant kappa (PP-PR-132). Each frame measures two weighted averages of the same grid. */
    double level[PP_PREVIEW_N] = {0};
    double gradient[PP_PREVIEW_N] = {0};
    for (unsigned j = 0U; j < samples; ++j) {
        const double u = (2.0 * ((double)j + 0.5) / samples) - 1.0;
        const double pos = (arc[j] + BEHIND_M + state->phase_m) / CELL_M;
        const size_t i = (size_t)pos;
        const double f = pos - (double)i;
        const double kernel = tilt[j] * (15.0 / (8.0 * samples)) * (1.0 - u * u) * (1.0 - u * u);
        level[i] += kernel * (1.0 - f);
        level[i + 1U] += kernel * f;
        gradient[i] += 7.0 * u * kernel * (1.0 - f);
        gradient[i + 1U] += 7.0 * u * kernel * f;
    }
    /* The noise floor is a curvature; at the middle it becomes y'' through the same tilt. */
    const double floor = cal->sigma_kappa_min * (double)cal->sigma_kappa_min
                         * tilt[samples / 2U] * tilt[samples / 2U];
    observe(state, level, pp_cubic_bend(&camera->centre, mid),
            floor + 4.0 * camera->var_c2 + 36.0 * mid * mid * camera->var_c3);
    observe(state, gradient, half * pp_cubic_third(&camera->centre),
            floor + 36.0 * half * half * camera->var_c3);
}

double pp_curve_preview_at(const pp_curve_preview_t *state, double distance_m)
{
    const double pos = (distance_m + state->phase_m + BEHIND_M) / CELL_M;
    if (!state->ready || !(pos >= 0.0 && pos < PP_PREVIEW_N - 1U)) {
        return 0.0;
    }
    const size_t i = (size_t)pos;
    return state->curvature[i] + (pos - (double)i) * (state->curvature[i + 1U] - state->curvature[i]);
}

bool pp_curve_preview_may_support(double lateral_error, double kappa, double speed_mps,
                                  const pp_calibration_t *cal)
{
    const bool inside = fabs(lateral_error) > cal->recenter_done && lateral_error * kappa > 0.0;
    return !inside || fabs(kappa) * speed_mps * speed_mps > PP_AYSMAX;
}

void pp_curve_preview_support(const pp_curve_preview_t *state, const pp_speed_profile_t *speed,
                              const pp_ref_samples_t *samples, const pp_calibration_t *cal,
                              double assistance[PP_TRAJECTORY_POINTS])
{
    const double cap = PP_AYSMAX - (0.5 * (double)cal->epsilon_ay);
    for (unsigned k = 0U; k < PP_TRAJECTORY_POINTS && samples->in_view[k]; ++k) {
        const double need = pp_curve_preview_at(state, speed->s[k]) * speed->v[k] * speed->v[k];
        assistance[k] = copysign(pp_clamp(2.0 * fabs(need) - PP_AYSMAX, 0.0, cap), need);
    }
    /* Work backwards to allow enough time to reach the requested assistance under the jerk limit. */
    for (unsigned k = PP_TRAJECTORY_POINTS - 1U; k > 0U; --k) {
        const double previous = assistance[k - 1U];
        const double step = PP_JERK_MAX_HWA * PP_GRID_STEP_S;
        if (assistance[k] > step && previous >= 0.0) {
            assistance[k - 1U] = fmax(previous, assistance[k] - step);
        } else if (assistance[k] < -step && previous <= 0.0) {
            assistance[k - 1U] = fmin(previous, assistance[k] + step);
        }
    }
}
