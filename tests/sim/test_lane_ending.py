import pytest

from eval import live, loader, openx
from interfaces import LineStatus, LineType, Side
from sim.sensors.lane_camera import CameraPose, LaneCamera
from sim.world.road import Road


@pytest.mark.parametrize("variant, taper_length, speed", [
    ("a", 110, 20.0), ("b", 60, 20.0), ("c", 110, 25.0),
])
def test_ego_lane_tapers_to_zero_in_a_portable_scenario(tmp_path, variant, taper_length, speed):
    source = loader.SCENARIO_DIR / "S42.xosc"
    concrete = openx.concrete(source, tmp_path / "S42.xosc", openx.anchors(source)[variant])
    openx.validate(concrete)
    openx.validate(concrete.with_suffix(".xodr"))
    scenario = openx.load_scenario(concrete)
    assert scenario == loader.load("S42", variant)
    assert scenario.speed_mps == speed
    assert scenario.start_offset_m == 0.0
    geometry = scenario.road_layout.geometry
    entry = geometry.section_at(scenario.start_s)
    assert [lane.id for lane in entry.lanes if lane.driving] == [1, -1, -2, -3]
    assert entry.bounds(geometry.ego_id, scenario.start_s) == (-1.75, 1.75)
    midpoint = 210 + taper_length / 2
    assert geometry.bounds(midpoint) == pytest.approx((-1.75, 0.0))
    end = 210 + taper_length
    assert scenario.start_s + speed * scenario.duration_s > end
    assert entry.bounds(1, end) == pytest.approx((-1.75, -1.75))
    after = geometry.section_at(end)
    assert [lane.id for lane in after.lanes if lane.driving] == [-1, -2, -3]
    for lane in after.lanes:
        assert after.bounds(lane.id, end) == entry.bounds(lane.id, scenario.start_s)


def test_camera_reports_the_taper_and_changes_lane_only_when_ego_moves_inside():
    scenario = loader.load("S42", "a")
    road = Road(list(scenario.segments), scenario.lane_width, scenario.road_layout)
    camera = LaneCamera(road)

    approach = camera.capture(0, CameraPose(190.0, 0.0, 0.0, 190.0))
    assert approach.lane_width == 3.5
    assert approach.lines[1].status == LineStatus.MEASURED
    assert approach.lines[1].c2 < 0.0
    assert approach.lines[2].type == LineType.DASHED

    narrowing = camera.capture(50_000, CameraPose(265.0, -0.875, 0.0, 265.0))
    assert narrowing.lane_width == pytest.approx(1.75)
    assert narrowing.lane_change == Side.NONE

    outside = camera.capture(100_000, CameraPose(321.0, -0.875, 0.0, 321.0))
    assert outside.lane_width == 0.0
    assert outside.lines[1].status == LineStatus.LOST
    assert outside.lane_change == Side.NONE

    moved = camera.capture(150_000, CameraPose(322.0, -3.5, 0.0, 322.0))
    assert moved.lane_change == Side.RIGHT
    assert moved.lane_width == 3.5
    assert moved.lines[1].type == LineType.SOLID
    assert camera.capture(200_000, CameraPose(323.0, -3.5, 0.0, 323.0)).lane_change == Side.NONE


def test_live_road_shows_all_four_lanes_and_the_new_left_edge():
    scenario = loader.load("S42", "a")
    road = Road(list(scenario.segments), scenario.lane_width, scenario.road_layout)
    lines = live.road_lines(road)
    assert sorted({line["o"] for line in lines}) == [-12.25, -8.75, -5.25, -1.75, 1.75]
    separator, edge = [line for line in lines if line["o"] == -1.75]
    assert separator["t"] == "DASHED"
    assert separator["segs"][0][-2] < 320.0
    assert edge["t"] == "SOLID"
    assert edge["segs"][0][:2] == [320.0, -1.75]
