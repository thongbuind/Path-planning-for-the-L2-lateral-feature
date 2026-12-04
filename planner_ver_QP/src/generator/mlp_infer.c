#include <math.h>
#include <stddef.h>

#include "mlp_infer.h"

#define F MLP_FEATURES
#define H MLP_HIDDEN
#define O MLP_OUTPUTS

/* Chỉ số đặc trưng theo nhóm gương (mlp_features.h). */
static const size_t even_idx[MLP_EVEN] = {6U, 13U, 14U, 15U, 16U, 17U, 18U, 19U, 20U, 41U, 42U, 43U, 44U};
static const size_t odd_idx[MLP_ODD] = {0U, 1U, 2U, 3U, 7U, 8U, 9U, 10U, 11U, 12U,
                                        21U, 22U, 23U, 24U, 25U, 26U, 27U,
                                        28U, 29U, 30U, 31U, 32U, 33U, 34U};
static const size_t pair_idx[MLP_PAIRS][2] = {{4U, 5U}, {35U, 36U}, {37U, 38U}, {39U, 40U}};

static float relu(float v)
{
    return (v > 0.0F) ? v : 0.0F;
}

static uint32_t normalize(const mlp_model_t *model, const double features[F],
                          double ood_sigma, float xn[F])
{
    for (size_t i = 0U; i < F; ++i) {
        if (!isfinite(features[i])) {
            return MLP_NOT_FINITE;
        }
        const double dev = features[i] - (double)model->mean[i];
        if (model->inv_std[i] == 0.0F) {
            /* sigma của đặc trưng hằng là sai số biểu diễn, độc lập với ngưỡng OOD. */
            if (fabs(dev) > (double)model->sigma[i]) {
                return MLP_FIXED_FEATURE_MISMATCH;
            }
            xn[i] = 0.0F;
            continue;
        }
        if (fabs(dev) > ood_sigma * (double)model->sigma[i]) {
            return MLP_OUT_OF_DOMAIN;
        }
        xn[i] = (float)dev * model->inv_std[i];
    }
    return MLP_OK;
}

static void parity_features(const float xn[F], float even[MLP_EVEN_IN], float odd[MLP_ODD_IN])
{
    for (size_t i = 0U; i < MLP_EVEN; ++i) {
        even[i] = xn[even_idx[i]];
    }
    for (size_t i = 0U; i < MLP_ODD; ++i) {
        odd[i] = xn[odd_idx[i]];
    }
    /* Với cặp (d_min, d_max), nửa hiệu là phần chẵn và nửa tổng là phần lẻ. */
    for (size_t p = 0U; p < MLP_PAIRS; ++p) {
        const float a = xn[pair_idx[p][0]];
        const float b = xn[pair_idx[p][1]];
        even[MLP_EVEN + p] = 0.5F * (b - a);
        odd[MLP_ODD + p] = 0.5F * (a + b);
    }
}

typedef struct {
    float normal[H];
    float mirror[H];
} mlp_pair_t;

static void first_layer(const mlp_model_t *model, const float xn[F], mlp_pair_t *out)
{
    float even[MLP_EVEN_IN];
    float odd[MLP_ODD_IN];
    parity_features(xn, even, odd);
    for (size_t h = 0U; h < H; ++h) {
        const float *we = &model->w_even[h * MLP_EVEN_IN];
        const float *wo = &model->w_odd[h * MLP_ODD_IN];
        float se = model->b1[h];
        float so = 0.0F;
        for (size_t i = 0U; i < MLP_EVEN_IN; ++i) {
            se += we[i] * even[i];
        }
        for (size_t i = 0U; i < MLP_ODD_IN; ++i) {
            so += wo[i] * odd[i];
        }
        out->normal[h] = relu(se + so);
        out->mirror[h] = relu(se - so);
    }
}

static void dense_pair(const float *weights, const float *bias, const mlp_pair_t *in, mlp_pair_t *out)
{
    for (size_t h = 0U; h < H; ++h) {
        const float *w = &weights[h * H];
        float a = bias[h];
        float b = bias[h];
        for (size_t i = 0U; i < H; ++i) {
            a += w[i] * in->normal[i];
            b += w[i] * in->mirror[i];
        }
        out->normal[h] = relu(a);
        out->mirror[h] = relu(b);
    }
}

static void output_layer(const mlp_model_t *model, const mlp_pair_t *in, double jerk[O])
{
    float difference[H];
    for (size_t h = 0U; h < H; ++h) {
        difference[h] = 0.5F * (in->normal[h] - in->mirror[h]);
    }
    /* Bias lớp ra và trung bình nhãn triệt tiêu trong hiệu hai nhánh. */
    for (size_t k = 0U; k < O; ++k) {
        const float *w = &model->w4[k * H];
        float sum = 0.0F;
        for (size_t h = 0U; h < H; ++h) {
            sum += w[h] * difference[h];
        }
        jerk[k] = (double)(sum * model->out_scale[k]);
    }
}

uint32_t mlp_jerk(const mlp_model_t *model, const double features[F], double jerk[O], double ood_sigma)
{
    float xn[F];
    const uint32_t code = normalize(model, features, ood_sigma, xn);
    if (code == MLP_OK) {
        mlp_pair_t a;
        mlp_pair_t b;
        first_layer(model, xn, &a);
        dense_pair(model->w2, model->b2, &a, &b);
        dense_pair(model->w3, model->b3, &b, &a);
        output_layer(model, &a, jerk);
    }
    return code;
}
