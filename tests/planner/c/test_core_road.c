/* Reference line qua T1, T2 và phần hình học: lane model báo đổi làn trên đường thẳng nhiều làn, và
 * xe chạy giữa làn trên đường cong một làn. Các đường này tự dựng, không lấy từ kịch bản benchmark. */
#include <math.h>
#include <string.h>

#include "pp_core.h"
#include "pp_math.h"
#include "pp_test.h"

#define START_US (10000000ULL)
#define LATENCY_US (50000ULL)
#define CYCLES (400U)
#define LANE_M (3.5)
#define SPEED_MPS (20.0)
#define CHANGE_START_S (3.0)
#define CHANGE_TIME_S (4.0)
#define PI (3.14159265358979323846)

typedef struct {
    double side;             /* 1: xe sang trái, -1: sang phải, 0: giữ làn. */
    uint32_t flag_late;      /* Cờ đổi làn trễ bấy nhiêu frame. */
    double false_from;       /* Khoảng thời gian lane model báo nhầm làn bên. */
    double false_until;
    double check_from;       /* Chỉ chấm từ lúc này. */
} case_t;

static const case_t *current;
static pp_core_state_t core;

static double seconds(uint64_t t_us)
{
    return ((double)t_us - (double)START_US) / PP_US_PER_S;
}

static double offset_at(double t)
{
    const double u = pp_clamp((t - CHANGE_START_S) / CHANGE_TIME_S, 0.0, 1.0);
    return current->side * LANE_M * 0.5 * (1.0 - cos(PI * u));
}

static double heading_at(double t)
{
    return atan((offset_at(t + 1.0e-4) - offset_at(t - 1.0e-4)) / (2.0e-4 * SPEED_MPS));
}

static void ego_motion(void *context, const pp_ego_motion_request_t *request,
                       pp_ego_motion_response_t *response)
{
    (void)context;
    const double t1 = seconds(request->t1_us);
    const double t2 = seconds(request->t2_us);
    const double psi = heading_at(t1);
    const double x = SPEED_MPS * (t2 - t1);
    const double y = offset_at(t2) - offset_at(t1);
    response->valid = true;
    response->dx = (float)((cos(psi) * x) + (sin(psi) * y));
    response->dy = (float)((-sin(psi) * x) + (cos(psi) * y));
    response->dyaw = (float)(heading_at(t2) - psi);
}

/* Làn mà lane model gán cho xe lúc chụp, tính theo số làn từ làn ban đầu. */
static int reported_lane(double t)
{
    const bool wrong = (t >= current->false_from) && (t < current->false_until);
    return (int)lround(offset_at(t) / LANE_M) + (wrong ? 1 : 0);
}

static pp_lane_model_t lane_model(uint64_t stamp_us)
{
    const double t = seconds(stamp_us);
    const double period = (double)PP_PLANNER_PERIOD_US / PP_US_PER_S;
    const double flag_t = t - ((double)current->flag_late * period);
    const int moved = reported_lane(flag_t) - reported_lane(flag_t - period);
    const double psi = heading_at(t);
    pp_lane_model_t model;
    (void)memset(&model, 0, sizeof(model));
    model.header.stamp_us = stamp_us;
    model.header.valid = true;
    model.lane_width = (float)LANE_M;
    model.lane_change = (moved == 0) ? PP_SIDE_NONE : ((moved > 0) ? PP_SIDE_LEFT : PP_SIDE_RIGHT);
    for (uint32_t i = 0U; i < PP_LANE_LINES; i++) {
        pp_lane_line_t *line = &model.lines[i];
        const double across = (((double)reported_lane(t) + 1.5 - (double)i) * LANE_M) - offset_at(t);
        line->c0 = (float)(across / cos(psi));
        line->c1 = (float)(-tan(psi));
        line->c3 = 1.0e-9F;
        line->variance[0] = 9.0e-4F;
        line->variance[1] = 4.0e-6F;
        line->variance[2] = 1.0e-8F;
        line->variance[3] = 1.0e-12F;
        line->view_range_end = 80.0F;
        line->confidence = 0.9F;
        line->status = PP_LINE_STATUS_MEASURED;
    }
    for (uint32_t i = 0U; i < PP_ROAD_EDGES; i++) {
        model.road_edges[i].status = PP_LINE_STATUS_LOST;
    }
    return model;
}

