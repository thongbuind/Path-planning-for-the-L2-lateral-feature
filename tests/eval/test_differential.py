from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from adapters.sil.sil_planner import PlannerLibraries
from eval import differential, loader
from interfaces import LccMode
from sim.faults.channel import ChannelFault
from sim.harness import Harness
from sim.scenario import Scenario
from sim.world.road import Segment


def test_twin_drops_exactly_the_messages_hit_and_outputs_are_compared(build_stub):
    planner = PlannerLibraries.at(build_stub())
    faults = (ChannelFault("counter_repeat", "lane_model", start_s=0.5, duration_s=0.5, every=2, value=10.0),
              ChannelFault("counter_stuck", "speed", start_s=0.5, duration_s=0.2))
    scenario = Scenario(name="short", segments=(Segment("straight", 200.0),), lane_width=3.5, speed_mps=20.0,
                        duration_s=1.5, channel_faults=faults)
    log = Harness(scenario, planner, seed=1).run()
    assert log.fault_hits[0] == [] and len(log.fault_hits[1]) == 10
    twin, requirements = differential.twin_of(scenario, log)
    assert requirements == {"PP-SWR-129", "PP-SWR-130"}
    assert [f.kind for f in twin.channel_faults] == ["drop_listed"]
    assert twin.channel_faults[0].indices == tuple(log.fault_hits[1])
    criteria = {c.id: c for c in differential.criteria(scenario, log, planner, 1)}
    assert set(criteria) == {"PP-SWR-129", "PP-SWR-130"} and all(c.applicable for c in criteria.values())


def _junction_run(wheel_deg=lambda x: 0.0, driving=lambda x: True, override=lambda x: False, scenario=None):
    """Log giả của S44v: xe đi thẳng 10 m/s, góc vô lăng và trạng thái LCC theo vị trí trục sau so với T+0."""
    scenario = scenario or loader.load("S44", "v")
    zero = scenario.junction.stations["approach_stop_line"] - scenario.junction_camera.sweep_stop_gap_m
    t_us = [k * 10_000 for k in range(1200)]
    x = [zero - 60.0 + 0.1 * k for k in range(len(t_us))]
    def cycle(t):
        u = 1e-5 * t - 60.0
        status = SimpleNamespace(path_valid=driving(u), lcc_mode=LccMode.LANE if driving(u) else LccMode.NONE)
        return SimpleNamespace(t0_us=t, lcc_status=status, function_requests=SimpleNamespace(
            message=SimpleNamespace(driver_override=override(u))))
    ratio = 15.0
    return scenario, SimpleNamespace(t_us=t_us, rear=[(p, 0.0, 0.0) for p in x], steering_ratio=ratio,
                                     wheel_angle=[np.radians(wheel_deg(p - zero)) / ratio for p in x],
                                     cycles=[cycle(t) for t in range(0, t_us[-1], 25_000)])


def test_bent_steering_ignores_steering_that_the_straight_twin_also_has():
    def wobble(x):
        return 3.0 * np.sin(x)
    scenario, log = _junction_run(lambda x: wobble(x) + (0.8 if x > -20 else 0.0))
    _, twin = _junction_run(wobble)
    c = differential.bent_steering(scenario, log, twin)
    assert c.id == "PP-SWR-072" and c.applicable and c.passed
    assert c.value == pytest.approx(0.8, abs=1e-6)


def test_bent_steering_counts_only_steering_toward_the_bent_line():
    scenario, log = _junction_run(lambda x: 1.5 if x > -20 else 0.0)
    _, twin = _junction_run()
    c = differential.bent_steering(scenario, log, twin)
    assert not c.passed and c.value == pytest.approx(1.5) and c.first_fail_s == pytest.approx(4.0, abs=0.02)
    w = replace(scenario, junction_camera=replace(scenario.junction_camera, sweep="right"))
    assert differential.bent_steering(w, log, twin).passed


@pytest.mark.parametrize("stopped", [{"driving": lambda x: x < -5.0}, {"override": lambda x: x >= -5.0}])
def test_bent_steering_stops_when_the_path_is_lost_or_the_driver_steers(stopped):
    _, twin = _junction_run()
    scenario, log = _junction_run(lambda x: 5.0 if x > -4.9 else 0.0, **stopped)
    assert differential.bent_steering(scenario, log, twin).passed
    scenario, log = _junction_run(lambda x: 5.0 if x > -5.5 else 0.0, **stopped)
    assert not differential.bent_steering(scenario, log, twin).passed


def test_bent_steering_skips_the_road_after_the_junction_and_a_run_without_lcc():
    scenario, twin = _junction_run()
    after = scenario.junction.stations["box_end"] - scenario.junction.stations["approach_stop_line"] + 4.0
    _, log = _junction_run(lambda x: 5.0 if x > after else 0.0)
    assert differential.bent_steering(scenario, log, twin).passed
    _, off = _junction_run(lambda x: 5.0, driving=lambda x: False)
    assert not differential.bent_steering(scenario, off, twin).applicable


def test_only_bent_line_variants_need_a_straight_twin():
    needs = {v for v in "bfgtuvwx" if differential.needs_straight_twin(loader.load("S44", v))}
    assert needs == set("uvwx")
    v = loader.load("S44", "v")
    assert not differential.needs_straight_twin(replace(v, loop="open"))
    assert not differential.needs_straight_twin(loader.load("S1", "a"))


def test_straight_twin_changes_only_the_shape_flag(monkeypatch):
    scenario, log = _junction_run()
    seen = []

    class Fake:
        def __init__(self, twin, planner, seed, controller_factory):
            seen.append((twin, planner, seed))

        def run(self):
            return log

    monkeypatch.setattr(differential, "Harness", Fake)
    criteria = differential.criteria(scenario, log, "planner", 7)
    assert [c.id for c in criteria] == ["PP-SWR-072"] and criteria[0].value == 0.0
    (twin, planner, seed), = seen
    assert (planner, seed) == ("planner", 7)
    assert twin.junction_camera == replace(scenario.junction_camera, sweep_bent=False)
    assert replace(twin, name=scenario.name, junction_camera=scenario.junction_camera) == scenario
