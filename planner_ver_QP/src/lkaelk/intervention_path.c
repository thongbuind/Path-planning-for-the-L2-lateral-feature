#include "intervention_path.h"

#include <math.h>
#include <stddef.h>
#include <string.h>

#include "input.h"
#include "output.h"
#include "pp_math.h"

#define PP_MARK_DTLE_ALLOW_M (0.3)
#define PP_CUT_PENALTY (1.0e3)  /* [m] Phạt ứng viên bị cắt (PP-TS-016). */

static void sample_profile(const pp_intervention_path_t *path, double elapsed, pp_lateral_path_t *out)
{
    for (uint32_t i = 0U; i < PP_TRAJECTORY_POINTS; i++) {
        const double t = elapsed + (double)i * PP_GRID_STEP_S;
        if (!path->two_phase || !(t >= path->profile.duration)) {
            pp_quintic_eval(&path->profile, t, &out->d[i], &out->d_dot[i], &out->d_ddot[i]);
            continue;
        }
        const double returning = t - path->profile.duration;
        if (path->two_speed && returning < path->fast_reversed.duration) {
            /* Đoạn về nhanh: q(T − τ), nên vận tốc đổi dấu. */
            const double tau = path->fast_reversed.duration - returning;
            pp_quintic_eval(&path->fast_reversed, tau, &out->d[i], &out->d_dot[i], &out->d_ddot[i]);
            out->d_dot[i] = -out->d_dot[i];
        } else {
            const double tau = path->two_speed ? returning - path->fast_reversed.duration : returning;
            pp_quintic_eval(&path->back, tau, &out->d[i], &out->d_dot[i], &out->d_ddot[i]);
        }
    }
}

/* Hãm chuyển động ra ngoài về vận tốc, gia tốc và jerk bằng không, rồi về tâm chậm để tránh vượt
 * tâm (PP-TS-026). */
/* Tỉ lệ giữa vận tốc ở điểm chuyển và vận tốc trung bình của đoạn về chậm (PP-TS-030). */
#define PP_TWO_SPEED_HANDOVER (1.5)

static double peak_jerk(const pp_quintic_t *q)
{
    const double vertex = (fabs(q->a[5]) > 0.0) ? pp_clamp(-q->a[4] / (5.0 * q->a[5]), 0.0, q->duration) : 0.0;
    const double times[3] = {0.0, vertex, q->duration};
    double peak = 0.0;
    for (uint32_t i = 0U; i < 3U; i++) {
        const double t = times[i];
        peak = fmax(peak, fabs((6.0 * q->a[3]) + (24.0 * q->a[4] * t) + (60.0 * q->a[5] * t * t)));
    }
    return peak;
}

static void build_path(pp_intervention_path_t *path, const pp_lateral_state_t *start, double sign,
                       double target, double duration, double t_return, double t_fast, double d_mid,
                       double jerk_max, double t_step)
{
    path->two_phase = false;
    path->two_speed = false;
    if ((sign * start->d_dot) <= 0.0) {
        /* Xe đã đi về phía tâm: một quintic, cùng thời lượng như V0 (T_return_object khi có xe
         * làn bên). */
        const double t_single = (t_fast > 0.0) ? t_fast : t_return;
        (void)pp_quintic_solve(start->d, start->d_dot, start->d_ddot, target, t_single, &path->profile);
    } else {
        const double peak = start->d + (0.4 * start->d_dot * duration)
                            + (0.05 * start->d_ddot * duration * duration);
        (void)pp_quintic_solve(start->d, start->d_dot, start->d_ddot, peak, duration, &path->profile);
        path->two_phase = true;
        const double mid = target + (sign * d_mid);
        if ((t_fast > 0.0) && (d_mid > 0.0) && ((sign * (peak - mid)) > 0.0)) {
            /* Về nhanh tới mid, giữ vận tốc hướng về tâm, rồi về chậm tới tâm: rời phía có xe làn
             * bên sớm (PP-SWR-088) mà không vượt qua tâm (PP-SWR-094). */
            const double v_mid = -sign * PP_TWO_SPEED_HANDOVER * d_mid / t_return;
            /* Đoạn về nhanh phải nằm trong giới hạn jerk. Nếu không, mọi candidate để lọt đoạn này
             * vào tầm path đều bị phạt và bước chọn đẩy nó ra ngoài tầm, tức là về muộn. */
            double t_leg = t_fast;
            (void)pp_quintic_solve(mid, -v_mid, 0.0, peak, t_leg, &path->fast_reversed);
            while ((peak_jerk(&path->fast_reversed) > jerk_max) && ((t_leg + t_step) <= t_return)) {
                t_leg += t_step;
                (void)pp_quintic_solve(mid, -v_mid, 0.0, peak, t_leg, &path->fast_reversed);
            }
            (void)pp_quintic_solve(mid, v_mid, 0.0, target, t_return, &path->back);
            path->two_speed = true;
            return;
        }
        (void)pp_quintic_solve(peak, 0.0, 0.0, target, t_return, &path->back);
    }
}

