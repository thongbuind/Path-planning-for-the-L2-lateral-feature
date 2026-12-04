"""Stand-in ACC thuộc bên chấm. Đọc LateralLimits và phát LongitudinalPlan theo ICD 6.3 và 5.7."""

from collections import deque
from dataclasses import dataclass, replace
from math import hypot, sqrt

from interfaces import (
    LONGITUDINAL_PLAN_POINTS,
    TRAJECTORY_STEP_S,
    FrameId,
    Header,
    LaneModel,
    LateralLimits,
    LineStatus,
    LongitudinalMode,
    ObjectList,
    Trajectory,
    LongitudinalPlan,
    LongitudinalPoint,
)

PERIOD_US = 25_000
AYSMAX = 2.5
AY_RESERVE = 0.3
CURVE_DECEL = 2.0
LOOKAHEAD_S = 0.5
STABLE_VMAX = 0.05
A_MIN, A_MAX = -3.0, 1.5
JERK_MAX = 2.5
ACT_DELAY_S, ACT_TAU_S = 0.1, 0.3
K_SPEED = 0.4
K_CURVE = 1.0
LIMITS_TIMEOUT_US = 75_000
STANDSTILL_GAP_M = 5.0
TIME_GAP_S = 1.8  # Khoảng thời gian bám xe tham chiếu ISO 15622:2018 mục 6.2.3.1.
K_GAP, K_REL = 0.5, 1.0
GAP_ACCEL_LIMIT = 1.0
CORRIDOR_MARGIN_M = 0.2
KEEP_MARGIN_M = 0.3
KEEP_S = 1.0
LOOK_AHEAD_S = 1.0
MOVING_MPS = 1.0
EGO_LENGTH_M = 4.9
# Tốc độ theo tầm nhìn (PP-TS-034): dừng được trong đoạn nhìn thấy, D = v²/(2·5) + 0,04·v + 17,5.
# Công thức khớp các mốc tầm phát hiện tối thiểu của UN R157: 46 m ở 60 km/h, 130 m ở 120 km/h,
# 150 m ở 130 km/h. Sàn 10 km/h là cận dưới dải tốc độ của LCC (ADAS Function Specification 7).
SIGHT_DECEL = 5.0
SIGHT_RESPONSE_S = 0.04
SIGHT_MARGIN_M = 17.5
SIGHT_MIN_MPS = 10 / 3.6
SIGHT_HOLD_US = 500_000  # Một vài frame tầm ngắn không làm xe phanh.


def sight_distance(speed_mps: float) -> float:
    """Tầm nhìn cần để chạy ở speed_mps [m]."""
    return speed_mps ** 2 / (2 * SIGHT_DECEL) + SIGHT_RESPONSE_S * speed_mps + SIGHT_MARGIN_M


def sight_speed(view_m: float) -> float:
    """Tốc độ lớn nhất cho tầm nhìn view_m [m/s]."""
    room = max(0.0, view_m - SIGHT_MARGIN_M)
    b = SIGHT_RESPONSE_S
    return max(SIGHT_MIN_MPS, SIGHT_DECEL * (sqrt(b * b + 2 * room / SIGHT_DECEL) - b))


@dataclass(frozen=True, slots=True)
class Lead:
    gap: float
    speed: float
    id: int = 0


