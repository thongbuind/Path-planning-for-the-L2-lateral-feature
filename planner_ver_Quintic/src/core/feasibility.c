#include "feasibility.h"

#include <math.h>
#include <string.h>

#include "pp_math.h"

#define PP_MIN_SPEED_MPS (1.0)
#define PP_CHANGED_KAPPA (1.0e-9)
#define PP_CURVE_STEP_M (2.0)
#define PP_CURVE_MAX_STEPS (200U)  /* Giới hạn khối lượng tính trong tối đa 400 m. */
#define PP_KAPPA_FLOOR (1.0e-5)
/* Chừa biên nhỏ để làm tròn float32 không đẩy kết quả vượt giới hạn. */
#define PP_LIMIT_SCALE (1.0 - 1.0e-6)

pp_function_limits_t pp_hwa_path_limits(const pp_calibration_t *cal, bool limit_reached)
{
    const double margin = limit_reached ? 0.0 : (double)cal->ay_margin_hwa;
    const pp_function_limits_t limits = {PP_AYSMAX + margin, PP_JERK_MAX_HWA, 0.0, 0.0};
    return limits;
}

void pp_feasibility_check(const pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                          const pp_ref_samples_t *ref, pp_path_check_t *out)
{
    double ay[PP_TRAJECTORY_POINTS];
    const uint32_t window = (uint32_t)lround(PP_JERK_WINDOW_S / PP_GRID_STEP_S);
    (void)memset(out, 0, sizeof(*out));

    for (uint32_t k = 0U; k < PP_TRAJECTORY_POINTS; k++) {
        const double v = (double)points[k].longitudinal_velocity_mps;
        const double need = v * v * ref->kappa[k];
        ay[k] = v * v * (double)points[k].curvature;
        out->ay_max = fmax(out->ay_max, fabs(ay[k]));
        out->ay_add_max = fmax(out->ay_add_max, fabs(ay[k] - need));
        if (ref->in_view[k]) {
            out->ay_need_max = fmax(out->ay_need_max, fabs(need));
        }
    }
    for (uint32_t k = 0U; (k + window) < PP_TRAJECTORY_POINTS; k++) {
        const double mean = (ay[k + window] - ay[k]) / ((double)window * PP_GRID_STEP_S);
        out->jerk_max = fmax(out->jerk_max, fabs(mean));
    }
}

static void curvature_interval(double kappa_ref, double v, double limit, bool near_and_observed,
                               const pp_function_limits_t *limits, double *lo, double *hi)
{
    *lo = -limit;
    *hi = limit;
    if (limits->ay_add_max > 0.0) {
        const double band = PP_LIMIT_SCALE * limits->ay_add_max / (v * v);
        const double lower = fmax(-limit, kappa_ref - band);
        const double upper = fmin(limit, kappa_ref + band);
        if (lower <= upper) {
            *lo = lower;
            *hi = upper;
        } else {
            *lo = pp_clamp(kappa_ref, -limit, limit);
            *hi = *lo;
        }
    } else if (near_and_observed && (limits->ay_support > 0.0) && (fabs(kappa_ref) * v * v > PP_AYSMAX)) {
        /* Khi vào cua, trợ giúp PP-SWR-006 vẫn chịu giới hạn góc vô lăng, jerk và tốc độ vô lăng. */
        const double support = fmin(limit, limits->ay_support / (v * v));
        if (kappa_ref > 0.0) {
            *lo = support;
        } else {
            *hi = -support;
        }
    }
}

static void apply_support_floor(double ay, double speed, double *lo, double *hi)
{
    const double kappa = pp_clamp(ay / (speed * speed), *lo, *hi);
    if (ay > 0.0) {
        *lo = kappa;
    } else if (ay < 0.0) {
        *hi = kappa;
    }
}

bool pp_feasibility_limit(pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                          const pp_ref_samples_t *ref, const pp_function_limits_t *limits,
                          const pp_vehicle_config_t *vehicle)
{
    return pp_feasibility_limit_candidate(points, ref, limits, vehicle, 0.0, NULL);
}

typedef struct {
    double wheelbase;
    double wheel_step;
    double jerk_step;
    double v2[PP_TRAJECTORY_POINTS];
    double cap[PP_TRAJECTORY_POINTS];
} pp_feasible_band_t;

static double curvature_from_ay(double ay, double v2, double at_rest)
{
    return v2 > 0.0 ? ay / v2 : at_rest;
}

/* Lan truyền giới hạn từ cuối lưới. Vì mỗi khoảng đối xứng và chứa 0, mọi độ cong
 * trong khoảng tại k đều có ít nhất một giá trị hợp lệ ở k + 1. */
