"""Vạch cong dần khi xe tới gần ngã tư: thay L1, R1 của camera giao lộ bằng hình số hóa từ ảnh của mentor.

Ảnh (2026-11-30) vẽ vạch trái ở bốn thời điểm T-3 đến T+0: càng gần ngã tư vạch càng cong, tới bán kính vài chục
mét; vạch phải vẫn thẳng tới khoảng 44 m. Camera đã tự xử lý góc 90 độ, nên vạch báo ra là một đường cong trơn.
Số đo lấy từ ảnh nên chỉ gần đúng. Ảnh không cho khoảng cách giữa các bước, độ tin cậy hay vị trí T+0 so với ngã
tư; các số đó là tham số của kịch bản (nhóm tự thống nhất).

Điểm nằm ở vị trí thật của hai vạch làn ego nên không có bước nhảy khi vào chế độ này. Không mô hình hóa che khuất.
"""

from dataclasses import dataclass, replace
from math import cos, sin

import numpy as np

from interfaces import LaneLine, LaneWidthSource, LineStatus, LineType, Side
from sim.sensors.line_fit import fit_line, lateral_sigma

STEPS = 3  # Từ T-3 đến T+0.
N_POINTS = 60
STRAIGHT_X_M = (3.9, 42.0)  # Đoạn thấy của vạch thẳng: đầu xe tới tầm nhìn gần bằng ảnh mentor.
MENTOR_LEFT_Y_M = 1.56  # Vạch trái cạnh xe ở T-3 trong ảnh; hình dạng dưới đây tính theo độ lệch so với mức này.
# (x phía trước, y sang trái) [m], đọc từ ảnh mentor theo lưới 5 m.
MENTOR_LEFT_XY_M = {
    -3: ((3.88, 1.56), (14.68, 2.44), (21.88, 3.24), (31.28, 5.04), (41.68, 7.24)),
    -2: ((2.48, 2.36), (7.08, 3.44), (13.88, 5.04), (20.48, 7.64), (24.68, 10.08), (31.88, 15.12), (37.40, 19.44)),
    -1: ((3.28, 3.16), (6.48, 5.04), (12.28, 7.64), (16.08, 10.08), (21.08, 15.12), (25.08, 20.16), (29.00, 25.32)),
    0: ((3.68, 2.52), (5.88, 5.04), (8.28, 10.08), (9.88, 15.12), (11.16, 20.16), (12.16, 25.32)),
}


def _shape(step: int):
    if step < -STEPS:
        return np.linspace(*STRAIGHT_X_M, N_POINTS), np.zeros(N_POINTS)
    x, y = np.array(MENTOR_LEFT_XY_M[step]).T
    xs = np.linspace(x.min(), x.max(), N_POINTS)
    return xs, np.polyval(np.polyfit(x, y, 3), xs) - MENTOR_LEFT_Y_M


_SHAPES = {k: _shape(k) for k in range(-STEPS - 1, 1)}


def bent_shape(u: float):
    """(x, độ lệch ra ngoài) [m] ở bước u. u = -4 là vạch thẳng, -3 đến 0 là T-3 đến T+0; ở giữa thì nội suy."""
    u = float(np.clip(u, -STEPS - 1, 0.0))
    k = min(-1, int(np.floor(u)))
    w = u - k
    (xa, ya), (xb, yb) = _SHAPES[k], _SHAPES[k + 1]
    return (1 - w) * xa + w * xb, (1 - w) * ya + w * yb


@dataclass(slots=True)
class _Seen:
    """Lần MEASURED cuối: điểm đã có nhiễu trong hệ thế giới."""

    points: np.ndarray
    sigma: np.ndarray
    us: int


