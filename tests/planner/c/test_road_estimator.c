/* Đường thật là hàm độ cong theo s. Camera giả lập khớp bình phương tối thiểu trong tầm nhìn. Các
 * đường này tự dựng để kiểm bộ ước lượng, không lấy từ kịch bản benchmark. */
#include <math.h>
#include <stddef.h>
#include <string.h>

#include "pp_test.h"
#include "road_estimator.h"

#define STEP_M (0.05)
#define POINTS (9000U)
#define DT_S (0.025)
#define FIT_POINTS (200U)
#define PI (3.14159265358979323846)
#define WIDTH_M (3.5)

typedef double (*profile_fn)(double s);

static double road_x[POINTS];
static double road_y[POINTS];
static double road_theta[POINTS];
static pp_road_t road;

/* PP-TS-037: cách chọn vạch mà run() dùng. */
enum { SELECT_CURRENT = 0, SELECT_HYPOTHESIS = 1, SELECT_FLAG = 2, SELECTORS = 3 };
static uint32_t selector = SELECT_CURRENT;
static pp_road_hyps_t hyps;

static void build_road(profile_fn kappa)
{
    road_x[0] = 0.0;
    road_y[0] = 0.0;
    road_theta[0] = 0.0;
    for (uint32_t i = 1U; i < POINTS; i++) {
        const double k = kappa(((double)i - 0.5) * STEP_M);
        const double middle = road_theta[i - 1U] + (0.5 * k * STEP_M);
        road_theta[i] = road_theta[i - 1U] + (k * STEP_M);
        road_x[i] = road_x[i - 1U] + (STEP_M * cos(middle));
        road_y[i] = road_y[i - 1U] + (STEP_M * sin(middle));
    }
}

typedef struct {
    double x;
    double y;
    double yaw;
} pose_t;

/* Xe ở toạ độ đường (s, d), lệch hướng psi so với đường. */
static pose_t car_at(double s, double d, double psi)
{
    const size_t i = (size_t)lround(s / STEP_M);
    const pose_t pose = {road_x[i] - (d * sin(road_theta[i])), road_y[i] + (d * cos(road_theta[i])),
                         road_theta[i] + psi};
    return pose;
}

static pp_motion_t motion_between(pose_t from, pose_t to, double yaw_error)
{
    const double c = cos(from.yaw);
    const double s = sin(from.yaw);
    const double dx = to.x - from.x;
    const double dy = to.y - from.y;
    const pp_motion_t motion = {(c * dx) + (s * dy), (-s * dx) + (c * dy), (to.yaw - from.yaw) + yaw_error};
    return motion;
}

static double no_extra(double s)
{
    (void)s;
    return 0.0;
}

/* Vạch cách tâm làn offset, khớp bình phương tối thiểu terms hệ số bằng phép chiếu Legendre. Mỗi
 * đoạn con lấy hai điểm Gauss nên các đa thức trực giao tới sai số làm tròn. */
static pp_boundary_t camera_line(pose_t car, double s, double offset, double start, double end,
                                 uint32_t terms, profile_fn extra)
{
    const double c = cos(car.yaw);
    const double sn = sin(car.yaw);
    const double m = 0.5 * (start + end);
    const double h = 0.5 * (end - start);
    double a[4] = {0.0};
    double last_x = -INFINITY;
    double last_y = 0.0;
    uint32_t next = 0U;
    pp_boundary_t line;
    (void)memset(&line, 0, sizeof(line));
    for (size_t i = (size_t)lround(fmax(0.0, s - 12.0) / STEP_M); (i < POINTS) && (next < FIT_POINTS); i++) {
        const double o = offset + extra((double)i * STEP_M);
        const double px = road_x[i] - (o * sin(road_theta[i])) - car.x;
        const double py = road_y[i] + (o * cos(road_theta[i])) - car.y;
        const double x = (c * px) + (sn * py);
        const double y = (-sn * px) + (c * py);
        while ((next < FIT_POINTS) && (last_x > -INFINITY)) {
            const double part = 2.0 / (double)FIT_POINTS;
            const double side = ((next % 2U) == 0U) ? -1.0 : 1.0;
            const double u = ((((double)(next - (next % 2U)) + 1.0) + (side / sqrt(3.0))) * part) - 1.0;
            const double xu = m + (h * u);
            if (xu > x) {
                break;
            }
            if (xu >= last_x) {
                const double yu = last_y + ((y - last_y) * (xu - last_x) / (x - last_x));
                const double p[4] = {1.0, u, 0.5 * ((3.0 * u * u) - 1.0), 0.5 * ((5.0 * u * u * u) - (3.0 * u))};
                for (uint32_t k = 0U; k < terms; k++) {
                    a[k] += ((2.0 * (double)k) + 1.0) * yu * p[k] / (double)FIT_POINTS;
                }
            }
            next++;
        }
        last_x = x;
        last_y = y;
    }
    PP_CHECK(next == FIT_POINTS);
    const double b[4] = {a[0] - (0.5 * a[2]), (a[1] - (1.5 * a[3])) / h, 1.5 * a[2] / (h * h),
                         2.5 * a[3] / (h * h * h)};
    line.poly.c[0] = b[0] - (b[1] * m) + (b[2] * m * m) - (b[3] * m * m * m);
    line.poly.c[1] = b[1] - (2.0 * b[2] * m) + (3.0 * b[3] * m * m);
    line.poly.c[2] = b[2] - (3.0 * b[3] * m);
    line.poly.c[3] = b[3];
    line.variance[0] = 9.0e-4;
    line.variance[1] = 4.0e-6;
    line.view_start = start;
    line.view_end = end;
    line.present = true;
    line.status = PP_LINE_STATUS_MEASURED;
    line.confidence = 1.0;
    line.terms = terms;
    return line;
}

typedef struct {
    profile_fn kappa;
    double v;
    double start;        /* Tầm nhìn. */
    double end;
    double seconds;
    double weave;        /* Biên độ xe lắc quanh tâm làn. */
    double yaw_bias;
    double noise;        /* 1: nhiễu c0, c1 ban ngày (PP-ASM-011). */
    double blind_from;   /* Không còn vạch nào. */
    double right_until;
    profile_fn left_extra;
    profile_fn right_extra;
    uint32_t terms;
    uint32_t hint;       /* 1: cờ loe T2 bật ở bên trái, 2: bên phải. */
    double hint_from;    /* Cờ bật từ thời điểm này. */
} scene_t;