static void init_core(const case_t *sc)
{
    static const pp_vehicle_config_t vehicle = {2.9F, 1.45F, 1.9F, 15.0F, 0.61F, 6.0F, 0.05F};
    current = sc;
    PP_CHECK(pp_core_init(&core, sizeof(core), sizeof(core), 1U, &vehicle) == PP_INIT_RESULT_OK);
}

/* Sai số lớn nhất của tâm làn tại xe so với làn truth. Số chu kỳ không có đường trả qua lost. */
static double worst_error(const case_t *sc, int (*truth)(double t), uint32_t *lost)
{
    double worst = 0.0;
    *lost = 0U;
    init_core(sc);
    for (uint32_t k = 0U; k < CYCLES; k++) {
        const uint64_t t0_us = START_US + ((uint64_t)k * PP_PLANNER_PERIOD_US);
        const pp_lane_model_t model = lane_model(t0_us - LATENCY_US);
        pp_speed_signals_t speed;
        pp_imu_signals_t imu;
        pp_usable_inputs_t in;
        pp_frame_t frame;
        (void)memset(&speed, 0, sizeof(speed));
        (void)memset(&imu, 0, sizeof(imu));
        (void)memset(&in, 0, sizeof(in));
        speed.speed_mps = (float)SPEED_MPS;
        speed.direction = PP_DIRECTION_FORWARD;
        in.lane_model = &model;
        in.speed = &speed;
        in.imu = &imu;
        pp_core_frame(&core, &in, t0_us, false, ego_motion, NULL, &frame);
        if (seconds(t0_us) < sc->check_from) {
            continue;
        }
        if (!frame.ref.valid) {
            (*lost)++;
            continue;
        }
        const double t = seconds(t0_us);
        const double centre = (((double)truth(t) * LANE_M) - offset_at(t)) / cos(heading_at(t));
        worst = fmax(worst, fabs(frame.ref.centre.c[0] - centre));
    }
    return worst;
}

/* Làn lane model báo trong frame planner đang dùng. */
static int lane_in_use(double t)
{
    return reported_lane(t - ((double)LATENCY_US / PP_US_PER_S));
}

static void test_driver_changes_lane(double side)
{
    const case_t sc = {side, 0U, INFINITY, INFINITY, 1.0};
    uint32_t lost = 0U;
    PP_CHECK(worst_error(&sc, lane_in_use, &lost) < 0.1);
    PP_CHECK(lost == 0U);
}

/* Xe qua vạch lúc 5 s. Cờ trễ một frame nên chỉ chấm sau khi cờ đã đến. */
static void test_late_flag(double side)
{
    const case_t sc = {side, 1U, INFINITY, INFINITY, 5.5};
    uint32_t lost = 0U;
    PP_CHECK(worst_error(&sc, lane_in_use, &lost) < 0.1);
    PP_CHECK(lost == 0U);
}

#if PP_USE_ROAD_ESTIMATOR
static int first_lane(double t)
{
    (void)t;
    return 0;
}

static void test_false_lane_change_is_not_followed(void)
{
    const case_t sc = {0.0, 0U, 4.0, 4.5, 1.0};
    uint32_t lost = 0U;
    PP_CHECK(worst_error(&sc, first_lane, &lost) < 0.1);
    PP_CHECK(lost == 0U);
    PP_CHECK(core.road_change == PP_SIDE_NONE);
}
#endif

#define STEP_M (0.05)
#define POINTS (6000U)
#define FIT_POINTS (40U)
#define VARIANCE_C0 (9.0e-4F)
#define MIN_LINE_M (3.5)