class LineSweep:
    """Thay hai vạch làn ego từ T-4 tới hết hộp giao lộ. Dừng hẳn khi trục sau ra khỏi làn hoặc camera đổi làn."""

    def __init__(self, cfg, junction, rng: np.random.Generator, view_start_m: float, view_end_m: float) -> None:
        # Luồng nhiễu riêng: camera nền rút số lần phụ thuộc vị trí xe, dùng chung thì lượt đối chứng lệch nhiễu.
        self.cfg, self.rng = cfg, rng.spawn(1)[0]
        self.view_start_m, self.view_end_m = view_start_m, view_end_m
        self.x0 = junction.stations["approach_stop_line"] - cfg.sweep_stop_gap_m  # Trục sau ở T+0.
        self.x_end = junction.stations["box_end"]
        marks = [p for p in junction.primitives
                 if p.leg == "approach" and p.klass in ("lane_line", "edge_line", "centre_line")]
        left = min((p for p in marks if p.points[0, 1] > 0), key=lambda p: p.points[0, 1])
        right = max((p for p in marks if p.points[0, 1] < 0), key=lambda p: p.points[0, 1])
        self.marks = {1: left, 2: right}
        self.y = {1: float(left.points[0, 1]), 2: float(right.points[0, 1])}
        self.bent = {"left": 1, "right": 2}.get(cfg.sweep)  # None: cả hai vạch thẳng (đối chứng).
        self.seen: dict[int, _Seen] = {}
        self.start_us: int | None = None
        self.width: float | None = None
        self.done = False

    def step_of(self, x: float) -> float:
        return (x - self.x0) / self.cfg.sweep_step_m

    def _visible(self, slot: int, u: float, now_us: int) -> bool:
        if slot == self.bent:
            return u <= 0.0
        period_us = round(self.cfg.sweep_flicker_s * 1e6)
        if u <= 0.0 and period_us:
            return (now_us - self.start_us) // period_us % 2 == 0  # Bắt đầu bằng nửa chu kỳ thấy vạch.
        return u <= 0.0 or self.cfg.sweep_after == "keep"

    def _line(self, slot, pose, now_us, lost, limit):
        """(LaneLine, điểm trong base_link). Điểm đã ghi được đưa về tư thế hiện tại, nên PREDICTED bù chuyển động."""
        seen = self.seen.get(slot)
        if seen is None:
            return lost, None
        age = (now_us - seen.us) * 1e-6
        if age > self.cfg.hold_s:
            del self.seen[slot]
            return lost, None
        c, s = cos(pose.yaw), sin(pose.yaw)
        d = seen.points - (pose.x, pose.y)
        pts = np.stack([c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1]], axis=1)
        end = self.view_end_m if limit is None else min(limit, self.view_end_m)
        keep = (pts[:, 0] >= self.view_start_m) & (pts[:, 0] <= end)
        pts, sigma = pts[keep], seen.sigma[keep]
        if len(pts) < max(5, self.cfg.min_points) or float(np.ptp(pts[:, 0])) < self.cfg.min_span_m:
            return lost, None
        coeffs, var = fit_line(pts[:, 0], pts[:, 1], sigma, degree=3)  # Mặc định chọn bậc 2 cho đoạn dưới 40 m, không theo được T+0.
        status, conf = LineStatus.MEASURED, self.cfg.sweep_conf
        if age > 0.0:
            status, conf = LineStatus.PREDICTED, conf * (1.0 - age / self.cfg.hold_s)
            var = var + np.array([(0.1 * age) ** 2, (0.01 * age) ** 2, 0.0, 0.0])
        mark = self.marks[slot]
        line_type = LineType.SOLID if slot == self.bent else mark.line_type
        crossable = mark.crossable_from_right if slot == 1 else mark.crossable_from_left
        return LaneLine(*map(float, coeffs), tuple(map(float, var)), float(pts[:, 0].min()), float(pts[:, 0].max()),
                        float(conf), line_type, bool(crossable), status, float(age)), pts

    def apply(self, now_us: int, pose, msg, view_limits, lost_line, lost_edge):
        """(LaneModel mới, {slot: điểm}) trong cửa sổ, ngoài cửa sổ trả None để giữ nguyên camera giao lộ."""
        u = self.step_of(pose.x)
        if msg.lane_change != Side.NONE or not self.y[2] < pose.y < self.y[1] or pose.x >= self.x_end:
            self.done = True
        if self.done or u < -STEPS - 1:
            return None
        if self.start_us is None:
            self.start_us, self.width = now_us, msg.lane_width
        noise = self.rng.standard_normal((2, N_POINTS))  # Rút đủ cho hai vạch mỗi khung: các biến thể cùng seed so được.
        lines, points = [lost_line] * 4, {}
        for slot in (1, 2):
            if self._visible(slot, u, now_us):
                side = 1.0 if slot == 1 else -1.0
                x, out = bent_shape(u if slot == self.bent and self.cfg.sweep_bent else -STEPS - 1)
                sigma = lateral_sigma(x, self.cfg.mount_x_m, self.cfg.sigma_u_px, self.cfg.image_width_px,
                                      self.cfg.fov_deg)
                y = self.y[slot] + side * out + sigma * noise[slot - 1]
                self.seen[slot] = _Seen(np.stack([pose.x + x, y], axis=1), sigma, now_us)
            limit = None if view_limits is None else view_limits[slot]
            lines[slot], pts = self._line(slot, pose, now_us, lost_line, limit)
            if pts is not None:
                points[slot] = pts
        left, right = lines[1], lines[2]
        source = LaneWidthSource.REMEMBERED
        if left.status == right.status == LineStatus.MEASURED:
            # Bề rộng làn đang chạy đo ở chỗ gần xe nhất, nơi vạch cong chưa loe ra nhiều.
            x = max(left.view_range_start, right.view_range_start)
            self.width = _at(left, x) - _at(right, x)
            source = LaneWidthSource.MEASURED
        return replace(msg, lines=tuple(lines), road_edges=(lost_edge, lost_edge), lane_width=float(self.width),
                       lane_width_source=source), points


def _at(line: LaneLine, x: float) -> float:
    return line.c0 + x * (line.c1 + x * (line.c2 + x * line.c3))