typedef struct {
    double e_max;        /* Sai số lớn nhất trong nửa sau. */
    double theta_max;
    double kappa_max;
    double e_end;
    double theta_end;
} errors_t;

static double uniform(uint32_t *seed)
{
    *seed = (*seed * 1664525U) + 1013904223U;
    return (double)(*seed >> 8U) / 16777216.0;
}

static double gauss(uint32_t *seed)
{
    const double u = fmax(uniform(seed), 1.0e-12);
    return sqrt(-2.0 * log(u)) * cos(2.0 * PI * uniform(seed));
}

static scene_t scene(profile_fn kappa, double v, double start, double end)
{
    const scene_t sc = {.kappa = kappa, .v = v, .start = start, .end = end, .seconds = 8.0,
                        .blind_from = INFINITY, .right_until = INFINITY, .left_extra = no_extra,
                        .right_extra = no_extra, .terms = 4U};
    return sc;
}

static errors_t run(const scene_t *sc)
{
    errors_t err = {0.0, 0.0, 0.0, 0.0, 0.0};
    uint32_t seed = 12345U;
    pose_t last = {0.0, 0.0, 0.0};
    const uint32_t steps = (uint32_t)lround(sc->seconds / DT_S);
    build_road(sc->kappa);
    pp_road_reset(&road);
    for (uint32_t k = 0U; k <= steps; k++) {
        const double t = (double)k * DT_S;
        const double s = STEP_M * round((20.0 + (sc->v * t)) / STEP_M);
        const double d = sc->weave * sin(2.0 * t);
        const double psi = atan(2.0 * sc->weave * cos(2.0 * t) / sc->v);
        const pose_t car = car_at(s, d, psi);
        if (k > 0U) {
            const pp_motion_t motion = motion_between(last, car, sc->yaw_bias * DT_S);
            if (selector == SELECT_HYPOTHESIS) {
                pp_road_hyps_predict(&hyps, &road, &motion, DT_S, &pp_calibration);
            } else {
                pp_road_predict(&road, &motion, DT_S, &pp_calibration);
            }
        }
        last = car;
        if (((k % 2U) == 0U) && (t < sc->blind_from)) {
            pp_boundary_t side[2] = {
                camera_line(car, s, 0.5 * WIDTH_M, sc->start, sc->end, sc->terms, sc->left_extra),
                camera_line(car, s, -0.5 * WIDTH_M, sc->start, sc->end, sc->terms, sc->right_extra)};
            pp_road_frame_t frame = {{&side[0], (t < sc->right_until) ? &side[1] : NULL},
                                     {(sc->hint == 1U) && (t >= sc->hint_from),
                                      (sc->hint == 2U) && (t >= sc->hint_from)}, NULL, WIDTH_M};
            for (uint32_t i = 0U; i < 2U; i++) {
                side[i].poly.c[0] += sc->noise * 0.03 * gauss(&seed);
                side[i].poly.c[1] += sc->noise * 0.002 * gauss(&seed);
            }
            if (!road.valid) {
                pp_reference_line_t ref;
                (void)memset(&ref, 0, sizeof(ref));
                ref.valid = true;
                ref.view_start = sc->start;
                ref.view_end = sc->end;
                ref.width = WIDTH_M;
                for (uint32_t i = 0U; i < PP_CUBIC_TERMS; i++) {
                    ref.centre.c[i] = 0.5 * (side[0].poly.c[i] + side[1].poly.c[i]);
                }
                pp_road_start(&road, &ref);
                pp_road_hyps_seed(&hyps, &road, &pp_calibration);
            }
            if (selector == SELECT_HYPOTHESIS) {
                pp_road_hyps_update(&hyps, &road, &frame, &pp_calibration);
            } else if (selector == SELECT_FLAG) {
                pp_road_update_flag(&road, &frame, &pp_calibration);
            } else {
                pp_road_update(&road, &frame, &pp_calibration);
            }
        }
        /* e là vị trí tâm làn so với xe; d và psi là của xe so với tâm làn. */
        err.e_end = road.x[PP_ROAD_E] + d;
        err.theta_end = road.x[PP_ROAD_THETA] + psi;
        if ((2U * k) > steps) {
            const double f = road.phase / PP_ROAD_CELL_M;
            const double kappa = ((1.0 - f) * road.x[PP_ROAD_KAPPA]) + (f * road.x[PP_ROAD_KAPPA + 1]);
            err.e_max = fmax(err.e_max, fabs(err.e_end));
            err.theta_max = fmax(err.theta_max, fabs(err.theta_end));
            err.kappa_max = fmax(err.kappa_max, fabs(kappa - sc->kappa(s)));
        }
    }
    PP_CHECK(road.valid);
    return err;
}

static double ramp(double s, double from, double length)
{
    return pp_clamp((s - from) / length, 0.0, 1.0);
}

static double straight(double s) { return 0.0 * s; }
static double bend_80(double s) { return ramp(s, 40.0, 20.0) / 80.0; }
static double bend_left_40(double s) { return ramp(s, 30.0, 15.0) / 40.0; }
static double bend_right_40(double s) { return -bend_left_40(s); }
static double hairpin(double s) { return ramp(s, 30.0, 10.0) / 25.0; }
static double s_curve(double s) { return 0.002 * sin((s - 20.0) * 2.0 * PI / 160.0); }
static double flare_left(double s) { const double a = fmax(0.0, s - 60.0); return 0.02 * a * a; }
static double flare_right(double s) { return -flare_left(s); }
static double gentle_left(double s) { const double a = fmax(0.0, s - 60.0); return 0.0025 * a * a; }
static double gentle_right(double s) { return -gentle_left(s); }
static double slow_right(double s) { const double a = fmax(0.0, s - 60.0); return -0.001 * a * a; }
static double late_flare_right(double s) { const double a = fmax(0.0, s - 45.0); return -0.01 * a * a; }
static double taper_left(double s) { return 3.5 * ramp(s, 100.0, 28.0); }
static double widen_left(double s) { return 0.75 * ramp(s, 100.0, 6.0); }
static double widen_right(double s) { return -widen_left(s); }
static double lane_ends_left(double s) { return -0.6 * ramp(s, 60.0, 18.0); }