typedef struct {
    double (*kappa)(double s);
    double (*left_extra)(double s);   /* Độ lệch thêm của vạch so với song song. */
    double (*right_extra)(double s);
    double v;
    double start;                     /* Tầm nhìn. */
    double end;
    double left_until;                /* Từ vị trí này của xe, lane model không còn vạch trái. */
    double right_until;
    uint32_t cycles;
    double left_stop;                 /* Vạch hết ở s này (0: không hết). */
    double right_stop;
    double resume;                    /* Vạch đã hết có lại từ s này (0: không có lại). */
    bool outer;                       /* Lane model thấy cả hai vạch làn bên, song song với làn. */
} scene_t;

typedef struct {
    uint32_t flared[2];               /* Số chu kỳ T2 đánh dấu vạch loe. */
    uint32_t rejected;
    uint32_t inferred;
    uint32_t held;
    uint32_t coasted;
    uint32_t lost;
    uint32_t road_lost;               /* Số chu kỳ V6 bỏ đường vì không được bắt đầu lại. */
    bool last_valid;
    double worst;                     /* Lệch lớn nhất của xe so với đường planner dùng. */
} result_t;

static const scene_t *scene_now;
static double road_x[POINTS];
static double road_y[POINTS];
static double road_theta[POINTS];

static double none(double s)
{
    (void)s;
    return 0.0;
}

static void build_road(const scene_t *sc)
{
    scene_now = sc;
    road_x[0] = 0.0;
    road_y[0] = 0.0;
    road_theta[0] = 0.0;
    for (uint32_t i = 1U; i < POINTS; i++) {
        const double k = sc->kappa(((double)i - 0.5) * STEP_M);
        const double middle = road_theta[i - 1U] + (0.5 * k * STEP_M);
        road_theta[i] = road_theta[i - 1U] + (k * STEP_M);
        road_x[i] = road_x[i - 1U] + (STEP_M * cos(middle));
        road_y[i] = road_y[i - 1U] + (STEP_M * sin(middle));
    }
}

/* Xe chạy đúng tâm làn. */
static void pose_at(double t, double *x, double *y, double *yaw)
{
    const double pos = (scene_now->v * t) / STEP_M;
    const size_t i = (size_t)pos;
    const double f = pos - (double)i;
    *x = road_x[i] + (f * (road_x[i + 1U] - road_x[i]));
    *y = road_y[i] + (f * (road_y[i + 1U] - road_y[i]));
    *yaw = road_theta[i] + (f * (road_theta[i + 1U] - road_theta[i]));
}

static void scene_motion(void *context, const pp_ego_motion_request_t *request,
                         pp_ego_motion_response_t *response)
{
    (void)context;
    double x1;
    double y1;
    double yaw1;
    double x2;
    double y2;
    double yaw2;
    pose_at(seconds(request->t1_us) + 1.0, &x1, &y1, &yaw1);
    pose_at(seconds(request->t2_us) + 1.0, &x2, &y2, &yaw2);
    response->valid = true;
    response->dx = (float)((cos(yaw1) * (x2 - x1)) + (sin(yaw1) * (y2 - y1)));
    response->dy = (float)((-sin(yaw1) * (x2 - x1)) + (cos(yaw1) * (y2 - y1)));
    response->dyaw = (float)(yaw2 - yaw1);
}

