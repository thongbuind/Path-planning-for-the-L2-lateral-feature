/* Đặc trưng đầu vào của MLP luồng C (PP-TS-031), dùng chung cho teacher và mọi generator MLP để hai bên
 * tính giống hệt nhau. Chỉ lấy từ bài toán QP dựng từ input của planner (pp_t7_qp_problem). Bản Python
 * tham chiếu: research/generator/qp/training/mlp/common.py (features). */

#ifndef LAB_MLP_FEATURES_H
#define LAB_MLP_FEATURES_H

#include "generators/qp.h"

/* 0–3: trạng thái đầu và mục tiêu; 4–5: hành lang tại k = 0; 6–12: tóm tắt path cũ trong vùng
 * continuity; 13–16: v; 17–20: ax; 21–27: v²κ; 28–34: j_ref = v³κ' + 2v ax κ;
 * 35–40: hành lang tại k = 9, 19, 29; 41: ay_limit; 42: recentering; 43: follow; 44: from_old. */
#define MLP_FEATURES (45U)
#define MLP_FEAT_V0 (13U)
#define MLP_OUTPUTS (PP_QP_N)

/* Phép soi gương d → −d (κ → −κ, κ' → −κ') đổi bài toán QP thành bài toán đối xứng, nghiệm jerk đổi dấu.
 * Trên đặc trưng: nhóm lẻ đổi dấu, cặp hành lang (d_min, d_max) → (−d_max, −d_min), nhóm chẵn giữ nguyên. */
#define MLP_EVEN (13U)  /* 6, 13–16, 17–20, 41, 42, 43, 44 */
#define MLP_ODD (24U)   /* 0–3, 7–12, 21–27, 28–34 */
#define MLP_PAIRS (4U)  /* (4, 5), (35, 36), (37, 38), (39, 40) */

void mlp_features(const pp_qp_problem_t *pb, double out[MLP_FEATURES]);

#endif
