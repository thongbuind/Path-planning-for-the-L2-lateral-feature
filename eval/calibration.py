"""Đọc các tham số calibration mà requirement tham chiếu, từ bộ dữ liệu của bản build đang chấm
(SRS 7).

Thư viện planner khai báo mã bộ calibration trong `pp_version()` (Interface Control Document): 12 ký tự
đầu SHA-256 của tệp `calibration.yaml` đã build. Bên chấm chọn tệp có cùng mã, như cách đọc A2L đi kèm
bản build. Build ngoài repo hoặc build gộp nhiều tệp calibration thì khai báo tệp qua `PP_CALIBRATION`.
"""

import hashlib
import os
import re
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


class UnknownCalibration(ValueError):
    """Không xác định được tệp calibration của bản build đang chấm."""


def calibration_id(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def declared_ids(version: str | None) -> set[str]:
    return set(_ID.findall(version or ""))


def file_for(version: str | None) -> Path:
    """Tệp calibration của planner có chuỗi `pp_version()` là `version`.

    Thứ tự: `PP_CALIBRATION` nếu đặt; tệp trong repo có cùng mã; tệp của Quintic khi planner không khai
    báo mã (planner giả trong test). Planner khai báo mã mà không tệp nào khớp thì báo lỗi, không đoán.
    """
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
    raise UnknownCalibration(
        f"no calibration file in the repo matches calibration {wanted} ({version}); "
        f"set {OVERRIDE_ENV}=<calibration.yaml used to build the planner>")


def for_version(version: str | None) -> dict[str, float]:
    return requirement_parameters(file_for(version))


def requirement_parameters(path: Path = CALIBRATION_FILE) -> dict[str, float]:
    return from_parameters(yaml.safe_load(Path(path).read_text(encoding="utf-8"))["parameters"])


def from_parameters(params: dict) -> dict[str, float]:
    return {name: float(params[name]["value"]) * _UNITS.get(params[name].get("unit", ""), 1.0)
            for name in REQUIREMENT_PARAMETERS if name in params or name != "conf_edge"}