/* Khớp cubic bình phương tối thiểu trên các điểm cách đều theo x, như camera. */
static void see_line(pp_lane_line_t *line, double t, double offset, double (*extra)(double s), double stop)
{
    double x0;
    double y0;
    double yaw;
    pose_at(t, &x0, &y0, &yaw);
    const double here = scene_now->v * t;
    double start = scene_now->start;
    double end = (stop > 0.0) ? fmin(scene_now->end, stop - here) : scene_now->end;
    if ((stop > 0.0) && ((end - start) < MIN_LINE_M)) {
        start = (scene_now->resume > 0.0) ? fmax(scene_now->start, scene_now->resume - here) : INFINITY;
        end = scene_now->end;
    }
    if ((end - start) < MIN_LINE_M) {
        return;
    }
    pp_cubic_fit_t fit;
    pp_cubic_t poly;
    pp_cubic_fit_begin(&fit, start, end);
    uint32_t next = 0U;
    double last_x = INFINITY;
    double last_y = 0.0;
    const double from = fmax(0.0, (scene_now->v * t) - 8.0);
    for (size_t i = (size_t)lround(from / STEP_M); (i < POINTS) && (next < FIT_POINTS); i++) {
        const double o = offset + extra((double)i * STEP_M);
        const double px = road_x[i] - (o * sin(road_theta[i])) - x0;
        const double py = road_y[i] + (o * cos(road_theta[i])) - y0;
        const double x = (cos(yaw) * px) + (sin(yaw) * py);
        const double y = (-sin(yaw) * px) + (cos(yaw) * py);
        while (next < FIT_POINTS) {
            const double want = start + ((end - start) * ((double)next + 0.5) / (double)FIT_POINTS);
            if ((want > x) || (want < last_x)) {
                break;
            }
            pp_cubic_fit_add(&fit, want, last_y + ((y - last_y) * (want - last_x) / (x - last_x)));
            next++;
        }
        last_x = x;
        last_y = y;
    }
    PP_CHECK(next == FIT_POINTS);
    PP_CHECK(pp_cubic_fit_solve(&fit, &poly));
    line->c0 = (float)poly.c[0];
    line->c1 = (float)poly.c[1];
    line->c2 = (float)poly.c[2];
    line->c3 = (float)poly.c[3];
    line->variance[0] = VARIANCE_C0;
    line->variance[1] = 4.0e-6F;
    line->view_range_start = (float)start;
    line->view_range_end = (float)end;
    line->confidence = 0.9F;
    line->status = PP_LINE_STATUS_MEASURED;
}

static result_t drive(const scene_t *sc)
{
    static const case_t unused = {0.0, 0U, INFINITY, INFINITY, 0.0};
    result_t r;
    (void)memset(&r, 0, sizeof(r));
    init_core(&unused);
    build_road(sc);
    for (uint32_t k = 0U; k < sc->cycles; k++) {
        const uint64_t t0_us = START_US + ((uint64_t)k * PP_PLANNER_PERIOD_US);
        const double seen_t = seconds(t0_us - LATENCY_US) + 1.0;
        const double seen_s = sc->v * seen_t;
        pp_lane_model_t model;
        pp_speed_signals_t speed;
        pp_imu_signals_t imu;
        pp_usable_inputs_t in;
        pp_frame_t frame;
        (void)memset(&model, 0, sizeof(model));
        (void)memset(&speed, 0, sizeof(speed));
        (void)memset(&imu, 0, sizeof(imu));
        (void)memset(&in, 0, sizeof(in));
        model.header.stamp_us = t0_us - LATENCY_US;
        model.header.valid = true;
        model.lane_width = (float)LANE_M;
        for (uint32_t i = 0U; i < PP_LANE_LINES; i++) {
            model.lines[i].status = PP_LINE_STATUS_LOST;
        }
        for (uint32_t i = 0U; i < PP_ROAD_EDGES; i++) {
            model.road_edges[i].status = PP_LINE_STATUS_LOST;
        }
        if (seen_s < sc->left_until) {
            see_line(&model.lines[PP_LINE_L1], seen_t, 0.5 * LANE_M, sc->left_extra, sc->left_stop);
        }
        if (seen_s < sc->right_until) {
            see_line(&model.lines[PP_LINE_R1], seen_t, -0.5 * LANE_M, sc->right_extra, sc->right_stop);
        }
        if (sc->outer) {
            see_line(&model.lines[PP_LINE_L2], seen_t, 1.5 * LANE_M, none, 0.0);
            see_line(&model.lines[PP_LINE_R2], seen_t, -1.5 * LANE_M, none, 0.0);
        }
        speed.speed_mps = (float)sc->v;
        speed.direction = PP_DIRECTION_FORWARD;
        imu.yaw_rate_rps = (float)(sc->v * sc->kappa(sc->v * (seconds(t0_us) + 1.0)));
        in.lane_model = &model;
        in.speed = &speed;
        in.imu = &imu;
        pp_core_frame(&core, &in, t0_us, false, scene_motion, NULL, &frame);
        r.flared[0] += frame.ref.line_flaring[0] ? 1U : 0U;
        r.flared[1] += frame.ref.line_flaring[1] ? 1U : 0U;
        r.rejected += (frame.ref.line_rejected[0] || frame.ref.line_rejected[1]) ? 1U : 0U;
        r.inferred += frame.ref.inferred ? 1U : 0U;
        r.held += frame.ref.flare_hold ? 1U : 0U;
        r.coasted += frame.ref.coasting ? 1U : 0U;
        r.lost += frame.ref.valid ? 0U : 1U;
        r.last_valid = frame.ref.valid;
#if PP_USE_ROAD_ESTIMATOR
        r.road_lost += core.road_lost ? 1U : 0U;
        PP_CHECK(!core.road_lost || !frame.ref.valid);
#endif
        if (frame.ref.valid) {
            pp_ref_point_t foot;
            double d = 0.0;
            pp_ref_project(&frame.ref, 0.0, 0.0, &foot, &d);
            r.worst = fmax(r.worst, fabs(d));
        }
    }
    return r;
}

