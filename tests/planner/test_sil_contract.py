import pytest

import interfaces as I
from adapters.sil.sil_planner import LCC, LKAELK, PlannerLibraries, SilPlanner, load_library

_PLANNERS = [
    pytest.param(PlannerLibraries.quintic(), id="quintic"),
    pytest.param(PlannerLibraries.qp(), id="qp"),
]
_BUILT = [p for p in (PlannerLibraries.quintic(), PlannerLibraries.qp()) if p.is_built()]
pytestmark = pytest.mark.skipif(
    not _BUILT,
    reason="planner libraries not built: build/planner_ver_Quintic or build/planner_ver_QP",
)

VP0 = I.VehicleConfig(2.9, 1.45, 1.9, 15.0, 0.61, 6.0, 0.05)

PLANNERS = [pytest.param(LCC, I.LccInputs, "lcc_status", id="lcc"),
            pytest.param(LKAELK, I.LkaElkInputs, "intervention_status", id="lkaelk")]


def no_motion(_request):
    return I.EgoMotionResponse(True, 0.0, 0.0, 0.0)


def make(libs, family, config):
    if not libs.is_built():
        pytest.skip(f"planner not built: {libs.location}")
    lib_path = libs.lcc if family is LCC else libs.lka_elk
    return SilPlanner(config, load_library(lib_path, family), family)


@pytest.mark.parametrize("libs", _PLANNERS)
@pytest.mark.parametrize("family, inputs, status", PLANNERS)
def test_init_with_valid_vehicle_config(libs, family, inputs, status):
    assert make(libs, family, VP0).init_result is I.InitResult.OK


@pytest.mark.parametrize("libs", _PLANNERS)
@pytest.mark.parametrize("config", [
    None,
    I.VehicleConfig(2.9, 1.45, 2.51, 15.0, 0.61, 6.0, 0.05),
    I.VehicleConfig(0.0, 0.0, 1.9, 15.0, 0.61, 6.0, 0.05),
    I.VehicleConfig(2.9, 3.0, 1.9, 15.0, 0.61, 6.0, 0.05),
    I.VehicleConfig(2.9, 1.45, 1.9, float("nan"), 0.61, 6.0, 0.05),
])
@pytest.mark.parametrize("family, inputs, status", PLANNERS)
def test_bad_vehicle_config_is_rejected(libs, family, inputs, status, config):
    planner = make(libs, family, config)
    assert planner.init_result is I.InitResult.BAD_VEHICLE_CONFIG
    out = planner.step(inputs(t0_us=25_000), no_motion)
    assert out.trajectory is None
    assert getattr(out, status) is not None
    assert not getattr(out, status).path_valid


@pytest.mark.parametrize("libs", _PLANNERS)
@pytest.mark.parametrize("family, inputs, status", PLANNERS)
def test_status_every_cycle_with_counter_and_stamp(libs, family, inputs, status):
    planner = make(libs, family, VP0)
    counters = []
    for k in range(1, 260):
        out = planner.step(inputs(t0_us=k * I.PLANNER_PERIOD_US), no_motion)
        assert getattr(out, status).header.stamp_us == k * I.PLANNER_PERIOD_US
        counters.append(getattr(out, status).header.counter)
        assert out.trajectory.planner_id == (I.PlannerId.LCC if family is LCC else I.PlannerId.LKA_ELK)
    assert counters[:3] == [0, 1, 2]
    assert counters[256] == 0


@pytest.mark.parametrize("libs", _PLANNERS)
@pytest.mark.parametrize("family, inputs, status", PLANNERS)
def test_inputs_cross_into_c(libs, family, inputs, status):
    line = I.LaneLine(0.0, 0.0, 0.0, 0.0, (0.0,) * 4, 0.0, 60.0, 0.9,
                      I.LineType.DASHED, True, I.LineStatus.MEASURED, 0.0)
    edge = I.RoadEdge(0.0, 0.0, 0.0, 0.0, (0.0,) * 4, 0.0, 60.0, 0.9,
                      I.RoadEdgeType.CURB, I.LineStatus.MEASURED, 0.0)
    lane = I.LaneModel(I.Header(10, 0, True, I.FrameId.BASE_LINK), (line,) * 4, (edge,) * 2,
                       3.5, I.LaneWidthSource.MEASURED, I.Side.NONE)
    out = make(libs, family, VP0).step(inputs(t0_us=25_000, lane_model=I.Received(lane, rx_us=20_000)), no_motion)
    assert getattr(out, status) is not None


@pytest.mark.parametrize("libs", _PLANNERS)
def test_lka_elk_trajectory_is_not_valid_without_a_request(libs):
    out = make(libs, LKAELK, VP0).step(I.LkaElkInputs(t0_us=25_000), no_motion)
    assert out.trajectory is not None and not out.trajectory.header.valid
    assert out.intervention_status.active_function is I.InterventionFunction.NONE


@pytest.mark.parametrize("libs", _PLANNERS)
def test_lcc_reports_no_mode_without_inputs(libs):
    out = make(libs, LCC, VP0).step(I.LccInputs(t0_us=25_000), no_motion)
    assert out.lcc_status.lcc_mode is I.LccMode.NONE and not out.lcc_status.path_valid
    assert out.lateral_limits is not None
