"""Chọn cặp đường đi và tốc độ khi hành lang giữ làn kết thúc."""

from dataclasses import dataclass, replace
from math import atan, cos, sin

import numpy as np

from interfaces import PLANNER_PERIOD_US, FrameId, Header, PlannerId, Pose2D, Trajectory, TrajectoryPoint, VehicleConfig
from interfaces.outputs.trajectory import TRAJECTORY_HORIZON_S, TRAJECTORY_POINTS, TRAJECTORY_STEP_S
from sim.sensors.lane_topology import LaneBounds, LaneTopology
from sim.stand_ins.acc import ACT_DELAY_S, ACT_TAU_S, A_MAX, A_MIN, JERK_MAX

_BODY_OVERHANG_M = 1.0
_STEP_S = TRAJECTORY_STEP_S
_PUBLISH_TIMES = np.arange(TRAJECTORY_POINTS) * _STEP_S


@dataclass(frozen=True)
class MergeCalibration:
    announce_s: float = 3.0
    reserve_s: float = 1.0
    lane_margin_m: float = 0.10
    tracking_margin_m: float = 0.15
    stop_margin_m: float = 1.0
    lateral_accel_mps2: float = 1.5
    lateral_jerk_mps3: float = 2.5
    minimum_shift_s: float = 4.0
    minimum_merge_speed_mps: float = 8.0
    speed_fractions: tuple[float, ...] = (1.0, 0.8, 0.6, 0.4)
    speed_response_s: float = 2 * ACT_TAU_S + ACT_DELAY_S
    planning_horizon_s: float = 12.0
    max_map_age_us: int = 250_000
    max_traffic_age_us: int = 250_000
    object_hold_s: float = 0.45
    object_side_margin_m: float = 0.25
    standstill_gap_m: float = 2.0
    rear_response_s: float = 1.4
    rear_brake_mps2: float = 3.0
    rear_limit_mps: float = 130 / 3.6
    settle_margin_m: float = 0.25
    combined_accel_mps2: float = 3.4


@dataclass(frozen=True)
class MergeEgo:
    station: float
    offset: float
    pose: tuple[float, float, float]
    speed: float
    acceleration: float
    command: float


@dataclass(frozen=True)
class TrafficTrack:
    stamp_us: int
    x: float
    y: float
    vx: float
    vy: float
    yaw: float
    length: float
    width: float


@dataclass(frozen=True)
class MergePlan:
    trajectory: Trajectory
    command: float
    phase: str
    target_lane: int | None
    source_limit_m: float
    stop_station_m: float | None
    verified: bool
    stop_xy: tuple[float, float] | None = None
    signal: int = 0


@dataclass(frozen=True)
class _Shift:
    target: int
    side: int
    start: float
    end: float
    speed: float
    stations: np.ndarray
    progress: np.ndarray