static void feasible_band(const pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                           const pp_function_limits_t *limits, const pp_vehicle_config_t *vehicle,
                           pp_feasible_band_t *band)
{
    band->wheelbase = (double)vehicle->wheelbase;
    band->wheel_step = PP_LIMIT_SCALE * ((double)vehicle->max_steering_wheel_rate
                       / (double)vehicle->steering_ratio) * PP_GRID_STEP_S;
    band->jerk_step = PP_LIMIT_SCALE * limits->jerk_max * PP_GRID_STEP_S;
    const double max_angle = fmin((double)vehicle->max_wheel_angle, atan2(1.0, 0.0));
    const double kappa_wheel = tan(max_angle) / band->wheelbase;
    for (size_t k = PP_TRAJECTORY_POINTS; k-- > 0U;) {
        const double v = (double)points[k].longitudinal_velocity_mps;
        band->v2[k] = v * v;
        band->cap[k] = PP_LIMIT_SCALE * fmin(limits->ay_max / fmax(band->v2[k], 1.0), kappa_wheel);
        if (k + 1U < PP_TRAJECTORY_POINTS) {
            const double next = band->cap[k + 1U];
            /* atan(wheelbase * kappa) có hệ số Lipschitz bằng wheelbase.
             * Dùng cận tuyến tính để bảo đảm hai khoảng jerk và lái giao nhau ở bước sau. */
            const double turn_step = band->wheel_step / band->wheelbase;
            const double ay = band->v2[k + 1U] * next + band->jerk_step;
            const double jerk = curvature_from_ay(ay, band->v2[k], INFINITY);
            const double dv2 = fabs(band->v2[k] - band->v2[k + 1U]);
            const double compatible = curvature_from_ay(
                band->jerk_step + band->v2[k + 1U] * turn_step, dv2, INFINITY);
            band->cap[k] = fmin(band->cap[k], fmin(compatible, fmin(next + turn_step, jerk)));
        }
    }
}

static void reachable_from_previous(const pp_feasible_band_t *band, size_t k, double previous,
                                    double *lo, double *hi)
{
    const double last_angle = atan(band->wheelbase * previous);
    const double last_ay = band->v2[k - 1U] * previous;
    const double angle_lo = last_angle - band->wheel_step;
    const double angle_hi = last_angle + band->wheel_step;
    const double right_angle = atan2(1.0, 0.0);
    const double steer_lo = angle_lo > -right_angle ? tan(angle_lo) / band->wheelbase : -INFINITY;
    const double steer_hi = angle_hi < right_angle ? tan(angle_hi) / band->wheelbase : INFINITY;
    const double jerk_lo = curvature_from_ay(last_ay - band->jerk_step, band->v2[k], -INFINITY);
    const double jerk_hi = curvature_from_ay(last_ay + band->jerk_step, band->v2[k], INFINITY);
    *lo = fmax(*lo, fmax(steer_lo, jerk_lo));
    *hi = fmin(*hi, fmin(steer_hi, jerk_hi));
    /* Các cận có thể lệch vài ULP khi hai khoảng chỉ chạm nhau. */
    *lo = fmin(*lo, *hi);
}

static double preferred_curvature(const pp_trajectory_point_t *point, double ref_kappa,
                                   bool observed, const pp_function_limits_t *limits,
                                   const pp_feasible_band_t *band, size_t k,
                                   double cruise_speed, const double *support)
{
    const double wanted = (double)point->curvature;
    const double actual_v = (double)point->longitudinal_velocity_mps;
    const double v = fmax(actual_v, PP_MIN_SPEED_MPS);
    double lo;
    double hi;
    curvature_interval(ref_kappa, v, band->cap[k], observed && point->time_from_start <= 1.0F,
                        limits, &lo, &hi);
    if (support != NULL) {
        apply_support_floor(support[k], v, &lo, &hi);
    }
    const double reserve = k > 0U && cruise_speed > v
        ? PP_LIMIT_SCALE * limits->ay_max / (cruise_speed * cruise_speed) : INFINITY;
    return pp_clamp(pp_clamp(wanted, -reserve, reserve), lo, hi);
}

