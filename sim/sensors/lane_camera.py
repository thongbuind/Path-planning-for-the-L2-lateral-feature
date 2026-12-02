"""Camera fit vạch và mép đường trong base_link tại lúc chụp. Đầu vào lý tưởng của ADAS dùng cùng
hình học.

Chế độ danh định giữ đúng bốn đảm bảo P1 đến P4 của Lane Model (Interface Control Document 5.1,
PP-PR-126). Chế độ không kiểm (`fit_checked=False`, lỗi `fit_unchecked`) bỏ chúng.
"""

from dataclasses import dataclass
from math import atan2, cos, radians, sin

import numpy as np

from interfaces import (
    FrameId,
    Header,
    LaneLine,
    LaneModel,
    LaneWidthSource,
    LineStatus,
    LineType,
    RoadEdge,
    RoadEdgeType,
    Side,
)
from sim.world.road import Marking, Road, RoadEdgeSpec, lane_boundaries

PERIOD_US = 50_000
LATENCY_US = 100_000
VIEW_START_M = 0.0
VIEW_END_M = 80.0
SIGMA_C0_M = 0.03
SIGMA_C1 = 0.002
CONFIDENCE = 1.0
FOV_DEG = 100.0  # Góc nhìn ngang, nhóm tự thống nhất; camera giao lộ dùng cùng mức.
MOUNT_X_M = 1.5  # Camera nằm trước trục sau.
FIT_TOLERANCE_M = 3.0 * SIGMA_C0_M  # P3: sai lệch đa thức so với vạch thật, nhóm tự thống nhất (3 σ_c0).
MIN_SPAN_M = 4.0  # P4: đoạn bị cắt ngắn hơn mức này thì báo mất, nhóm tự thống nhất.
_ZERO_VARIANCE = (0.0,) * 4
_LOST_LINE = LaneLine(0.0, 0.0, 0.0, 0.0, _ZERO_VARIANCE, 0.0, 0.0, 0.0,
                      LineType.UNKNOWN, False, LineStatus.LOST, 0.0)
_LOST_EDGE = RoadEdge(0.0, 0.0, 0.0, 0.0, _ZERO_VARIANCE, 0.0, 0.0, 0.0,
                      RoadEdgeType.UNKNOWN, LineStatus.LOST, 0.0)


@dataclass(frozen=True, slots=True)
class CameraPose:
    x: float
    y: float
    yaw: float
    s_hint: float  # Chiều dài cung của xe để giới hạn phần đường dùng cho phép fit.


