from dataclasses import replace

import pytest

import interfaces as I
from eval import aspects, labels, loader, metrics
from sim.harness import PlannerCycle
from sim.world.road import Road, RoadEdgeSpec, RoadLayout, Segment

from sim.stand_ins.arbitrator import ActiveFunction, SystemStatus

A, F = ActiveFunction, I.InterventionPhase


@pytest.mark.parametrize("scenario, variant, level, expected", [
    ("S1", "a", "L0", "drive"),
    ("S4", "a", "L0", "drive"),
    ("S1", "e", "L1", "drive"),
    ("S1b", "a", "L2", "drive_limited"),
    ("S14", "a", "L2", "drive_limited"),
    ("S8", "late", "L0", "refuse"),
])
def test_labels_of_anchors(scenario, variant, level, expected):
    assert labels.of(loader.load(scenario, variant)) == {"difficulty": level, "expected": expected}


def test_faults_profile_and_view_raise_the_level():
    s1a = loader.load("S1", "a")
    one = loader.with_fault(s1a, "F01", "a")
    assert labels.difficulty(one) == "L3"
    assert labels.difficulty(loader.with_fault(one, "F02", "a")) == "L4"
    assert labels.difficulty(replace(s1a, profile="VP-5")) == "L1"
    assert labels.difficulty(replace(s1a, lane_width=2.5)) == "L1"
    assert labels.difficulty(replace(s1a, hwa_view_gate=True, camera_view_m=20.0)) == "L5"
    assert labels.difficulty(s1a, swept=True) == "L3"
    assert labels.of(loader.with_fault(loader.load("S1b", "a"), "F01", "a"))["expected"] == "drive_limited"


def test_aspects_filter_by_labels():
    assert aspects.members("S1", "a", ["anchor"], {"difficulty": "L0", "expected": "drive"}) == ["B1", "B6", "B7", "B8"]
    assert "B5" in aspects.members("S8", "late", ["anchor"], {"difficulty": "L0", "expected": "refuse"})
    assert "B2" in aspects.members("S4", None, ["protocol"], {"difficulty": "L0", "expected": "drive"})
    assert {"B3", "B5"} <= set(aspects.members("S1b", "a", ["anchor"], {"difficulty": "L2", "expected": "drive_limited"}))
    assert "B4" in aspects.members("F02", None, ["boundary"], {"difficulty": "L3", "expected": "drive"})


OK = {k: True for k in ("lane_model", "object_list", "imu", "steering", "speed", "vehicle_state", "function_requests")}