/* Vòng phản hồi của PP-PR-118: xe lắc trên đường thẳng không được thành độ cong của đường. */
static void test_weaving_is_not_road_curvature(void)
{
    const double starts[] = {0.0, 6.0, 9.0};
    for (size_t i = 0U; i < sizeof(starts) / sizeof(starts[0]); i++) {
        for (uint32_t terms = 2U; terms <= 4U; terms++) {
            scene_t sc = scene(straight, 8.0, starts[i], 25.0);
            sc.weave = 0.4;
            sc.terms = terms;
            const errors_t err = run(&sc);
            PP_CHECK(err.kappa_max < 1.0e-6);
            PP_CHECK(err.e_max < 1.0e-3);
            PP_CHECK(err.theta_max < 1.0e-4);
        }
    }
}

static void test_bend_seen_only_ahead(void)
{
    for (uint32_t terms = 3U; terms <= 4U; terms++) {
        scene_t sc = scene(bend_80, 11.0, 6.0, 25.0);
        sc.terms = terms;
        const errors_t err = run(&sc);
        PP_CHECK(err.kappa_max < 5.0e-4);
        PP_CHECK(err.e_max < 0.01);
    }
}

static void test_tight_bend(void)
{
    scene_t sc = scene(hairpin, 5.5, 0.0, 20.0);
    sc.seconds = 12.0;
    const errors_t err = run(&sc);
    PP_CHECK(err.kappa_max < 1.0e-3);
    PP_CHECK(err.e_max < 0.03);
}

/* Một cubic trên 80 m không mô tả được đường này; phép chiếu và bộ nhớ thì có (PP-TS-005). */
static void test_s_curve_longer_than_a_cubic(void)
{
    scene_t sc = scene(s_curve, 25.0, 0.0, 80.0);
    double cubic_max = 0.0;
    const errors_t err = run(&sc);
    for (double s = 60.0; s < 200.0; s += 5.0) {
        const pp_boundary_t centre = camera_line(car_at(s, 0.0, 0.0), s, 0.0, 0.0, 80.0, 4U, no_extra);
        cubic_max = fmax(cubic_max, fabs((2.0 * centre.poly.c[2]) - s_curve(s)));
    }
    PP_CHECK(err.kappa_max < (0.2 * cubic_max));
    PP_CHECK(err.e_max < 0.01);
}

static void test_day_noise(void)
{
    scene_t sc = scene(s_curve, 25.0, 0.0, 80.0);
    sc.noise = 1.0;
    const errors_t err = run(&sc);
    PP_CHECK(err.kappa_max < 5.0e-4);
    PP_CHECK(err.e_max < 0.06);
    PP_CHECK(!road.suspect[0] && !road.suspect[1] && !road.settled);
}

static void test_learns_yaw_rate_bias(void)
{
    scene_t sc = scene(straight, 20.0, 0.0, 60.0);
    sc.yaw_bias = 0.3 * PI / 180.0;  /* PP-SWR-136 */
    sc.seconds = 15.0;
    const errors_t err = run(&sc);
    PP_CHECK_NEAR(road.x[PP_ROAD_BIAS], sc.yaw_bias, 0.1 * sc.yaw_bias);
    PP_CHECK(err.e_max < 0.01);
    PP_CHECK(err.theta_max < 0.001);
}

static void test_prediction_without_lines(void)
{
    scene_t sc = scene(bend_80, 11.0, 6.0, 25.0);
    sc.weave = 0.1;
    sc.seconds = 5.0;
    sc.blind_from = 4.0;  /* T_coast */
    const errors_t err = run(&sc);
    PP_CHECK(fabs(err.e_end) < 0.02);
    PP_CHECK(fabs(err.theta_end) < 0.005);
}

/* Một vạch loe ra ngoài hoặc mở thành làn rẽ: đường đi theo vạch kia (PP-SWR-060). */
static void test_one_line_leaving(void)
{
    scene_t sc = scene(straight, 8.0, 6.0, 25.0);
    sc.noise = 1.0;
    sc.seconds = 6.0;
    sc.left_extra = flare_left;
    errors_t err = run(&sc);
    PP_CHECK(road.suspect[0] && !road.suspect[1]);
    PP_CHECK(err.e_max < 0.10);
    PP_CHECK(err.theta_max < 0.01);

    sc.right_until = 3.8;  /* Mất luôn vạch đúng: chỉ còn dự báo. */
    err = run(&sc);
    PP_CHECK(road.suspect[0] && (err.e_max < 0.15));

    sc = scene(straight, 14.0, 0.0, 60.0);
    sc.noise = 1.0;
    sc.left_extra = taper_left;
    err = run(&sc);
    PP_CHECK(road.suspect[0] && (err.e_max < 0.10));
}

/* Đầu cua trùng với chỗ một vạch loe ra. */
static void test_line_leaving_where_the_bend_starts(void)
{
    scene_t sc = scene(bend_80, 8.0, 6.0, 25.0);
    sc.noise = 1.0;
    sc.seconds = 4.5;
    sc.right_extra = late_flare_right;
    const errors_t err = run(&sc);
    PP_CHECK(!road.suspect[0] && road.suspect[1]);
    PP_CHECK(err.e_max < 0.10);
}

static void test_symmetric_widening_keeps_the_middle(void)
{
    scene_t sc = scene(straight, 14.0, 0.0, 60.0);
    sc.noise = 1.0;
    sc.left_extra = widen_left;
    sc.right_extra = widen_right;
    errors_t err = run(&sc);
    PP_CHECK(!road.suspect[0] && !road.suspect[1]);
    PP_CHECK(err.e_max < 0.10);

    sc = scene(straight, 8.0, 6.0, 25.0);
    sc.noise = 1.0;
    sc.seconds = 5.0;
    sc.left_extra = flare_left;
    sc.right_extra = flare_right;
    err = run(&sc);
    PP_CHECK(!road.suspect[0] && !road.suspect[1]);
    PP_CHECK(err.e_max < 0.10);
}

/* Hai vạch tách thoải: NIS không phân định được, nên dùng cờ T2 khi nó đứng yên ở một bên. */
static void test_steady_hint_settles_a_gentle_opening(void)
{
    scene_t sc = scene(straight, 8.0, 6.0, 25.0);
    sc.noise = 1.0;
    sc.left_extra = gentle_left;
    sc.hint = 1U;
    const errors_t err = run(&sc);
    PP_CHECK(road.suspect[0] && !road.suspect[1]);
    PP_CHECK(err.e_max < 0.10);
    /* Cờ không có tác dụng khi khe giữa hai vạch không mở. */
    sc.left_extra = no_extra;
    (void)run(&sc);
    PP_CHECK(!road.suspect[0] && !road.suspect[1]);
}