class LaneCamera:
    def __init__(self, road: Road, view_end_m: float = VIEW_END_M, *, view_start_m: float = VIEW_START_M,
                 ideal: bool = False) -> None:
        if not 0.0 <= view_start_m < view_end_m:
            raise ValueError("camera view must satisfy 0 <= start < end")
        self.road = road
        self.view_start_m = view_start_m
        self.view_end_m = view_end_m
        self.variance = _ZERO_VARIANCE if ideal else (SIGMA_C0_M ** 2, SIGMA_C1 ** 2, 0.0, 0.0)
        self._counter = 0
        self.lane_index = 0
        self.fit_checked = True

    def _markings(self) -> tuple[Marking | None, ...]:
        layout = self.road.layout.markings
        if self.lane_index == 0:
            return layout
        centre = self.lane_index * self.road.lane_width
        known = sorted((m for m in layout if m is not None), key=lambda m: m.offset_m)
        left = [m for m in known if m.offset_m > centre]
        right = [m for m in reversed(known) if m.offset_m < centre]
        pick = lambda side, i: side[i] if len(side) > i else None
        return (pick(left, 1), pick(left, 0), pick(right, 0), pick(right, 1))

    def _lane_change(self, pose: CameraPose) -> Side:
        d = self.road.project(pose.x, pose.y, pose.s_hint).d
        w = self.road.lane_width
        if abs(d - self.lane_index * w) <= 0.5 * w:
            return Side.NONE
        new = round(d / w)
        side = Side.LEFT if new > self.lane_index else Side.RIGHT
        self.lane_index = new
        return side

    def _fit(self, offset: float, pose: CameraPose,
             view_end: float | None = None) -> tuple[float, float, float, float, float, float] | None:
        xs, ys = self.road.parallel(offset, pose.s_hint - 10.0, pose.s_hint + self.view_end_m + 20.0)
        return self._fit_points(xs, ys, pose, view_end)

    def _fit_points(self, xs, ys, pose: CameraPose, view_end: float | None):
        end = self.view_end_m if view_end is None else min(self.view_end_m, view_end)
        c, s = cos(pose.yaw), sin(pose.yaw)
        dx, dy = xs - pose.x, ys - pose.y
        bx = c * dx + s * dy
        by = -s * dx + c * dy
        keep = (bx >= self.view_start_m) & (bx <= end)
        if np.count_nonzero(keep) < 4:
            return None
        bx, by = bx[keep], by[keep]
        if not self.fit_checked:
            c3, c2, c1, c0 = np.polyfit(bx, by, 3)
            return float(c0), float(c1), float(c2), float(c3), float(bx.min()), float(bx.max())
        return self._checked_fit(bx, by)

    @staticmethod
    def _track_end(bx, by) -> int | None:
        """P1: số điểm đầu của vạch (xếp theo chiều dài cung) camera bám liên tục được. Đầu gần giữ như
        cũ, theo `view_start_m`. Đầu xa dừng ở khúc quay ngược (x giảm) hoặc khi vạch ra khỏi FOV."""
        n = len(bx)
        folds = np.flatnonzero(np.diff(bx) < 0)
        if folds.size:
            n = int(folds[0]) + 1
        inside = np.abs(np.arctan2(by, bx - MOUNT_X_M)) <= radians(FOV_DEG) / 2
        seen = np.flatnonzero(inside[:n])
        if seen.size == 0:
            return None
        out = np.flatnonzero(~inside[int(seen[0]):n])
        return n if out.size == 0 else int(seen[0]) + int(out[0])

    @staticmethod
    def _cubic(bx, by):
        """Hệ số c0..c3 và sai lệch lớn nhất của đa thức so với các điểm."""
        c3, c2, c1, c0 = np.polyfit(bx, by, 3)
        return (float(c0), float(c1), float(c2), float(c3)), float(np.abs(np.polyval((c3, c2, c1, c0), bx) - by).max())

    def _checked_fit(self, bx, by):
        full = len(bx)
        n = self._track_end(bx, by)
        if n is None:
            return None
        if n < full and float(bx[n - 1] - bx[0]) < MIN_SPAN_M:
            return None  # P4
        coeffs, err = self._cubic(bx[:n], by[:n])
        if err > FIT_TOLERANCE_M:
            # P2, P3: cắt tại đoạn dài nhất mà cubic còn khớp trong sai lệch cho phép.
            lo = int(np.searchsorted(bx[:n], bx[0] + MIN_SPAN_M))
            if lo < 4 or lo >= n:
                return None
            ok, err = self._cubic(bx[:lo], by[:lo])
            if err > FIT_TOLERANCE_M:
                return None
            coeffs, hi = ok, n
            while hi - lo > 1:
                mid = (lo + hi) // 2
                trial, err = self._cubic(bx[:mid], by[:mid])
                if err <= FIT_TOLERANCE_M:
                    lo, coeffs = mid, trial
                else:
                    hi = mid
            n = lo
        if n < full and float(bx[:n].max() - bx[0]) < MIN_SPAN_M:
            return None  # P4
        c0, c1, c2, c3 = coeffs
        return c0, c1, c2, c3, float(bx[:n].min()), float(bx[:n].max())

    def _line(self, marking: Marking | None, pose: CameraPose, view_end: float | None) -> LaneLine:
        if marking is None:
            return _LOST_LINE
        return self._line_from_fit(marking, self._fit(marking.offset_m, pose, view_end))

    def _line_from_fit(self, marking, fit) -> LaneLine:
        if fit is None:
            return LaneLine(0.0, 0.0, 0.0, 0.0, _ZERO_VARIANCE, 0.0, 0.0, 0.0,
                            marking.type, marking.crossable, LineStatus.LOST, 0.0)
        c0, c1, c2, c3, start, end = fit
        return LaneLine(c0, c1, c2, c3, self.variance, start, end, CONFIDENCE,
                        marking.type, marking.crossable, LineStatus.MEASURED, 0.0)

    def _edge(self, edge: RoadEdgeSpec | None, pose: CameraPose) -> RoadEdge:
        if edge is None:
            return _LOST_EDGE
        fit = self._fit(edge.offset_m, pose)
        if fit is None:
            return _LOST_EDGE
        c0, c1, c2, c3, start, end = fit
        return RoadEdge(c0, c1, c2, c3, self.variance, start, end, CONFIDENCE,
                        edge.type, LineStatus.MEASURED, 0.0)

    def _variable_lines(self, pose: CameraPose, limits):
        geometry = self.road.layout.geometry
        assert geometry is not None
        projection = self.road.project(pose.x, pose.y, pose.s_hint)
        s = projection.s
        new = geometry.lane_index(s, projection.d, self.lane_index)
        change = Side.NONE
        if new != self.lane_index:
            change = Side.LEFT if new > self.lane_index else Side.RIGHT
            self.lane_index = new
        right, left = lane_boundaries(geometry.id_at_index(new))
        low, high = geometry.bounds(s, new)
        lines = []
        # L2, L1, R1, R2: vạch sơn thứ hai, thứ nhất kể từ biên làn mình ra ngoài mỗi phía.
        for boundary, side, rank, view_end in zip((left, left, right, right), (1, 1, -1, -1),
                                                   (1, 0, 0, 1), limits, strict=True):
            seen = self.road.seen_line(boundary, side, rank, pose.s_hint - 10.0,
                                       pose.s_hint + self.view_end_m + 20.0, s)
            fit = None if seen is None else self._fit_points(seen[1], seen[2], pose, view_end)
            if fit is not None:
                lines.append(self._line_from_fit(seen[0].marking(0.0, side), fit))
                continue
            # Không thấy vạch: báo mất, loại vạch theo biên của làn như trước.
            paint = geometry.paint_ahead(boundary + side * rank, s)
            lines.append(_LOST_LINE if paint is None else self._line_from_fit(paint.marking(0.0, side), None))
        return tuple(lines), high - low, change

    def capture(self, now_us: int, pose: CameraPose,
                view_limits: tuple[float | None, ...] | None = None, *, fit_checked: bool = True) -> LaneModel:
        self.fit_checked = fit_checked
        limits = view_limits if view_limits is not None else (None,) * len(self.road.layout.markings)
        if self.road.layout.geometry is None:
            change = self._lane_change(pose)
            lines = tuple(self._line(marking, pose, limit)
                          for marking, limit in zip(self._markings(), limits, strict=True))
            width = self.road.lane_width
        else:
            lines, width, change = self._variable_lines(pose, limits)
        edges = tuple(self._edge(edge, pose) for edge in self.road.layout.edges)
        msg = LaneModel(Header(now_us, self._counter, True, FrameId.BASE_LINK), lines,
                        edges, width,
                        LaneWidthSource.MEASURED, change)
        self._counter = (self._counter + 1) % 256
        return msg
