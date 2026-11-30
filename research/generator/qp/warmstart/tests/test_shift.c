/* L0 của phép dịch warm start được dùng khi MLP nằm ngoài miền. */

#include <math.h>
#include <string.h>

#include "generators/qp.h"
#include "pp_test.h"
#include "shift.h"

#define N PP_QP_N
#define CYCLE_S (0.025)

/* Chuỗi tuyến tính 1 + 2i dịch 25 ms = 1/4 bước 0,1 s: 1 + 2(i + 0,25); phần tử cuối giữ nguyên. */
static void test_shift_quarter_step_linear(void)
{
    double in[N];
    double out[N];
    for (size_t i = 0U; i < N; i++) {
        in[i] = 1.0 + (2.0 * (double)i);
    }
    PP_CHECK(sws_shift_hold(in, out, N, PP_GRID_STEP_S, CYCLE_S));
    for (size_t i = 0U; (i + 1U) < N; i++) {
        PP_CHECK_NEAR(out[i], 1.0 + (2.0 * ((double)i + 0.25)), 1e-12);
    }
    PP_CHECK(out[N - 1U] == in[N - 1U]);
}

/* Jerk hằng từng đoạn: out[i] bằng trung bình jerk trên đoạn [i·step + dt, (i+1)·step + dt) của chuỗi cũ. */
static void test_shift_is_mean_over_shifted_interval(void)
{
    double in[N];
    double out[N];
    for (size_t i = 0U; i < N; i++) {
        in[i] = sin(0.7 * (double)i) + (0.1 * (double)i);
    }
    PP_CHECK(sws_shift_hold(in, out, N, PP_GRID_STEP_S, CYCLE_S));
    const size_t sub = 4000U;
    for (size_t i = 0U; i < N; i++) {
        double sum = 0.0;
        for (size_t q = 0U; q < sub; q++) {
            const double t = ((double)i * PP_GRID_STEP_S) + CYCLE_S
                             + (((double)q + 0.5) * PP_GRID_STEP_S / (double)sub);
            size_t idx = (size_t)(t / PP_GRID_STEP_S);
            idx = (idx < N) ? idx : (N - 1U);
            sum += in[idx];
        }
        PP_CHECK_NEAR(out[i], sum / (double)sub, 1e-9);
    }
}

/* Dịch 0,25 s (2,5 bước) trên 5 mẫu: hai mẫu đầu nội suy 1/2, phần còn lại giữ jerk cuối; dịch quá chuỗi
 * cho toàn mẫu cuối. */
static void test_shift_tail_holds_last(void)
{
    const double in[5] = {1.0, 3.0, 7.0, 11.0, 13.0};
    double out[5];
    PP_CHECK(sws_shift_hold(in, out, 5U, 0.1, 0.25));
    PP_CHECK_NEAR(out[0], 9.0, 1e-12);
    PP_CHECK_NEAR(out[1], 12.0, 1e-12);
    PP_CHECK(out[2] == 13.0);
    PP_CHECK(out[3] == 13.0);
    PP_CHECK(out[4] == 13.0);
    PP_CHECK(sws_shift_hold(in, out, 5U, 0.1, 10.0));
    for (size_t i = 0U; i < 5U; i++) {
        PP_CHECK(out[i] == 13.0);
    }
    /* Trên chuỗi tuyến tính, dịch 50 ms một lần bằng hai lần dịch 25 ms (ngoài đoạn giữ đuôi). */
    double once[5];
    double twice[5];
    const double lin[5] = {0.0, 1.0, 2.0, 3.0, 4.0};
    PP_CHECK(sws_shift_hold(lin, once, 5U, 0.1, CYCLE_S));
    PP_CHECK(sws_shift_hold(once, once, 5U, 0.1, CYCLE_S));
    PP_CHECK(sws_shift_hold(lin, twice, 5U, 0.1, 2.0 * CYCLE_S));
    for (size_t i = 0U; (i + 2U) < 5U; i++) {
        PP_CHECK_NEAR(once[i], twice[i], 1e-12);
    }
}

/* Dịch tại chỗ trùng từng bit với dịch ra mảng khác; dt = 0 giữ nguyên; input sai thì không ghi. */
static void test_shift_in_place_zero_and_invalid(void)
{
    double in[N];
    double out[N];
    double inplace[N];
    for (size_t i = 0U; i < N; i++) {
        in[i] = cos(0.3 * (double)i);
    }
    (void)memcpy(inplace, in, sizeof(in));
    PP_CHECK(sws_shift_hold(in, out, N, PP_GRID_STEP_S, 0.06));
    PP_CHECK(sws_shift_hold(inplace, inplace, N, PP_GRID_STEP_S, 0.06));
    PP_CHECK(memcmp(out, inplace, sizeof(out)) == 0);
    PP_CHECK(sws_shift_hold(in, out, N, PP_GRID_STEP_S, 0.0));
    PP_CHECK(memcmp(out, in, sizeof(out)) == 0);

    double keep[N];
    (void)memcpy(keep, out, sizeof(out));
    PP_CHECK(!sws_shift_hold(in, out, N, PP_GRID_STEP_S, -0.025));
    PP_CHECK(!sws_shift_hold(in, out, N, PP_GRID_STEP_S, NAN));
    PP_CHECK(!sws_shift_hold(in, out, N, PP_GRID_STEP_S, INFINITY));
    PP_CHECK(!sws_shift_hold(in, out, N, 0.0, CYCLE_S));
    PP_CHECK(!sws_shift_hold(in, out, 0U, PP_GRID_STEP_S, CYCLE_S));
    PP_CHECK(!sws_shift_hold(NULL, out, N, PP_GRID_STEP_S, CYCLE_S));
    PP_CHECK(memcmp(out, keep, sizeof(out)) == 0);
}

int main(void)
{
    test_shift_quarter_step_linear();
    test_shift_is_mean_over_shifted_interval();
    test_shift_tail_holds_last();
    test_shift_in_place_zero_and_invalid();
    return PP_TEST_RESULT();
}
