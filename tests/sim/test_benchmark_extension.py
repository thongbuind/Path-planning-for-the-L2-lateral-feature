"""Cơ chế thêm cho ca benchmark mở rộng: lỗi lane model mới, xe chuyển ngang nhiều nhịp, điểm va
chạm Euro NCAP và ca vòng hở.
"""

from dataclasses import replace

import numpy as np
import pytest

from eval import departure, generate
from eval.metrics import _Truth, _ncap_driveability
from interfaces import LineStatus, LineType, RoadEdgeType, Side
from sim.harness import RunLog
from sim.faults.lane import LaneFault, LaneFaultInjector
from sim.scenario import Scenario
from sim.sensors.lane_camera import CameraPose, LaneCamera
from sim.vehicle.profiles import PROFILES
from sim.world.road import Road, RoadEdgeSpec, RoadLayout, Segment, Marking
from sim.world.traffic import LateralMotion, Traffic, TrafficSpec


def _road(edges=False):
    layout = None
    if edges:
        marks = tuple(Marking(o, LineType.DASHED, True) for o in (5.25, 1.75, -1.75, -5.25))
        layout = RoadLayout(marks, (RoadEdgeSpec(5.5, RoadEdgeType.GRASS_GRAVEL),
                                    RoadEdgeSpec(-5.5, RoadEdgeType.GRASS_GRAVEL)))
    return Road([Segment("straight", 300.0)], 3.5, layout)


def _frame(t_us, road=None):
    return LaneCamera(road or _road()).capture(t_us, CameraPose(50.0, 0.0, 0.0, 50.0))


def _apply(faults, t_us, road=None, seed=1):
    return LaneFaultInjector(tuple(faults), np.random.default_rng(seed)).apply(_frame(t_us, road))


def test_periodic_fault_is_active_only_in_the_first_part_of_each_period():
    fault = LaneFault("lose_line", start_s=1.0, duration_s=1.0, lines=(2,), period_s=0.2, duty=0.5)
    active = [fault.active(t * 0.05) for t in range(20, 32)]
    assert active == [True, True, False, False] * 3
    assert not fault.active(0.95) and not fault.active(2.0)


@pytest.mark.parametrize("period, duty", [(-0.1, 0.5), (0.2, 0.0), (0.2, 1.5)])
def test_periodic_fault_rejects_bad_period(period, duty):
    with pytest.raises(ValueError):
        LaneFault("lose_line", period_s=period, duty=duty)


def test_adopt_outer_reports_the_outer_line_as_the_ego_line():
    clean = _frame(0)
    out = _apply([LaneFault("adopt_outer", lines=(2,))], 0)
    assert out.lines[2] == clean.lines[3]
    assert out.lines[3].status == LineStatus.LOST
    assert out.lane_width == pytest.approx(clean.lane_width + abs(clean.lines[3].c0 - clean.lines[2].c0))
    assert out.lines[1] == clean.lines[1]


def test_line_type_changes_only_type_and_crossability():
    clean = _frame(0)
    out = _apply([LaneFault("line_type", lines=(2,), value=float(LineType.SOLID))], 0)
    assert out.lines[2].type == LineType.SOLID and not out.lines[2].crossable
    assert out.lines[2].c0 == clean.lines[2].c0 and out.lane_width == clean.lane_width
    with pytest.raises(ValueError):
        LaneFault("line_type", value=9.0)


def test_noise_reaches_road_edges_only_when_edges_are_listed():
    road = _road(edges=True)
    clean = _frame(0, road)
    lines_only = _apply([LaneFault("noise", sigma_c0=0.1)], 0, road)
    assert lines_only.road_edges == clean.road_edges
    edges_only = _apply([LaneFault("noise", lines=(), edges=(1,), sigma_c0=0.1)], 0, road)
    assert edges_only.lines == clean.lines
    assert edges_only.road_edges[0] == clean.road_edges[0]
    assert edges_only.road_edges[1].c0 != clean.road_edges[1].c0
    assert edges_only.road_edges[1].variance[0] == pytest.approx(0.01)


def test_line_noise_sequence_is_unchanged_without_edges():
    """Ca F01 cũ phải giữ đúng chuỗi mẫu: bốn vạch nhân hai mỗi frame, không thêm mẫu nào."""
    fault = LaneFault("noise", sigma_c0=0.075, sigma_c1=0.005)
    injector = LaneFaultInjector((fault,), np.random.default_rng(5))
    rng = np.random.default_rng(5)
    for k in range(3):
        clean = _frame(k * 50_000)
        out = injector.apply(clean)
        draws = rng.standard_normal((4, 2))
        assert out.lines[1].c0 == clean.lines[1].c0 + 0.075 * float(draws[1, 0])


def test_vehicle_follows_consecutive_lateral_motions():
    spec = TrafficSpec(1, 100.0, 3.5, 20.0, lateral_motion=LateralMotion(1.0, 2.0, 2.0),
                       next_motions=(LateralMotion(4.0, 2.0, 3.5),))
    traffic = Traffic(Road([Segment("straight", 2000.0)], 3.5), (spec,))
    expected = {0.5: 3.5, 3.0: 2.0, 4.0: 2.0, 5.0: 2.75, 7.0: 3.5}
    for t, d in expected.items():
        assert traffic.at(t)[0].d == pytest.approx(d)


def test_overlapping_lateral_motions_are_rejected():
    with pytest.raises(ValueError):
        TrafficSpec(1, 100.0, 3.5, 20.0, lateral_motion=LateralMotion(1.0, 2.0, 2.0),
                    next_motions=(LateralMotion(2.0, 1.0, 3.5),))


