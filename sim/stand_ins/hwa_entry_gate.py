"""Điều kiện vào LCC khi tài xế bấm nút (ADAS Function Specification mục 7, PP-PR-003).

Khi yêu cầu LCC chuyển sang REQUEST, khối Chức năng ADAS chạy thử kiểm DLC hai phía, lệch tâm,
góc lệch so với làn và xi-nhan. Khi thiếu cả hai vạch, hành lang là cặp mép nếu thoả E1 đến E8 của
ADAS Function Specification mục 7; quy tắc viết từ văn bản đó, không từ thiết kế của planner.
Không thoả thì từ chối: giữ STANDBY tới
khi yêu cầu rời REQUEST (lần bấm sau). Tay trên vô lăng chưa có trong kịch bản nên chưa kiểm.
"""

from dataclasses import dataclass, replace
from math import atan, degrees, hypot, sqrt

from interfaces import EgoMotionResponse, FunctionRequest, LaneLine, LaneModel, LaneWidthSource
from interfaces import LineStatus, RequestState, RoadEdge, Side, VehicleConfig
from sim.stand_ins.adas_observation import SIDES, VehicleMotion, clearance, trusted
from sim.stand_ins.lateral_controller import PREVIEW_S

LEFT_EGO, RIGHT_EGO = 1, 2
_US_PER_S = 1_000_000
_LANE_WIDTH_MIN, _LANE_WIDTH_MAX = 2.5, 5.5
_ROUNDING_M = 1e-6  # Sai số làm tròn số thực khi so với biên ODD; không phải dung sai thiết kế.


@dataclass(frozen=True, slots=True)
class HwaEntryCalibration:
    hwa_entry_dlc: float = 0.2
    hwa_entry_offset: float = 0.5
    hwa_entry_heading_deg: float = 2.0
    t_entry_wait: float = 0.5
    conf_inferred: float = 0.8
    k_sigma: float = 2.0
    hwa_edge_width_tol: float = 0.5


def _y(line, x: float) -> float:
    return line.c0 + x * (line.c1 + x * (line.c2 + x * line.c3))


def _slope(edge: RoadEdge, x: float) -> float:
    return edge.c1 + x * (2 * edge.c2 + x * 3 * edge.c3)


class HwaEntryGate:
    def __init__(self, vehicle: VehicleConfig, cal: HwaEntryCalibration = HwaEntryCalibration()) -> None:
        self.vehicle = vehicle
        self.cal = cal
        self.state: str | None = None
        self._since_us = 0

    def _edge_corridor(self, lane: LaneModel) -> tuple[RoadEdge, RoadEdge] | None:
        """Hai mép làm hành lang khi mất cả hai vạch làn mình (ADAS Function Specification mục 7, E1 đến E8)."""
        cal, front = self.cal, self.vehicle.wheelbase
        if any(lane.lines[i].status != LineStatus.LOST for i in (LEFT_EGO, RIGHT_EGO)):  # E1
            return None
        if any(trusted(lane.lines[i], cal.conf_inferred, 0.0) for i in (0, 3)):  # E2
            return None
        left, right = lane.road_edges
        if not (trusted(left, cal.conf_inferred, 0.0) and trusted(right, cal.conf_inferred, 0.0)):  # E3
            return None
        if (lane.lane_width_source != LaneWidthSource.MEASURED  # E4
                or not _LANE_WIDTH_MIN - _ROUNDING_M <= lane.lane_width <= _LANE_WIDTH_MAX + _ROUNDING_M):
            return None
        start = max(left.view_range_start, right.view_range_start)  # E5
        end = min(left.view_range_end, right.view_range_end)
        if not start <= front <= end:
            return None
        if not all(_y(right, x) < 0.0 < _y(left, x) for x in (0.0, front)):  # E6
            return None
        for x in (front, end):  # E7
            slope = 0.5 * (_slope(left, x) + _slope(right, x))
            width = (_y(left, x) - _y(right, x)) / hypot(1.0, slope)
            if (not _LANE_WIDTH_MIN - _ROUNDING_M <= width <= _LANE_WIDTH_MAX + _ROUNDING_M
                    or abs(width - lane.lane_width) > cal.hwa_edge_width_tol):
                return None
        sigma_w = hypot(*(sqrt(e.variance[0] + front * front * e.variance[1]) for e in (left, right)))  # E8
        if cal.k_sigma * sigma_w > cal.hwa_edge_width_tol:
            return None
        return left, right

    def _entry_boundaries(self, lane: LaneModel) -> tuple[LaneLine, LaneLine] | tuple[RoadEdge, RoadEdge] | None:
        left, right = lane.lines[LEFT_EGO], lane.lines[RIGHT_EGO]
        if left.status != LineStatus.LOST and right.status != LineStatus.LOST:
            return left, right
        return self._edge_corridor(lane)

    def entry_ok(self, lane: LaneModel) -> bool | None:
        """None khi lane model chưa xác định được hành lang để kiểm điều kiện vào."""
        boundaries = self._entry_boundaries(lane)
        if boundaries is None:
            return None
        left, right = boundaries
        x_front, half = self.vehicle.wheelbase, self.vehicle.vehicle_width / 2
        dlc_left = _y(left, x_front) - half
        dlc_right = -_y(right, x_front) - half
        offset = abs(left.c0 + right.c0) / 2  # Lệch tâm tại base_link, như d0 của planner (T6).
        heading = degrees(abs(atan((left.c1 + right.c1) / 2)))
        return (min(dlc_left, dlc_right) >= self.cal.hwa_entry_dlc
                and offset <= self.cal.hwa_entry_offset and heading <= self.cal.hwa_entry_heading_deg)

    def _resume_clearance_ok(self, lane: LaneModel, frame: EgoMotionResponse | None,
                             motion: VehicleMotion | None) -> bool:
        if frame is None or not frame.valid or motion is None:
            return False
        boundaries = self._entry_boundaries(lane)
        if boundaries is None:
            return False
        response_s = PREVIEW_S + self.vehicle.actuator_delay
        for side, boundary in zip(SIDES, boundaries, strict=True):
            gap = clearance(boundary, side, frame, self.vehicle, motion)
            if gap is None or gap.dlc - max(0.0, gap.outward_speed) * response_s < self.cal.hwa_entry_dlc:
                return False
        return True

    def apply(self, request: FunctionRequest, now_us: int, lane: LaneModel | None,
              indicator: Side = Side.NONE, *, lane_too_narrow: bool = False,
              frame: EgoMotionResponse | None = None, motion: VehicleMotion | None = None) -> FunctionRequest:
        if request.state != RequestState.REQUEST:
            self.state = None
            return request
        standby = replace(request, state=RequestState.STANDBY)
        unavailable = replace(request, state=RequestState.UNAVAILABLE)
        if self.state == "refused":
            return unavailable if lane_too_narrow else standby
        if lane_too_narrow:
            self.state = "narrow" if self.state in ("accepted", "narrow") else "refused"
            return unavailable
        if self.state == "narrow":
            if (lane is None or indicator != Side.NONE or not self.entry_ok(lane)
                    or not self._resume_clearance_ok(lane, frame, motion)):
                return unavailable
            self.state = "accepted"
        if self.state == "accepted":
            return request
        if self.state is None:
            self.state, self._since_us = "pending", now_us
        ok = self.entry_ok(lane) if lane is not None else None
        if ok is None:
            if now_us - self._since_us > round(self.cal.t_entry_wait * _US_PER_S):
                self.state = "refused"
            return standby
        self.state = "accepted" if ok and indicator == Side.NONE else "refused"
        return request if self.state == "accepted" else standby
