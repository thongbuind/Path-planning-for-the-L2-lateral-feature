from dataclasses import replace

import pytest

from eval import loader, metrics, planner_choice, runner
from sim.world.traffic import TrafficSpec


@pytest.mark.parametrize("variant, profile", [("a", "VP-0"), ("b", "VP-2"), ("c", "VP-5")])
def test_clear_adjacent_lane_finishes_before_the_old_lane_runs_out(variant, profile):
    scenario = replace(loader.load("S42", variant), name="clear transition", profile=profile)
    log = runner.run(scenario, 1, planner_choice.resolve(None))
    evidence = metrics.lane_merge_evidence(log)
    assert evidence is not None
    assert evidence.min_road_clearance_m >= 0
    assert evidence.merge_completed_s is not None
    assert evidence.merge_completed_station_m < evidence.source_limit_m
    paired = [c for c in log.cycles if c.merge_plan is not None]
    assert paired
    for cycle in paired:
        assert cycle.trajectory.header.stamp_us == cycle.path_status.coordinated_stamp_us
        plan = cycle.longitudinal_plan.message
        assert plan.header.stamp_us == cycle.trajectory.header.stamp_us
        assert [p.v for p in plan.points] == [p.longitudinal_velocity_mps for p in cycle.trajectory.points]
    assert min(log.a_x) < 0
    assert evidence.max_lateral_jerk_mps3 <= 5.0
    first_prepare = next(c.t0_us for c in paired if c.merge_plan.phase == "PREPARING")
    first_merge = next(c.t0_us for c in paired if c.merge_plan.phase == "MERGING")
    assert first_merge - first_prepare >= 3_000_000
    assert max(abs(y) for t, (_, y, _) in zip(log.t_us, log.rear) if t < first_merge) < 0.05
    if variant == "a":
        assert evidence.merge_completed_station_m < 243


def test_blocked_target_stops_before_the_taper_consumes_the_lane():
    scenario = loader.load("S42", "a")
    traffic = tuple(TrafficSpec(i, station, -3.5, 0) for i, station in enumerate(range(106, 250, 12), 1))
    scenario = replace(scenario, name="blocked transition", traffic=traffic)
    log = runner.run(scenario, 1, planner_choice.resolve(None))
    evidence = metrics.lane_merge_evidence(log)
    assert evidence is not None
    assert evidence.min_road_clearance_m >= 0
    assert evidence.merge_completed_s is None
    assert evidence.stopped_before_limit


def test_original_fixed_speed_replay_fails_the_system_check():
    scenario = replace(loader.load("S42", "a"), acc="off", lane_merge_preview_m=0.0)
    log = runner.run(scenario, 1, planner_choice.resolve(None))
    evidence = metrics.lane_merge_evidence(log)
    assert evidence is not None
    assert evidence.min_road_clearance_m < 0 or evidence.unresolved_limit_s is not None


@pytest.mark.parametrize("variant", ["d", "e", "f"])
def test_catalog_traffic_variants_keep_the_real_vehicle_in_a_safe_corridor(variant):
    scenario = loader.load("S42", variant)
    log = runner.run(scenario, 1, planner_choice.resolve(None))
    result = metrics.evaluate(log)
    evidence = result.info["lane_merge"]
    assert evidence["first_edge_contact_s"] is None
    assert evidence["first_vehicle_contact_s"] is None
    assert evidence["unresolved_limit_s"] is None
    assert evidence["merge_completed_s"] is not None or evidence["stopped_before_limit"]
    assert result.system == []  # ADAS-LE-001 đến 005 nằm ở result.system, không ở result.issues


def test_missing_object_observations_do_not_authorize_a_lane_change():
    from sim.faults.channel import ChannelFault

    scenario = replace(loader.load("S42", "a"),
                       channel_faults=(ChannelFault("drop", "object_list", 0.0, 16.0),))
    log = runner.run(scenario, 1, planner_choice.resolve(None))
    evidence = metrics.lane_merge_evidence(log)
    assert evidence.stopped_before_limit
    assert evidence.merge_completed_s is None
    assert all(c.merge_plan is None or c.merge_plan.signal == 0 for c in log.cycles)


def test_mirrored_lane_ending_merges_to_the_left():
    scenario = loader.load("S42", "a")
    layout = scenario.road_layout
    geometry = layout.geometry
    sections = tuple(replace(section, offset_m=-section.offset_m,
                             lanes=tuple(replace(lane, id=-lane.id) for lane in section.lanes))
                     for section in geometry.sections)
    mirrored = replace(layout, geometry=replace(geometry, sections=sections, ego_id=-geometry.ego_id))
    scenario = replace(scenario, name="mirrored lane ending", road_layout=mirrored, speed_mps=18.0)
    log = runner.run(scenario, 2, planner_choice.resolve(None))
    evidence = metrics.lane_merge_evidence(log)
    assert evidence.min_road_clearance_m >= 0
    assert evidence.merge_completed_s is not None
    assert any(c.merge_plan and c.merge_plan.signal == 1 for c in log.cycles)


def test_adjacent_lane_for_oncoming_traffic_is_not_a_merge_target():
    scenario = loader.load("S42", "a")
    layout = scenario.road_layout
    geometry = layout.geometry
    sections = tuple(replace(section,
                             lanes=tuple(replace(lane, forward=False) if lane.id < 0 else lane
                                         for lane in section.lanes))
                     for section in geometry.sections)
    road = replace(layout, geometry=replace(geometry, sections=sections))
    log = runner.run(replace(scenario, road_layout=road), 1, planner_choice.resolve(None))
    evidence = metrics.lane_merge_evidence(log)
    assert evidence.stopped_before_limit
    assert evidence.merge_completed_s is None


def test_short_map_horizon_at_high_speed_preserves_a_safe_outcome():
    scenario = replace(loader.load("S42", "c"), lane_merge_preview_m=80.0)
    log = runner.run(scenario, 2, planner_choice.resolve(None))
    evidence = metrics.lane_merge_evidence(log)
    assert evidence.first_edge_contact_s is None
    assert evidence.unresolved_limit_s is None
    assert evidence.merge_completed_s is not None or evidence.stopped_before_limit
