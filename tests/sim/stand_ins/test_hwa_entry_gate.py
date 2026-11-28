from interfaces import CancelReason, EgoMotionResponse, ElkReason, FunctionRequest, RequestState, Side
from sim.sensors.lane_camera import CameraPose, LaneCamera
from sim.stand_ins.adas_observation import VehicleMotion
from sim.stand_ins.hwa_entry_gate import HwaEntryGate
from sim.vehicle.profiles import PROFILES
from sim.world.road import Road, Segment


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