/* T2 đã đánh dấu đúng một vạch thì không chờ khe mở mới bỏ: vạch uốn chậm kéo đường đi theo nó, rồi
 * T2 so với chính đường đó nên thôi đánh dấu. */
static void test_flagged_line_is_left_out_before_the_gap_opens(void)
{
    for (uint32_t terms = 3U; terms <= 4U; terms++) {
        scene_t sc = scene(straight, 8.0, 2.0, 22.0);
        sc.seconds = 3.5;
        sc.terms = terms;
        sc.right_extra = slow_right;
        sc.hint = 2U;
        (void)run(&sc);
        PP_CHECK(!road.settled && !road.suspect[0] && !road.suspect[1] && !(road.hold_s > 0.0));
        for (uint32_t j = 0U; j < PP_ROAD_CELLS; j++) {
            PP_CHECK(fabs(road.x[PP_ROAD_KAPPA + j]) < 1.0e-5);
        }
    }
    /* Đầu cua cũng có thể bật cờ ở vạch phía trong cua. Vạch kia cong theo cùng đường nên vẫn đủ. */
    scene_t sc = scene(bend_80, 11.0, 6.0, 25.0);
    sc.hint = 1U;
    const errors_t err = run(&sc);
    PP_CHECK(err.kappa_max < 5.0e-4);
    PP_CHECK(err.e_max < 0.02);
}

/* Làn hẹp lại: tâm làn phải theo vạch dịch vào trong (làn kết thúc). */
static void test_line_moving_inward_is_followed(void)
{
    scene_t sc = scene(straight, 8.0, 0.0, 25.0);
    sc.left_extra = lane_ends_left;
    sc.seconds = 11.0;
    const errors_t err = run(&sc);
    PP_CHECK(!road.suspect[0] && !road.suspect[1]);
    PP_CHECK_NEAR(err.e_end, -0.3, 0.03);
}

static void test_lost_suspect_line_is_forgotten(void)
{
    scene_t sc = scene(straight, 8.0, 6.0, 25.0);
    sc.seconds = 6.0;
    sc.left_extra = flare_left;
    (void)run(&sc);
    PP_CHECK(road.suspect[0]);
    const pp_motion_t still = {0.0, 0.0, 0.0};
    const pp_road_frame_t none = {{NULL, NULL}, {false, false}, NULL, WIDTH_M};
    for (uint32_t i = 0U; i < 45U; i++) {
        pp_road_predict(&road, &still, DT_S, &pp_calibration);
        pp_road_update(&road, &none, &pp_calibration);
    }
    PP_CHECK(!road.suspect[0] && !road.suspect[1]);
}

static void test_lines_with_different_views(void)
{
    scene_t sc = scene(bend_80, 11.0, 0.0, 30.0);
    (void)run(&sc);
    const pose_t car = car_at(108.0, 0.0, 0.0);
    const pp_boundary_t left = camera_line(car, 108.0, 0.5 * WIDTH_M, 6.0, 40.0, 4U, no_extra);
    const pp_boundary_t right = camera_line(car, 108.0, -0.5 * WIDTH_M, 0.0, 24.0, 4U, no_extra);
    const pp_road_frame_t pair = {{&left, &right}, {false, false}, NULL, WIDTH_M};
    for (uint32_t i = 0U; i < 5U; i++) {
        const pp_motion_t still = {0.0, 0.0, 0.0};
        pp_road_predict(&road, &still, DT_S, &pp_calibration);
        pp_road_update(&road, &pair, &pp_calibration);
    }
    PP_CHECK(road.valid && !road.suspect[0] && !road.suspect[1]);
    PP_CHECK_NEAR(road.x[PP_ROAD_E], 0.0, 0.03);
}

static void test_write(void)
{
    scene_t sc = scene(bend_80, 11.0, 0.0, 40.0);
    (void)run(&sc);
    pp_reference_line_t ref;
    (void)memset(&ref, 0, sizeof(ref));
    ref.valid = true;
    ref.view_end = 40.0;
    ref.width = WIDTH_M;
    pp_road_write(&road, &ref);
    const pp_ref_nodes_t *nodes = &ref.nodes;
    PP_CHECK(ref.sampled && (nodes->n > nodes->origin) && (nodes->n <= PP_REF_NODES));
    PP_CHECK_NEAR(nodes->s[nodes->origin], 0.0, 1.0e-12);
    PP_CHECK_NEAR(nodes->s[0], -PP_REF_BACK_M, 1.0e-9);
    PP_CHECK_NEAR(nodes->x[nodes->n - 1U], 40.0, 0.02);
    PP_CHECK_NEAR(ref.view_end, 40.0, 0.02);
    PP_CHECK_NEAR(ref.width, WIDTH_M, 0.0);
    for (uint32_t i = nodes->origin; i < nodes->n; i++) {
        PP_CHECK_NEAR(pp_cubic_value(&ref.centre, nodes->x[i]), nodes->y[i], 0.05);
        PP_CHECK((i == nodes->origin) || (nodes->s[i] > nodes->s[i - 1U]));
    }
    /* Phần đã đi qua vẫn là cung 80 m. */
    PP_CHECK_NEAR(nodes->kappa[nodes->origin - 5U], 1.0 / 80.0, 5.0e-4);
    PP_CHECK_NEAR(nodes->kappa[nodes->origin], 1.0 / 80.0, 5.0e-4);

    /* Chưa thấy đoạn đó thì không báo là đã quan sát. */
    road.seen_s = 10.0;
    ref.view_end = 40.0;
    pp_road_write(&road, &ref);
    PP_CHECK((ref.view_end < 10.5) && (ref.view_end > 9.0));
}

/* T4 giữ path liên tục tới view_end, nên trong cua gắt nó phải là x mà lane model báo, không phải
 * điểm tâm làn ngang với đầu mút của một vạch (PP-SWR-018, 100 đến 102). */
