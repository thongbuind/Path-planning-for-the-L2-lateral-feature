"""Phép fit vạch từ các điểm có nhiễu pixel, dùng cho camera giao lộ và lỗi `fit_noise`."""

from math import radians, tan

import numpy as np

from sim.sensors.lane_camera import SIGMA_C0_M, SIGMA_C1

FOV_DEG = 100.0  # Các mức của camera giao lộ, nhóm tự thống nhất.
MOUNT_X_M = 1.5
IMAGE_WIDTH_PX = 1920.0
SIGMA_U_PX = 0.5
PRIOR_VAR = (0.0, 0.0, 0.005 ** 2, 5e-5 ** 2)  # Độ cong chưa mô hình hóa: |kappa| tới 0,01 1/m.
X_SCALE = 50.0
QUAD_SPAN_M = 4.0  # nhóm tự thống nhất: đoạn ngắn hơn mức này chỉ fit bậc một.


def lateral_sigma(x, mount_x_m=MOUNT_X_M, sigma_u_px=SIGMA_U_PX, image_width_px=IMAGE_WIDTH_PX, fov_deg=FOV_DEG):
    """Độ lệch chuẩn ngang [m] của điểm vạch cách trục sau x [m]."""
    f = (image_width_px / 2) / tan(radians(fov_deg) / 2)
    return np.maximum(SIGMA_C0_M, (x - mount_x_m) * sigma_u_px / f)


def fit_line(x, y, sigma, degree=None):
    """Hệ số c0 đến c3 và phương sai của từng hệ số. Bậc fit theo độ dài đoạn thấy, trừ khi cho sẵn `degree`."""
    n = len(x)
    if degree is None:
        span = float(x.max() - x.min())
        degree = 1 if span < QUAD_SPAN_M or float(x.min()) > 2.0 * span else 2 if span < 40.0 else 3
    deg = min(degree, n - 1)
    xs = x / X_SCALE
    A = np.vander(xs, deg + 1, increasing=True)
    w = 1.0 / np.maximum(sigma, 1e-3)
    Aw = A * w[:, None]
    sol, *_ = np.linalg.lstsq(Aw, y * w, rcond=None)
    cov = np.linalg.pinv(Aw.T @ Aw)
    r = (A @ sol - y) * w
    chi = max(1.0, float(r @ r) / max(1, n - deg - 1))
    coeffs = np.zeros(4)
    var = np.array(PRIOR_VAR)
    for k in range(deg + 1):
        coeffs[k] = sol[k] / X_SCALE ** k
        var[k] = cov[k, k] * chi / X_SCALE ** (2 * k)
    var[0] = max(var[0], SIGMA_C0_M ** 2)
    var[1] = max(var[1], SIGMA_C1 ** 2)
    return coeffs, var