/* Thẳng 30 m, clothoid 15 m, cua R = 30 m, rồi clothoid 15 m tới s = 105 m. */
static double bend_left(double s)
{
    return fmin(pp_clamp((s - 30.0) / 15.0, 0.0, 1.0), pp_clamp((105.0 - s) / 15.0, 0.0, 1.0)) / 30.0;
}

static double bend_right(double s)
{
    return -bend_left(s);
}

/* Cua nối thẳng vào đường thẳng ở s = 105 m, không có clothoid. */
static double sudden_exit_left(double s)
{
    return (s < 105.0) ? (pp_clamp((s - 30.0) / 15.0, 0.0, 1.0) / 30.0) : 0.0;
}

static double sudden_exit_right(double s)
{
    return -sudden_exit_left(s);
}

/* Cua thoải hơn, R = 60 m. */
static double wide_bend(double s)
{
    return pp_clamp((s - 60.0) / 15.0, 0.0, 1.0) / 60.0;
}

/* Camera chỉ thấy từ 6 m: cubic của nó bị phần cua phía xa uốn, nên khác hẳn đường tại xe. */
static void test_tight_bend_keeps_the_road(double (*kappa)(double s))
{
    const scene_t sc = {kappa, none, none, 6.0, 6.0, 24.0, INFINITY, INFINITY, 560U, 0.0, 0.0, 0.0, false};
    const result_t r = drive(&sc);
    /* Vạch ngoài có thể có cờ; còn vạch kia thì không mất đường. */
    PP_CHECK((r.rejected + r.held + r.coasted + r.lost) == 0U);
#if PP_USE_ROAD_ESTIMATOR
    PP_CHECK(r.worst < 0.15);
#endif
}

/* Vừa hết cua, vạch ngoài tách khỏi đường dự báo giống hệt một gờ. Có thể có cờ, nhưng còn vạch kia
 * nên vẫn phải có đường đúng. */
static void test_sudden_bend_exit(double (*kappa)(double s))
{
    const scene_t sc = {kappa, none, none, 6.0, 6.0, 24.0, INFINITY, INFINITY, 700U, 0.0, 0.0, 0.0, false};
    const result_t r = drive(&sc);
    PP_CHECK((r.rejected + r.held + r.coasted + r.lost) == 0U);
#if PP_USE_ROAD_ESTIMATOR
    PP_CHECK(r.worst < 0.15);
#endif
}

