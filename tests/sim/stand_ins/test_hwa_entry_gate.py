from dataclasses import replace

from interfaces import CancelReason, EgoMotionResponse, ElkReason, FunctionRequest, LaneWidthSource
from interfaces import LineStatus, RequestState, RoadEdgeType, Side
from sim.sensors.lane_camera import CameraPose, LaneCamera
from sim.stand_ins.adas_observation import VehicleMotion
from sim.stand_ins.hwa_entry_gate import HwaEntryGate
from sim.vehicle.profiles import PROFILES
from sim.world.road import Road, RoadEdgeSpec, RoadLayout, Segment


def _edge_only_lane(offset=0.0, edge_y=(1.75, -1.75)):
    layout = RoadLayout((None,) * 4, tuple(RoadEdgeSpec(y, RoadEdgeType.GRASS_GRAVEL) for y in edge_y))
    camera = LaneCamera(Road([Segment("straight", 200.0)], 3.5, layout))
    return camera.capture(0, CameraPose(50.0, offset, 0.0, 50.0))


def _gate():
    return HwaEntryGate(PROFILES["VP-0"].vehicle_config())


def test_edge_pair_accepted_and_off_centre_refused():
    gate = _gate()
    request = FunctionRequest(RequestState.REQUEST, Side.NONE, float("inf"), ElkReason.NONE, CancelReason.NONE)
    centered = _edge_only_lane()

    assert gate.entry_ok(centered) is True
    assert gate.entry_ok(_edge_only_lane(offset=0.6)) is False
    assert gate.apply(request, 0, centered).state == RequestState.REQUEST


def test_edge_pair_at_the_odd_limits_is_accepted():
    gate = _gate()
    for width in (2.5, 5.5):
        lane = replace(_edge_only_lane(edge_y=(width / 2, -width / 2)), lane_width=width)
        assert gate.entry_ok(lane) is True


def test_edge_pair_heading_too_large_is_refused():
    gate = _gate()
    lane = _edge_only_lane()
    left, right = lane.road_edges
    tilted = replace(lane, road_edges=(replace(left, c1=0.06), replace(right, c1=0.06)))

    assert gate.entry_ok(tilted) is False


def test_edge_pair_undetermined_when_corridor_is_not_safe():
    gate = _gate()
    lane = _edge_only_lane()
    left, right = lane.road_edges

    # một mép mất
    assert gate.entry_ok(replace(lane, road_edges=(left, replace(right, status=LineStatus.LOST)))) is None
    # mép thiếu tin
    assert gate.entry_ok(replace(lane, road_edges=(left, replace(right, confidence=0.5)))) is None
    # hai làn giữa hai mép (bề rộng làn đo được 2,6 m, hai mép cách 5,2 m)
    two_lanes = _edge_only_lane(edge_y=(2.6, -2.6))
    assert gate.entry_ok(replace(two_lanes, lane_width=2.6)) is None
    # bề rộng chỉ nhớ được
    assert gate.entry_ok(replace(lane, lane_width_source=LaneWidthSource.REMEMBERED)) is None
    # không có tầm nhìn chung tại trục trước
    assert gate.entry_ok(replace(lane, road_edges=(left, replace(right, view_range_start=10.0)))) is None
    assert gate.entry_ok(replace(lane, road_edges=(replace(left, view_range_end=1.0), right))) is None
    # cặp mép của làn bên cạnh: xe không nằm giữa hai mép
    assert gate.entry_ok(replace(lane, road_edges=(replace(left, c0=5.25), replace(right, c0=1.75)))) is None
    # hai mép không song song
    assert gate.entry_ok(replace(lane, road_edges=(left, replace(right, c1=0.02)))) is None
    # mép nhiễu
    noisy = replace(right, variance=(0.09, 4e-6, 0.0, 0.0))
    assert gate.entry_ok(replace(lane, road_edges=(replace(left, variance=(0.09, 4e-6, 0.0, 0.0)), noisy))) is None


def test_edge_pair_refused_when_a_trusted_adjacent_line_is_present():
    gate = _gate()
    lane = _edge_only_lane()
    adjacent = replace(lane.lines[0], c0=3.5, view_range_end=60.0, confidence=0.9, status=LineStatus.MEASURED,
                       variance=(0.0009, 4e-6, 0.0, 0.0))
    with_line = replace(lane, lines=(adjacent, *lane.lines[1:]))
    weak = replace(adjacent, confidence=0.5)

    assert gate.entry_ok(with_line) is None
    assert gate.entry_ok(replace(lane, lines=(weak, *lane.lines[1:]))) is True


def test_edge_pair_wait_then_refuse():
    gate = _gate()
    request = FunctionRequest(RequestState.REQUEST, Side.NONE, float("inf"), ElkReason.NONE, CancelReason.NONE)
    lane = replace(_edge_only_lane(), lane_width_source=LaneWidthSource.REMEMBERED)

    assert gate.apply(request, 0, lane).state == RequestState.STANDBY
    assert gate.apply(request, 400_000, lane).state == RequestState.STANDBY
    assert gate.state == "pending"
    assert gate.apply(request, 600_000, lane).state == RequestState.STANDBY
    assert gate.state == "refused"


def test_two_line_entry_is_unchanged_and_ignores_edge_rule():
    gate = _gate()
    camera = LaneCamera(Road([Segment("straight", 200.0)], 3.5))
    centered = camera.capture(0, CameraPose(50.0, 0.0, 0.0, 50.0))
    astride = camera.capture(50_000, CameraPose(50.0, 1.1, 0.0, 50.0))
    one_lost = replace(centered, lines=(centered.lines[0], replace(centered.lines[1], status=LineStatus.LOST),
                                        *centered.lines[2:]))

    assert gate.entry_ok(centered) is True
    assert gate.entry_ok(astride) is False
    assert gate.entry_ok(one_lost) is None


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