def _cycle(k, active=A.LCC, valid=True, hwa=I.RequestState.REQUEST, lka=I.RequestState.STANDBY,
           lka_phase=F.NONE, inputs=OK):
    points = tuple(I.TrajectoryPoint(0.1 * i, I.Pose2D(0.0, 0.0, 0.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
                   for i in range(I.TRAJECTORY_POINTS))
    traj = I.Trajectory(I.Header(k, 0, True, I.FrameId.BASE_LINK), points, 0.0, I.PlannerId.LCC)
    status = SystemStatus(I.BasicHeader(k, 0, True), valid, active if valid else A.NONE, lka_phase, F.NONE, False, False)
    reqs = tuple(I.FunctionRequest(s, I.Side.NONE, 0.0, I.ElkReason.NONE, I.CancelReason.NONE)
                 for s in (hwa, lka, I.RequestState.STANDBY))
    fr = I.Received(I.FunctionRequests(I.BasicHeader(k, 0, True), reqs, False), k)
    return PlannerCycle(k * 25_000, traj, status, None, 0, None, fr, None, dict(inputs))


def _score(cycles, outcome="drive"):
    return metrics.over_refusal(cycles, outcome)


def test_hwa_requested_but_not_driven_is_over_refusal():
    cycles = [_cycle(k) for k in range(40)] + [_cycle(k, valid=False) for k in range(40, 60)]
    c = _score(cycles)
    assert c.applicable and not c.passed and c.value == 20 and c.first_fail_s == pytest.approx(1.0)
    assert not _score(cycles, "refuse").applicable


OUTER_CAL = {"conf_ego": 0.6, "conf_inferred": 0.8}
SEEN, GONE = (I.LineStatus.MEASURED, 1.0), (I.LineStatus.LOST, 0.0)


def _lines_lost(after, active_after):
    """LKA lái 40 chu kỳ với đủ vạch, rồi chỉ còn vạch ngoài."""
    cycles = [replace(_cycle(k, active=A.LKA, hwa=I.RequestState.STANDBY, lka=I.RequestState.REQUEST,
                             lka_phase=F.ACTIVE), lane_boundaries=(SEEN,) * 6) for k in range(40)]
    return cycles + [replace(_cycle(k, active=active_after, hwa=I.RequestState.STANDBY,
                                    lka=I.RequestState.REQUEST), lane_boundaries=after) for k in range(40, 80)]


def test_dropping_lka_on_outer_lines_only_is_not_over_refusal():
    outer = (SEEN, GONE, GONE, SEEN, GONE, GONE)
    ok = metrics.over_refusal(_lines_lost(outer, A.NONE), "drive", cal=OUTER_CAL)
    assert ok.applicable and ok.passed
    kept = metrics.over_refusal(_lines_lost(outer, A.LKA), "drive", cal=OUTER_CAL)
    assert not kept.passed


def test_dropping_lka_with_one_ego_line_left_is_over_refusal():
    one_ego = (SEEN, SEEN, GONE, SEEN, GONE, GONE)
    c = metrics.over_refusal(_lines_lost(one_ego, A.NONE), "drive", cal=OUTER_CAL)
    assert not c.passed and c.value > 0


def test_lost_input_and_one_second_after_are_not_counted():
    bad = {**OK, "lane_model": False}
    cycles = ([_cycle(k) for k in range(40)] + [_cycle(k, valid=False, inputs=bad) for k in range(40, 60)]
              + [_cycle(k, valid=False) for k in range(60, 110)] + [_cycle(k) for k in range(110, 140)])
    c = _score(cycles)
    # Cuối chu kỳ 59 là lần mất đầu vào sau cùng. Chấm lại từ 2,5 s sau khi hết cửa sổ khôi phục.
    assert c.value == 10 and c.first_fail_s == pytest.approx(2.5)


def test_started_intervention_must_continue_until_completed():
    lka = I.RequestState.REQUEST
    cycles = ([_cycle(k) for k in range(20)]
              + [_cycle(k, active=A.LCC, lka=lka) for k in range(20, 25)]
              + [_cycle(k, active=A.LKA, lka=lka, lka_phase=F.ACTIVE) for k in range(25, 50)]
              + [_cycle(k, active=A.LCC, lka=lka, lka_phase=F.ACTIVE) for k in range(50, 55)]
              + [_cycle(k, active=A.LCC, lka=lka, lka_phase=F.COMPLETED) for k in range(55, 70)])
    c = _score(cycles)
    assert c.value == 5 and c.first_fail_s == pytest.approx(50 * 0.025)


def test_driving_hwa_without_request_is_a_wrong_choice():
    cycles = [_cycle(k) for k in range(20)] + [_cycle(k, hwa=I.RequestState.STANDBY) for k in range(20, 30)]
    assert _score(cycles).value == 9


def _fc(k, valid=True, inputs=OK, times=None, local=None):
    c = _cycle(k, valid=valid, inputs=inputs)
    return replace(c, t0_local_us=local if local is not None else c.t0_us, input_times=times)


def _ids(criteria):
    return {c.id: c for c in criteria}


def test_chassis_and_ego_motion_loss_must_end_the_path_within_one_cycle():
    imu_bad = {**OK, "imu": False}
    late = [_fc(k) for k in range(10)] + [_fc(k, inputs=imu_bad) for k in range(10, 14)] + [_fc(14)]
    c = _ids(metrics.fault_reaction_criteria(late, 1.0))["PP-SWR-142"]
    assert c.applicable and c.value == 3 and c.first_fail_s == pytest.approx(11 * 0.025)
    good = [_fc(k) for k in range(10)] + [_fc(10, inputs=imu_bad)] + [_fc(k, valid=False, inputs=imu_bad) for k in range(11, 14)]
    assert _ids(metrics.fault_reaction_criteria(good, 1.0))["PP-SWR-142"].passed
    ego_bad = {**OK, "ego_motion": False}
    c = _ids(metrics.fault_reaction_criteria([_fc(k, inputs=ego_bad if k >= 5 else OK) for k in range(8)], 1.0))
    assert c["PP-SWR-143"].value == 2 and not c["PP-SWR-142"].applicable


def test_lane_model_loss_keeps_the_path_for_t_coast_then_ends_it():
    lost = {**OK, "lane_model": False}
    def run(invalid_from):
        return [_fc(k, valid=not (k >= invalid_from), inputs=lost if k >= 10 else OK) for k in range(60)]
    t_coast = 0.5
    assert _ids(metrics.fault_reaction_criteria(run(30), t_coast))["PP-SWR-124"].passed
    early = _ids(metrics.fault_reaction_criteria(run(12), t_coast))["PP-SWR-124"]
    late = _ids(metrics.fault_reaction_criteria(run(40), t_coast))["PP-SWR-124"]
    assert not early.passed and not late.passed and late.first_fail_s == pytest.approx(32 * 0.025)


def test_future_or_old_lane_stamp_is_judged_on_its_own_requirement():
    lost = {**OK, "lane_model": False}
    future = [_fc(k, valid=k < 30, inputs=lost if k >= 10 else OK,
                  times={"lane_model": (k * 25_000 + 50_000, k * 25_000, True)}) for k in range(40)]
    c = _ids(metrics.fault_reaction_criteria(future, 0.5))
    assert c["PP-SWR-132"].applicable and c["PP-SWR-132"].passed and not c["PP-SWR-124"].applicable


def test_requests_timeout_needs_none_and_invalid_and_043():
    cycles = [_fc(k, times={"function_requests": (k * 25_000, k * 25_000, True)}) for k in range(10)]
    cycles += [_fc(k, times={"function_requests": (9 * 25_000, 9 * 25_000, True)}) for k in range(10, 16)]
    c = _ids(metrics.fault_reaction_criteria(cycles, 1.0))["PP-SWR-145"]
    # Timeout khi t0 - rx > 75 ms. Cho một chu kỳ phản ứng trước khi buộc kết thúc path.
    assert c.value == 2
    status = SystemStatus(I.BasicHeader(0, 0, True), False, A.LCC, F.NONE, F.NONE, False, False)
    bad = replace(_fc(3), path_status=status)
    assert not _ids(metrics.fault_reaction_criteria([_fc(0), bad], 1.0))["PP-SWR-043"].passed


def test_predicted_or_low_confidence_boundaries_are_not_enough():
    M, P, L = I.LineStatus.MEASURED, I.LineStatus.PREDICTED, I.LineStatus.LOST
    cal = {"conf_ego": 0.6, "conf_inferred": 0.8}
    def with_b(b):
        return replace(_fc(0), lane_boundaries=b)
    assert metrics.lane_usable(with_b(((L, 0.0), (M, 0.7), (L, 0.0), (L, 0.0), (L, 0.0), (L, 0.0))), cal)
    assert not metrics.lane_usable(with_b(((P, 1.0),) * 6), cal)
    assert not metrics.lane_usable(with_b(((M, 0.7), (L, 0.0), (L, 0.0), (M, 0.7), (L, 0.0), (L, 0.0))), cal)
    assert metrics.lane_usable(with_b(((M, 0.9), (L, 0.0), (L, 0.0), (L, 0.0), (L, 0.0), (L, 0.0))), cal)


def test_outer_boundary_requires_a_valid_path_and_disallows_lka():
    lost = (I.LineStatus.LOST, 0.0)
    measured = (I.LineStatus.MEASURED, 0.9)
    boundaries = (measured, lost, lost, lost, lost, lost)
    cycles = [
        replace(_fc(0), lane_boundaries=boundaries),
        replace(_fc(1, valid=False), lane_boundaries=boundaries),
        replace(_cycle(2, active=A.LKA), lane_boundaries=boundaries),
        replace(_fc(3, valid=False, inputs={**OK, "imu": False}), lane_boundaries=boundaries),
    ]
    road = Road([Segment("straight", 100.0)], 3.5)
    log = type("Log", (), {"road": road})()
    criteria = _ids(metrics.boundary_fallback_criteria(log, cycles, {"conf_ego": 0.6, "conf_inferred": 0.8}))
    assert criteria["PP-SWR-147"].value == 1 and criteria["PP-SWR-147"].first_fail_s == pytest.approx(0.025)
    assert criteria["PP-SWR-047"].value == 1 and criteria["PP-SWR-047"].first_fail_s == pytest.approx(0.05)


@pytest.mark.parametrize("right_offset, fails", [(-1.75, 0), (-5.25, 1)])
def test_outer_edge_does_not_qualify_for_road_edge_elk_exception(right_offset, fails):
    lost = (I.LineStatus.LOST, 0.0)
    measured = (I.LineStatus.MEASURED, 0.9)
    cycle = _cycle(0, active=A.ELK)
    requests = cycle.function_requests.message.requests
    elk = I.FunctionRequest(I.RequestState.REQUEST, I.Side.RIGHT, 0.5, I.ElkReason.ROAD_EDGE,
                            I.CancelReason.NONE)
    inputs = replace(cycle.function_requests, message=replace(cycle.function_requests.message,
                     requests=(*requests[:2], elk)))
    cycle = replace(cycle, function_requests=inputs, lane_boundaries=(lost,) * 4 + (measured,) * 2)
    layout = RoadLayout((None,) * 4, tuple(RoadEdgeSpec(d, I.RoadEdgeType.CURB) for d in (1.75, right_offset)))
    road = Road([Segment("straight", 100.0)], 3.5, layout)
    log = type("Log", (), {"road": road})()
    cal = {"conf_ego": 0.6, "conf_inferred": 0.8, "conf_edge": 0.7}
    c = _ids(metrics.boundary_fallback_criteria(log, [cycle], cal))["PP-SWR-047"]
    assert c.applicable and c.value == fails
