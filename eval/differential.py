"""Cặp ca giữ nguyên seed.

- PP-SWR-129, 130: bản đối chứng bỏ lỗi lặp counter hoặc thay các lỗi nhảy/đứng counter bằng mất đúng frame bị ảnh hưởng.
- PP-SWR-072: bản đối chứng giữ thẳng vạch cong theo giao lộ; lúc thấy, lúc mất và nhiễu của vạch không đổi.
"""

from dataclasses import replace

import numpy as np

from eval.metrics import Criterion, _lcc_driving
from sim.faults import channel as channel_faults
from sim.harness import Harness, RunLog
from sim.scenario import Scenario
from sim.sensors.line_sweep import STEPS
from sim.stand_ins.lateral_controller import LateralController

BENT_WHEEL_MAX_DEG = 1.0  # PP-SWR-072.


def needs_twin(scenario: Scenario) -> bool:
    return any(channel_faults.has_twin(f, scenario.can_bus or scenario.realism) for f in scenario.channel_faults)


def twin_of(scenario: Scenario, log: RunLog) -> tuple[Scenario, set[str]]:
    can = scenario.can_bus or scenario.realism
    kept, requirements = [], set()
    for fault, hits in zip(scenario.channel_faults, log.fault_hits):
        if not channel_faults.has_twin(fault, can):
            kept.append(fault)
            continue
        requirements.add(channel_faults.requirement(fault, can))
        twin = channel_faults.equivalent(fault, hits, can)
        if twin is not None:
            kept.append(twin)
    return replace(scenario, channel_faults=tuple(kept), name=scenario.name + "_twin"), requirements


def _outputs(c):
    return c.trajectory, c.path_status, c.lateral_limits


def needs_straight_twin(scenario: Scenario) -> bool:
    if scenario.junction is None or scenario.loop == "open" or scenario.adas_mode == "A":
        return False
    cfg = scenario.junction_camera.effective()
    return cfg.sweep in ("left", "right") and cfg.sweep_bent


def bent_window(scenario: Scenario, log: RunLog) -> tuple[int, int] | None:
    """[đầu, cuối) theo chỉ số tick: từ lúc vạch bắt đầu cong tới khi path LCC mất, tài xế ghi đè hoặc trục sau ra
    khỏi hộp giao lộ. None nếu LCC không lái lúc vạch bắt đầu cong.
    """
    cfg = scenario.junction_camera
    onset_m = (scenario.junction.stations["approach_stop_line"] - cfg.sweep_stop_gap_m
               - (STEPS + 1) * cfg.sweep_step_m)
    x = np.asarray(log.rear)[:, 0]
    inside = (x >= onset_m) & (x < scenario.junction.stations["box_end"])
    if not inside.any():
        return None
    start = int(np.argmax(inside))
    stop = start + int(np.argmin(inside[start:])) if not inside[start:].all() else len(x)
    t = np.asarray(log.t_us)
    k0 = max(0, int(np.searchsorted([c.t0_us for c in log.cycles], t[start], side="right")) - 1)
    for c in log.cycles[k0:]:
        rx = c.function_requests
        if c.t0_us > t[stop - 1]:
            break
        if not _lcc_driving(c) or (rx is not None and rx.message.driver_override):
            stop = max(start, int(np.searchsorted(t, c.t0_us)))
            break
    return (start, stop) if stop > start else None


def bent_steering(scenario: Scenario, log: RunLog, twin: RunLog) -> Criterion:
    """Phần góc vô lăng về phía vạch cong mà lượt đối chứng không có, so tại cùng vị trí dọc (PP-SWR-072)."""
    metric = "Góc vô lăng lớn nhất do vạch cong gây ra trong lúc path LCC hợp lệ [độ]"
    limit = f"<= {BENT_WHEEL_MAX_DEG:g}"
    window = bent_window(scenario, log)
    if window is None:
        return Criterion("PP-SWR-072", metric, float("nan"), limit, True, applicable=False)
    start, stop = window
    sign = 1.0 if scenario.junction_camera.sweep == "left" else -1.0
    x, x_twin = np.asarray(log.rear)[start:stop, 0], np.maximum.accumulate(np.asarray(twin.rear)[:, 0])
    x = x[x <= x_twin[-1]]  # Hai lượt cùng thời lượng, nên chỉ có thể lệch vài mm ở cuối lượt.
    straight = np.interp(x, x_twin, twin.wheel_angle)
    extra = sign * np.degrees((np.asarray(log.wheel_angle)[start:start + len(x)] - straight) * log.steering_ratio)
    worst = float(np.max(extra))
    over = np.flatnonzero(extra > BENT_WHEEL_MAX_DEG)
    return Criterion("PP-SWR-072", metric, worst, limit, not len(over),
                     first_fail_s=log.t_us[start + over[0]] * 1e-6 if len(over) else None)


def _straight_criteria(scenario, log, planner, seed, controller_factory) -> list[Criterion]:
    if not needs_straight_twin(scenario):
        return []
    if bent_window(scenario, log) is None:
        return [bent_steering(scenario, log, log)]
    camera = replace(scenario.junction_camera, sweep_bent=False)
    twin = Harness(replace(scenario, junction_camera=camera, name=scenario.name + "_straight"), planner, seed,
                   controller_factory=controller_factory).run()
    return [bent_steering(scenario, log, twin)]


def criteria(scenario: Scenario, log: RunLog, planner, seed: int, *,
             controller_factory=LateralController) -> list[Criterion]:
    return (_straight_criteria(scenario, log, planner, seed, controller_factory)
            + _channel_criteria(scenario, log, planner, seed, controller_factory))


def _channel_criteria(scenario, log, planner, seed, controller_factory) -> list[Criterion]:
    if not needs_twin(scenario):
        return []
    twin_scenario, requirements = twin_of(scenario, log)
    twin = Harness(twin_scenario, planner, seed, controller_factory=controller_factory).run()
    differ = [a.t0_us for a, b in zip(log.cycles, twin.cycles) if _outputs(a) != _outputs(b)]
    differ += [c.t0_us for c in log.cycles[len(twin.cycles):]]
    first = differ[0] * 1e-6 if differ else None
    return [Criterion(r, "Chu kỳ output khác ca tham chiếu cùng seed", float(len(differ)), "= 0",
                      not differ, first_fail_s=first) for r in sorted(requirements)]
