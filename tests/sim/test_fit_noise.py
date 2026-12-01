from dataclasses import replace
from math import sqrt

import numpy as np
import pytest

import interfaces as I
from eval import generate, loader, openx
from sim.faults.lane import LaneFault, LaneFaultInjector
from sim.sensors.lane_camera import CameraPose, LaneCamera
from sim.sensors.line_fit import fit_line, lateral_sigma
from sim.world.road import Road


def _message(view=(6.0, 25.0), n=1):
    scenario = loader.load("S2", "b")
    road = Road(list(scenario.segments), scenario.lane_width, scenario.road_layout)
    camera = LaneCamera(road, view_end_m=view[1], view_start_m=view[0])
    return [camera.capture(k * 50_000, CameraPose(50.0, 0.0, 0.0, 50.0)) for k in range(n)]


def _poly(line, x):
    return line.c0 + x * (line.c1 + x * (line.c2 + x * line.c3))


def _apply(messages, *faults, seed=3):
    injector = LaneFaultInjector(faults, np.random.default_rng(seed))
    return [injector.apply(m) for m in messages]


def test_reported_variance_comes_from_the_fit():
    message = _message()[0]
    line = _apply([message], LaneFault("fit_noise", lines=(1, 2), value=1.0))[0].lines[1]
    x = np.arange(line.view_range_start, line.view_range_end + 1e-9, 0.25)
    _, expected = fit_line(x, np.zeros_like(x), lateral_sigma(x))
    # Phương sai còn nhân theo phần dư của từng frame nên chỉ so cỡ; c3 không được fit thì giữ mức mặc định.
    assert 0.9 <= line.variance[2] / expected[2] <= 2.0
    assert line.variance[3] == pytest.approx(expected[3])
    assert all(v > 0.0 for v in line.variance)


def test_errors_are_correlated_so_the_seen_part_stays_accurate():
    clean = _message(n=400)
    noisy = _apply(clean, LaneFault("fit_noise", lines=(1,), value=1.0))
    error = {x: np.std([_poly(b.lines[1], x) - _poly(a.lines[1], x) for a, b in zip(clean, noisy, strict=True)])
             for x in (6.0, 25.0)}
    independent = sqrt(sum(np.std([getattr(b.lines[1], f"c{k}") for b in noisy]) ** 2 * 25.0 ** (2 * k)
                           for k in range(4)))
    assert 0.0 < error[6.0] < 0.03 and 0.0 < error[25.0] < 0.03
    assert independent > 3.0 * error[25.0]


def test_scale_multiplies_the_point_noise():
    clean = _message(n=300)
    spread = [np.std([b.lines[1].c2 for b in _apply(clean, LaneFault("fit_noise", lines=(1,), value=v))])
              for v in (1.0, 2.5)]
    assert spread[1] / spread[0] == pytest.approx(2.5, rel=0.02)


def test_only_selected_seen_lines_change_inside_the_window():
    message = _message()[0]
    lost = replace(message, lines=(*message.lines[:2], replace(message.lines[2], status=I.LineStatus.LOST),
                                   message.lines[3]))
    out = _apply([lost], LaneFault("fit_noise", lines=(1, 2), value=1.0))[0]
    assert out.lines[1] != lost.lines[1]
    assert (out.lines[0], out.lines[2], out.lines[3]) == (lost.lines[0], lost.lines[2], lost.lines[3])
    assert out.lines[1].view_range_start == lost.lines[1].view_range_start
    assert _apply([lost], LaneFault("fit_noise", start_s=1.0, lines=(1,), value=1.0))[0] == lost


def test_start_time_does_not_shift_the_random_sequence():
    clean = _message(n=6)
    early = _apply(clean, LaneFault("fit_noise", lines=(1,), value=1.0))
    late = _apply(clean, LaneFault("fit_noise", start_s=0.15, lines=(1,), value=1.0))
    assert late[:3] == clean[:3] and late[3:] == early[3:]


def test_parameters_are_checked():
    for bad in (dict(value=0.0), dict(value=float("nan")), dict(value=1.0, edges=(0,))):
        with pytest.raises(ValueError):
            LaneFault("fit_noise", **bad)


@pytest.mark.parametrize("variant, view", [("a", (6, 25)), ("b", (0, 25)), ("c", (6, 25)), ("d", (6, 80)),
                                           ("e", (6, 80))])
def test_s45_input_reaches_the_lane_model(variant, view):
    scenario = loader.load("S45", variant)
    assert (scenario.camera_view_start_m, scenario.camera_view_m) == view
    assert [(f.kind, f.lines, f.value, f.duration_s) for f in scenario.lane_faults] == \
        [("fit_noise", (0, 1, 2, 3), 1.0, None)]
    # LaneCamera lấy mẫu đường thêm 20 m sau tầm nhìn.
    length = sum(s.length for s in scenario.segments)
    assert scenario.start_s + scenario.speed_mps * scenario.duration_s + view[1] + 20.0 <= length


def test_s45_a_and_b_differ_only_in_the_hidden_near_part():
    a, b = loader.load("S45", "a"), loader.load("S45", "b")
    assert replace(a, camera_view_start_m=0.0, name=b.name, notes=b.notes) == b


def test_s45_is_in_every_suite_with_the_noise_seeds():
    for name, seeds in (("smoke", {1}), ("regression", {1, 2}), ("full", set(range(1, 11)))):
        plan = generate.plan(name)
        cases = {c["id"]: c for c in plan["cases"] if c["family"] == "S45" and "anchor" in c["methods"]}
        assert {c["anchor"] for c in cases.values()} == set("abcde")
        for case_id in cases:
            assert {r["seed"] for r in plan["runs"] if r["case"] == case_id} == seeds


def test_s45_files_are_valid():
    for suffix in (".xosc", ".anchors.xosc", ".ranges.xosc"):
        openx.validate(loader.SCENARIO_DIR / f"S45{suffix}")