class LaneMerge:
    def __init__(self, vehicle: VehicleConfig, calibration: MergeCalibration = MergeCalibration()):
        self.vehicle = vehicle
        self.cal = calibration
        self.source: int | None = None
        self.shift: _Shift | None = None
        self.announced_us: int | None = None
        self.prepared: _Shift | None = None
        self.last_map: LaneTopology | None = None
        self.last_limit: float | None = None
        self.tracks: dict[int, TrafficTrack] = {}
        self.times = np.arange(round(calibration.planning_horizon_s / _STEP_S) + 1) * _STEP_S

    def limited_view_speed(self, now_us: int, station: float) -> float:
        road = self.last_map
        if road is None or now_us - road.stamp_us > self.cal.max_map_age_us:
            return 0.0
        front = self.vehicle.wheelbase + _BODY_OVERHANG_M
        distance = max(0.0, road.stations[-1] - station - front - self.cal.stop_margin_m)
        brake = -A_MIN
        response = ACT_DELAY_S + 3 * ACT_TAU_S + (A_MAX - A_MIN) / JERK_MAX
        delay_speed = brake * response
        return float(np.sqrt(delay_speed**2 + 2 * brake * distance) - delay_speed)

    def _speed_plan(self, ego: MergeEgo, goal: float):
        speeds = [ego.speed]
        accels = [ego.acceleration]
        stations = [ego.station]
        target = -float("inf") if goal == 0.0 else (goal - ego.speed) / self.cal.speed_response_s
        desired = np.clip(target, A_MIN, A_MAX)
        first = float(np.clip(desired, ego.command - JERK_MAX * PLANNER_PERIOD_US * 1e-6,
                              ego.command + JERK_MAX * PLANNER_PERIOD_US * 1e-6))
        command = first
        for t in self.times[1:]:
            v, a = speeds[-1], accels[-1]
            desired = A_MIN if goal == 0.0 else float(np.clip((goal - v) / self.cal.speed_response_s, A_MIN, A_MAX))
            command = min(command + JERK_MAX * _STEP_S, max(command - JERK_MAX * _STEP_S, desired))
            effective = ego.command if t <= ACT_DELAY_S + _STEP_S else command
            a += (effective - a) * (1.0 - np.exp(-_STEP_S / ACT_TAU_S))
            v1 = max(0.0, v + a * _STEP_S)
            stations.append(stations[-1] + 0.5 * (v + v1) * _STEP_S)
            speeds.append(v1)
            accels.append(a)
        return first, np.array(stations), np.array(speeds), np.array(accels)

    def _source_limit(self, road: LaneTopology, lane: LaneBounds, station: float) -> float | None:
        width = self.vehicle.vehicle_width + 2 * self.cal.lane_margin_m
        widths = lane.left - lane.right
        narrow = np.flatnonzero((widths < width) & (road.stations >= station))
        if narrow.size == 0:
            return None
        i = narrow[0]
        if i == 0:
            return float(road.stations[0])
        return float(np.interp(width, widths[i-1:i+1][::-1], road.stations[i-1:i+1][::-1]))

    def _path(self, road: LaneTopology, source_id: int, shift: _Shift | None, stations: np.ndarray):
        grid = road.stations
        source = road.lanes[source_id]
        d = source.centre
        if shift is not None:
            target = road.lanes[shift.target]
            u = np.interp(grid, shift.stations, shift.progress)
            blend = u**3 * (10 - 15 * u + 6 * u**2)
            d = d + blend * (target.centre - d)
        rx, ry, road_yaw = road.poses.T
        yaw0 = np.unwrap(road_yaw)
        x = rx - d * np.sin(yaw0)
        y = ry + d * np.cos(yaw0)
        dx, dy = np.gradient(x, grid), np.gradient(y, grid)
        yaw = np.unwrap(np.arctan2(dy, dx))
        kappa = np.gradient(yaw, grid) / np.maximum(np.hypot(dx, dy), 0.1)
        return tuple(np.interp(stations, grid, samples) for samples in (x, y, yaw, kappa, d, yaw0))

    def _contained(self, road, source_id, shift, stations, speed, path):
        source = road.lanes[source_id]
        grid = road.stations
        _, _, yaw, _, lateral, road_yaw = path
        # Phần dự phòng trễ bám giảm theo tốc độ. Biên tĩnh vẫn áp dụng khi xe đứng.
        motion_margin = self.cal.tracking_margin_m * np.minimum(1.0, speed / self.cal.minimum_merge_speed_mps)
        half = self.vehicle.vehicle_width / 2 + self.cal.lane_margin_m + motion_margin
        front = self.vehicle.wheelbase + _BODY_OVERHANG_M
        c, s = np.cos(yaw - road_yaw), np.sin(yaw - road_yaw)
        long = np.array([-_BODY_OVERHANG_M, -_BODY_OVERHANG_M, front, front])
        transverse = half[:, None] * [-1, 1, -1, 1]
        x = stations[:, None] + c[:, None] * long - s[:, None] * transverse
        d = lateral[:, None] + s[:, None] * long + c[:, None] * transverse
        if x.max() > grid[-1] or x.min() < grid[0]:
            return False
        cells = np.clip(np.searchsorted(grid, x, side="right") - 1, 0, len(grid) - 1)
        right, left = np.interp(x, grid, source.right), np.interp(x, grid, source.left)
        in_source = np.all((d >= right) & (d <= left) & source.forward[cells], axis=1)
        if shift is None:
            return bool(np.all(in_source))
        target = road.lanes[shift.target]
        tr, tl = np.interp(x, grid, target.right), np.interp(x, grid, target.left)
        in_target = np.all((d >= tr) & (d <= tl) & target.forward[cells], axis=1)
        outer = np.all((d >= np.minimum(right, tr)) & (d <= np.maximum(left, tl))
                       & source.forward[cells] & target.forward[cells], axis=1)
        crossing = outer & ~in_source & ~in_target
        if np.any(crossing):
            cross_min = x[crossing].min()
            cross_max = x[crossing].max()
            lo = max(0, np.searchsorted(grid, cross_min, side="right") - 1)
            hi = np.searchsorted(grid, cross_max, side="left") + 1
            allowed = source.cross_right if shift.side < 0 else source.cross_left
            if not np.all(allowed[lo:hi]):
                return False
        return bool(np.all(in_source | in_target | outer))

    def _clear(self, now_us, speed, path):
        x, y, yaw, _, _, _ = path
        c, s = np.cos(yaw), np.sin(yaw)
        half_length = self.vehicle.wheelbase / 2 + _BODY_OVERHANG_M
        x = x + c * self.vehicle.wheelbase / 2
        y = y + s * self.vehicle.wheelbase / 2
        half_width = self.vehicle.vehicle_width / 2 + self.cal.object_side_margin_m
        for obj in self.tracks.values():
            elapsed = self.times[:len(x)] + (now_us - obj.stamp_us) * 1e-6
            dx, dy = obj.x + elapsed * obj.vx - x, obj.y + elapsed * obj.vy - y
            co, si = np.abs(np.cos(obj.yaw - yaw)), np.abs(np.sin(obj.yaw - yaw))
            lon = dx * c + dy * s
            lat = np.abs(-dx * s + dy * c)
            side = half_width + co * obj.width / 2 + si * obj.length / 2
            gap = np.abs(lon) - half_length - co * obj.length / 2 - si * obj.width / 2
            relative = obj.vx * c + obj.vy * s - speed
            closing = np.maximum(0.0, np.where(lon < 0, relative, -relative))
            reserve = (self.cal.standstill_gap_m + closing * self.cal.rear_response_s
                       + closing**2 / (2 * self.cal.rear_brake_mps2))
            if np.any((lat <= side) & (gap < reserve)):
                return False
        return True

    def _candidate(self, now_us, road, ego, shift, goal, source_limit, full=True, preparing=False):
        command, stations, speed, accel = self._speed_plan(ego, goal)
        braking = goal == 0.0
        if braking:
            stopped = np.flatnonzero(speed <= 0.01)
            verified_to = stopped[0] if stopped.size else len(speed) - 1
            count = min(len(stations), max(TRAJECTORY_POINTS, verified_to + 1))
        else:
            station = shift.end + self.vehicle.wheelbase + _BODY_OVERHANG_M
            count = max(TRAJECTORY_POINTS, np.searchsorted(stations, station) + 1)
            if count > len(stations) and full:
                return None
            count = min(count, len(stations))
        stations, speed, accel = stations[:count], speed[:count], accel[:count]
        x, y, yaw, kappa, d, road_yaw = self._path(road, self.source, shift, stations)
        path = (x, y, yaw, kappa, d, road_yaw)
        front = self.vehicle.wheelbase + _BODY_OVERHANG_M
        if braking:
            stopped_in_source = (stations[-1] + front + self.cal.stop_margin_m <= source_limit
                                 and self._contained(road, self.source, None, stations[-1:], speed[-1:],
                                                     tuple(v[-1:] for v in path)))
            stopped_in_target = (shift is not None and stations[-1] >= shift.end
                                 and self._contained(road, shift.target, None, stations[-1:], speed[-1:],
                                                     tuple(v[-1:] for v in path)))
            contained = speed[-1] <= 0.01 and (stopped_in_source or stopped_in_target)
        else:
            reserve = shift.speed * self.cal.reserve_s
            contained = shift.end + front + reserve <= source_limit
        lateral_accel = speed**2 * kappa
        dynamics = (np.max(np.hypot(accel, lateral_accel)) <= self.cal.combined_accel_mps2
                    and np.max(np.abs(lateral_accel)) <= self.cal.lateral_accel_mps2
                    and np.max(np.abs(np.diff(lateral_accel))) / _STEP_S <= self.cal.lateral_jerk_mps3)
        verified = bool(contained and dynamics and self._contained(road, self.source, shift, stations, speed, path)
                        and self._clear(now_us, speed, path))
        if full and not verified:
            return None
        if preparing:
            # Trong lúc báo hiệu, controller tiếp tục nhận path giữ làn.
            x, y, yaw, kappa, _, _ = self._path(road, self.source, None, stations)
        ox, oy, oyaw = ego.pose
        c, s = cos(oyaw), sin(oyaw)
        points = tuple(TrajectoryPoint(
            float(t), Pose2D(float((px - ox) * c + (py - oy) * s),
                             float(-(px - ox) * s + (py - oy) * c),
                             float((h - oyaw + np.pi) % (2 * np.pi) - np.pi)),
            float(v), 0.0, float(a), float(v * k), float(k), atan(self.vehicle.wheelbase * k), 0.0)
            for t, px, py, h, v, a, k in zip(_PUBLISH_TIMES, x, y, yaw, speed, accel, kappa))
        observed = np.searchsorted(stations[:TRAJECTORY_POINTS] + front, road.stations[-1], side="right")
        horizon = min(TRAJECTORY_HORIZON_S, max(0, observed - 1) * TRAJECTORY_STEP_S)
        trajectory = Trajectory(Header(now_us, round(now_us / PLANNER_PERIOD_US) % 256, True, FrameId.BASE_LINK),
                                points, horizon, PlannerId.LCC)
        if braking:
            phase = "STOPPED" if ego.speed <= 0.05 else "BRAKING"
        else:
            phase = "MERGING"
        return MergePlan(trajectory, command, phase, shift.target if shift else None, source_limit,
                         float(stations[-1]) if braking and speed[-1] <= 0.01 else None, verified,
                         (float(x[-1]), float(y[-1])) if braking and speed[-1] <= 0.01 else None,
                         shift.side if shift else 0)

    def _prepare(self, now_us, road, ego, limit, front_range, rear_range, remaining, target_speed):
        front = self.vehicle.wheelbase + _BODY_OVERHANG_M
        source = road.lanes[self.source]
        for target_id, side in road.adjacent(self.source):
            if self.prepared is not None and target_id != self.prepared.target:
                continue
            target = road.lanes[target_id]
            d = np.interp(ego.station, road.stations, target.centre - source.centre)
            if abs(d) < self.vehicle.vehicle_width / 2:
                continue
            duration = max(self.cal.minimum_shift_s,
                           np.cbrt(60 * abs(d) / self.cal.lateral_jerk_mps3))
            goals = ((target_speed,) if target_speed is not None else
                     tuple(dict.fromkeys([*(max(self.cal.minimum_merge_speed_mps, ego.speed * f)
                                           for f in self.cal.speed_fractions), self.cal.minimum_merge_speed_mps])))
            for goal in goals:
                relative = max(0.0, self.cal.rear_limit_mps - goal)
                required = (self.cal.rear_response_s * relative
                            + relative**2 / (2 * self.cal.rear_brake_mps2) + goal)
                if required > rear_range:
                    continue
                _, station, _, _ = self._speed_plan(ego, goal)
                start = float(np.interp(remaining, self.times, station))
                end = float(np.interp(remaining + duration, self.times, station))
                if end - start < abs(d) or end - ego.station + 2 * front > front_range:
                    continue
                count = int(np.ceil(duration / _STEP_S)) + 1
                progress = np.linspace(0.0, 1.0, count)
                shift_stations = np.interp(remaining + duration * progress, self.times, station)
                shift = _Shift(target_id, side, start, end, goal, shift_stations, progress)
                plan = self._candidate(now_us, road, ego, shift, goal, limit, preparing=remaining > 0)
                if plan is not None:
                    return shift, plan
        return None, None

    def update(self, now_us: int, ego: MergeEgo, road: LaneTopology | None,
               objects: dict[int, TrafficTrack], object_stamp_us: int | None, front_range: float,
               rear_range: float, lane_observed: bool, enabled: bool, can_steer: bool) -> MergePlan | None:
        if not enabled:
            self.source = None
            self.shift = self.prepared = None
            self.announced_us = self.last_limit = None
            return None
        if road is not None:
            self.last_map = road
        road = self.last_map
        if road is None or len(road.stations) < 3 or not road.stations[0] <= ego.station < road.stations[-1]:
            return None
        fresh = (lane_observed and now_us - road.stamp_us <= self.cal.max_map_age_us
                 and object_stamp_us is not None and now_us - object_stamp_us <= self.cal.max_traffic_age_us)
        self.tracks.update(objects)
        self.tracks = {i: obj for i, obj in self.tracks.items()
                       if now_us - obj.stamp_us <= self.cal.object_hold_s * 1e6}

        if self.source is None:
            grid = road.stations
            current = [i for i, lane in road.lanes.items()
                       if lane.forward[max(0, np.searchsorted(grid, ego.station, side="right") - 1)]
                       and np.interp(ego.station, grid, lane.right) < ego.offset
                       < np.interp(ego.station, grid, lane.left)]
            if len(current) != 1:
                return None
            self.source = current[0]
        source = road.lanes[self.source]
        limit = self._source_limit(road, source, ego.station)
        if limit is not None:
            self.last_limit = limit if self.last_limit is None else min(self.last_limit, limit)
        limit = self.last_limit
        if limit is None:
            self.source = None
            return None

        if self.shift is not None:
            shift = self.shift
            target = road.lanes[shift.target]
            centre = np.interp(ego.station, road.stations, target.centre)
            if (ego.station >= shift.end and abs(ego.offset - centre) <= self.cal.settle_margin_m):
                self.source, self.shift, self.last_limit = None, None, None
                return None
            if fresh and can_steer:
                plan = self._candidate(now_us, road, ego, shift, shift.speed, limit)
                if plan is not None:
                    return plan
            half = self.vehicle.vehicle_width / 2 + self.cal.tracking_margin_m
            source_centre = np.interp(ego.station, road.stations, source.centre)
            if (abs(ego.offset - source_centre) <= self.cal.settle_margin_m
                    and np.interp(ego.station, road.stations, source.right) + half <= ego.offset
                    <= np.interp(ego.station, road.stations, source.left) - half):
                stop = self._candidate(now_us, road, ego, None, 0.0, limit)
                if stop is not None:
                    self.shift = None
                    return stop
            return self._candidate(now_us, road, ego, shift, 0.0, limit, full=False)

        stop = self._candidate(now_us, road, ego, None, 0.0, limit, full=False)
        if not fresh or not can_steer:
            self.announced_us = None
            self.prepared = None
            return stop
        elapsed = 0.0 if self.announced_us is None else (now_us - self.announced_us) * 1e-6
        remaining = max(0.0, self.cal.announce_s - elapsed)
        goal = self.prepared.speed if self.prepared else None
        shift, plan = self._prepare(now_us, road, ego, limit, front_range, rear_range, remaining, goal)
        if plan is None:
            self.announced_us = None
            self.prepared = None
            return stop
        if remaining == 0.0:
            self.shift = shift
            self.announced_us = None
            self.prepared = None
            return plan
        if not stop.verified:
            self.announced_us = None
            self.prepared = None
            return stop
        self.announced_us = now_us if self.announced_us is None else self.announced_us
        self.prepared = shift
        return replace(plan, phase="PREPARING", stop_station_m=stop.stop_station_m, stop_xy=stop.stop_xy)
