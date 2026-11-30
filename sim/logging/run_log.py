import dataclasses
import enum
import math
from pathlib import Path

from sim.logging.mcap_writer import McapWriter

TRUTH_EVERY_US = 10_000


def _num(x: float) -> float | None:
    x = float(x)
    return float(f"{x:.6g}") if math.isfinite(x) else None


def _plain(value):
    """Đổi enum sang tên, làm tròn float và ghi null cho giá trị không hữu hạn."""
    if isinstance(value, enum.Enum):
        return value.name
    if dataclasses.is_dataclass(value):
        return {f.name: _plain(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, bool) or value is None or isinstance(value, (int, str)):
        return value
    if isinstance(value, float):
        return _num(value)
    if hasattr(value, "item"):
        return _plain(value.item())
    return str(value)


def _trajectory(t) -> dict:
    return {"stamp_us": t.header.stamp_us, "counter": t.header.counter, "valid": t.header.valid,
            "observed_horizon_s": _num(t.observed_horizon_s),
            "points": [{"t": _num(p.time_from_start), "x": _num(p.pose.x), "y": _num(p.pose.y),
                        "yaw": _num(p.pose.yaw), "v": _num(p.longitudinal_velocity_mps),
                        "curvature": _num(p.curvature), "front_wheel_angle": _num(p.front_wheel_angle_rad)}
                       for p in t.points]}


MAX_POINTS_PER_DETECTION = 40


def raw_frame(frame) -> dict:
    """Một RawFrame thành JSON gọn: mỗi phát hiện có nhãn thật (leg, class), nhãn đoán (guess), slot đã
    nhận (L2, L1, R1, R2, EL, ER hoặc null), lý do loại, điểm [x, y] trong base_link và cờ used (điểm nào
    thực sự vào phép fit của slot). Điểm lấy thưa tới MAX_POINTS_PER_DETECTION."""
    slots = ("L2", "L1", "R1", "R2", "EL", "ER")
    dets = []
    for d in frame.detections:
        step = max(1, math.ceil(len(d.points) / MAX_POINTS_PER_DETECTION))
        dets.append({"leg": d.leg, "class": d.klass, "guess": d.guess, "confused": d.confused, "bend": d.bend,
                     "slot": slots[d.slot] if d.slot >= 0 else None, "reason": d.reason or None,
                     "pts": [[round(float(x), 2), round(float(y), 2)] for x, y in d.points[::step]],
                     "used": [bool(u) for u in d.used[::step]]})
    return {"stamp_us": frame.stamp_us, "dets": dets,
            "slots": [{"slot": r.slot, "status": r.status, "n_points": r.n_points,
                       "view_start": _num(r.view_start), "view_end": _num(r.view_end)} for r in frame.slots]}


def write(log, path: Path, run: dict[str, str] | None = None) -> Path:
    scenario = log.scenario
    with McapWriter(path, profile="pp-sil") as out:
        out.metadata("run", {"scenario": scenario.name, "seed": str(log.seed), "profile": scenario.profile,
                             "init_result": str(log.init_result), **(run or {})})
        out.metadata("scenario", {f.name: repr(getattr(scenario, f.name)) for f in dataclasses.fields(scenario)})
        for c in log.cycles:
            ns = c.t0_us * 1000
            if c.trajectory is not None:
                out.message("/planner/trajectory", ns, _trajectory(c.trajectory))
            if c.path_status is not None:
                out.message("/planner/path_status", ns, _plain(c.path_status))
            if c.merge_plan is not None:
                plan = c.merge_plan
                out.message("/adas/lane_merge", ns, {
                    "plan_us": plan.trajectory.header.stamp_us,
                    "phase": plan.phase,
                    "target_lane": plan.target_lane,
                    "signal": plan.signal,
                    "verified": plan.verified,
                    "command_mps2": plan.command,
                    "stop_station_m": plan.stop_station_m,
                })
            if c.lcc_status is not None:
                out.message("/planner/lcc_status", ns, _plain(c.lcc_status))
            if c.intervention_status is not None:
                out.message("/planner/intervention_status", ns, _plain(c.intervention_status))
            if c.lateral_limits is not None:
                out.message("/planner/lateral_limits", ns, _plain(c.lateral_limits))
            if c.function_requests is not None:
                out.message("/planner/function_requests", ns,
                            {"rx_us": c.function_requests.rx_us, **_plain(c.function_requests.message)})
            out.message("/planner/cycle", ns, {
                "compute_ms": _num(c.compute_ns * 1e-6),
                "lane_capture_us": c.lane_view[0] if c.lane_view else None,
                "lane_view_end_m": _num(c.lane_view[1]) if c.lane_view else None,
                "lane_view_reported_m": _num(c.lane_view_reported) if c.lane_view_reported is not None else None})
        for frame in log.raw_detections or ():
            out.message("/perception/raw_detections", frame.stamp_us * 1000, raw_frame(frame))
        for program in log.scenario.signals:
            end_s = log.t_us[-1] * 1e-6 if log.t_us else 0.0
            for t, name in program.changes(end_s):
                out.message("/world/signals", round(t * 1e9), {"controller": program.name, "phase": name,
                                                              "states": program.state_at(t + 1e-9)})
        road, half_lane, half_car = log.road, 0.5 * log.road.lane_width, 0.5 * log.vehicle_width
        step = max(1, round(TRUTH_EVERY_US / max(1, (log.t_us[1] - log.t_us[0]) if len(log.t_us) > 1 else 1)))
        s_rear = s_front = None
        for k in range(0, len(log.t_us), step):
            rear, front = log.rear[k], log.front[k]
            pr = road.project(rear[0], rear[1], s_rear)
            pf = road.project(front[0], front[1], s_front)
            s_rear, s_front = pr.s, pf.s
            out.message("/truth/vehicle", log.t_us[k] * 1000, {
                "x": _num(rear[0]), "y": _num(rear[1]), "yaw": _num(rear[2]), "speed": _num(log.speed[k]),
                "a_y": _num(log.a_y[k]), "a_x": _num(log.a_x[k]) if k < len(log.a_x) else None,
                "wheel_angle": _num(log.wheel_angle[k]),
                "eps_controlling": bool(log.eps_controlling[k]) if k < len(log.eps_controlling) else None,
                "lane_offset_m": _num(pr.d), "lane_width_m": _num(road.lane_width),
                "dlc_left_m": _num(half_lane - pf.d - half_car), "dlc_right_m": _num(half_lane + pf.d - half_car)})
    return Path(path)