static void test_view_end_follows_the_reported_range(void)
{
    const profile_fn bends[2] = {bend_left_40, bend_right_40};
    for (uint32_t i = 0U; i < 2U; i++) {
        scene_t sc = scene(bends[i], 8.0, 0.0, 22.0);
        (void)run(&sc);
        pp_reference_line_t ref;
        (void)memset(&ref, 0, sizeof(ref));
        ref.valid = true;
        ref.view_end = 22.0;
        ref.width = WIDTH_M;
        pp_road_write(&road, &ref);
        PP_CHECK_NEAR(ref.view_end, 22.0, 0.02);
    }
}

/* Cua R = 25 m: vạch ngoài tới được x = 24,8 m còn tâm làn thì không. Phép đo vẫn phải được dùng. */
static void test_outer_line_seen_past_the_centre(void)
{
    scene_t sc = scene(hairpin, 5.0, 0.0, 12.0);
    sc.seconds = 6.0;
    (void)run(&sc);
    const pose_t car = car_at(50.0, 0.0, 0.0);
    const pp_boundary_t right = camera_line(car, 50.0, -0.5 * WIDTH_M, 0.0, 24.8, 4U, no_extra);
    const pp_road_frame_t frame = {{NULL, &right}, {false, false}, NULL, WIDTH_M};
    for (uint32_t i = 0U; i < 5U; i++) {
        const pp_motion_t still = {0.0, 0.0, 0.0};
        pp_road_predict(&road, &still, DT_S, &pp_calibration);
        pp_road_update(&road, &frame, &pp_calibration);
        PP_CHECK(road.valid && !(road.blind_s > 0.0));
    }
    PP_CHECK(road.seen_s > 24.8);
    PP_CHECK_NEAR(road.x[PP_ROAD_E], 0.0, 0.05);
}

/* Bắt đầu lại không xóa bias đã học, nhưng xóa độ chắc chắn. */
/* Độ cong tuyến tính giữa các mốc lưới 4 m, nên trạng thái ghi đúng được đường này. */
static double grid_bend(double s) { return fmin(1.0, fmax(0.0, (s - 12.0) / 8.0)) / 30.0; }
static double flare_out_left(double s) { const double a = fmax(0.0, s - 10.0); return 0.03 * a * a; }
static double flare_out_right(double s) { return -flare_out_left(s); }

static void exact_road(profile_fn kappa)
{
    pp_road_reset(&road);
    for (uint32_t j = 0U; j < PP_ROAD_CELLS; j++) {
        road.x[PP_ROAD_KAPPA + j] = kappa((double)j * PP_ROAD_CELL_M);
    }
    road.valid = true;
}

static void test_line_is_compared_in_the_camera_fit(double side)
{
    const pose_t car = {0.0, 0.0, 0.0};
    build_road(grid_bend);
    exact_road(grid_bend);
    pp_boundary_t line = camera_line(car, 0.0, side * 0.5 * WIDTH_M, 6.0, 22.0, 4U, no_extra);
    /* Đường tại xe thẳng, nhưng cubic của camera đã cong quá ngưỡng cờ loe 0,0015. */
    PP_CHECK(fabs(line.poly.c[2]) > 0.0015);
    pp_road_compare(&road, &line);
    PP_CHECK(line.road_diff_valid);
    PP_CHECK_NEAR(line.road_diff.c[1], 0.0, 2e-3);
    PP_CHECK_NEAR(line.road_diff.c[2], 0.0, 2e-4);
    PP_CHECK_NEAR(line.road_diff.c[3], 0.0, 2e-5);

    /* Vạch loe từ 10 m: ra ngoài ở phía xa và nghiêng vào trong ở đầu đoạn thấy. */
    build_road(no_extra);
    exact_road(no_extra);
    line = camera_line(car, 0.0, side * 0.5 * WIDTH_M, 6.0, 22.0, 4U,
                       (side > 0.0) ? flare_out_left : flare_out_right);
    pp_road_compare(&road, &line);
    const double c1 = line.road_diff.c[1] + (12.0 * line.road_diff.c[2]) + (108.0 * line.road_diff.c[3]);
    const double c2 = line.road_diff.c[2] + (18.0 * line.road_diff.c[3]);
    PP_CHECK(((side * c1) < -0.015) && ((side * c2) > 0.0015));

    /* Độ lệch cả vạch không phải hình dạng. */
    line = camera_line(car, 0.0, side * 3.0 * WIDTH_M, 6.0, 22.0, 4U, no_extra);
    pp_road_compare(&road, &line);
    PP_CHECK_NEAR(line.road_diff.c[1], 0.0, 1e-9);
    PP_CHECK_NEAR(line.road_diff.c[2], 0.0, 1e-9);
}

static void test_line_that_cannot_be_compared(void)
{
    const pose_t car = {0.0, 0.0, 0.0};
    build_road(no_extra);
    exact_road(no_extra);
    pp_boundary_t line = camera_line(car, 0.0, 0.5 * WIDTH_M, 6.0, 22.0, 4U, no_extra);
    road.x[PP_ROAD_THETA] = 1.5;  /* Gần vuông góc với đoạn nhìn. */
    pp_road_compare(&road, &line);
    PP_CHECK(line.road_diff_valid && (line.road_diff.c[1] == 0.0) && (line.road_diff.c[2] == 0.0));
    road.valid = false;
    pp_road_compare(&road, &line);
    PP_CHECK(!line.road_diff_valid);
    road.valid = true;
    line.present = false;
    pp_road_compare(&road, &line);
    PP_CHECK(!line.road_diff_valid);
}

/* Đường sau xe quay hơn nửa vòng. Phép chiếu tìm node theo x, nên không được nhảy sang phần đó. */
static void test_projection_after_a_hard_turn(double side)
{
    pp_reference_line_t ref;
    pp_road_reset(&road);
    (void)memset(&ref, 0, sizeof(ref));
    ref.valid = true;
    ref.view_end = 12.0;
    ref.width = WIDTH_M;
    ref.centre.c[2] = side * 0.5 / 20.0;
    pp_road_start(&road, &ref);
    pp_road_write(&road, &ref);
    const pp_ref_nodes_t *nodes = &ref.nodes;
    PP_CHECK(road.valid && (nodes->origin > 0U));
    PP_CHECK_NEAR(nodes->s[nodes->origin], 0.0, 1.0e-12);
    for (uint32_t i = 1U; i < nodes->n; i++) {
        PP_CHECK(nodes->x[i] > nodes->x[i - 1U]);
    }
    /* Đường là cung 20 m qua gốc: xe ở gốc, trục trước và một điểm sau xe. */
    const double ahead[] = {0.0, 3.0, -5.0};
    for (size_t i = 0U; i < (sizeof(ahead) / sizeof(ahead[0])); i++) {
        pp_ref_point_t foot;
        double d = 0.0;
        pp_ref_project(&ref, ahead[i], 0.0, &foot, &d);
        const double radius = sqrt((ahead[i] * ahead[i]) + (20.0 * 20.0));
        PP_CHECK_NEAR(d, side * (20.0 - radius), 0.05);
    }
}

