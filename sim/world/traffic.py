from dataclasses import dataclass, field
from math import atan2, hypot, isfinite, pi

import numpy as np

from sim.world.road import Road


@dataclass(frozen=True, slots=True)
class LateralMotion:
    start_s: float
    duration_s: float
    target_offset_m: float

    def __post_init__(self) -> None:
        if (not all(map(isfinite, (self.start_s, self.duration_s, self.target_offset_m)))
                or self.start_s < 0 or self.duration_s <= 0):
            raise ValueError("invalid traffic lateral motion")

    def at(self, t_s: float, initial_offset_m: float) -> tuple[float, float]:
        u = (t_s - self.start_s) / self.duration_s
        if u <= 0:
            return initial_offset_m, 0.0
        if u >= 1:
            return self.target_offset_m, 0.0
        delta = self.target_offset_m - initial_offset_m
        blend = u**3 * (10 - 15 * u + 6 * u**2)
        rate = 30 * u**2 * (1 - u)**2 / self.duration_s
        return initial_offset_m + delta * blend, delta * rate


@dataclass(frozen=True, slots=True)
class TrafficSpec:
    id: int
    s0: float
    d: float
    speed: float
    length: float = 4.8
    width: float = 1.9
    direction: int = 1  # +1 cùng chiều tăng s, -1 ngược chiều.
    lateral_motion: LateralMotion | None = None
    # Các lần chuyển ngang tiếp theo, không chồng thời gian; mỗi lần bắt đầu từ đích của lần trước.
    next_motions: tuple[LateralMotion, ...] = ()
    # Nội suy tuyến tính các mốc (t_s, speed_mps) và giữ mốc cuối. Danh sách rỗng dùng speed cố
    # định.
    speed_profile: tuple[tuple[float, float], ...] = ()
    kind: str = "CAR"
    # Đường đi trong hệ sim: đường gấp khúc (x, y), xe đi theo quãng đường s0 + đã đi (AssignRouteAction);
    # hoặc quỹ đạo có thời gian (t, x, y) (FollowTrajectoryAction, dùng cho người đi bộ, chờ rồi đi).
    route: tuple[tuple[float, float], ...] | None = field(default=None, repr=False)
    trajectory: tuple[tuple[float, float, float], ...] | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.route is not None and self.trajectory is not None:
            raise ValueError("a traffic actor follows either a route or a trajectory")
        if self.route is not None and (len(self.route) < 2 or self.lateral_motion is not None
                                       or self.direction != 1):
            raise ValueError("route needs two points, direction +1 and no lateral motion")
        if self.trajectory is not None:
            times = [p[0] for p in self.trajectory]
            if len(times) < 2 or any(b < a for a, b in zip(times, times[1:])):
                raise ValueError("trajectory needs at least two vertices with non-decreasing time")
        if (not all(map(isfinite, (self.s0, self.d, self.speed, self.length, self.width)))
                or self.speed < 0 or self.length <= 0 or self.width <= 0
                or self.direction not in (-1, 1)):
            raise ValueError("invalid traffic state or direction")
        if self.next_motions:
            chain = (self.lateral_motion, *self.next_motions)
            if self.lateral_motion is None or any(b.start_s < a.start_s + a.duration_s - 1e-9
                                                  for a, b in zip(chain, chain[1:])):
                raise ValueError("lateral motions must follow one another without overlap")
        times = [t for t, _ in self.speed_profile]
        if self.speed_profile and (
                times[0] != 0.0 or any(b <= a for a, b in zip(times, times[1:]))
                or not all(isfinite(t) and isfinite(v) and v >= 0 for t, v in self.speed_profile)
                or self.speed_profile[0][1] != self.speed):
            raise ValueError("speed profile needs t from 0 increasing, speed >= 0, first speed = speed")

    def lateral(self, t_s: float) -> tuple[float, float]:
        """Vị trí ngang và vận tốc ngang tại thời điểm t."""
        if self.lateral_motion is None:
            return self.d, 0.0
        previous, state = self.lateral_motion, self.lateral_motion.at(t_s, self.d)
        for motion in self.next_motions:
            if t_s <= motion.start_s:
                break
            previous, state = motion, motion.at(t_s, previous.target_offset_m)
        return state

    def travelled(self, t_s: float) -> tuple[float, float]:
        if not self.speed_profile:
            return self.speed * t_s, self.speed
        dist = 0.0
        points = self.speed_profile
        for (t0, v0), (t1, v1) in zip(points, points[1:]):
            if t_s <= t1:
                u = (t_s - t0) / (t1 - t0)
                v = v0 + (v1 - v0) * u
                return dist + 0.5 * (v0 + v) * (t_s - t0), v
            dist += 0.5 * (v0 + v1) * (t1 - t0)
        t_last, v_last = points[-1]
        return dist + v_last * (t_s - t_last), v_last


