from dataclasses import replace

from interfaces import CancelReason, EgoMotionResponse, ElkReason, FunctionRequest, LaneWidthSource
from interfaces import LineStatus, RequestState, RoadEdgeType, Side
from sim.sensors.lane_camera import CameraPose, LaneCamera
from sim.stand_ins.adas_observation import VehicleMotion
from sim.stand_ins.hwa_entry_gate import HwaEntryGate
from sim.vehicle.profiles import PROFILES
from sim.world.road import Road, RoadEdgeSpec, RoadLayout, Segment


def test_hwa_entry_uses_edges_only_when_they_bound_one_observed_lane():
    gate = HwaEntryGate(PROFILES["VP-0"].vehicle_config())
    layout = RoadLayout((None,) * 4, tuple(RoadEdgeSpec(y, RoadEdgeType.GRASS_GRAVEL) for y in (1.75, -1.75)))
    camera = LaneCamera(Road([Segment("straight", 200.0)], 3.5, layout))
    centered = camera.capture(0, CameraPose(50.0, 0.0, 0.0, 50.0))
    offset = camera.capture(50_000, CameraPose(50.0, 0.6, 0.0, 50.0))
    request = FunctionRequest(RequestState.REQUEST, Side.NONE, float("inf"), ElkReason.NONE, CancelReason.NONE)
    left, right = centered.road_edges

    assert gate.entry_ok(centered) is True
    assert gate.entry_ok(replace(centered, road_edges=(left, replace(right, view_range_start=0.1)))) is True
    assert gate.entry_ok(offset) is False
    assert gate.entry_ok(replace(centered, road_edges=(left, replace(right, status=LineStatus.LOST)))) is None
    assert gate.entry_ok(replace(centered, road_edges=(left, replace(right, c0=-3.25)))) is None
    assert gate.entry_ok(replace(centered, road_edges=(left, replace(right, view_range_start=10.0)))) is None
    assert gate.entry_ok(replace(centered, lane_width_source=LaneWidthSource.REMEMBERED)) is None
    assert gate.apply(request, 0, centered).state == RequestState.REQUEST


def test_narrow_lane_suspends_hwa_until_entry_conditions_return():
    gate = HwaEntryGate(PROFILES["VP-0"].vehicle_config())
    camera = LaneCamera(Road([Segment("straight", 200.0)], 3.5))
    centered = camera.capture(0, CameraPose(50.0, 0.0, 0.0, 50.0))
    astride = camera.capture(50_000, CameraPose(50.0, 1.1, 0.0, 50.0))
    request = FunctionRequest(RequestState.REQUEST, Side.NONE, float("inf"), ElkReason.NONE, CancelReason.NONE)
    frame = EgoMotionResponse(True, 0.0, 0.0, 0.0)
    drifting = VehicleMotion(25.0, 1.5, 0.0, 0.0, 0.0)
    steady = VehicleMotion(25.0, 0.0, 0.0, 0.0, 0.0)

    assert gate.apply(request, 0, centered).state == RequestState.REQUEST
    assert gate.apply(request, 25_000, centered, lane_too_narrow=True).state == RequestState.UNAVAILABLE
    assert gate.apply(request, 50_000, None).state == RequestState.UNAVAILABLE
    assert gate.apply(request, 75_000, astride, frame=frame, motion=steady).state == RequestState.UNAVAILABLE
    assert gate.apply(request, 100_000, centered, frame=frame, motion=drifting).state == RequestState.UNAVAILABLE
    assert gate.apply(request, 125_000, centered, frame=frame, motion=steady).state == RequestState.REQUEST


def test_narrow_lane_refuses_initial_request_until_driver_retries():
    gate = HwaEntryGate(PROFILES["VP-0"].vehicle_config())
    camera = LaneCamera(Road([Segment("straight", 200.0)], 3.5))
    lane = camera.capture(0, CameraPose(50.0, 0.0, 0.0, 50.0))
    request = FunctionRequest(RequestState.REQUEST, Side.NONE, float("inf"), ElkReason.NONE, CancelReason.NONE)
    standby = FunctionRequest(RequestState.STANDBY, Side.NONE, float("inf"), ElkReason.NONE, CancelReason.NONE)

    assert gate.apply(request, 0, lane, lane_too_narrow=True).state == RequestState.UNAVAILABLE
    assert gate.apply(request, 25_000, lane).state == RequestState.STANDBY
    assert gate.apply(standby, 50_000, lane).state == RequestState.STANDBY
    assert gate.apply(request, 75_000, lane).state == RequestState.REQUEST
