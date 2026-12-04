"""Test hợp đồng: bên chấm đọc calibration của đúng bản build đang chấm (PP-ADR-023)."""

import subprocess

import pytest

from eval import calibration


def _version(cal_id: str) -> str:
    return (f"pp_lcc 1.0.0 commit abc calibration {cal_id} source 111111111111 t7 x"
            f" | pp_lkaelk 1.0.0 commit abc calibration {cal_id} source 111111111111")


@pytest.fixture(autouse=True)
def _no_override(monkeypatch):
    monkeypatch.delenv(calibration.OVERRIDE_ENV, raising=False)


@pytest.mark.parametrize("path", [p for p in calibration.KNOWN_FILES if p.is_file()])
def test_each_build_gets_its_own_calibration_file(path):
    assert calibration.file_for(_version(calibration.calibration_id(path))) == path


def test_build_whose_calibration_differs_is_scored_with_its_own_values(tmp_path, monkeypatch):
    own = tmp_path / "calibration.yaml"
    text = calibration.CALIBRATION_FILE.read_text(encoding="utf-8")
    own.write_text(text.replace("T_coast:          {value: 1.0,", "T_coast:          {value: 9.5,", 1),
                   encoding="utf-8")
    monkeypatch.setattr(calibration, "KNOWN_FILES", (calibration.CALIBRATION_FILE, own))
    cal = calibration.for_version(_version(calibration.calibration_id(own)))
    assert cal["T_coast"] == 9.5
    assert cal["T_coast"] != calibration.requirement_parameters()["T_coast"]


def test_unknown_calibration_is_an_error_not_a_guess():
    with pytest.raises(calibration.UnknownCalibration):
        calibration.file_for(_version("000000000000"))


def test_scores_with_historical_calibration_only_when_digest_matches(tmp_path, monkeypatch):
    commit = "a1b2c3d4e5f6"
    old = tmp_path / "old.yaml"
    old.write_bytes(calibration.CALIBRATION_FILE.read_bytes() + b"\n# old build\n")
    cal_id = calibration.calibration_id(old)
    data = old.read_bytes()
    calls = []

    def git_show(args, *, cwd, capture_output, check):
        calls.append(args[2])
        assert args[:2] == ["git", "show"] and cwd == calibration.ROOT
        if args[2] != f"{commit}:planner/calibration/calibration.yaml":
            raise subprocess.CalledProcessError(128, args)
        return subprocess.CompletedProcess(args, 0, stdout=data)

    monkeypatch.setattr(calibration.subprocess, "run", git_show)
    version = _version(cal_id).replace("commit abc", f"commit {commit}-dirty")
    expected = calibration.requirement_parameters(old)
    assert calibration.for_version(version) == expected
    assert calls == [f"{commit}:{path}" for path in calibration._HISTORICAL_PATHS]
    assert calibration.for_version(version.replace("t7 x", "t7 y")) == expected
    assert len(calls) == len(calibration._HISTORICAL_PATHS)
    with pytest.raises(calibration.UnknownCalibration, match="PP_CALIBRATION"):
        calibration.for_version(version.replace(cal_id, "000000000000"))


def test_mixed_calibration_sets_are_an_error():
    mixed = ("pp_lcc 1.0.0 commit abc calibration aaaaaaaaaaaa source 1"
             " | pp_lkaelk 1.0.0 commit abc calibration bbbbbbbbbbbb source 1")
    with pytest.raises(calibration.UnknownCalibration):
        calibration.file_for(mixed)


def test_override_names_the_file_for_builds_outside_the_repo(tmp_path, monkeypatch):
    own = tmp_path / "external.yaml"
    own.write_text(calibration.CALIBRATION_FILE.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setenv(calibration.OVERRIDE_ENV, str(own))
    assert calibration.file_for(_version("000000000000")) == own


def test_missing_override_file_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setenv(calibration.OVERRIDE_ENV, str(tmp_path / "missing.yaml"))
    with pytest.raises(calibration.UnknownCalibration):
        calibration.file_for(None)


def test_planner_without_declared_calibration_uses_the_default():
    assert calibration.file_for(None) == calibration.CALIBRATION_FILE
    assert calibration.file_for("fake planner") == calibration.CALIBRATION_FILE


def _built(planner):
    return all(path.is_file() for path, _ in planner.paths())


@pytest.mark.parametrize("name", ["quintic", "qp"])
def test_harness_records_the_build_so_scoring_uses_its_calibration(name):
    from adapters.sil.sil_planner import PlannerLibraries
    from sim.harness import Harness
    from sim.scenario import Scenario
    from sim.world.road import Segment

    planner = getattr(PlannerLibraries, name)()
    if not _built(planner):
        pytest.skip(f"planner libraries not built: {planner.location}")
    scenario = Scenario(name="short", segments=(Segment("straight", 100.0),), lane_width=3.5,
                        speed_mps=20.0, duration_s=1.0)
    log = Harness(scenario, planner, seed=1).log
    assert log.planner_version == planner.version()
    expected = calibration.ROOT / f"planner_ver_{'Quintic' if name == 'quintic' else 'QP'}"
    assert calibration.file_for(log.planner_version) == expected / "calibration" / "calibration.yaml"
