"""Mở lưới calibration của plan thành cấu hình riêng (eval/study.py, GĐ 4.2 của PP-TS-031)."""

import pytest

from eval import study

VARIANTS = {
    "quintic_duration": {"calibration": {}, "cmake": {"PP_T7": "quintic_duration"}},
    "qp_jerk_admm": {"calibration": {"qp_iters": 150}, "cmake": {"PP_T7": "qp_jerk_admm"}},
}
# Lưới đặt quanh calibration mặc định hiện hành, để test không gắn với giá trị đã chỉnh.
_DEFAULTS = {vid: study._defaults(s) for vid, s in
             zip(VARIANTS, study.variant_sets({"variants": VARIANTS}))}
_T_HWA, _T_REC = _DEFAULTS["quintic_duration"]["T_hwa"], _DEFAULTS["quintic_duration"]["T_recenter"]
_W_DEV, _W_COMFORT = _DEFAULTS["qp_jerk_admm"]["qp_w_dev"], _DEFAULTS["qp_jerk_admm"]["qp_w_comfort"]
PLAN = {
    "variants": VARIANTS,
    "tuning_grid": {
        "quintic_duration": {"T_hwa": [_T_HWA - 0.5, _T_HWA, _T_HWA + 0.5],
                             "T_recenter": [_T_REC - 0.5, _T_REC, _T_REC + 0.5]},
        "qp_jerk_admm": {"qp_w_dev+qp_w_comfort": [[_W_DEV / 2, _W_COMFORT / 2], [_W_DEV, _W_COMFORT]]},
    },
}


def test_grid_skips_the_default_cell_and_keeps_variant_values():
    sets, groups, warnings = study.grid_sets(PLAN)
    assert not warnings
    assert len(groups["quintic_duration"]) == 9 and groups["quintic_duration"][0] == "quintic_duration"
    names = {s.name for s in sets}
    assert study.grid_name("quintic_duration", {"T_hwa": _T_HWA - 0.5, "T_recenter": _T_REC - 0.5}) in names
    # Ô mặc định là biến thể gốc.
    assert study.grid_name("quintic_duration", {"T_hwa": _T_HWA, "T_recenter": _T_REC}) not in names
    qp = next(s for s in sets if s.name.startswith("qp_jerk_admm-"))
    assert qp.values == {"qp_iters": 150, "qp_w_dev": _W_DEV / 2, "qp_w_comfort": _W_COMFORT / 2}
    assert qp.cmake == (("PP_T7", "qp_jerk_admm"),)


def test_grid_without_default_cell_is_refused():
    plan = {**PLAN, "tuning_grid": {"quintic_duration": {"T_hwa": [_T_HWA - 0.5, _T_HWA + 0.5]}}}
    with pytest.raises(SystemExit):
        study.grid_sets(plan)


def test_undefined_grid_is_a_draft_warning_and_an_error_when_strict():
    plan = {**PLAN, "tuning_grid": {"qp_jerk_admm": {"x": None}}}
    assert study.grid_sets(plan)[2]
    with pytest.raises(SystemExit):
        study.grid_sets(plan, strict=True)


def test_campaign_plan_grids_expand():
    import yaml
    plan = yaml.safe_load(study.find_plan("PP-TS-031").read_text(encoding="utf-8"))
    sets, groups, _ = study.grid_sets(plan)
    assert len(groups["quintic_duration"]) == 9 and len(groups["qp_jerk_admm"]) == 9


# --- `scenario:` của biến thể (PP-TS-035). Không chạy simulation. ---

def test_plans_without_scenario_are_unchanged():
    from eval import sweep
    sets = study.variant_sets(PLAN)
    assert all(s.scenario == () for s in sets)
    grid, _, _ = study.grid_sets(PLAN)
    assert all(s.scenario == () for s in grid)
    plain = sweep.load_run(["S42", "a"])
    assert sweep.load_run(["S42", "a"], scenario=()).name == plain.name == "S42a"
    assert sweep.load_run(["S42", "a"], scenario=()) == plain


def test_scenario_override_is_applied_and_inherited_by_the_grid():
    from eval import sweep
    plan = {"variants": {"V0": {"scenario": {"lane_merge_preview_m": 0}, "calibration": {}},
                         "V1": {"scenario": {}, "calibration": {}}},
            "tuning_grid": {"V0": {"T_hwa": [2.5, 3.0]}}}
    v0, v1 = study.variant_sets(plan)
    assert v0.scenario == (("lane_merge_preview_m", 0.0),) and v1.scenario == ()
    scenario = sweep.load_run(["S42", "a"], scenario=v0.scenario)
    assert scenario.lane_merge_preview_m == 0.0
    assert sweep.load_run(["S42", "a"], scenario=v1.scenario).lane_merge_preview_m == 180.0
    grid, _, _ = study.grid_sets(plan)
    assert grid and all(s.scenario == v0.scenario for s in grid)


def test_variants_get_separate_run_identities():
    from eval import sweep
    v0 = sweep.load_run(["S42", "a"], scenario=(("lane_merge_preview_m", 0.0),))
    v1 = sweep.load_run(["S42", "a"])
    assert v0.name != v1.name and "lane_merge_preview_m=0" in v0.name
    other = sweep.load_run(["S42", "a"], scenario=(("lane_merge_preview_m", 90.0),))
    assert len({v0.name, v1.name, other.name}) == 3


@pytest.mark.parametrize("bad", [{"acc": "off"}, {"lane_merge_preview_m": -1}, {"lane_merge_preview_m": "x"},
                                 {"lane_merge_preview_m": float("nan")}, {"lane_merge_preview_m": True}, ["x"]])
def test_unknown_or_invalid_scenario_keys_are_rejected(bad):
    plan = {"variants": {"V0": {"scenario": bad}}}
    with pytest.raises(SystemExit, match="V0"):
        study.variant_sets(plan)


def test_pp_ts_035_plan_loads_with_the_installed_suite():
    import yaml
    from eval import sweep
    plan = yaml.safe_load(study.find_plan("PP-TS-035").read_text(encoding="utf-8"))
    suite = sweep.load_suite(plan["suite"])
    assert plan["parts"] == ["test"] and plan["locked"] is None and "tuning" not in suite
    v0, v1 = study.variant_sets(plan)
    assert v0.scenario == (("lane_merge_preview_m", 0.0),) and v1.scenario == ()
    runs = suite["test"]["runs"]
    assert len(runs) == 12 and suite["test"]["seeds"] == [1, 2, 3]
    assert {sweep.load_run(r, scenario=v0.scenario).lane_merge_preview_m for r in runs} == {0.0}
    assert all(sweep.scope_of(suite, r) for r in runs)