static double candidate_score(const pp_intervention_path_t *profile, const pp_reference_line_t *ref,
                              const pp_speed_profile_t *speed, const pp_function_limits_t *limits,
                              const pp_vehicle_config_t *vehicle, double sign, double allowed_crossing,
                              double crossing_d)
{
    pp_lateral_path_t lateral;
    pp_trajectory_point_t points[PP_TRAJECTORY_POINTS];
    pp_ref_samples_t refs;
    pp_path_check_t check;
    sample_profile(profile, 0.0, &lateral);
    if (!pp_output_points(ref, &lateral, speed, vehicle->wheelbase, points, &refs)) {
        return INFINITY;
    }
    pp_feasibility_check(points, &refs, &check);
    const double authority = fmax(check.ay_max / limits->ay_max,
        fmax(check.ay_add_max / limits->ay_add_max, check.jerk_max / limits->jerk_max));
    if (authority > 1.0) {
        return INFINITY;
    }
    /* Candidate đã bị T10 cắt không còn giữ điều kiện biên đã tối ưu. Kiểm jerk từng bước và tốc
     * độ vô lăng trước khi chọn. */
    pp_trajectory_point_t limited[PP_TRAJECTORY_POINTS];
    (void)memcpy(limited, points, sizeof(limited));
    const double cut = pp_feasibility_limit(limited, &refs, limits, vehicle) ? PP_CUT_PENALTY : 0.0;
    const double half = 0.5 * (ref->width - (double)vehicle->vehicle_width);
    double intrusion = 0.0;
    for (uint32_t i = 0U; i < PP_TRAJECTORY_POINTS; i++) {
        const pp_pose2d_t *pose = &points[i].pose;
        pp_ref_point_t foot;
        double front_d;
        pp_ref_project(ref, (double)pose->x + (double)vehicle->wheelbase * cos(pose->yaw),
                       (double)pose->y + (double)vehicle->wheelbase * sin(pose->yaw), &foot, &front_d);
        intrusion = fmax(intrusion, fmax((sign * front_d) - crossing_d - allowed_crossing,
                                        (-sign * front_d) - half));
    }
    return cut + intrusion;
}

static double crossing_limit(double half, double sign, double tlc, double lateral_speed,
                             double front_d)
{
    if (isfinite(tlc) && (sign * lateral_speed > 0.0)) {
        return fmin(half, (sign * front_d) + (sign * lateral_speed * fmax(0.0, tlc)));
    }
    return half;
}

void pp_intervention_begin(pp_intervention_path_t *path, const pp_intervention_request_t *req,
                           double tlc, uint64_t t0_us, const pp_reference_line_t *ref,
                           const pp_lateral_state_t *start, const pp_speed_profile_t *speed,
                           const pp_function_limits_t *limits, const pp_vehicle_config_t *vehicle,
                           const pp_calibration_t *cal, bool elk)
{
    const double sign = (req->side == PP_SIDE_LEFT) ? 1.0 : -1.0;
    const double half = 0.5 * (ref->width - (double)vehicle->vehicle_width);
    const double target = 0.0;
    const double max_duration = (double)cal->intervention_T_max;
    const double step = (double)cal->intervention_T_step;
    const double duration = fmin(elk ? (double)cal->T_elk : (double)cal->T_lka, max_duration);
    /* Khi xe làn bên sắp ngang hàng, ưu tiên rời phía đó sớm hơn (PP-SWR-088). */
    const bool object = elk && ((req->reason == PP_ELK_REASON_ONCOMING) || (req->reason == PP_ELK_REASON_OVERTAKING));
    /* Đoạn chậm luôn dài T_return; xe làn bên chỉ rút ngắn đoạn nhanh (PP-TS-030 V2). */
    const double t_return = (double)cal->T_return;
    const double t_fast = object ? (double)cal->T_return_object : 0.0;
    const double d_mid = (double)cal->d_return_object;
    path->start_us = t0_us;
    build_path(path, start, sign, target, duration, t_return, t_fast, d_mid, limits->jerk_max, step);
    const double allowed_crossing = elk ? 0.0 : PP_MARK_DTLE_ALLOW_M;
    pp_ref_point_t front;
    double front_d;
    pp_ref_project(ref, vehicle->wheelbase, 0.0, &front, &front_d);
    const double crossing_d = crossing_limit(half, sign, tlc, start->d_dot, front_d);
    double best = candidate_score(path, ref, speed, limits, vehicle, sign, allowed_crossing, crossing_d);
    const uint32_t count = (uint32_t)floor(max_duration / step);
    for (uint32_t n = 1U; (n <= count) && (best > 0.0); n++) {
        const double t = (double)n * step;
        pp_intervention_path_t candidate = *path;
        build_path(&candidate, start, sign, target, t, t_return, t_fast, d_mid, limits->jerk_max, step);
        const double score = candidate_score(&candidate, ref, speed, limits, vehicle, sign, allowed_crossing, crossing_d);
        if (score < best) {
            best = score;
            *path = candidate;
        }
    }
}

void pp_intervention_sample(const pp_intervention_path_t *path, uint64_t t0_us,
                            pp_lateral_path_t *out)
{
    const double elapsed = (t0_us >= path->start_us) ? (double)(t0_us - path->start_us) / PP_US_PER_S : 0.0;
    sample_profile(path, elapsed, out);
}

