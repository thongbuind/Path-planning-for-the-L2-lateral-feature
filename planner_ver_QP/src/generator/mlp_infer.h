/* Suy luận MLP 3 lớp ẩn × 64 (ReLU) của luồng C, đối xứng gương: j(x) = (g(x) − g(Mx)) / 2, nên
 * j(Mx) = −j(x) đúng từng bit (bài toán QP đối xứng khi soi gương, mlp_features.h). Không dùng heap,
 * không có biến toàn cục ngoài weights const của generator, cùng input cho cùng output. Bản numpy tham
 * chiếu: research/generator/qp/training/mlp/model.py (forward). */

#ifndef LAB_MLP_INFER_H
#define LAB_MLP_INFER_H

#include <stdbool.h>
#include <stdint.h>

#include "mlp_features.h"

#define MLP_HIDDEN (64U)
#define MLP_EVEN_IN (MLP_EVEN + MLP_PAIRS)  /* Đầu vào chẵn của lớp 1: 13 đặc trưng chẵn, 4 nửa hiệu của cặp. */
#define MLP_ODD_IN (MLP_ODD + MLP_PAIRS)  /* Đầu vào lẻ: 24 đặc trưng lẻ, 4 nửa tổng của cặp. */

typedef struct {
    const float *mean;  /* [MLP_FEATURES] trung bình của train (đối xứng gương). */
    const float *sigma;  /* [MLP_FEATURES] độ lệch chuẩn dùng cho kiểm ngoài miền (đã có sàn). */
    const float *inv_std;  /* [MLP_FEATURES] 1/σ khi chuẩn hóa; 0 với đặc trưng hằng trên train. */
    const float *w_even;  /* [MLP_HIDDEN][MLP_EVEN_IN] lớp 1, phần chẵn. */
    const float *w_odd;  /* [MLP_HIDDEN][MLP_ODD_IN] lớp 1, phần lẻ. */
    const float *b1;  /* [MLP_HIDDEN] */
    const float *w2;  /* [MLP_HIDDEN][MLP_HIDDEN] */
    const float *b2;  /* [MLP_HIDDEN] */
    const float *w3;  /* [MLP_HIDDEN][MLP_HIDDEN] */
    const float *b3;  /* [MLP_HIDDEN] */
    const float *w4;  /* [MLP_OUTPUTS][MLP_HIDDEN]; bias lớp ra triệt tiêu trong phép đối xứng. */
    const float *out_scale;  /* [MLP_OUTPUTS] σ của nhãn jerk [m/s³]. */
} mlp_model_t;

/* Mã kết quả của mlp_jerk. */
#define MLP_OK (0U)
#define MLP_NOT_FINITE (1U)  /* Đặc trưng không hữu hạn. */
#define MLP_OUT_OF_DOMAIN (2U)  /* Đặc trưng lệch quá MLP_OOD_SIGMA so với train. */
#define MLP_FIXED_FEATURE_MISMATCH (3U)  /* Giá trị hằng khác giá trị dùng khi train. */

/* Kiểm miền đặc trưng trước khi suy luận jerk [m/s³] trên t_0 tới t_29. */
uint32_t mlp_jerk(const mlp_model_t *model, const double features[MLP_FEATURES],
                  double jerk[MLP_OUTPUTS], double ood_sigma);

#endif
