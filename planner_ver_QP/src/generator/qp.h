#ifndef PP_QP_H
#define PP_QP_H

#include <stddef.h>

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
    bool warm;
} pp_qp_ws_t;

/* Mỗi phần tử k tương ứng t_{k+1}. */
typedef struct {
    pp_lateral_state_t start;
    double d_target;
    double d_target_shift;  /* Bù offset của path đã công bố trong hàm mục tiêu. */
    double v[PP_QP_N];
    double ax[PP_QP_N];
    double kappa[PP_QP_N];
    double d_max[PP_QP_N];
    double d_min[PP_QP_N];
    double d_old[PP_QP_N];
    bool has_old[PP_QP_N];
    double ay_limit;
    double jerk_limit;
    double wheel_curvature_max;  /* 1/m, 0 nếu caller không cung cấp giới hạn góc lái. */
    double dkappa[PP_QP_N];
    bool recentering;
    bool follow;
    bool from_old;
} pp_qp_problem_t;

typedef struct {
    double velocity[PP_QP_N];
    double position[PP_QP_N];
    double gram[PP_QP_N * (PP_QP_N + 1U) / 2U];
    double p[PP_QP_N][PP_QP_N];
    double l[PP_QP_N][PP_QP_N];
} pp_qp_matrices_t;

typedef struct {
    double q[PP_QP_VARS];
    double lo[PP_QP_ROWS];
    double hi[PP_QP_ROWS];
    double raw_lo_a[PP_QP_N];
    double raw_hi_a[PP_QP_N];
    double d_free[PP_QP_N];
    double v_free[PP_QP_N];
} pp_qp_bounds_t;

/* Bộ nhớ tạm của solver nằm trong instance LCC. */
typedef struct {
    pp_qp_matrices_t matrices;
    pp_qp_bounds_t bounds;
} pp_qp_scratch_t;

typedef struct {
    const pp_qp_problem_t *problem;
    const pp_calibration_t *cal;
    const double *seed;
} pp_qp_request_t;

typedef enum {
    PP_QP_NUMERIC_FAILURE,
    PP_QP_APPROXIMATE,
    PP_QP_CONSTRAINTS_MET
} pp_qp_status_t;

void pp_qp_reset(pp_qp_ws_t *ws);
double pp_qp_reference_jerk(const pp_qp_problem_t *pb, size_t k);
/* Chỉ gọi với mẫu có has_old[k]. */
double pp_qp_continuity_target(const pp_qp_problem_t *pb, size_t k);
void pp_qp_clamp_seed(const pp_qp_problem_t *pb, double seed[PP_QP_N]);

/* Trạng thái solver chỉ mô tả nghiệm nội bộ. Kiểm tra path cuối thuộc tầng gọi. */
pp_qp_status_t pp_qp_solve(pp_qp_ws_t *ws, pp_qp_scratch_t *scratch,
                            const pp_qp_request_t *request, pp_lateral_path_t *out);

#endif
