"""Tiêm lỗi sau lúc camera chụp và trước khi phát LaneModel. LaneModel không báo cờ lỗi cho planner
(PP-ASM-009).
"""

from dataclasses import dataclass, replace

import numpy as np

from interfaces import LaneModel, LineStatus, LineType
from sim.faults import trigger
from sim.sensors.line_fit import fit_line, lateral_sigma

KINDS = ("noise", "c0_jump", "lose_line", "fade_line", "c2_error", "c3_error",
         "view_short", "view_flicker", "view_extend", "lose_all", "confidence", "lane_change_late",
         "adopt_outer", "line_type", "fit_noise", "fit_unchecked")
# Vạch làn mình và vạch ngoài cùng phía mà camera có thể nhận nhầm thành vạch làn mình.
OUTER_OF_EGO = {1: 0, 2: 3}
VIEW_LIMIT_KINDS = ("view_short", "view_flicker")
_CAMERA_PERIOD_US = 50_000
_FIT_STEP_M = 0.25  # Bước điểm vạch như của camera giao lộ (POINT_STEP_M).
_FIT_MAX_POINTS = 800  # Đủ cho vùng thấy dài 200 m.
ALL_LINES = (0, 1, 2, 3)
ALL_EDGES = (0, 1)


@dataclass(frozen=True, slots=True)
class LaneFault:
    kind: str
    start_s: float = 0.0
    duration_s: float | None = None  # None kéo dài đến hết run.
    lines: tuple[int, ...] = ALL_LINES
    value: float = 0.0
    sigma_c0: float = 0.0
    sigma_c1: float = 0.0
    edges: tuple[int, ...] = ()
    trigger: str | None = None
    ramp_s: float = 0.0
    # Với side=drift, chọn vạch và mép theo chiều lệch của xe. Dấu value hướng ra xa xe (F24).
    side: str = ""
    # Lỗi lặp theo chu kỳ trong cửa sổ lỗi: có hiệu lực ở phần đầu `duty` của mỗi chu kỳ. 0 là liên tục.
    period_s: float = 0.0
    duty: float = 0.5

    def __post_init__(self) -> None:
        if self.ramp_s < 0 or self.side not in ("", "drift"):
            raise ValueError("ramp_s must not be negative; side is empty or drift")
        if self.period_s < 0 or not 0 < self.duty <= 1:
            raise ValueError("period_s must not be negative; duty is in (0, 1]")
        if self.kind == "line_type" and self.value not in [int(t) for t in LineType]:
            raise ValueError("line_type takes a LineType value")
        if self.kind == "fit_noise" and (not self.value > 0 or self.edges):
            raise ValueError("fit_noise takes a positive noise scale and no edges")
        if self.kind not in KINDS:
            raise ValueError(f"unknown lane fault {self.kind!r}")
        trigger.check(self.trigger)

    def active(self, t_s: float) -> bool:
        if not (t_s >= self.start_s and (self.duration_s is None or t_s < self.start_s + self.duration_s)):
            return False
        if self.period_s == 0:
            return True
        # Tính bằng µs để ranh giới chu kỳ không lệch theo sai số số thực.
        period_us = round(self.period_s * 1e6)
        return (round(t_s * 1e6) - round(self.start_s * 1e6)) % period_us < round(self.duty * period_us)


def resolve_side(fault: LaneFault, drift_curvature: float | None) -> LaneFault:
    if fault.side != "drift":
        return fault
    left = drift_curvature is not None and drift_curvature > 0
    return replace(fault, side="", lines=(1,) if left else (2,), edges=(0,) if left else (1,),
                   value=fault.value if left else -fault.value)


def _ramp(fault: LaneFault, t_s: float) -> float:
    if fault.ramp_s <= 0.0:
        return 1.0
    return min(1.0, max(0.0, (t_s - fault.start_s) / fault.ramp_s))


