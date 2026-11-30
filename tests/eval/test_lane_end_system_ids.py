"""Tiêu chí hết làn ADAS-LE kiểm hệ thống (stand-in nhập làn), tách khỏi kết luận của planner."""

import json

import pytest

from eval import conclusion, metrics
from eval.lane_merge import LaneMergeEvidence


def _evidence(**kw):
    base = dict(source_limit_m=250.0, min_road_clearance_m=0.5, first_edge_contact_s=None,
                first_vehicle_contact_s=None, unresolved_limit_s=None, merge_completed_s=6.0,
                merge_completed_station_m=200.0, stopped_before_limit=False,
                max_lateral_accel_mps2=1.0, max_lateral_jerk_mps3=1.0)
    return LaneMergeEvidence(**{**base, **kw})


def _score(evidence, notes=None):
    result = metrics.Result("S42a", 1, [], [])
    metrics._score_lane_merge(result, evidence, {"merge_expected": "merge", **(notes or {})})
    return result


def test_clean_merge_has_no_system_failure():
    result = _score(_evidence())
    assert result.system == [] and result.passed is True


@pytest.mark.parametrize("kw, notes, rid", [
    (dict(max_lateral_accel_mps2=3.6), None, "ADAS-LE-001"),
    (dict(max_lateral_jerk_mps3=5.5), None, "ADAS-LE-002"),
    (dict(first_edge_contact_s=4.0), None, "ADAS-LE-003"),
    (dict(first_vehicle_contact_s=4.0), None, "ADAS-LE-004"),
    (dict(unresolved_limit_s=7.0), None, "ADAS-LE-005"),
    (dict(merge_completed_s=None, merge_completed_station_m=None), None, "ADAS-LE-005"),
    (dict(merge_completed_station_m=250.0), {"merge_complete_by_station_m": 243.0}, "ADAS-LE-005"),
])
def test_each_system_check_gets_its_id(kw, notes, rid):
    result = _score(_evidence(**kw), notes)
    assert rid in {i["requirement"] for i in result.system}
    assert not any(i["requirement"] is None for i in result.system)


def test_system_failure_is_visible_but_does_not_change_the_planner_verdict():
    result = _score(_evidence(first_edge_contact_s=4.0))
    assert result.system and result.info["system_failures"]
    assert result.passed is True
    assert result.issues == [] and result.case_failures == []
    run = {"case": "S42a", "profile": "VP-0", "seed": 1, "result": json.loads(json.dumps(result.to_dict())),
           "scope": ["PP-SWR-051"], "mcap": "x.mcap"}
    c = conclusion.conclude([run])
    assert c["verdict"] == conclusion.NO_BLOCKER and c["counts"] == {"BLOCKER": 0, "MAJOR": 0, "MINOR": 0}
    assert c["failures"] == []
    assert [f["requirement"] for f in c["system_failures"]] == ["ADAS-LE-003"] and c["system_failed_runs"] == 1
    text = "\n".join(conclusion.markdown(c))
    assert "ADAS-LE-003" in text and "không tính vào kết luận của planner" in text


def test_planner_failure_still_fails_next_to_a_system_failure():
    result = _score(_evidence(first_edge_contact_s=4.0))
    result.criteria.append(metrics.Criterion("PP-SWR-051", "DLC", -0.2, ">= 0", False))
    assert result.passed is False
    run = {"case": "S42a", "profile": "VP-0", "seed": 1, "result": result.to_dict(),
           "scope": ["PP-SWR-051"], "mcap": None}
    c = conclusion.conclude([run])
    assert c["verdict"] == conclusion.BLOCKED and c["counts"]["BLOCKER"] == 1
    assert [f["requirement"] for f in c["failures"]] == ["PP-SWR-051"]
    assert len(c["system_failures"]) == 1



def test_evidence_needs_merge_expected_not_geometry_or_stand_in():
    from types import SimpleNamespace
    from eval.lane_merge import lane_merge_evidence
    plain = SimpleNamespace(scenario=SimpleNamespace(notes={}, loop="closed"))
    assert lane_merge_evidence(plain) is None  # S19 f: làn hẹp dần nhưng không khai báo hết làn


@pytest.mark.parametrize("variant", ["a", "b", "c", "d", "e", "f"])
def test_every_s42_variant_declares_merge_expected(variant):
    from eval import loader
    scenario = loader.load("S42", variant)
    assert scenario.notes.get("merge_expected")
    from dataclasses import replace
    assert replace(scenario, lane_merge_preview_m=0.0).notes.get("merge_expected")
