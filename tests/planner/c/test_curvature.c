#include <string.h>

#include "curvature.h"
#include "pp_test.h"

static pp_cubic_t centre_with_kappa(double kappa0, double slope)
{
    const pp_cubic_t c = {{0.0, 0.0, 0.5 * kappa0, slope / 6.0}};
    return c;
}

static void test_first_measurement_initialises(void)
{
    pp_curvature_t c;
    pp_curvature_reset(&c);
    const pp_cubic_t centre = centre_with_kappa(0.001, 1e-5);
    pp_curvature_update_camera(&c, &centre, 0.0, 0.0, 0.0, 80.0, &pp_calibration);
    PP_CHECK(c.valid[0] && c.valid[40] && !c.valid[41]);
    PP_CHECK_NEAR(c.kappa[10], 0.001 + (1e-5 * 20.0), 1e-12);
    const double floor_var = (double)pp_calibration.sigma_kappa_min * (double)pp_calibration.sigma_kappa_min;
    PP_CHECK_NEAR(c.var[10], floor_var, 1e-15);
}

static void test_outlier_gets_a_tenth_of_the_weight(void)
{
    pp_curvature_t c;
    pp_curvature_reset(&c);
    const pp_cubic_t right = centre_with_kappa(0.001, 0.0);
    const pp_cubic_t wrong = centre_with_kappa(0.002, 0.0);
    pp_curvature_update_camera(&c, &right, 0.0, 0.0, 0.0, 80.0, &pp_calibration);
    const double prior = c.kappa[5];
    const double var = c.var[5];
    const double r = (double)pp_calibration.sigma_kappa_min * (double)pp_calibration.sigma_kappa_min;
    pp_curvature_update_camera(&c, &wrong, 0.0, 0.0, 0.0, 80.0, &pp_calibration);
    /* 0,001 vượt ngưỡng k_jump × sigma, nên gain giảm còn một phần mười. */
    const double gain = 0.1 * var / (var + r);
    PP_CHECK_NEAR(c.kappa[5], prior + (gain * 0.001), 1e-12);
}

static void test_predict_shifts_by_distance(void)
{
    pp_curvature_t c;
    pp_curvature_reset(&c);
    const pp_cubic_t centre = centre_with_kappa(0.0, 1e-5);
    pp_curvature_update_camera(&c, &centre, 0.0, 0.0, 0.0, 80.0, &pp_calibration);
    pp_curvature_predict(&c, 3.0, &pp_calibration);
    PP_CHECK_NEAR(c.kappa[0], 1e-5 * 3.0, 1e-12);
    PP_CHECK_NEAR(c.kappa[10], 1e-5 * 23.0, 1e-12);
    PP_CHECK(!c.valid[40]);
    PP_CHECK(c.var[10] > (double)pp_calibration.sigma_kappa_min * (double)pp_calibration.sigma_kappa_min);
}

static void test_fit_recovers_line(void)
{
    pp_curvature_t c;
    double c2 = 0.0;
    double c3 = 0.0;
    pp_curvature_reset(&c);
    const pp_cubic_t centre = centre_with_kappa(0.002, -1e-5);
    pp_curvature_update_camera(&c, &centre, 0.0, 0.0, 0.0, 80.0, &pp_calibration);
    PP_CHECK(pp_curvature_fit(&c, 80.0, &c2, &c3));
    PP_CHECK_NEAR(c2, centre.c[2], 1e-12);
    PP_CHECK_NEAR(c3, centre.c[3], 1e-12);
}

static void test_yaw_rate_only_above_5_mps(void)
{
    pp_curvature_t c;
    pp_curvature_reset(&c);
    pp_curvature_update_yaw(&c, 0.01, 4.0, &pp_calibration);
    PP_CHECK(!c.valid[0]);
    pp_curvature_update_yaw(&c, 0.025, 25.0, &pp_calibration);
    PP_CHECK(c.valid[0]);
    PP_CHECK_NEAR(c.kappa[0], 0.001, 1e-12);
}

static void test_yaw_use_follows_the_build_choice(void)
{
    PP_CHECK(pp_curvature_uses_yaw(0.0) == (PP_T5_YAW_MODE != PP_T5_YAW_OFF));
    PP_CHECK(pp_curvature_uses_yaw(-0.2) == (PP_T5_YAW_MODE != PP_T5_YAW_OFF));
    PP_CHECK(pp_curvature_uses_yaw(0.1) == (PP_T5_YAW_MODE == PP_T5_YAW_ALWAYS));
}

/* Đường thẳng thấy từ 6 m tới 25 m, σ(c3) lớn, xe đang xoay về tâm làn. r / v chỉ kéo độ cong của
 * đường khi bản build dùng nó mà camera không đo được s = 0 (PP-PR-118). */
static void test_vehicle_turn_on_a_straight_road_without_near_view(void)
{
    const pp_cubic_t straight = centre_with_kappa(0.0, 0.0);
    const double sigma_c3 = 5.0e-5;
    const double x_start = 6.0;
    const double v = 8.33;
    const double yaw_rate = 0.03;
    pp_curvature_t c;
    double c2 = 0.0;
    double c3 = 0.0;
    pp_curvature_reset(&c);
    for (uint32_t i = 0U; i < 20U; i++) {
        pp_curvature_update_camera(&c, &straight, 0.0, sigma_c3 * sigma_c3, x_start, 25.0, &pp_calibration);
        if (pp_curvature_uses_yaw(x_start)) {
            pp_curvature_update_yaw(&c, yaw_rate, v, &pp_calibration);
        }
    }
    PP_CHECK(pp_curvature_fit(&c, 25.0, &c2, &c3));
    if (PP_T5_YAW_MODE == PP_T5_YAW_ALWAYS) {
        PP_CHECK(2.0 * c2 > 0.5 * yaw_rate / v);
    } else {
        PP_CHECK_NEAR(c2, 0.0, 1e-12);
        PP_CHECK_NEAR(c3, 0.0, 1e-12);
    }
}

int main(void)
{
    test_first_measurement_initialises();
    test_outlier_gets_a_tenth_of_the_weight();
    test_predict_shifts_by_distance();
    test_fit_recovers_line();
    test_yaw_rate_only_above_5_mps();
    test_yaw_use_follows_the_build_choice();
    test_vehicle_turn_on_a_straight_road_without_near_view();
    return PP_TEST_RESULT();
}
