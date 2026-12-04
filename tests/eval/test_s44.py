"""S44: file đường và kịch bản khớp bộ sinh `eval.s44`; mọi biến thể nạp được với nhãn và mã đúng."""

from dataclasses import replace

import pytest

from eval import generate, labels, live, loader, metrics, openx, s44
from sim.harness import RunLog
from sim.world.road import Road


def test_files_match_the_generator():
    stale = [p.name for p, text in s44.files().items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
    assert not stale, f"chạy python3 -m eval.s44: {stale}"


def test_every_variant_loads_with_its_id_and_label():
    assert "l" not in s44.variants()  # Mã l để trống, không dùng lại.
    anchors = openx.anchors(s44.SCENARIOS / "S44.xosc")
    retired = openx.parameter_sets(s44.SCENARIOS / "S44.xosc", ".retired.anchors.xosc")
    assert set(anchors) == set(s44.ACTIVE) == set("bfgtuvwx")
    assert set(retired) == set(s44.variants()) - set(s44.ACTIVE)
    for letter in (*anchors, *retired):
        sc = loader.load("S44", letter)
        assert sc.name == f"S44{letter}" and sc.junction is not None
        assert labels.of(sc)["expected"] == "drive"


def test_mentor_shape_variants_differ_from_v_in_one_factor():
    v = loader.load("S44", "v")
    changes = {"t": {"sweep": "straight"}, "u": {"sweep_after": "keep"}, "x": {"sweep_flicker_s": 0.5}}
    for letter, change in changes.items():
        sc = loader.load("S44", letter)
        assert sc.junction_camera == replace(v.junction_camera, **change)
        assert replace(sc, name=v.name, notes=v.notes, junction=v.junction, junction_camera=v.junction_camera) == v
    w = loader.load("S44", "w")
    assert w.junction_camera == replace(v.junction_camera, sweep="right")
    assert (w.speed_mps, w.start_s, w.camera_view_m) == (v.speed_mps, v.start_s, v.camera_view_m)


def test_speed_range_uses_the_configuration_of_v():
    sc = openx.load_scenario(s44.SCENARIOS / "S44.xosc")
    assert sc.name == "S44v" and sc.junction_camera == loader.load("S44", "v").junction_camera


def test_s44_runs_with_the_noise_seeds_and_without_retired_variants():
    for name, seeds in (("smoke", {1}), ("regression", {1, 2}), ("full", set(range(1, 11)))):
        plan = generate.plan(name)
        cases = {c["id"]: c for c in plan["cases"] if c["family"] == "S44"}
        assert {c["anchor"] for c in cases.values()} - {None} == set(s44.ACTIVE)
        for case_id, case in cases.items():
            expected = seeds if case["anchor"] else {1, 2}
            assert {r["seed"] for r in plan["runs"] if r["case"] == case_id} == expected


def test_retired_variants_are_hidden_from_the_workbench_catalog():
    assert {e["v"] for e in live.catalog()["scenarios"] if e["sid"] == "S44"} == set(s44.ACTIVE)


def test_junction_clearance_uses_ego_route_when_camera_switches_lane():
    scenario = loader.load("S44", "s")
    road = Road(list(scenario.segments), scenario.lane_width, scenario.road_layout)
    station = scenario.junction.stations["box_start"]
    pose = road.pose_at(station, 0.14)
    log = RunLog(scenario, 1, road, 1.9, 2.9, 0.5, 1.0, 15.0, 0,
                 t_us=[1_000_000], rear=[pose], lane_index_changes=[(1_000_000, 1)])
    projected = metrics.lane_relative(log).road.project(*pose[:2])
    assert projected.d == pytest.approx(0.14)
