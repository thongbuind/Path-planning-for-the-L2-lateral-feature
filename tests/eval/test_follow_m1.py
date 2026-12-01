"""M1 của FOLLOW chấm theo path LCC planner phát, không theo độ lệch của xe trước (PP-SWR-171, 172)."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

import interfaces as I
from eval import metrics
from sim.harness import PlannerCycle

LIMIT = 0.32


def _cycle(valid=True, header_valid=True):
    points = tuple(I.TrajectoryPoint(0.1 * i, I.Pose2D(0.0, 0.0, 0.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
                   for i in range(I.TRAJECTORY_POINTS))
    traj = I.Trajectory(I.Header(0, 0, header_valid, I.FrameId.BASE_LINK), points, 0.0, I.PlannerId.LCC)
    lcc = I.LccStatus(I.BasicHeader(0, 0, True), valid, I.LccMode.FOLLOW, 0.0, False, False)
    return PlannerCycle(0, traj, None, None, 0, lcc_trajectory=traj, lcc_status=lcc)


def _truth(monkeypatch, offset):
    d = np.full(I.TRAJECTORY_POINTS, offset)
    monkeypatch.setattr(metrics, "_path_truth", lambda *a, **k: (SimpleNamespace(d=d), 0.0))
    return SimpleNamespace(log=SimpleNamespace(road=None))


def test_good_path_passes_even_when_the_lead_is_offset(monkeypatch):
    # Xe trước lệch 0,5 m nhưng path phát chỉ lệch 0,10 m: M1 thoả, vào FOLLOW không bị tính là sai.
    assert metrics._follow_entry_path_ok(_cycle(), _truth(monkeypatch, 0.10), LIMIT)


def test_path_over_the_limit_fails(monkeypatch):
    assert not metrics._follow_entry_path_ok(_cycle(), _truth(monkeypatch, 0.40), LIMIT)


def test_limit_is_strict(monkeypatch):
    assert not metrics._follow_entry_path_ok(_cycle(), _truth(monkeypatch, LIMIT), LIMIT)


@pytest.mark.parametrize("cycle", [_cycle(valid=False), _cycle(header_valid=False)])
def test_invalid_path_is_never_a_pass(monkeypatch, cycle):
    assert not metrics._follow_entry_path_ok(cycle, _truth(monkeypatch, 0.0), LIMIT)


def test_missing_path_is_never_a_pass(monkeypatch):
    assert not metrics._follow_entry_path_ok(replace(_cycle(), lcc_trajectory=None), _truth(monkeypatch, 0.0), LIMIT)


@pytest.mark.parametrize(("mode", "expected"), [
    (I.LccMode.LANE, False),
    (I.LccMode.INFERRED, False),
    (I.LccMode.COAST, False),
    (I.LccMode.FOLLOW, True),
])
def test_mode_scoring_allows_rejecting_an_ego_marking(mode, expected):
    cycle = _cycle()
    measured = (I.LineStatus.MEASURED, 0.9)
    lost = (I.LineStatus.LOST, 0.0)
    cycle = replace(cycle, inputs_ok={"lane_model": True},
                    lane_boundaries=(measured, measured, lost, lost, lost, lost),
                    lcc_status=replace(cycle.lcc_status, lcc_mode=mode))
    assert metrics._lcc_source_conflicts(cycle, {"conf_ego": 0.6, "conf_inferred": 0.8}) is expected


def test_mode_scoring_requires_an_outer_measurement_for_inferred():
    cycle = _cycle()
    measured = (I.LineStatus.MEASURED, 0.9)
    lost = (I.LineStatus.LOST, 0.0)
    cycle = replace(cycle, inputs_ok={"lane_model": True},
                    lane_boundaries=(lost, measured, lost, lost, lost, lost),
                    lcc_status=replace(cycle.lcc_status, lcc_mode=I.LccMode.INFERRED))
    assert metrics._lcc_source_conflicts(cycle, {"conf_ego": 0.6, "conf_inferred": 0.8})
