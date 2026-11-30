"""Chấm hành vi hết làn từ chuyển động và hình học thật trong simulator."""

from dataclasses import dataclass
from math import cos, hypot, sin
from typing import TYPE_CHECKING

import numpy as np

from sim.world.road import lane_boundaries
from sim.world.traffic import Traffic

if TYPE_CHECKING:
    from sim.harness import RunLog

_TRUTH_SAMPLE_US = 10_000
_STOP_SPEED_MPS = 0.05
_JERK_WINDOW_S = 0.5  # UN R171 §6.2.3
_BODY_OVERHANG_M = 1.0


@dataclass(frozen=True)
class LaneMergeEvidence:
    source_limit_m: float
    min_road_clearance_m: float
    first_edge_contact_s: float | None
    first_vehicle_contact_s: float | None
    unresolved_limit_s: float | None
    merge_completed_s: float | None
    merge_completed_station_m: float | None
    stopped_before_limit: bool
    max_lateral_accel_mps2: float
    max_lateral_jerk_mps3: float


def lane_merge_evidence(log: "RunLog", lane_margin_m: float = 0.10) -> LaneMergeEvidence | None:
    # Chỉ ca khai báo `merge_expected` là bài thử hết làn; hình học một mình không đủ (S19 f hẹp dần
    # nhưng không phải ca hết làn). Không phụ thuộc stand-in đang bật hay tắt.
    if not log.scenario.notes.get("merge_expected"):
        return None
    road = log.road
    geometry = road.layout.geometry
    if log.scenario.loop != "closed" or geometry is None or not log.rear:
        return None
    start, offset = log.scenario.start_s, log.scenario.start_offset_m
    source = geometry.id_at_index(geometry.lane_index(start, offset, 0))
    stations = np.arange(start, road.length, 0.5)
    min_width = log.vehicle_width + 2 * lane_margin_m
    limit = None
    for station in stations:
        low, high = geometry.section_at(station).bounds(source, station)
        if high - low < min_width:
            if station == start:
                return None  # Ca làn hẹp sẵn được chấm khả dụng LCC.
            limit = float(station)
            break
    if limit is None or start + log.scenario.speed_mps * log.scenario.duration_s < limit:
        return None
    target_lanes = set()
    source_right, source_left = lane_boundaries(source)
    for section in geometry.sections:
        for lane in section.lanes:
            if lane.driving and lane.forward and lane.id != source:
                right, left = lane_boundaries(lane.id)
                if left == source_right or right == source_left:
                    target_lanes.add(lane.id)

    traffic = Traffic(road, log.scenario.traffic)
    sample_idx = np.unique(np.r_[np.searchsorted(log.t_us, np.arange(0, log.t_us[-1], _TRUTH_SAMPLE_US)),
                                 len(log.t_us) - 1])
    half = log.vehicle_width / 2
    front = log.wheelbase + _BODY_OVERHANG_M
    half_length = (front + _BODY_OVERHANG_M) / 2
    best = float("inf")
    edge_t = contact_t = late_t = completion_t = completion_station = None
    stopped = False
    hint = start
    for i in sample_idx:
        x, y, yaw = log.rear[i]
        c, s = cos(yaw), sin(yaw)
        centre = road.project(x, y, hint)
        hint = centre.s
        corners = [road.project(x + a*c - b*s, y + a*s + b*c, hint)
                   for a in (-_BODY_OVERHANG_M, front) for b in (-half, half)]
        clearance = min(min(p.d - low, high - p.d)
                        for p in corners for low, high in [geometry.section_at(p.s).extent(p.s)])
        best = min(best, clearance)
        time_s = log.t_us[i] * 1e-6
        if edge_t is None and clearance < 0:
            edge_t = time_s
        max_station = max(p.s for p in corners)
        if completion_t is None:
            for lane in target_lanes:
                if all(low + lane_margin_m <= p.d <= high - lane_margin_m
                       for p in corners for low, high in [geometry.section_at(p.s).bounds(lane, p.s)]):
                    completion_t, completion_station = time_s, centre.s
                    if max_station >= limit:
                        late_t = time_s if late_t is None else late_t
                    break
            if completion_t is None and late_t is None and max_station >= limit:
                late_t = time_s
        stopped = (log.speed[i] <= _STOP_SPEED_MPS and max_station < limit
                   and all(low + lane_margin_m <= p.d <= high - lane_margin_m
                           for p in corners for low, high in [geometry.section_at(p.s).bounds(source, p.s)]))
        if contact_t is None:
            cx, cy = x + log.wheelbase / 2*c, y + log.wheelbase / 2*s
            for obj in traffic.at(time_s):
                dx, dy = obj.x - cx, obj.y - cy
                tc, ts = cos(obj.heading), sin(obj.heading)
                if hypot(dx, dy) > hypot(half_length, half) + hypot(obj.length, obj.width) / 2:
                    continue
                if all(abs(ax*dx + ay*dy) <=
                       half_length * abs(ax*c + ay*s) + half * abs(ay*c - ax*s)
                       + obj.length / 2 * abs(ax*tc + ay*ts) + obj.width / 2 * abs(ay*tc - ax*ts)
                       for ax, ay in ((c, s), (-s, c), (tc, ts), (-ts, tc))):
                    contact_t = time_s
                    break

    times = np.array(log.t_us) * 1e-6
    lateral_accel = np.asarray(log.a_y)
    after = times + _JERK_WINDOW_S <= times[-1]
    ay_after = np.interp(times[after] + _JERK_WINDOW_S, times, lateral_accel)
    average_jerk = np.abs(ay_after - lateral_accel[after]) / _JERK_WINDOW_S
    return LaneMergeEvidence(limit, best, edge_t, contact_t, late_t, completion_t, completion_station, bool(stopped),
                             float(np.max(np.abs(lateral_accel))), float(np.max(average_jerk, initial=0.0)))
