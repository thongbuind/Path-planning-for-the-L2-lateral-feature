/* QP T7 dùng jerk ngang theo lưới thời gian, với biến nới mềm để giữ bài toán khả thi (PP-TS-003). */

#ifndef PP_QP_H
#define PP_QP_H

#include <stdbool.h>
#include <stdint.h>

#include "lateral_state.h"
#include "pp_calibration.h"
#include "pp_path.h"

#define PP_QP_N (PP_TRAJECTORY_POINTS - 1U)
#define PP_QP_BLOCKS (3U)
#define PP_QP_VARS (PP_QP_BLOCKS * PP_QP_N)
#define PP_QP_ROWS (8U * PP_QP_N)

typedef struct {
    double x[PP_QP_VARS];
    double z[PP_QP_ROWS];
    double y[PP_QP_ROWS];
    double rho;
    double d_target;
    double residual;
    double slack;
    bool warm;
    uint32_t iterations;  /* Số vòng ADMM của lần giải gần nhất. */
} pp_qp_ws_t;

/* Mảng ứng với t_1 tới t_30; phần tử k là t_{k+1}. */
typedef struct {
    pp_lateral_state_t start;
    double d_target;
    double v[PP_QP_N];
    double ax[PP_QP_N];
    double kappa[PP_QP_N];
    double d_max[PP_QP_N];  /* Hành lang [m], dương về trái. */
    double d_min[PP_QP_N];
    double d_old[PP_QP_N];
    bool has_old[PP_QP_N];
    double ay_limit;
    double jerk_limit;
    double dkappa[PP_QP_N];
    bool recentering;
    bool follow;
    bool from_old;
} pp_qp_problem_t;

void pp_qp_reset(pp_qp_ws_t *ws);

/* Ghi trạng thái bắt đầu vào điểm 0. Trả false nếu kết quả có giá trị không hữu hạn. */
bool pp_generate_qp(pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                    pp_lateral_path_t *out);

/* Như pp_generate_qp, nhưng khi seed khác NULL thì jerk xuất phát của ADMM là seed[0..PP_QP_N-1] thay
 * cho warm start và biến nới được tính nhất quán theo seed. Dùng cho generator nghiên cứu. */
bool pp_generate_qp_seeded(pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                           const double seed[PP_QP_N], pp_lateral_path_t *out);

/* So sánh hàm mục tiêu QP + phạt vi phạm ràng buộc cứng giữa seed mới và ws->x (đã dịch).
 * Trả true nếu seed tốt hơn (hoặc ws chưa warm). */
bool pp_qp_prefer_seed(const pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                       const double seed[PP_QP_N]);

/* Residual nguyên thủy tương đối và tổng trị tuyệt đối biến nới của lần giải gần nhất. */
void pp_qp_stats(const pp_qp_ws_t *ws, double *residual, double *slack);

/* Kiểm nghiệm của ws (residual đối ngẫu tương đối và vi phạm hàng cứng a_y, jerk theo bounds() của qp.c). */
void pp_qp_check(const pp_qp_ws_t *ws, const pp_calibration_t *cal, const pp_qp_problem_t *pb,
                 double d_target_before, bool warm_before, double *dual, double *viol_ay, double *viol_jerk);

#endif
