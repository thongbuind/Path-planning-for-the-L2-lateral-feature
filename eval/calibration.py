"""Đọc các tham số calibration mà requirement tham chiếu, từ bộ dữ liệu của bản build đang chấm
(SRS 7).

Thư viện planner khai báo mã bộ calibration trong `pp_version()` (Interface Control Document): 12 ký tự
đầu SHA-256 của tệp `calibration.yaml` đã build. Bên chấm chọn tệp có cùng mã, như cách đọc A2L đi kèm
bản build. Nếu tệp đã thay đổi hoặc bị xóa, bên chấm tra tại commit của bản build và kiểm lại mã.
Build ngoài repo hoặc build gộp nhiều tệp calibration thì khai báo tệp qua `PP_CALIBRATION`.
"""

import hashlib
import os
import re
import subprocess
from functools import lru_cache
from math import pi
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CALIBRATION_FILE = ROOT / "planner_ver_Quintic" / "calibration" / "calibration.yaml"
# Bộ calibration của các bản planner trong repo (PP-ADR-023).
KNOWN_FILES = (
    CALIBRATION_FILE,
    ROOT / "planner_ver_QP" / "calibration" / "calibration.yaml",
)
OVERRIDE_ENV = "PP_CALIBRATION"
REQUIREMENT_PARAMETERS = (
    "epsilon_ay", "free_space_min", "gap_truck_min",
    "T_end_hold", "v_lat_end", "d_end", "heading_end", "ay_add_end",
    "T_coast", "conf_ego", "conf_inferred",
    "conf_edge",
    "offset_truck", "ttc_offset_start", "t_offset_hold",
    "follow_lat_max", "follow_vlat_max", "d_end", "dlc_offset_min",
)
_UNITS = {"deg": pi / 180.0, "ms": 1e-3}
_ID = re.compile(r"\bcalibration ([0-9a-f]{12})\b")
_COMMIT = re.compile(r"\bcommit ([0-9a-f]{7,40})(?:-dirty)? calibration ")
_HISTORICAL_PATHS = tuple(p.relative_to(ROOT).as_posix() for p in KNOWN_FILES) + (
    "planner/calibration/calibration.yaml",
)


class UnknownCalibration(ValueError):
    """Không xác định được tệp calibration của bản build đang chấm."""


def calibration_id(path: Path) -> str:
    return _digest(Path(path).read_bytes())


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def declared_ids(version: str | None) -> set[str]:
    return set(_ID.findall(version or ""))


def _local_file(version: str | None) -> Path | None:
    override = os.environ.get(OVERRIDE_ENV)
    if override:
        path = Path(override)
        if not path.is_file():
            raise UnknownCalibration(f"{OVERRIDE_ENV}={override}: file not found")
        return path
    ids = declared_ids(version)
    if not ids:
        return CALIBRATION_FILE
    if len(ids) > 1:
        raise UnknownCalibration(f"planner libraries declare different calibration sets {sorted(ids)}: {version}")
    (wanted,) = ids
    for path in KNOWN_FILES:
        if path.is_file() and calibration_id(path) == wanted:
            return path
    return None


def _unknown(version: str | None) -> UnknownCalibration:
    (wanted,) = declared_ids(version)
    return UnknownCalibration(
        f"no calibration file matches calibration {wanted} ({version}); "
        f"set {OVERRIDE_ENV}=<calibration.yaml used to build the planner>")


def file_for(version: str | None) -> Path:
    """Trả đường dẫn tới calibration có sẵn trên đĩa.

    Ưu tiên `PP_CALIBRATION`, sau đó tìm theo mã. Planner không khai mã thì dùng Quintic.
    """
    path = _local_file(version)
    if path is not None:
        return path
    raise _unknown(version)


@lru_cache(maxsize=64)
def _historical_calibration(commits: tuple[str, ...], wanted: str) -> bytes | None:
    for commit in commits:
        for path in _HISTORICAL_PATHS:
            try:
                data = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT,
                                      capture_output=True, check=True).stdout
            except subprocess.CalledProcessError:
                continue
            except OSError:
                return None
            if _digest(data) == wanted:
                return data
    return None


def for_version(version: str | None) -> dict[str, float]:
    path = _local_file(version)
    if path is not None:
        return requirement_parameters(path)
    (wanted,) = declared_ids(version)
    commits = tuple(dict.fromkeys(_COMMIT.findall(version or "")))
    data = _historical_calibration(commits, wanted)
    if data is not None:
        return from_parameters(yaml.safe_load(data)["parameters"])
    raise _unknown(version)


def requirement_parameters(path: Path = CALIBRATION_FILE) -> dict[str, float]:
    return from_parameters(yaml.safe_load(Path(path).read_text(encoding="utf-8"))["parameters"])


def from_parameters(params: dict) -> dict[str, float]:
    return {name: float(params[name]["value"]) * _UNITS.get(params[name].get("unit", ""), 1.0)
            for name in REQUIREMENT_PARAMETERS if name in params or name != "conf_edge"}