@dataclass(frozen=True, slots=True)
class TrafficState:
    id: int
    x: float
    y: float
    heading: float  # Góc của vector vận tốc trong tọa độ thế giới.
    speed: float
    s: float
    d: float
    length: float
    width: float
    kind: str = "CAR"


class Traffic:
    def __init__(self, road: Road, specs: tuple[TrafficSpec, ...]) -> None:
        self.road = road
        self.specs = specs
        self._paths = {}
        for spec in specs:
            if spec.route is not None:
                xy = np.asarray(spec.route, dtype=float)
                seg = np.hypot(*np.diff(xy, axis=0).T)
                self._paths[spec.id] = (xy, np.r_[0.0, np.cumsum(seg)], np.arctan2(*np.diff(xy, axis=0).T[::-1]))
            elif spec.trajectory is not None:
                tr = np.asarray(spec.trajectory, dtype=float)
                self._paths[spec.id] = tr

    def _state_from_xy(self, spec, x, y, heading, speed):
        # Chiếu lên chuỗi ego chỉ để báo s, d; xe ở xa chuỗi vẫn có giá trị hữu hạn.
        p = self.road.project(x, y)
        return TrafficState(spec.id, x, y, heading, speed, p.s, p.d, spec.length, spec.width, spec.kind)

    def _on_route(self, spec, t_s):
        xy, arc, hdg = self._paths[spec.id]
        travelled, speed_now = spec.travelled(t_s)
        dist = spec.s0 + travelled
        if dist >= arc[-1]:
            return self._state_from_xy(spec, float(xy[-1, 0]), float(xy[-1, 1]), float(hdg[-1]), 0.0)
        i = int(min(max(np.searchsorted(arc, dist, side="right") - 1, 0), len(hdg) - 1))
        u = (dist - arc[i]) / max(arc[i + 1] - arc[i], 1e-9)
        x = float(xy[i, 0] + u * (xy[i + 1, 0] - xy[i, 0]))
        y = float(xy[i, 1] + u * (xy[i + 1, 1] - xy[i, 1]))
        return self._state_from_xy(spec, x, y, float(hdg[i]), speed_now)

    def _on_trajectory(self, spec, t_s):
        tr = self._paths[spec.id]
        if t_s >= tr[-1, 0]:
            return self._state_from_xy(spec, float(tr[-1, 1]), float(tr[-1, 2]), self._traj_heading(tr, len(tr) - 2), 0.0)
        if t_s <= tr[0, 0]:
            return self._state_from_xy(spec, float(tr[0, 1]), float(tr[0, 2]), self._traj_heading(tr, 0), 0.0)
        i = int(np.searchsorted(tr[:, 0], t_s, side="right") - 1)
        dt = tr[i + 1, 0] - tr[i, 0]
        u = (t_s - tr[i, 0]) / dt if dt > 0 else 1.0
        x = float(tr[i, 1] + u * (tr[i + 1, 1] - tr[i, 1]))
        y = float(tr[i, 2] + u * (tr[i + 1, 2] - tr[i, 2]))
        step = hypot(tr[i + 1, 1] - tr[i, 1], tr[i + 1, 2] - tr[i, 2])
        speed = step / dt if dt > 0 else 0.0
        return self._state_from_xy(spec, x, y, self._traj_heading(tr, i), speed)

    @staticmethod
    def _traj_heading(tr, i):
        """Hướng của đoạn gần nhất có chuyển động; người đứng chờ giữ hướng đã đi."""
        for k in list(range(i, -1, -1)) + list(range(i + 1, len(tr) - 1)):
            dx, dy = tr[k + 1, 1] - tr[k, 1], tr[k + 1, 2] - tr[k, 2]
            if hypot(dx, dy) > 1e-9:
                return float(atan2(dy, dx))
        return 0.0

    def at(self, t_s: float) -> list[TrafficState]:
        out = []
        for spec in self.specs:
            if spec.route is not None:
                out.append(self._on_route(spec, t_s))
                continue
            if spec.trajectory is not None:
                out.append(self._on_trajectory(spec, t_s))
                continue
            travelled, speed_now = spec.travelled(t_s)
            longitudinal = spec.direction * speed_now
            s = spec.s0 + spec.direction * travelled
            d, lateral = spec.lateral(t_s)
            x, y, heading = self.road.pose_at(s, d)
            if longitudinal or lateral:
                heading += atan2(lateral, longitudinal)
            elif spec.direction < 0:
                heading += pi
            speed = hypot(longitudinal, lateral)
            out.append(TrafficState(spec.id, x, y, heading, speed, s, d, spec.length, spec.width, spec.kind))
        return out
