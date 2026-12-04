"""PP-SWR-073, 074 và T_coast của PP-SWR-124 khi có vạch cong theo giao lộ. Không chạy planner."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

import interfaces as I
from eval import loader, metrics
from interfaces import LccMode
from sim.harness import PlannerCycle, RunLog
from sim.sensors.line_sweep import bent_shape
from sim.stand_ins.arbitrator import ActiveFunction, SystemStatus
from sim.world.road import Road

M, L = I.LineStatus.MEASURED, I.LineStatus.LOST
CAL = {"conf_ego": 0.6, "conf_inferred": 0.8}
OK = {k: True for k in ("lane_model", "imu", "steering", "speed", "function_requests", "ego_motion")}
LOST, SEEN = (L, 0.0), (M, 0.9)
BOTH = (LOST, SEEN, SEEN, LOST, LOST, LOST)
LEFT = (LOST, SEEN, LOST, LOST, LOST, LOST)
NONE = (LOST,) * 6


def _cycle(k, valid=True, lines=BOTH, bent=(False, False), inputs=OK, lcc=I.RequestState.REQUEST, override=False):
    stamp = k * 25_000
    traj = SimpleNamespace(header=SimpleNamespace(valid=valid))
    status = SystemStatus(I.BasicHeader(stamp, 0, True), valid, ActiveFunction.LCC if valid else ActiveFunction.NONE,
                          I.InterventionPhase.NONE, I.InterventionPhase.NONE, False, False)
    lcc_status = SimpleNamespace(path_valid=valid, lcc_mode=LccMode.LANE if valid else LccMode.NONE)
    requests = tuple(I.FunctionRequest(s, I.Side.NONE, 0.0, I.ElkReason.NONE, I.CancelReason.NONE)
                     for s in (lcc, I.RequestState.OFF, I.RequestState.OFF))
    rx = I.Received(I.FunctionRequests(I.BasicHeader(stamp, 0, True), requests, override), stamp)
    return PlannerCycle(stamp, traj, status, None, 0, function_requests=rx, inputs_ok=dict(inputs),
                        lane_boundaries=lines, lcc_trajectory=traj, lcc_status=lcc_status, bent_ego=bent)


# ---------- gắn vạch cong ----------

def _line(x, y):
    c = np.polyfit(x, y, 3)[::-1]
    return I.LaneLine(*map(float, c), (0.0,) * 4, float(x[0]), float(x[-1]), 0.9, I.LineType.SOLID, False, M, 0.0)


def _junction_log():
    """Một tick của S44v, trục sau giữa làn và cách vạch dừng 30 m."""
    sc = loader.load("S44", "v")
    road = Road(list(sc.segments), sc.lane_width, sc.road_layout)
    pose = road.pose_at(sc.junction.stations["approach_stop_line"] - 30.0, 0.0)
    return metrics.lane_relative(RunLog(sc, 1, road, 2.254, 2.9, 0.5, 1.0, 15.0, 0, t_us=[0], rear=[pose],
                                        front=[pose], speed=[30 / 3.6]))


def _flags(left=None, right=None):
    log = _junction_log()
    x = np.linspace(4.0, 40.0, 30)
    half = 1.675
    left = _line(x, np.full(30, half)) if left is None else left
    right = _line(x, np.full(30, -half)) if right is None else right
    cycle = replace(_cycle(0), ego_lines=(left, right), lane_view=(0, 40.0))
    return metrics.mark_bent_lines(log, [cycle], metrics._Truth(log))[0].bent_ego


def test_only_a_line_that_leaves_the_real_lane_is_marked():
    assert _flags() == (False, False)
    for step in (-3, -2, -1, 0):  # Hình trong ảnh mentor.
        x, out = bent_shape(step)
        assert _flags(left=_line(x, 1.675 + out)) == (True, False)
        assert _flags(right=_line(x, -1.675 - out)) == (False, True)


def test_a_small_error_a_far_bend_and_an_inward_line_are_not_marked():
    x = np.linspace(4.0, 40.0, 30)
    free = (3.35 - 2.254) / 2
    assert _flags(left=_line(x, np.full(30, 1.675 + 0.9 * free))) == (False, False)
    assert _flags(left=_line(x, 1.675 - 0.002 * x ** 2)) == (False, False)
    assert _flags(left=_line(np.linspace(26.0, 40.0, 30), np.full(30, 5.0))) == (False, False)  # Xa hơn quãng 3 s.


def test_lines_are_not_marked_outside_junction_runs():
    log = SimpleNamespace(scenario=loader.load("S1", "a"))
    cycles = [_cycle(0)]
    assert metrics.mark_bent_lines(log, cycles, None) is cycles


# ---------- PP-SWR-073 ----------

@pytest.mark.parametrize("change, applicable, passed", [
    ({}, True, False),
    ({"lines": LEFT}, True, False),
    ({"lines": LEFT, "bent": (True, False)}, False, True),  # Chỉ còn vạch cong.
    ({"bent": (True, False)}, True, False),  # Vạch phải còn tốt.
    ({"lines": (LOST, (M, 0.5), LOST, LOST, LOST, LOST)}, False, True),
    ({"inputs": {**OK, "imu": False}}, False, True),
    ({"lcc": I.RequestState.OFF}, False, True),
])
def test_073_judges_path_loss_while_a_good_line_is_seen(change, applicable, passed):
    cycles = [_cycle(0, **change), _cycle(1, valid=False, **change), _cycle(2, valid=False, **change)]
    c = metrics.kept_line_criterion(cycles, CAL)
    assert (c.applicable, c.passed) == (applicable, passed)
    if applicable:
        assert c.value == 1 and c.first_fail_s == pytest.approx(0.025)


def test_073_allows_one_cycle_after_the_line_returns():
    cycles = [_cycle(0, lines=NONE), _cycle(1, valid=False)]
    assert metrics.kept_line_criterion(cycles, CAL).passed


# ---------- PP-SWR-124 ----------

def _coast(last_valid, only_bent=range(0), lost=range(0), n=120):
    out = []
    for k in range(n):
        lines, bent = (LEFT, (True, False)) if k in only_bent else (NONE if k in lost else BOTH, (False, False))
        out.append(_cycle(k, valid=k <= last_valid, lines=lines, bent=bent))
    return next(c for c in metrics.lane_loss_criteria(out, 1.0, CAL) if c.id == "PP-SWR-124")


def test_124_may_count_t_coast_from_the_time_only_a_bent_line_is_left():
    windows = dict(only_bent=range(10, 30), lost=range(30, 120))
    assert _coast(49, **windows).passed  # 1 s từ lúc chỉ còn vạch cong.
    assert _coast(69, **windows).passed  # 1 s từ lúc mất mọi biên.
    assert _coast(60, **windows).passed
    assert not _coast(40, **windows).passed
    assert not _coast(75, **windows).passed


def test_124_does_not_force_the_path_off_while_a_bent_line_is_left():
    windows = dict(only_bent=range(10, 120))
    assert _coast(119, **windows).passed and _coast(49, **windows).passed
    assert not _coast(30, **windows).passed


def test_124_is_unchanged_without_a_bent_line():
    assert _coast(49, lost=range(10, 120)).passed
    assert not _coast(45, lost=range(10, 120)).passed
    assert not _coast(55, lost=range(10, 120)).passed


# ---------- PP-SWR-074 ----------

def _release(d_of_t, cycles):
    log = _junction_log()
    start = log.scenario.junction.stations["approach_stop_line"]
    t_us = list(range(0, 3_000_000, 5_000))
    poses = [log.road.pose_at(start + 8.0e-6 * t, d_of_t(t * 1e-6)) for t in t_us]
    log = replace(log, t_us=t_us, rear=poses, front=poses)
    return metrics.release_criteria(log, cycles, metrics._Truth(log))[0]


def _off_at(k_off, n=120, **after):
    return [_cycle(k, valid=k < k_off, lines=BOTH if k < k_off else NONE, **(after if k >= k_off else {}))
            for k in range(n)]


def test_074_judges_one_second_after_the_path_is_lost():
    off = _off_at(20)  # Path mất ở 0,5 s.
    assert _release(lambda t: 0.0, off).passed
    late = _release(lambda t: 2.0 if t > 1.6 else 0.0, off)
    assert late.applicable and late.passed
    early = _release(lambda t: -2.0 if t > 1.3 else 0.0, off)
    assert not early.passed and early.value < 0 and early.first_fail_s == pytest.approx(0.5)


def test_074_stops_when_the_planner_or_the_driver_steers_again():
    drift = lambda t: 2.0 if t > 0.9 else 0.0
    back = [c if k < 30 else _cycle(k) for k, c in enumerate(_off_at(20))]
    assert _release(drift, back).passed
    driver = [c if k < 30 else _cycle(k, valid=False, lines=NONE, override=True) for k, c in enumerate(_off_at(20))]
    assert _release(drift, driver).passed


def test_074_skips_other_causes_and_runs_outside_junctions():
    drift = lambda t: 2.0
    assert not _release(drift, _off_at(20, inputs={**OK, "imu": False})).applicable
    assert not _release(drift, _off_at(20, lcc=I.RequestState.OFF)).applicable
    assert not _release(drift, _off_at(0)).applicable
    assert metrics.release_criteria(SimpleNamespace(scenario=loader.load("S1", "a")), _off_at(20), None) == []


def test_refusal_is_not_judged_while_only_a_bent_line_is_left():
    bent = [_cycle(k, valid=False, lines=LEFT, bent=(True, False)) for k in range(80)]
    good = [_cycle(k, valid=False) for k in range(80)]
    assert not metrics.over_refusal(bent, "drive", cal=CAL).applicable
    assert not metrics.over_refusal(good, "drive", cal=CAL).passed


def test_harness_logs_the_ego_lines_only_for_junctions_and_outside_the_checksum():
    from eval import checksum
    from sim.harness import Harness
    from tests.sim.fakes import planner_set  # Planner giả bằng Python.
    log = Harness(replace(loader.load("S44", "v"), duration_s=0.4), planner_set(), 1).run()
    seen = [c for c in log.cycles if c.ego_lines is not None]
    assert seen and all(len(c.ego_lines) == 2 for c in seen)
    for c in seen:
        assert [(ln.status, ln.confidence) for ln in c.ego_lines] == list(c.lane_boundaries[1:3])
    changed = replace(log, cycles=[replace(c, ego_lines=None, bent_ego=(True, True)) for c in log.cycles])
    assert checksum.behavior_checksum(changed) == checksum.behavior_checksum(log)
    plain = Harness(replace(loader.load("S1", "a"), duration_s=0.4), planner_set(), 1).run()
    assert all(c.ego_lines is None for c in plain.cycles)