/* Chỉ so vị trí tại xe. */
static void test_agrees_with_t2(void)
{
    scene_t sc = scene(straight, 20.0, 0.0, 60.0);
    sc.seconds = 3.0;
    (void)run(&sc);
    pp_reference_line_t ref;
    (void)memset(&ref, 0, sizeof(ref));
    ref.valid = true;
    ref.view_end = 60.0;
    ref.width = WIDTH_M;
    const double limit = (double)pp_calibration.k_jump
                         * sqrt(road.p[PP_ROAD_E][PP_ROAD_E]
                                + ((double)pp_calibration.sigma_mem0 * (double)pp_calibration.sigma_mem0));
    for (uint32_t i = 0U; i < 2U; i++) {
        const double sign = (i == 0U) ? 1.0 : -1.0;
        ref.centre.c[0] = road.x[PP_ROAD_E] + (sign * (limit - 0.01));
        PP_CHECK(pp_road_agrees(&road, &ref, &pp_calibration));
        ref.centre.c[0] = road.x[PP_ROAD_E] + (sign * (limit + 0.01));
        PP_CHECK(!pp_road_agrees(&road, &ref, &pp_calibration));
    }
    ref.centre.c[0] = road.x[PP_ROAD_E];
    ref.valid = false;
    PP_CHECK(!pp_road_agrees(&road, &ref, &pp_calibration));
    ref.valid = true;
    road.valid = false;
    PP_CHECK(!pp_road_agrees(&road, &ref, &pp_calibration));
}

static void test_restart_keeps_bias(void)
{
    scene_t sc = scene(straight, 20.0, 0.0, 60.0);
    sc.yaw_bias = 0.2 * PI / 180.0;
    sc.seconds = 15.0;
    (void)run(&sc);
    const double bias = road.x[PP_ROAD_BIAS];
    const double var = road.p[PP_ROAD_BIAS][PP_ROAD_BIAS];
    pp_reference_line_t ref;
    (void)memset(&ref, 0, sizeof(ref));
    ref.valid = true;
    ref.view_end = 60.0;
    ref.width = WIDTH_M;
    road.valid = false;
    pp_road_start(&road, &ref);
    PP_CHECK(road.valid);
    PP_CHECK_NEAR(road.x[PP_ROAD_BIAS], bias, 1.0e-12);
    PP_CHECK(road.p[PP_ROAD_BIAS][PP_ROAD_BIAS] > var);
    pp_road_reset(&road);
    PP_CHECK_NEAR(road.x[PP_ROAD_BIAS], 0.0, 0.0);
}

/* Chuyển làn thật dời tâm làn một bề rộng và giữ hình dạng đường. Chuyển làn mà lane model báo khi xe
 * còn giữa làn thì không đổi gì (PP-SWR-061). */
static void test_lane_change_moves_the_centre(void)
{
    for (uint32_t left = 0U; left < 2U; left++) {
        const double sign = (left == 1U) ? 1.0 : -1.0;
        const double d = sign * 1.9;  /* Vừa qua vạch giữa hai làn. */
        scene_t sc = scene(bend_80, 11.0, 0.0, 40.0);
        (void)run(&sc);
        pp_road_t before = road;
        PP_CHECK(!pp_road_change_lane(&road, left == 1U, &pp_calibration));
        PP_CHECK(memcmp(&before, &road, sizeof(road)) == 0);

        road.x[PP_ROAD_E] -= d;
        PP_CHECK(pp_road_change_lane(&road, left == 1U, &pp_calibration));
        PP_CHECK_NEAR(road.x[PP_ROAD_E], (sign * WIDTH_M) - d, 0.02);
        PP_CHECK_NEAR(road.x[PP_ROAD_KAPPA + 2], (1.0 / 80.0) / (1.0 - (sign * WIDTH_M / 80.0)), 1.0e-4);

        const pose_t car = car_at(108.0, d, 0.0);
        const pp_boundary_t near_line = camera_line(car, 108.0, sign * 0.5 * WIDTH_M, 0.0, 40.0, 4U, no_extra);
        const pp_boundary_t far_line = camera_line(car, 108.0, sign * 1.5 * WIDTH_M, 0.0, 40.0, 4U, no_extra);
        const pp_road_frame_t frame = {{(left == 1U) ? &far_line : &near_line,
                                        (left == 1U) ? &near_line : &far_line},
                                       {false, false}, NULL, WIDTH_M};
        road.frame_s = 2.0 * DT_S;
        pp_road_update(&road, &frame, &pp_calibration);
        PP_CHECK(road.valid && !(road.conflict_s > 0.0) && !road.suspect[0] && !road.suspect[1]);
        PP_CHECK_NEAR(road.x[PP_ROAD_E], (sign * WIDTH_M) - d, 0.05);
    }
}

/* T2 giữ đường lâu rồi trả lại vạch: khoảng giữ không tính vào thời gian của cờ loe hay mất phép đo. */
static void test_long_gap_is_not_evidence(void)
{
    scene_t sc = scene(straight, 8.0, 6.0, 25.0);
    (void)run(&sc);
    const pose_t car = car_at(84.0, 0.0, 0.0);
    const pp_boundary_t left = camera_line(car, 84.0, 0.5 * WIDTH_M, 6.0, 25.0, 4U, gentle_left);
    const pp_boundary_t right = camera_line(car, 84.0, -0.5 * WIDTH_M, 6.0, 25.0, 4U, gentle_right);
    const pp_road_frame_t pair = {{&left, &right}, {true, false}, NULL, WIDTH_M};
    const pp_road_frame_t none = {{NULL, NULL}, {false, false}, NULL, WIDTH_M};
    const pp_motion_t still = {0.0, 0.0, 0.0};
    for (uint32_t i = 0U; i < 200U; i++) {
        pp_road_predict(&road, &still, DT_S, &pp_calibration);
    }
    PP_CHECK_NEAR(road.blind_s, 0.0, 0.0);
    pp_road_update(&road, &pair, &pp_calibration);
    PP_CHECK(road.flaring_s[0] < 0.5);
    PP_CHECK(!road.suspect[0] && !road.suspect[1]);

    pp_road_predict(&road, &still, DT_S, &pp_calibration);
    pp_road_update(&road, &none, &pp_calibration);
    PP_CHECK(road.blind_s > 0.0);
}