static void test_one_line_into_a_bend(double left_until, double right_until)
{
    const scene_t sc = {wide_bend, none, none, 11.0, 6.0, 40.0, left_until, right_until, 300U,
                        0.0, 0.0, 0.0, false};
    const result_t r = drive(&sc);
    PP_CHECK((r.flared[0] + r.flared[1]) == 0U);
    PP_CHECK((r.rejected + r.held + r.coasted + r.lost) == 0U);
#if PP_USE_ROAD_ESTIMATOR
    PP_CHECK(r.worst < 0.15);
#endif
}

#if PP_USE_ROAD_ESTIMATOR
/* Gờ cong ra ngoài từ s = 60 m, bán kính 15 m. */
static double kerb(double s)
{
    const double a = pp_clamp(s - 60.0, 0.0, 12.0);
    return 15.0 - sqrt((15.0 * 15.0) - (a * a));
}

static double kerb_right(double s)
{
    return -kerb(s);
}

/* Vạch kia mất khi xe ở 45 m, gờ loe từ 60 m: giữ đường thẳng, không theo gờ. */
static void test_real_kerb_is_not_followed(size_t side, double start)
{
    const scene_t sc = {none, (side == 0U) ? kerb : none, (side == 0U) ? none : kerb_right, 8.0, start,
                        30.0, (side == 0U) ? INFINITY : 45.0, (side == 0U) ? 45.0 : INFINITY, 262U,
                        0.0, 0.0, 0.0, false};
    const result_t r = drive(&sc);
    PP_CHECK((r.held > 0U) && (r.flared[1U - side] == 0U));
    PP_CHECK((r.rejected + r.coasted + r.lost) == 0U);
    PP_CHECK(r.worst < 0.05);
}

#define SHARP_M (6.0)
#define SHARP_STOP_M (60.0 + (0.707 * SHARP_M))   /* Gờ đã quay 45°. */
#define LATE_M (3.0)
#define AGAIN_M (110.0)

/* Gờ bán kính 6 m từ s = 60 m, rồi bình thường lại sau giao lộ. */
static double sharp_kerb(double s)
{
    const double a = (s < AGAIN_M) ? pp_clamp(s - 60.0, 0.0, 0.8 * SHARP_M) : 0.0;
    return SHARP_M - sqrt((SHARP_M * SHARP_M) - (a * a));
}

static double sharp_kerb_right(double s)
{
    return -sharp_kerb(s);
}

/* Gờ phải bắt đầu sau gờ trái nên trung bình hai gờ không còn là tâm làn. */
static double late_kerb_right(double s)
{
    return -sharp_kerb((s < AGAIN_M) ? (s - LATE_M) : s);
}

/* Vạch kia mất trước gờ và camera không thấy gần xe. Một vạch ngoại suy về xe không được dời làn. */
static void test_far_kerb_does_not_move_the_lane(size_t side)
{
    const bool left = (side == 0U);
    const scene_t sc = {none, left ? sharp_kerb : none, left ? none : sharp_kerb_right, 8.0, 6.0, 30.0,
                        left ? INFINITY : 45.0, left ? 45.0 : INFINITY, 262U,
                        left ? SHARP_STOP_M : 0.0, left ? 0.0 : SHARP_STOP_M, 0.0, false};
    const result_t r = drive(&sc);
    PP_CHECK(r.worst < 0.15);
}

/* Hai gờ loe về hai phía không phải hai bên của một làn. Planner bỏ đường, rồi dùng lại khi có hai
 * vạch bình thường. */
