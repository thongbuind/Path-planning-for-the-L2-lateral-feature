"""S44: file đường và kịch bản khớp bộ sinh `eval.s44`; mọi biến thể nạp được với nhãn và mã đúng."""

import pytest

from eval import labels, loader, metrics, openx, s44
from sim.harness import RunLog
from sim.world.road import Road


def test_files_match_the_generator():
    stale = [p.name for p, text in s44.files().items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
    assert not stale, f"chạy python3 -m eval.s44: {stale}"


def test_every_variant_loads_with_its_id_and_label():
    assert "l" not in s44.variants()  # Mã l để trống, không dùng lại.
    anchors = openx.anchors(s44.SCENARIOS / "S44.xosc")
    assert set(anchors) == set(s44.variants())
    for letter in anchors:
        sc = loader.load("S44", letter)
        assert sc.name == f"S44{letter}" and sc.junction is not None
        assert labels.of(sc)["expected"] == "drive"


def test_junction_clearance_uses_ego_route_when_camera_switches_lane():
    scenario = loader.load("S44", "s")
    road = Road(list(scenario.segments), scenario.lane_width, scenario.road_layout)
    station = scenario.junction.stations["box_start"]
    pose = road.pose_at(station, 0.14)
    log = RunLog(scenario, 1, road, 1.9, 2.9, 0.5, 1.0, 15.0, 0,
                 t_us=[1_000_000], rear=[pose], lane_index_changes=[(1_000_000, 1)])
    projected = metrics.lane_relative(log).road.project(*pose[:2])
    assert projected.d == pytest.approx(0.14)