def _departure(**kwargs):
    base = Scenario(name="x", segments=(Segment("straight", 900.0),), lane_width=3.5, speed_mps=20.0,
                    duration_s=12.0, start_s=100.0,
                    traffic=(TrafficSpec(1, 300.0, 3.25, 20.0, 2.0, 0.65, -1, kind="MOTORCYCLE"),),
                    road_layout=RoadLayout(tuple(Marking(o, LineType.DASHED, True)
                                                 for o in (5.25, 1.75, -1.75, -5.25))))
    return departure.configure(base, side="left", v_lat_mps=0.4, radius_m=1200.0, gap_m=0.8,
                               boundary="marking", target="oncoming", steer_start_s=2.0, torque_nm=1.0,
                               wind_n=0.0, bank_grade=0.0, indicated=False, passive_hands_on=True,
                               late_request=False, **kwargs)


def test_default_target_sync_is_unchanged():
    assert _departure().traffic == _departure(target_offset_m=1.5, impact_pct=None, impact_ref="edge").traffic


def test_higher_oncoming_impact_percentage_meets_with_less_lateral_travel():
    """Với xe máy cách vạch 1,0 m, 110 % gặp sớm hơn 100 % đúng 10 % bề rộng xe mình."""
    low = _departure(target_offset_m=1.0, impact_pct=100.0, impact_ref="centre").traffic[0]
    high = _departure(target_offset_m=1.0, impact_pct=110.0, impact_ref="centre").traffic[0]
    assert low.d == high.d == pytest.approx(1.75 - 0.0 + 1.0, abs=0.1)
    width = PROFILES["VP-0"].width_with_mirrors
    # Xe ngược chiều: gặp sớm hơn dt thì phải xuất phát gần hơn tốc độ đóng lại nhân dt.
    dt = 0.1 * width / 0.4
    assert low.s0 - high.s0 == pytest.approx(dt * (20.0 + 20.0 * np.cos(np.arcsin(0.02))), rel=0.01)


def test_open_loop_copies_selected_anchors_and_faults_once():
    cases = [
        {"id": "S1-a-VP-0-x", "family": "S1", "anchor": "a", "host": None, "methods": ["anchor"],
         "parameters": {"profile": "VP-0"}, "file": "cases/S1-a-VP-0-x.xosc"},
        {"id": "S1-a-VP-1-x", "family": "S1", "anchor": "a", "host": None, "methods": ["anchor"],
         "parameters": {"profile": "VP-1"}, "file": "cases/S1-a-VP-1-x.xosc"},
        {"id": "F02-a-S1a-VP-0-x", "family": "F02", "anchor": "a", "host": "S1a", "methods": ["anchor"],
         "parameters": {"profile": "VP-0"}, "file": "cases/F02-a-S1a-VP-0-x.xosc"},
        {"id": "F02-a-S1a-VP-1-x", "family": "F02", "anchor": "a", "host": "S1a", "methods": ["anchor"],
         "parameters": {"profile": "VP-1"}, "file": "cases/F02-a-S1a-VP-1-x.xosc"},
    ]
    runs = [{"case": c["id"], "seed": 1} for c in cases]
    suite = {"open_loop": {"anchors": [["S1", "a"]], "faulted": {"faults": ["F02"], "hosts": ["S1a"]}}}
    generate._open_loop_cases(suite, cases, runs)
    added = [c for c in cases if c.get("loop") == "open"]
    assert [c["id"] for c in added] == ["S1-a-VP-0-x-open", "F02-a-S1a-VP-0-x-open"]
    assert [r["case"] for r in runs[4:]] == [c["id"] for c in added]
    with pytest.raises(ValueError):
        generate._open_loop_cases({"open_loop": {"anchors": [["S9", "z"]]}}, cases, runs)


def test_ncap_driveability_reports_wheel_rate_and_correction_distance():
    segments = (Segment("straight", 300),)
    scenario = Scenario("S31a", segments, 3.5, 20.0, start_offset_m=0.0,
                        notes={"departure_v_lat_mps": 0.4, "departure_boundary": "marking"})
    road = Road(list(segments), 3.5)
    log = RunLog(scenario, 1, road, 1.9, 2.9, .61, 6.0, 15.0, 0)
    for t in range(0, 6_000_001, 10_000):
        seconds = t * 1e-6
        # Xe sát vạch trái nhất lúc 1 s rồi về tâm; vô lăng quay đều 0,5 rad trong 1 s.
        y = 0.6 - 0.6 * abs(seconds - 1.0) if seconds < 2.0 else 0.0
        log.t_us.append(t)
        log.rear.append((10 + 20 * seconds, y, 0.0))
        log.front.append((12.9 + 20 * seconds, y, 0.0))
        log.wheel_angle.append(min(seconds, 1.0) * 0.5 / 15.0)
    out = _ncap_driveability(_Truth(log), 0, 2_000_000, Side.LEFT)
    assert out["wheel_angle_change_deg"] == pytest.approx(np.degrees(0.5), rel=1e-6)
    assert out["wheel_rate_max_dps"] == pytest.approx(np.degrees(0.5), rel=1e-6)
    assert out["wheel_rate_limit_dps"] == 30.0 and out["wheel_rate_applies"]
    boundary = road.layout.markings[1].offset_m
    assert out["correction_distance_m"] == pytest.approx(boundary)
    assert out["correction_limit_m"] == pytest.approx(boundary)