bool pp_feasibility_limit_candidate(pp_trajectory_point_t points[PP_TRAJECTORY_POINTS],
                          const pp_ref_samples_t *ref, const pp_function_limits_t *limits,
                          const pp_vehicle_config_t *vehicle, double cruise_speed,
                          const double support[PP_TRAJECTORY_POINTS])
{
    const double dt = PP_GRID_STEP_S;
    const double wheelbase = (double)vehicle->wheelbase;
    pp_feasible_band_t band;
    feasible_band(points, limits, vehicle, &band);
    double kappa[PP_TRAJECTORY_POINTS];
    uint32_t first_changed = PP_TRAJECTORY_POINTS;

    for (uint32_t k = 0U; k < PP_TRAJECTORY_POINTS; ++k) {
        double lo = -band.cap[k];
        double hi = band.cap[k];
        if (k > 0U) {
            reachable_from_previous(&band, k, kappa[k - 1U], &lo, &hi);
        }
        const double wanted = preferred_curvature(&points[k], ref->kappa[k], ref->in_view[k],
                                                   limits, &band, k, cruise_speed, support);
        kappa[k] = pp_clamp(wanted, lo, hi);
        if (fabs(kappa[k] - (double)points[k].curvature) > PP_CHANGED_KAPPA) {
            first_changed = (first_changed == PP_TRAJECTORY_POINTS) ? k : first_changed;
        }
    }
    if (first_changed == 0U) {
        points[0].curvature = (float)kappa[0];
        points[0].heading_rate_rps = (float)((double)points[0].longitudinal_velocity_mps * kappa[0]);
        points[0].front_wheel_angle_rad = (float)atan(wheelbase * kappa[0]);
        first_changed = 1U;  /* Giữ pose tại t = 0. */
    }
    for (uint32_t k = first_changed; k < PP_TRAJECTORY_POINTS; k++) {
        const pp_trajectory_point_t *a = &points[k - 1U];
        pp_trajectory_point_t *b = &points[k];
        const double v = (double)b->longitudinal_velocity_mps;
        const double ds = 0.5 * ((double)a->longitudinal_velocity_mps + v) * dt;
        const double yaw_a = (double)a->pose.yaw;
        const double yaw_b = yaw_a + (0.5 * (kappa[k - 1U] + kappa[k]) * ds);
        const double mid = 0.5 * (yaw_a + yaw_b);
        b->pose.x = (float)((double)a->pose.x + (ds * cos(mid)));
        b->pose.y = (float)((double)a->pose.y + (ds * sin(mid)));
        b->pose.yaw = (float)atan2(sin(yaw_b), cos(yaw_b));
        b->curvature = (float)kappa[k];
        b->heading_rate_rps = (float)(v * kappa[k]);
        b->front_wheel_angle_rad = (float)atan(wheelbase * kappa[k]);
        b->lateral_velocity_mps = (float)(v * sin(yaw_b - ref->theta[k]));
    }
    return first_changed < PP_TRAJECTORY_POINTS;
}

void pp_limit_flag_reset(pp_limit_flag_t *flag)
{
    (void)memset(flag, 0, sizeof(*flag));
}

void pp_limit_flag_update(pp_limit_flag_t *flag, double ay_need_max, double ay_limit,
                          const pp_calibration_t *cal, double cycle_s)
{
    /* Dung sai tránh thêm một chu kỳ vì 0.2F lớn hơn 0.2. */
    const double wanted = ceil(((0.5 * (double)cal->T_flag) / cycle_s) - 1.0e-6);
    const uint8_t cycles = (wanted < 1.0) ? 1U : ((wanted > 255.0) ? 255U : (uint8_t)wanted);
    const double band = (double)cal->delta_ay;

    if (!flag->reached) {
        flag->on_cycles = (ay_need_max > (ay_limit + band))
                          ? (uint8_t)((flag->on_cycles < 255U) ? (flag->on_cycles + 1U) : 255U) : 0U;
        if (flag->on_cycles >= cycles) {
            flag->reached = true;
            flag->on_cycles = 0U;
        }
    } else {
        flag->off_cycles = (ay_need_max < (ay_limit - band))
                           ? (uint8_t)((flag->off_cycles < 255U) ? (flag->off_cycles + 1U) : 255U) : 0U;
        if (flag->off_cycles >= cycles) {
            flag->reached = false;
            flag->off_cycles = 0U;
        }
    }
}

void pp_curve_limit(const pp_reference_line_t *ref, double ay_limit, pp_curve_limit_t *out)
{
    pp_ref_walker_t walker;
    pp_ref_point_t p;
    (void)memset(out, 0, sizeof(*out));
    pp_ref_walk_begin(&walker, ref, &p);
    out->kappa_max = fabs(p.kappa);

    for (uint32_t i = 1U; (i <= PP_CURVE_MAX_STEPS) && !walker.on_arc; i++) {
        const double s = (double)i * PP_CURVE_STEP_M;
        pp_ref_walk_to(&walker, s, &p);
        if (!walker.on_arc && (fabs(p.kappa) > out->kappa_max)) {
            out->kappa_max = fabs(p.kappa);
            out->distance = s;
        }
    }
    out->v_max = sqrt(ay_limit / fmax(out->kappa_max, PP_KAPPA_FLOOR));
}

double pp_ay_need_max(const pp_reference_line_t *ref, const pp_speed_profile_t *speed)
{
    pp_ref_walker_t walker;
    pp_ref_point_t p;
    double need = 0.0;
    pp_ref_walk_begin(&walker, ref, &p);
    for (uint32_t k = 0U; (k < PP_TRAJECTORY_POINTS) && !walker.on_arc; k++) {
        pp_ref_walk_to(&walker, speed->s[k], &p);
        if (!walker.on_arc) {
            need = fmax(need, speed->v[k] * speed->v[k] * fabs(p.kappa));
        }
    }
    return need;
}
