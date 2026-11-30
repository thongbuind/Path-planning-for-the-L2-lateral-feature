#ifndef PP_T7_QP_PROBLEM_H
#define PP_T7_QP_PROBLEM_H

#include "generators/pp_t7_input.h"
#include "generators/qp.h"

/* Dựng bài toán QP jerk từ input: hành lang, độ cong, tốc độ trên t_1 tới t_30 và path cũ chiếu lên ref. */
void pp_t7_qp_problem(const pp_calibration_t *cal, const pp_t7_input_t *in, pp_qp_problem_t *pb);

#endif