static void test_two_kerbs_are_not_a_lane(void)
{
    scene_t sc = {none, sharp_kerb, late_kerb_right, 8.0, 6.0, 40.0, INFINITY, INFINITY, 262U,
                  SHARP_STOP_M, SHARP_STOP_M + LATE_M, AGAIN_M, false};
    result_t r = drive(&sc);
    PP_CHECK(r.worst < 0.15);
    PP_CHECK(r.road_lost > 0U);

    sc.cycles = 600U;
    r = drive(&sc);
    PP_CHECK(r.worst < 0.15);
    PP_CHECK(r.last_valid && !core.road_lost && core.road.valid);

    /* T2 cũng đã mất đường thì đây là lần bắt đầu mới, nên một vạch là đủ. */
    sc.right_until = 65.0;
    r = drive(&sc);
    PP_CHECK(r.worst < 0.15);
    PP_CHECK((r.road_lost > 0U) && r.last_valid && !core.road_lost && core.road.valid);
}
#endif

#if PP_USE_ROAD_ESTIMATOR
/* Vạch loe ra liên tục từ s = 60 m, như mép ngã tư. */
static double flare_out(double s)
{
    const double a = fmax(0.0, s - 60.0);
    return 0.01 * a * a;
}

static double flare_out_right(double s)
{
    return -flare_out(s);
}

/* PP-PR-129: vạch làn mình còn lại loe, vạch kia mất, hai vạch làn bên vẫn thấy. Khâu kiểm tra vạch
 * suy tâm từ vạch làn bên; bộ ước lượng chỉ được dùng tâm đó, không dùng vạch loe. */
static void test_inferred_centre_replaces_flaring_line(size_t side)
{
    const bool left = (side == 0U);
    const scene_t sc = {none, left ? flare_out : none, left ? none : flare_out_right, 8.0, 0.0, 30.0,
                        left ? INFINITY : 45.0, left ? 45.0 : INFINITY, 480U, 0.0, 0.0, 0.0, true};
    const result_t r = drive(&sc);
    PP_CHECK(r.inferred > 0U);
    PP_CHECK(r.worst < 0.15);
}
#endif

/* Đoạn so hai path là tầm nhìn lane model báo, dù reference line suy từ biên ngoài chỉ tới gần hơn. */
static void test_continuity_covers_the_lane_model_view(void)
{
    pp_reference_line_t ref;
    (void)memset(&ref, 0, sizeof(ref));
    ref.valid = true;
    ref.view_end = 20.0;
    PP_CHECK_NEAR(pp_core_continuity_limit(&ref, 50.0), 50.0, 1e-9);
    PP_CHECK_NEAR(pp_core_continuity_limit(&ref, 10.0), 20.0, 1e-9);
    PP_CHECK(isinf(pp_core_continuity_limit(&ref, INFINITY)));
    ref.coasting = true;
    PP_CHECK(isinf(pp_core_continuity_limit(&ref, 50.0)));
    ref.coasting = false;
    ref.valid = false;
    PP_CHECK(isinf(pp_core_continuity_limit(&ref, 50.0)));
}

int main(void)
{
    test_continuity_covers_the_lane_model_view();
    test_driver_changes_lane(1.0);
    test_driver_changes_lane(-1.0);
    test_late_flag(1.0);
    test_late_flag(-1.0);
    test_tight_bend_keeps_the_road(bend_left);
    test_tight_bend_keeps_the_road(bend_right);
    test_sudden_bend_exit(sudden_exit_left);
    test_sudden_bend_exit(sudden_exit_right);
    test_one_line_into_a_bend(25.0, INFINITY);
    test_one_line_into_a_bend(INFINITY, 25.0);
#if PP_USE_ROAD_ESTIMATOR
    test_false_lane_change_is_not_followed();
    test_real_kerb_is_not_followed(0U, 0.0);
    test_real_kerb_is_not_followed(1U, 0.0);
    test_real_kerb_is_not_followed(0U, 6.0);
    test_real_kerb_is_not_followed(1U, 6.0);
    test_far_kerb_does_not_move_the_lane(0U);
    test_far_kerb_does_not_move_the_lane(1U);
    test_two_kerbs_are_not_a_lane();
    test_inferred_centre_replaces_flaring_line(0U);
    test_inferred_centre_replaces_flaring_line(1U);
#endif
    return PP_TEST_RESULT();
}