static void test_bad_input_is_ignored(void)
{
    pp_reference_line_t ref;
    (void)memset(&ref, 0, sizeof(ref));
    pp_road_start(&road, &ref);
    PP_CHECK(!road.valid);  /* Không có tâm làn hợp lệ. */
    ref.valid = true;
    ref.centre.c[0] = 0.1;
    ref.view_end = 40.0;
    ref.width = WIDTH_M;
    pp_road_start(&road, &ref);
    PP_CHECK(road.valid);

    pp_boundary_t bad[3];
    (void)memset(bad, 0, sizeof(bad));
    for (size_t i = 0U; i < 3U; i++) {
        bad[i].view_end = 40.0;
        bad[i].variance[0] = 9.0e-4;
        bad[i].variance[1] = 4.0e-6;
        bad[i].terms = 4U;
    }
    bad[0].poly.c[0] = NAN;
    bad[1].variance[0] = NAN;
    bad[2].view_start = 40.0;
    for (size_t i = 0U; i < 3U; i++) {
        const pp_road_frame_t one = {{&bad[i], NULL}, {false, false}, NULL, WIDTH_M};
        const pp_road_frame_t both = {{&bad[i], &bad[i]}, {false, false}, NULL, WIDTH_M};
        pp_road_update(&road, &one, &pp_calibration);
        pp_road_update(&road, &both, &pp_calibration);
        PP_CHECK(road.valid);
        PP_CHECK_NEAR(road.x[PP_ROAD_E], 0.1, 1.0e-9);
    }
    const pp_motion_t broken[3] = {{NAN, 0.0, 0.0}, {0.0, INFINITY, 0.0}, {0.0, 0.0, NAN}};
    for (size_t i = 0U; i < 3U; i++) {
        pp_road_predict(&road, &broken[i], DT_S, &pp_calibration);
        PP_CHECK(!road.valid);
        pp_road_start(&road, &ref);
        PP_CHECK(road.valid);
    }
    const pp_motion_t back = {-10.0, 0.0, 0.0};
    pp_road_start(&road, &ref);
    pp_road_predict(&road, &back, DT_S, &pp_calibration);
    PP_CHECK(!road.valid);
}

static void test_covariance_stays_valid(void)
{
    scene_t sc = scene(s_curve, 25.0, 6.0, 80.0);
    sc.noise = 1.0;
    sc.seconds = 12.0;
    (void)run(&sc);
    for (uint32_t i = 0U; i < PP_ROAD_N; i++) {
        PP_CHECK(road.p[i][i] > 0.0);
        for (uint32_t j = 0U; j < i; j++) {
            PP_CHECK_NEAR(road.p[i][j], road.p[j][i], 1.0e-15);
            PP_CHECK((road.p[i][j] * road.p[i][j]) <= (1.0001 * road.p[i][i] * road.p[j][j]));
        }
    }
}

/* PP-TS-037: các ca chung cho mọi cách chọn vạch. Ngưỡng là sai số tâm làn chấp nhận được, không phải
 * hành vi bên trong của một phương án. */
static const char *const SELECTOR_NAMES[SELECTORS] = {"V0", "V1", "V2"};
static double flare_c2 = 0.0;
static double curve_radius = 1.0;

static double flare_right_at_100(double s)
{
    const double a = fmax(0.0, s - 100.0);
    return -flare_c2 * a * a;
}

static double widen_left_eased(double s)
{
    const double u = ramp(s, 100.0, 100.0);
    return 0.75 * u * u * (3.0 - (2.0 * u));
}

static double widen_right_eased(double s) { return -widen_left_eased(s); }
static double curve_left(double s) { return ramp(s, 40.0, 20.0) / curve_radius; }
static double taper_slope = 0.0;

/* Lối ra dạng vát: vạch phải đi thẳng theo góc vát từ s = 100 m, tới khi cách vạch cũ một làn. */
static double taper_right_at_100(double s)
{
    return -fmin(WIDTH_M, taper_slope * fmax(0.0, s - 100.0));
}

static double taper_left_at_100(double s) { return -taper_right_at_100(s); }

static uint32_t selection_failures[SELECTORS];

/* Ca so sánh của study: ca trượt được in ra và đếm cho từng phương án, kể cả bản hiện tại, không làm
 * hỏng bộ test. Khi study được quyết định, ca của phương án được chọn thành PP_CHECK. */
static void selection_check(bool ok, const char *name)
{
    if (!ok) {
        selection_failures[selector]++;
        (void)printf("TRƯỢT %s: %s\n", SELECTOR_NAMES[selector], name);
    }
}

static void report(const char *name, uint32_t sel, const errors_t *err)
{
    (void)printf("%-36s %s  e_max %6.3f  e_end %+7.3f  kappa_max %.5f", name, SELECTOR_NAMES[sel], err->e_max,
                 err->e_end, err->kappa_max);
    if (sel == SELECT_HYPOTHESIS) {
        static const char *const HYP[PP_ROAD_HYPS] = {"H2", "HL", "HR"};
        (void)printf("  thắng %s", HYP[hyps.best]);
    }
    (void)printf("\n");
}

/* Một vạch loe ra, đường thẳng, độ cong của vạch 2·c2 từ 0,002 tới 0,02 1/m. Cờ loe bật lúc vạch vừa
 * loe trong tầm nhìn, bật muộn khi khe đã mở rõ, hoặc không bật. */