def _fit_noise(line, scale: float, draws):
    """Fit lại vạch từ các điểm có nhiễu pixel trong vùng thấy. Sai số các hệ số tương quan; phương sai
    báo ra là của chính phép fit đó."""
    x = np.arange(line.view_range_start, line.view_range_end + 1e-9, _FIT_STEP_M)[:_FIT_MAX_POINTS]
    if line.status == LineStatus.LOST or len(x) < 2:
        return line
    sigma = scale * lateral_sigma(x)
    y = line.c0 + x * (line.c1 + x * (line.c2 + x * line.c3)) + sigma * draws[:len(x)]
    coeffs, variance = fit_line(x, y, sigma)
    c0, c1, c2, c3 = (float(c) for c in coeffs)
    return replace(line, c0=c0, c1=c1, c2=c2, c3=c3, variance=tuple(float(v) for v in variance))


class LaneFaultInjector:
    def __init__(self, faults: tuple[LaneFault, ...], rng: np.random.Generator) -> None:
        self.faults = faults
        self.rng = rng
        self._late_flag = None

    def view_limits(self, stamp_us: int) -> tuple[float | None, ...]:
        t_s = stamp_us * 1e-6
        limits: list[float | None] = [None] * len(ALL_LINES)
        odd = (stamp_us // _CAMERA_PERIOD_US) % 2 == 1
        for fault in self.faults:
            if fault.kind not in VIEW_LIMIT_KINDS or not fault.active(t_s):
                continue
            if fault.kind == "view_flicker" and not odd:
                continue
            for i in fault.lines:
                limits[i] = fault.value if limits[i] is None else min(limits[i], fault.value)
        return tuple(limits)

    def fit_checked(self, stamp_us: int) -> bool:
        """Sai khi có lỗi `fit_unchecked`: camera bỏ P1 đến P4 và gửi cubic khớp trên mọi điểm trong tầm nhìn."""
        t_s = stamp_us * 1e-6
        return not any(f.kind == "fit_unchecked" and f.active(t_s) for f in self.faults)

    def apply(self, message: LaneModel) -> LaneModel:
        t_s = message.header.stamp_us * 1e-6
        lines = list(message.lines)
        edges = list(message.road_edges)
        width = message.lane_width
        for fault in self.faults:
            if fault.kind == "noise":
                # Lấy mẫu nhiễu ở mọi frame để đổi thời điểm lỗi không làm lệch chuỗi ngẫu nhiên.
                draws = self.rng.standard_normal((len(lines), 2))
                # Chỉ lỗi nhiễu có mép đường mới lấy thêm mẫu, để chuỗi của F01 giữ nguyên.
                edge_draws = self.rng.standard_normal((len(edges), 2)) if fault.edges else None
                if not fault.active(t_s):
                    continue
                for j in fault.edges:
                    edge = edges[j]
                    if edge.status == LineStatus.LOST:
                        continue
                    variance = (fault.sigma_c0 ** 2, fault.sigma_c1 ** 2) + tuple(edge.variance[2:])
                    edges[j] = replace(edge, c0=edge.c0 + fault.sigma_c0 * float(edge_draws[j, 0]),
                                       c1=edge.c1 + fault.sigma_c1 * float(edge_draws[j, 1]),
                                       variance=variance)
                for i in fault.lines:
                    line = lines[i]
                    if line.status == LineStatus.LOST:
                        continue
                    variance = (fault.sigma_c0 ** 2, fault.sigma_c1 ** 2) + tuple(line.variance[2:])
                    lines[i] = replace(line, c0=line.c0 + fault.sigma_c0 * float(draws[i, 0]),
                                       c1=line.c1 + fault.sigma_c1 * float(draws[i, 1]),
                                       variance=variance)
                continue
            if fault.kind == "fit_noise":
                # Lấy mẫu ở mọi frame, như lỗi noise.
                draws = self.rng.standard_normal((len(lines), _FIT_MAX_POINTS))
                if fault.active(t_s):
                    for i in fault.lines:
                        lines[i] = _fit_noise(lines[i], fault.value, draws[i])
                continue
            if not fault.active(t_s):
                continue
            if fault.kind == "adopt_outer":
                # Camera báo vạch ngoài là vạch làn mình; vạch ngoài đó không còn được báo riêng.
                for i in fault.lines:
                    outer = OUTER_OF_EGO.get(i)
                    if outer is None or lines[outer].status == LineStatus.LOST:
                        continue
                    if lines[i].status != LineStatus.LOST:
                        width += abs(lines[outer].c0 - lines[i].c0)
                    lines[i] = lines[outer]
                    lines[outer] = replace(lines[outer], status=LineStatus.LOST, confidence=0.0)
                continue
            for i in fault.lines:
                line = lines[i]
                if fault.kind == "line_type":
                    kind = LineType(int(fault.value))
                    lines[i] = replace(line, type=kind, crossable=kind == LineType.DASHED)
                elif fault.kind == "c0_jump":
                    lines[i] = replace(line, c0=line.c0 + fault.value * _ramp(fault, t_s))
                elif fault.kind == "c2_error":
                    lines[i] = replace(line, c2=line.c2 + fault.value)
                elif fault.kind == "c3_error":
                    lines[i] = replace(line, c3=line.c3 + fault.value)
                elif fault.kind == "view_extend":
                    if line.status != LineStatus.LOST:
                        lines[i] = replace(line, view_range_end=max(line.view_range_end, fault.value))
                elif fault.kind == "lose_line":
                    lines[i] = replace(line, status=LineStatus.LOST, confidence=0.0)
                elif fault.kind == "fade_line":
                    left = 1.0 - (t_s - fault.start_s) / fault.value
                    if left <= 0.0:
                        lines[i] = replace(line, status=LineStatus.LOST, confidence=0.0)
                    else:
                        lines[i] = replace(line, confidence=line.confidence * left)
        for fault in self.faults:
            if not fault.active(t_s):
                continue
            if fault.kind == "lose_all":
                elapsed = t_s - fault.start_s
                predicted = elapsed < fault.value
                status = LineStatus.PREDICTED if predicted else LineStatus.LOST
                def gone(b):
                    if b.status == LineStatus.LOST:
                        return b
                    return replace(b, status=status, predicted_duration=elapsed if predicted else 0.0,
                                   confidence=b.confidence if predicted else 0.0)
                lines = [gone(b) for b in lines]
                edges = [gone(b) for b in edges]
                continue
            for i in fault.edges:
                edge = edges[i]
                if fault.kind == "lose_line":
                    edges[i] = replace(edge, status=LineStatus.LOST, confidence=0.0)
                elif fault.kind == "fade_line":
                    left = 1.0 - (t_s - fault.start_s) / fault.value
                    edges[i] = (replace(edge, status=LineStatus.LOST, confidence=0.0) if left <= 0.0
                                else replace(edge, confidence=edge.confidence * left))
                elif fault.kind == "confidence" and edge.status != LineStatus.LOST:
                    edges[i] = replace(edge, confidence=fault.value)
                elif fault.kind == "c0_jump" and edge.status != LineStatus.LOST:
                    edges[i] = replace(edge, c0=edge.c0 + fault.value * _ramp(fault, t_s))
            if fault.kind == "confidence":
                for i in fault.lines:
                    if lines[i].status != LineStatus.LOST:
                        lines[i] = replace(lines[i], confidence=fault.value)
        flag = message.lane_change
        if any(f.kind == "lane_change_late" and f.active(t_s) for f in self.faults):
            flag, self._late_flag = (self._late_flag if self._late_flag is not None else type(flag).NONE,
                                     flag if flag != type(flag).NONE else None)
        elif self._late_flag is not None:
            flag, self._late_flag = self._late_flag, None
        return replace(message, lines=tuple(lines), road_edges=tuple(edges), lane_change=flag, lane_width=width)