class LeadSelector:
    def __init__(self, vehicle_width: float, wheelbase: float) -> None:
        self.half = vehicle_width / 2
        self.front = wheelbase / 2 + EGO_LENGTH_M / 2
        self._moving: set[int] = set()
        self._target: Lead | None = None
        self._target_us = 0
        self._outside_since: int | None = None
        self._missing_since: int | None = None

    @staticmethod
    def _centre(x: float, path: list[tuple[float, float]], lane: LaneModel | None) -> float:
        if path and x <= path[-1][0]:
            for (x0, y0), (x1, y1) in zip(path, path[1:]):
                if x <= x1:
                    u = 0.0 if x1 <= x0 else (x - x0) / (x1 - x0)
                    return y0 + max(0.0, min(1.0, u)) * (y1 - y0)
            return path[0][1]
        if lane is not None and all(lane.lines[i].status != LineStatus.LOST for i in (1, 2)):
            left, right = lane.lines[1], lane.lines[2]
            return 0.5 * sum(l.c0 + l.c1 * x + l.c2 * x * x + l.c3 * x ** 3 for l in (left, right))
        return path[-1][1] if path else 0.0

    def _offset(self, obj, x: float, y: float, path, lane) -> float:
        return abs(y - self._centre(x, path, lane)) - obj.width / 2

    @property
    def target_id(self) -> int | None:
        return self._target.id if self._target is not None else None

    def _observe(self, lead: Lead | None, now_us: int) -> Lead | None:
        if lead is None or lead.id != self.target_id:
            self._outside_since = None
        self._target, self._target_us = lead, now_us
        self._missing_since = None
        return lead

    def _coast(self, now_us: int, v: float) -> Lead | None:
        lead = self._target
        if lead is None:
            return None
        if self._missing_since is None:
            self._missing_since = now_us
        dt = (now_us - self._target_us) * 1e-6
        gap = lead.gap + (lead.speed - v) * dt
        if gap <= 0.0 or now_us - self._missing_since > KEEP_S * 1e6:
            return self._observe(None, now_us)
        self._target, self._target_us = Lead(gap, lead.speed, lead.id), now_us
        return self._target

    def update(self, now_us: int, objects: ObjectList | None, trajectory: Trajectory | None,
               lane: LaneModel | None, v: float) -> Lead | None:
        if objects is None:
            return self._coast(now_us, v)
        target_id = self.target_id
        target_seen = False
        path = ([(p.pose.x, p.pose.y) for p in trajectory.points] if trajectory is not None else [])
        age = max(0.0, (now_us - objects.header.stamp_us) * 1e-6)
        best, chosen = None, None
        for obj in objects.objects[:objects.num_objects]:
            is_target = obj.id == target_id
            target_seen |= is_target
            # Xe đang cắt ngang rõ rệt (giao lộ) không thành mục tiêu mới, kể cả khi nhiễu từng đánh dấu
            # nó "đang tiến" ở khung trước. Mục tiêu hiện có giữ luật giữ và bỏ cũ.
            if not is_target and abs(obj.vy) >= MOVING_MPS and abs(obj.vy) > obj.vx:
                continue
            if obj.vx > 0 and hypot(obj.vx, obj.vy) >= MOVING_MPS:
                self._moving.add(obj.id)
            if obj.id not in self._moving or obj.vx <= -MOVING_MPS:
                continue
            speed = max(0.0, obj.vx)
            x = obj.x + (speed - v) * age
            y = obj.y + obj.vy * age
            gap = x - obj.length / 2 - self.front
            if gap <= 0:
                continue
            inside = min(self._offset(obj, x, y, path, lane),
                         self._offset(obj, x + (speed - v) * LOOK_AHEAD_S, y + obj.vy * LOOK_AHEAD_S, path, lane))
            lead = Lead(gap, speed, obj.id)
            if is_target:
                chosen = (inside, lead)
            if inside < self.half + CORRIDOR_MARGIN_M and (best is None or gap < best.gap):
                best = lead
        if chosen is not None:
            if chosen[0] < self.half + CORRIDOR_MARGIN_M + KEEP_MARGIN_M:
                self._outside_since = None
            elif self._outside_since is None:
                self._outside_since = now_us
            if self._outside_since is None or now_us - self._outside_since <= KEEP_S * 1e6:
                if best is None or chosen[1].gap <= best.gap:
                    return self._observe(chosen[1], now_us)
        elif best is None and not target_seen:
            # Khung sót mục tiêu và ObjectList trễ dùng chung cửa sổ giữ track (PP-PR-083).
            return self._coast(now_us, v)
        return self._observe(best, now_us)


@dataclass
class _Curve:
    v_max: float
    distance: float