static void test_selection_one_line_flaring(void)
{
    static const double C2[] = {0.001, 0.003, 0.01};
    static const double FLAG_FROM[] = {1.5, 4.0, INFINITY};
    static const char *const FLAG_NAMES[] = {"sớm", "muộn", "không"};
    for (uint32_t sel = 0U; sel < SELECTORS; sel++) {
        selector = sel;
        for (uint32_t i = 0U; i < 3U; i++) {
            for (uint32_t j = 0U; j < 3U; j++) {
                scene_t sc = scene(straight, 14.0, 0.0, 60.0);
                sc.noise = 1.0;
                sc.seconds = 10.0;
                flare_c2 = C2[i];
                sc.right_extra = flare_right_at_100;
                sc.hint = 2U;
                sc.hint_from = FLAG_FROM[j];
                const errors_t err = run(&sc);
                char name[64];
                (void)snprintf(name, sizeof(name), "loe c2 %.3f, cờ %s", C2[i], FLAG_NAMES[j]);
                report(name, sel, &err);
                if (FLAG_FROM[j] < INFINITY) {
                    selection_check(fabs(err.e_end) < 0.15, name);
                }
            }
        }
    }
    selector = SELECT_CURRENT;
}

/* Lối ra vát 1°, 3°, 5° ở 25 m/s: vạch tách đi thẳng, không cong dần. Với cờ loe, tâm làn phải theo vạch
 * kia; không cờ thì chỉ in kết quả. */
static void test_selection_exit_taper(void)
{
    static const double DEG[] = {1.0, 3.0, 5.0};
    static const double FLAG_FROM[] = {0.5, 2.5, INFINITY};
    static const char *const FLAG_NAMES[] = {"sớm", "muộn", "không"};
    for (uint32_t sel = 0U; sel < SELECTORS; sel++) {
        selector = sel;
        for (uint32_t k = 0U; k < 6U; k++) {
            const uint32_t i = k % 3U;
            const bool left = k >= 3U;  /* Vạch trái tách: kiểm thứ tự giả thuyết không quyết định kết quả. */
            for (uint32_t j = 0U; j < 3U; j++) {
                scene_t sc = scene(straight, 25.0, 0.0, 60.0);
                sc.noise = 1.0;
                sc.seconds = 8.0;
                taper_slope = tan(DEG[i] * PI / 180.0);
                if (left) {
                    sc.left_extra = taper_left_at_100;
                } else {
                    sc.right_extra = taper_right_at_100;
                }
                sc.hint = left ? 1U : 2U;
                sc.hint_from = FLAG_FROM[j];
                const errors_t err = run(&sc);
                char name[64];
                (void)snprintf(name, sizeof(name), "vát %.0f° %s, cờ %s", DEG[i], left ? "trái" : "phải",
                               FLAG_NAMES[j]);
                report(name, sel, &err);
                if (FLAG_FROM[j] < INFINITY) {
                    selection_check(fabs(err.e_end) < 0.15, name);
                }
            }
        }
    }
    selector = SELECT_CURRENT;
}

/* Làn mở rộng đều hai bên 1,5 m trên 100 m: tâm làn vẫn ở giữa hai vạch. */
static void test_selection_even_widening(void)
{
    for (uint32_t sel = 0U; sel < SELECTORS; sel++) {
        selector = sel;
        scene_t sc = scene(straight, 25.0, 0.0, 60.0);
        sc.noise = 1.0;
        sc.seconds = 8.0;
        sc.left_extra = widen_left_eased;
        sc.right_extra = widen_right_eased;
        errors_t err = run(&sc);
        report("mở rộng đều 1,5 m / 100 m", sel, &err);
        selection_check(err.e_max < 0.10, "mở rộng đều");
        sc.hint = 1U;
        sc.hint_from = 1.0;
        err = run(&sc);
        report("mở rộng đều, cờ sai vạch trái", sel, &err);
        selection_check(err.e_max < 0.10, "mở rộng đều, cờ sai vạch trái");
    }
    selector = SELECT_CURRENT;
}

/* Cua R 300, 150, 80 m, hai vạch song song, cờ loe bật sai suốt ở vạch trong hoặc vạch ngoài. */
static void test_selection_curve_with_wrong_flag(void)
{
    static const double RADIUS[] = {300.0, 150.0, 80.0};
    static const double SPEED[] = {25.0, 20.0, 14.0};
    for (uint32_t sel = 0U; sel < SELECTORS; sel++) {
        selector = sel;
        for (uint32_t i = 0U; i < 3U; i++) {
            for (uint32_t hint = 1U; hint <= 2U; hint++) {
                curve_radius = RADIUS[i];
                scene_t sc = scene(curve_left, SPEED[i], 0.0, 60.0);
                sc.noise = 1.0;
                sc.seconds = 6.0;
                sc.hint = hint;
                const errors_t err = run(&sc);
                char name[64];
                (void)snprintf(name, sizeof(name), "cua R %.0f, cờ sai vạch %s", RADIUS[i],
                               (hint == 1U) ? "trong" : "ngoài");
                report(name, sel, &err);
                selection_check(err.e_max < 0.10, name);
            }
        }
    }
    selector = SELECT_CURRENT;
}

int main(void)
{
    test_weaving_is_not_road_curvature();
    test_bend_seen_only_ahead();
    test_tight_bend();
    test_s_curve_longer_than_a_cubic();
    test_day_noise();
    test_learns_yaw_rate_bias();
    test_prediction_without_lines();
    test_one_line_leaving();
    test_line_leaving_where_the_bend_starts();
    test_symmetric_widening_keeps_the_middle();
    test_steady_hint_settles_a_gentle_opening();
    test_flagged_line_is_left_out_before_the_gap_opens();
    test_line_moving_inward_is_followed();
    test_lost_suspect_line_is_forgotten();
    test_lines_with_different_views();
    test_write();
    test_view_end_follows_the_reported_range();
    test_outer_line_seen_past_the_centre();
    test_line_is_compared_in_the_camera_fit(1.0);
    test_line_is_compared_in_the_camera_fit(-1.0);
    test_line_that_cannot_be_compared();
    test_projection_after_a_hard_turn(1.0);
    test_projection_after_a_hard_turn(-1.0);
    test_agrees_with_t2();
    test_restart_keeps_bias();
    test_lane_change_moves_the_centre();
    test_long_gap_is_not_evidence();
    test_bad_input_is_ignored();
    test_covariance_stays_valid();
    test_selection_one_line_flaring();
    test_selection_exit_taper();
    test_selection_even_widening();
    test_selection_curve_with_wrong_flag();
    (void)printf("PP-TS-037 ca trượt: V1 %u, V2 %u\n", selection_failures[SELECT_HYPOTHESIS],
                 selection_failures[SELECT_FLAG]);
    return PP_TEST_RESULT();
}
