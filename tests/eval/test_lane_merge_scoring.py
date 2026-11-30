"""Chu kỳ nhập làn: chấm output planner ghi song song, không chấm stand-in (PP-PR-101)."""

from dataclasses import replace

import interfaces as I
from eval import metrics
from sim.harness import PlannerCycle
from sim.stand_ins.arbitrator import ActiveFunction as A, SystemStatus

OK = {k: True for k in ("lane_model", "object_list", "imu", "steering", "speed", "vehicle_state", "function_requests")}
F = I.InterventionPhase
REQ, STANDBY = I.RequestState.REQUEST, I.RequestState.STANDBY


def _traj(k):
    points = tuple(I.TrajectoryPoint(0.1 * i, I.Pose2D(0.0, 0.0, 0.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
                   for i in range(I.TRAJECTORY_POINTS))
    return I.Trajectory(I.Header(k, 0, True, I.FrameId.BASE_LINK), points, 0.0, I.PlannerId.LCC)


def _cycle(k, active, lcc_drives=True, lka=STANDBY):
    """Chu kỳ LCC ở REQUEST; `active` là chức năng stand-in trả ra, LCC planner song song lái hay không."""
    status = SystemStatus(I.BasicHeader(k, 0, True), True, active, F.NONE, F.NONE, False, False)
    reqs = tuple(I.FunctionRequest(s, I.Side.NONE, 0.0, I.ElkReason.NONE, I.CancelReason.NONE)
                 for s in (REQ, lka, STANDBY))
    fr = I.Received(I.FunctionRequests(I.BasicHeader(k, 0, True), reqs, False), k)
    lcc = I.LccStatus(I.BasicHeader(k, 0, True), lcc_drives, I.LccMode.LANE if lcc_drives else I.LccMode.NONE,
                      0.0, False, False)
    return PlannerCycle(k * 25_000, _traj(k), status, None, 0, None, fr, None, dict(OK),
                        lcc_trajectory=_traj(k), lcc_status=lcc)


def _score(cycles):
    return metrics.over_refusal(cycles, "drive")


def test_merge_standin_with_lcc_driving_is_not_over_refusal():
    cycles = [_cycle(k, A.LCC) for k in range(40)] + [_cycle(k, A.LANE_MERGE) for k in range(40, 120)]
    c = _score(cycles)
    assert c.applicable and c.passed and c.value == 0


def test_merge_with_lcc_planner_refusing_still_fails():
    cycles = ([_cycle(k, A.LCC) for k in range(40)]
              + [_cycle(k, A.LANE_MERGE, lcc_drives=False) for k in range(40, 120)])
    c = _score(cycles)
    assert not c.passed and c.value > 0


def test_merge_standin_does_not_hide_missing_lka():
    """LKA đã bắt đầu lái rồi tới hết bài ở REQUEST mà stand-in nhập làn chiếm path: planner vẫn sai."""
    lka = [replace(_cycle(k, A.LKA, lka=REQ), path_status=replace(_cycle(k, A.LKA).path_status, lka_phase=F.ACTIVE))
           for k in range(40)]
    merge = [_cycle(k, A.LANE_MERGE, lka=REQ) for k in range(40, 120)]
    c = _score(lka + merge)
    assert not c.passed and c.value > 0


def test_hwa_available_share_counts_parallel_lcc_in_merge():
    cycles = [_cycle(k, A.LANE_MERGE) for k in range(20)]
    judged = [c for c in cycles if metrics._hwa(metrics._planner_continuity_cycle(c))]
    assert len(judged) == len(cycles) and not any(metrics._hwa(c) for c in cycles)


def _log(n):
    from types import SimpleNamespace
    t = [k * 25_000 for k in range(n)]
    pose = [(0.0, 0.0, 0.0)] * n
    return SimpleNamespace(t_us=t, speed=[10.0] * n, lane_index_changes=[], rear=pose, front=pose)


def _by_id(criteria, rid):
    return next(c for c in criteria if c.id == rid)


def test_pp_swr_054_counts_parallel_lcc_in_merge():
    cycles = [_cycle(k, A.LANE_MERGE) for k in range(40)]
    ok = _by_id(metrics.switch_criteria(_log(40), cycles, {}), "PP-SWR-054")
    assert ok.applicable and ok.passed
    refusing = [_cycle(k, A.LANE_MERGE, lcc_drives=False) for k in range(40)]
    bad = _by_id(metrics.switch_criteria(_log(40), refusing, {}), "PP-SWR-054")
    assert not bad.passed and bad.value == 40


def test_pp_swr_155_judges_lcc_not_the_merge_stand_in():
    """LongitudinalPlan mất: path LCC phải còn hợp lệ. Stand-in nhập làn còn hợp lệ không che lỗi của LCC."""
    def lost(k, lcc_drives):
        c = _cycle(k, A.LANE_MERGE, lcc_drives=lcc_drives)
        return replace(c, inputs_ok={**OK, "longitudinal_plan": k >= 1 and False})
    base = [_cycle(k, A.LCC) for k in range(1)]
    base = [replace(c, inputs_ok={**OK, "longitudinal_plan": True}) for c in base]
    good = metrics.longitudinal_criteria(_log(10), base + [lost(k, True) for k in range(1, 10)])
    bad = metrics.longitudinal_criteria(_log(10), base + [lost(k, False) for k in range(1, 10)])
    g, b = (_by_id(x, "PP-SWR-155") for x in (good, bad))
    assert b.value > g.value