class Acc:
    def __init__(self, set_speed_mps: float, read_limits: bool = True) -> None:
        """read_limits=False là tài xế đè tốc độ: bỏ qua LateralLimits và tầm nhìn, dùng cho lượt
        đối chứng của S14 (R79 Phụ lục 8, mục 3.2.2).
        """
        self.set_speed = set_speed_mps
        self.read_limits = read_limits
        self._limits: LateralLimits | None = None
        self._limits_rx = 0
        self._curve: _Curve | None = None
        self._last_cmd = 0.0
        self._counter = 0
        self.mode = LongitudinalMode.CRUISE
        self.command = 0.0
        self._lead: Lead | None = None
        self._views: deque[tuple[int, float]] = deque()

    def _target_speed(self, now_us: int, view_m: float | None) -> float:
        """Tốc độ đặt hiệu lực: không vượt tốc độ theo tầm nhìn lớn nhất của SIGHT_HOLD_US vừa qua.
        Không biết tầm nhìn thì giữ giới hạn cuối.
        """
        if not self.read_limits:
            return self.set_speed
        if view_m is not None:
            self._views.append((now_us, view_m))
        while len(self._views) > 1 and now_us - self._views[0][0] > SIGHT_HOLD_US:
            self._views.popleft()
        if not self._views:
            return self.set_speed
        return min(self.set_speed, sight_speed(max(v for _, v in self._views)))

    def on_lateral_limits(self, msg: LateralLimits, rx_us: int) -> None:
        self._limits, self._limits_rx = msg, rx_us

    def _fresh_limits(self, now_us: int) -> LateralLimits | None:
        m = self._limits
        if m is None or not m.header.valid or now_us - self._limits_rx > LIMITS_TIMEOUT_US:
            return None
        return m

    def _update_curve(self, limits: LateralLimits | None, travelled: float) -> None:
        if limits is None or not self.read_limits:
            self._curve = None
            return
        c = self._curve
        if c is not None and abs(limits.v_max - c.v_max) <= STABLE_VMAX * c.v_max:
            c.distance = max(0.0, c.distance - travelled)
            c.v_max = min(c.v_max, limits.v_max)
        else:
            self._curve = _Curve(limits.v_max, limits.distance)

    @staticmethod
    def _law(v: float, set_speed: float, curve: _Curve | None, d: float, no_accel: bool,
             lead: Lead | None = None):
        a = K_SPEED * (set_speed - v)
        mode = LongitudinalMode.CRUISE
        if lead is not None:
            gap_error = lead.gap - (STANDSTILL_GAP_M + TIME_GAP_S * v)
            a_follow = (min(GAP_ACCEL_LIMIT, max(-GAP_ACCEL_LIMIT, K_GAP * gap_error))
                        + K_REL * (lead.speed - v))
            if a_follow < a:
                a, mode = a_follow, LongitudinalMode.FOLLOW
        if curve is not None:
            v_t = curve.v_max * sqrt(1.0 - AY_RESERVE / AYSMAX)
            room = max(0.0, d - LOOKAHEAD_S * v)
            v_allowed = sqrt(v_t * v_t + 2.0 * CURVE_DECEL * room)
            slope = -CURVE_DECEL * v / max(v_allowed, 0.1) if room > 0.0 else 0.0
            a_curve = slope + K_CURVE * (v_allowed - v)
            if a_curve < a:
                a, mode = a_curve, LongitudinalMode.CURVE_LIMIT
        if no_accel:
            a = min(a, 0.0)
        return a, mode

    def step(self, now_us: int, v: float, lead: Lead | None = None,
             view_m: float | None = None, speed_cap: float | None = None) -> LongitudinalPlan:
        dt = PERIOD_US * 1e-6
        self._lead = lead
        self._target = self._target_speed(now_us, view_m)
        if speed_cap is not None:
            self._target = min(self._target, speed_cap)
        limits = self._fresh_limits(now_us)
        self._update_curve(limits, v * dt)
        # Khi mất LateralLimits hoặc cờ giới hạn bật, ACC không tăng tốc (SQTS 4.7).
        no_accel = limits is None or (self.read_limits and limits.lateral_limit_reached)
        d = self._curve.distance if self._curve is not None else 0.0
        a, self.mode = self._law(v, self._target, self._curve, d, no_accel, lead)
        a = min(A_MAX, max(A_MIN, a))
        a = min(self._last_cmd + JERK_MAX * dt, max(self._last_cmd - JERK_MAX * dt, a))
        self._last_cmd = self.command = a
        return self._plan(now_us, v, d, no_accel)

    def coordinate(self, trajectory: Trajectory, command: float) -> LongitudinalPlan:
        self._last_cmd = self.command = command
        self.mode = LongitudinalMode.CRUISE
        points = tuple(LongitudinalPoint(p.longitudinal_velocity_mps, p.acceleration_mps2)
                       for p in trajectory.points)
        plan = LongitudinalPlan(replace(trajectory.header, counter=self._counter), self.mode, points, 0)
        self._counter = (self._counter + 1) % 256
        return plan

    def _plan(self, now_us: int, v: float, d: float, no_accel: bool) -> LongitudinalPlan:
        """Chạy cùng luật điều khiển trên lưới dự báo 0,1 s, không áp độ trễ của actuator."""
        step = float(TRAJECTORY_STEP_S)
        points = []
        a_prev = self.command
        lead = self._lead
        target_id = lead.id if lead is not None else 0
        for _ in range(LONGITUDINAL_PLAN_POINTS):
            points.append(LongitudinalPoint(max(v, 0.0), a_prev))
            a, _ = self._law(v, self._target, self._curve, d, no_accel, lead)
            if lead is not None:
                lead = Lead(lead.gap + (lead.speed - v) * step, lead.speed, lead.id)
            a = min(A_MAX, max(A_MIN, a))
            a = min(a_prev + JERK_MAX * step, max(a_prev - JERK_MAX * step, a))
            d = max(0.0, d - v * step)
            v = max(0.0, v + a * step)
            a_prev = a
        msg = LongitudinalPlan(Header(now_us, self._counter, True, FrameId.BASE_LINK),
                               self.mode, tuple(points), target_id)
        self._counter = (self._counter + 1) % 256
        return msg


class LongitudinalActuator:
    def __init__(self, speed_mps: float) -> None:
        self.speed = speed_mps
        self.accel = 0.0
        self._queue: deque[tuple[int, float]] = deque()
        self._target = 0.0

    def command(self, now_us: int, accel: float) -> None:
        self._queue.append((now_us + round(ACT_DELAY_S * 1e6), accel))

    def step(self, now_us: int, dt: float) -> float:
        while self._queue and self._queue[0][0] <= now_us:
            self._target = self._queue.popleft()[1]
        self.accel += (self._target - self.accel) * dt / ACT_TAU_S
        self.speed = max(0.0, self.speed + self.accel * dt)
        return self.speed
