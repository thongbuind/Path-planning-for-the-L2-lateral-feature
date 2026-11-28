from math import degrees

import pytest

from eval import case, live, loader, openx
from sim.world.road import Road


@pytest.mark.parametrize("variant, angle", [("a", 50.1), ("b", 63.7), ("f", 90), ("g", 75)])
def test_s41_is_two_opposite_turns(variant, angle):
    scenario = loader.load("S41", variant)
    road = Road(list(scenario.segments), scenario.lane_width, scenario.road_layout)
    assert max(road.kappa) > 0 > min(road.kappa)
    assert degrees(max(road.theta)) == pytest.approx(angle, abs=0.1)
    assert road.theta[-1] == pytest.approx(0.0, abs=1e-9)
    assert scenario.start_s + scenario.speed_mps * scenario.duration_s > sum(
        segment.length for segment in scenario.segments[:-1]
    )


@pytest.mark.parametrize("variant, angle", [("a", 180), ("b", 150), ("c", 165), ("d", -180)])
def test_s43_has_one_turn_and_exact_exit_heading(tmp_path, variant, angle):
    source = loader.SCENARIO_DIR / "S43.xosc"
    concrete = openx.concrete(source, tmp_path / "S43.xosc", openx.anchors(source)[variant])
    openx.validate(concrete)
    openx.validate(concrete.with_suffix(".xodr"))
    scenario = openx.load_scenario(concrete)
    assert scenario == loader.load("S43", variant)
    road = Road(list(scenario.segments), scenario.lane_width, scenario.road_layout)
    sign = 1 if angle > 0 else -1
    assert min(sign * road.kappa) >= 0
    assert degrees(road.theta[-1]) == pytest.approx(angle, abs=1e-9)
    assert scenario.start_s + scenario.speed_mps * scenario.duration_s > sum(
        segment.length for segment in scenario.segments[:-1]
    )


def test_retired_s41_variants_resolve_for_reruns_but_not_in_workbench_catalog():
    visible = {(entry["sid"], entry["v"]) for entry in live.catalog()["scenarios"]}
    assert {variant for sid, variant in visible if sid == "S41"} == {"a", "b", "f", "g"}
    assert {variant for sid, variant in visible if sid == "S43"} == {"a", "b", "c", "d"}
    for variant in "cde":
        recipe = {"kind": "catalog", "sid": "S41", "v": variant}
        assert case.resolve(recipe).name == f"S41{variant}"
        assert "benchmark/scenarios/S41.retired.anchors.xosc" in case.inputs(recipe)
        assert f"benchmark/roads/S41{variant}.xodr" in case.inputs(recipe)
