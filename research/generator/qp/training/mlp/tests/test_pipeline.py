"""Kiểm nhẹ pipeline MLP luồng C (không chạy simulator): python3 -m pytest research/generator/qp/training/mlp/tests -q"""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import common  # noqa: E402
import model as mlp  # noqa: E402
import scenarios  # noqa: E402


def _random_features(rng, n=200):
    x = rng.normal(size=(n, common.F))
    half = rng.uniform(0.1, 1.5, n)
    for a, b in common.PAIRS:
        x[:, a], x[:, b] = -half, half
    x[:, 41] = 2.6
    return x


def test_mirror_is_involution_and_model_is_odd():
    rng = np.random.default_rng(1)
    x = _random_features(rng)
    assert np.array_equal(common.mirror(common.mirror(x)), x)
    norm = mlp.normaliser(x)
    assert np.all(norm["mean"][common.ODD] == 0.0) and norm["inv_std"][41] == 0.0
    p = mlp.init(rng)
    scale = np.ones(common.N)
    j = mlp.forward(p, norm, x, scale)
    assert np.array_equal(mlp.forward(p, norm, common.mirror(x), scale), -j)
    sym = x.copy()
    sym[:, common.ODD] = 0.0
    assert np.all(mlp.forward(p, norm, sym, scale) == 0.0)


def test_c_style_export_matches_float64():
    rng = np.random.default_rng(2)
    x = _random_features(rng)
    norm = mlp.normaliser(x)
    p = mlp.init(rng)
    we, wo = mlp.even_odd_weights(p)
    arrays = dict(mean=norm["mean"], inv_std=norm["inv_std"], w_even=we, w_odd=wo, b1=p["b1"], w2=p["w2"],
                  b2=p["b2"], w3=p["w3"], b3=p["b3"], w4=p["w4"], out_scale=np.ones(common.N))
    assert np.abs(mlp.forward_c(arrays, x) - mlp.forward(p, norm, x, np.ones(common.N))).max() < 1e-4


def test_gradient_matches_finite_difference():
    rng = np.random.default_rng(3)
    x = _random_features(rng, 20)
    y = rng.normal(size=(20, common.N))
    norm = mlp.normaliser(x)
    p = mlp.init(rng)
    w = np.ones(common.N)
    loss, grads = mlp.loss_and_grad(p, norm, x, y, w, 1e-3)
    for key in p:
        idx = tuple(int(rng.integers(s)) for s in p[key].shape)
        q = {k: v.copy() for k, v in p.items()}
        q[key][idx] += 1e-6
        assert abs((mlp.loss_and_grad(q, norm, x, y, w, 1e-3)[0] - loss) / 1e-6 - grads[key][idx]) < 1e-4


def _curve_spec(source):
    return dict(id="t", family="single_curve", noise="N0", split="train", seed=100, speed_mps=source.speed_mps,
                profile="VP-0", lane_width=source.lane_width, acc="off", loop="closed", overrides=[],
                segments=[(s.kind, s.length, s.curvature_end) for s in source.segments])


def test_regression_geometry_is_excluded():
    """Kịch bản trùng hình học của một ca regression bị loại, kể cả khi khác tốc độ."""
    from eval import sweep
    s1d = sweep.load_run(["S1", "d"])
    import overlap
    sigs = [overlap.signature(s1d)]
    spec = _curve_spec(s1d)
    assert scenarios.excluded(spec, sigs)
    spec["speed_mps"] = s1d.speed_mps + 3.0
    assert scenarios.excluded(spec, sigs)  # Cùng hình học, khác tốc độ: mức geometry.
    spec["segments"] = [(k, l, c * 1.5) for k, l, c in spec["segments"]]
    assert not scenarios.excluded(spec, sigs)


def test_exclusion_comes_from_the_current_regression_plan():
    """Plan có thêm một ca thì kịch bản trùng ca đó bị loại; không có ca đó thì giữ."""
    from eval import sweep
    import overlap
    s1d = sweep.load_run(["S1", "d"])
    fake_case = {"id": "c", "source": "x", "parameters": {}}
    plan = {"cases": [fake_case], "runs": []}
    original = overlap.case_signature
    overlap.case_signature = lambda case: overlap.signature(s1d)
    try:
        sigs, info = scenarios.exclusion_signatures(plan)
    finally:
        overlap.case_signature = original
    assert info["regression_cases"] == 1 and info["regression_signatures"] == 1
    assert scenarios.excluded(_curve_spec(s1d), sigs)
    assert not scenarios.excluded(_curve_spec(s1d), [])


def test_unbuildable_regression_case_stops_collection():
    import overlap
    original = overlap.case_signature
    overlap.case_signature = lambda case: None
    try:
        with pytest.raises(RuntimeError, match="cannot build the signature"):
            scenarios.exclusion_signatures({"cases": [{"id": "c", "source": "x", "parameters": {}}], "runs": []})
    finally:
        overlap.case_signature = original


def test_training_provenance_matches_the_current_weights():
    """Hồ sơ huấn luyện cạnh weights.h ghi đúng sha256 của trọng số hiện tại và đủ ba tập kịch bản."""
    import overlap
    record, why = overlap.load_provenance()
    assert why is None
    assert record["scenarios"] and {s["split"] for s in record["scenarios"]} == {"train", "validation", "ood"}


def test_split_cells_cover_every_family_and_noise():
    cells = scenarios.VALIDATION_CELLS
    assert {f for f, _ in cells} == set(scenarios.FAMILIES)
    assert {n for _, n in cells} == set(scenarios.NOISE_NAMES)


def test_integrate_matches_constant_jerk():
    jerk = np.full(common.N, 0.6)
    d = common.integrate(np.array([0.1, 0.2, 0.0]), jerk)
    t = np.arange(1, common.N + 1) * common.DT
    assert np.allclose(d, 0.1 + 0.2 * t + 0.6 * t ** 3 / 6.0)
