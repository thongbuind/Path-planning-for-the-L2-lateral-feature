"""Trùng lặp giữa dữ liệu huấn luyện MLP và các ca của regression (chống rò rỉ).

Hai việc dùng chung một quy tắc:
- collect: scenarios.py loại kịch bản huấn luyện trùng bất kỳ ca nào của regression plan hiện tại.
- regression: gắn nhãn từng cặp (ca, seed) là seen / unseen / unknown theo hồ sơ huấn luyện đã ghi.

Hồ sơ huấn luyện (`training_provenance.json` cạnh `weights.h`) ghi sha256 của trọng số, hash manifest
kịch bản và chữ ký hình học của từng kịch bản huấn luyện. Hồ sơ không khớp trọng số hiện tại thì mọi cặp là
`unknown`, không bao giờ là `unseen`.

Mức trùng, từ chặt đến lỏng (nhãn của cặp là mức chặt nhất tìm thấy):
- exact: cùng đường, tốc độ, làn, profile, lệch và hướng đầu (dung sai 1e-6).
- anchor: quy tắc loại PP-T7 cũ: cùng chuỗi đoạn đường, độ cong và chiều dài lệch ≤ 5 %, tốc độ ≤ 1 km/h,
  làn ≤ 0,1 m (hoặc cùng ca thẳng có xe tải gần S3).
- geometry: cùng hình học đường cong (chuỗi đoạn, độ cong, chiều dài ≤ 5 %), khác tốc độ, làn, profile hoặc seed.
- geometry_straight: đường chỉ có đoạn thẳng. Hình học tầm thường nên mọi ca thẳng của regression trùng họ
  `straight_offset` và `truck_offset` của dữ liệu huấn luyện. Vẫn tính là đã thấy (thận trọng).
- none: không trùng mức nào, nhãn `unseen`.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WEIGHTS = ROOT / "research" / "generator" / "qp" / "warmstart" / "model" / "weights.h"
PROVENANCE = WEIGHTS.with_name("training_provenance.json")
FORMAT = 1
LEVELS = ("exact", "anchor", "geometry", "geometry_straight", "none")
SEEN, UNSEEN, UNKNOWN = "seen", "unseen", "unknown"
LABELS = (UNSEEN, SEEN, UNKNOWN)
REL, ABS_LENGTH = 0.05, 1.0
V_TOL, LANE_TOL = 1.0 / 3.6, 0.1


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def signature(scenario) -> dict:
    """Chữ ký của Scenario: đường, tốc độ, làn, profile, lệch đầu, xe phía trước."""
    return {"kinds": [s.kind for s in scenario.segments], "kappa": [float(s.curvature_end) for s in scenario.segments],
            "length": [float(s.length) for s in scenario.segments], "v": float(scenario.speed_mps),
            "lane": float(scenario.lane_width), "profile": scenario.profile,
            "offset": float(scenario.start_offset_m), "heading": float(scenario.start_heading_rad),
            "traffic": sorted([float(t.speed), float(t.d)] for t in scenario.traffic)}


def _close(a, b, rel, abs_) -> bool:
    return abs(a - b) <= max(abs_, rel * max(abs(a), abs(b)))


def same_geometry(a: dict, b: dict) -> bool:
    return (a["kinds"] == b["kinds"]
            and all(_close(x, y, REL, 1e-6) for x, y in zip(a["kappa"], b["kappa"]))
            and all(_close(x, y, REL, ABS_LENGTH) for x, y in zip(a["length"][:-1], b["length"][:-1])))


def straight_only(sig: dict) -> bool:
    return all(kind == "straight" for kind in sig["kinds"])


def _same_anchor(a: dict, b: dict) -> bool:
    if not (_close(a["v"], b["v"], 0.0, V_TOL) and _close(a["lane"], b["lane"], 0.0, LANE_TOL)):
        return False
    if same_geometry(a, b):
        return True
    return bool(a["traffic"] and b["traffic"] and straight_only(a) and straight_only(b)
                and any(abs((a["v"] - x[0]) - (b["v"] - y[0])) <= 0.5 for x in a["traffic"] for y in b["traffic"]))


def _same_exact(a: dict, b: dict) -> bool:
    return (a["kinds"] == b["kinds"]
            and all(_close(x, y, 1e-6, 1e-9) for x, y in zip(a["kappa"] + a["length"], b["kappa"] + b["length"]))
            and _close(a["v"], b["v"], 1e-6, 1e-6) and _close(a["lane"], b["lane"], 1e-6, 1e-6)
            and a["profile"] == b["profile"] and _close(a["offset"], b["offset"], 1e-6, 1e-6)
            and _close(a["heading"], b["heading"], 1e-6, 1e-6))


def level(sig: dict, trained: list[dict]) -> str:
    """Mức trùng chặt nhất của một ca với các chữ ký đã huấn luyện."""
    best = LEVELS.index("none")
    for other in trained:
        if _same_exact(sig, other):
            return "exact"
        if _same_anchor(sig, other):
            best = min(best, 1)
        elif same_geometry(sig, other):
            best = min(best, 3 if straight_only(sig) else 2)
        elif straight_only(sig) and straight_only(other):
            best = min(best, 3)
    return LEVELS[best]


def excluded(sig: dict, plan_signatures: list[dict]) -> bool:
    """Loại một kịch bản huấn luyện khi nó trùng một ca của regression ở mức exact, anchor hoặc geometry cong.
    Hình học chỉ có đoạn thẳng thì dùng quy tắc anchor (cùng tốc độ và làn): nếu loại hết mọi đường thẳng thì
    không còn họ thẳng để huấn luyện."""
    for other in plan_signatures:
        if _same_exact(sig, other) or _same_anchor(sig, other):
            return True
        if not straight_only(sig) and same_geometry(sig, other):
            return True
    return False


def case_signature(case: dict):
    """Chữ ký của ca concrete của plan, không ghi file. Trả None khi không dựng được."""
    from eval import openx
    try:
        return signature(openx.load_scenario(ROOT / case["source"], case["parameters"]))
    except Exception:  # noqa: BLE001 - ca không đọc được thì nhãn unknown, không đoán.
        return None


def plan_signatures(plan: dict) -> dict:
    """Chữ ký của mọi ca trong plan (theo id ca)."""
    cache, out = {}, {}
    for case in plan["cases"]:
        key = json.dumps([case["source"], case["parameters"]], sort_keys=True, default=str)
        if key not in cache:
            cache[key] = case_signature(case)
        out[case["id"]] = cache[key]
    return out


def load_provenance(path=None, weights=None) -> tuple[dict | None, str | None]:
    """(hồ sơ, None) khi hồ sơ dùng được cho trọng số hiện tại; (None, lý do) khi không."""
    weights = Path(weights) if weights is not None else WEIGHTS
    path = Path(path) if path is not None else weights.with_name("training_provenance.json")
    if not path.is_file():
        return None, f"thiếu hồ sơ huấn luyện {path.name}"
    if not weights.is_file():
        return None, f"thiếu {weights.name}"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None, f"{path.name} không đọc được"
    if data.get("format") != FORMAT or not isinstance(data.get("scenarios"), list):
        return None, f"{path.name} sai định dạng"
    if data.get("weights_sha256") != sha256_file(weights):
        return None, f"{path.name} ghi cho trọng số khác (sha256 weights.h không khớp)"
    if not data.get("manifest_sha256"):
        return None, f"{path.name} không ghi hash manifest kịch bản"
    return data, None


def trained_signatures(provenance: dict) -> list[dict]:
    """Kịch bản đã dùng để huấn luyện hoặc chọn epoch (train, validation). Ngoài miền chỉ để báo cáo: không tính."""
    return [s["signature"] for s in provenance["scenarios"] if s["split"] in ("train", "validation")]


def label_runs(plan: dict, runs: list[dict], provenance: dict | None, reason: str | None,
               signatures: dict | None = None) -> dict:
    """{(ca, seed): {"label": seen|unseen|unknown, "level": ..., "why": ...}} cho các lượt đã chọn."""
    if provenance is None:
        return {(r["case"], r["seed"]): {"label": UNKNOWN, "level": None, "why": reason} for r in runs}
    trained = trained_signatures(provenance)
    signatures = signatures if signatures is not None else plan_signatures(plan)
    by_case, out = {}, {}
    for r in runs:
        case = r["case"]
        if case not in by_case:
            sig = signatures.get(case)
            by_case[case] = ({"label": UNKNOWN, "level": None, "why": "không dựng được chữ ký của ca"}
                             if sig is None else _label(sig, trained))
        out[(case, r["seed"])] = by_case[case]
    return out


def _label(sig: dict, trained: list[dict]) -> dict:
    found = level(sig, trained)
    return {"label": UNSEEN if found == "none" else SEEN, "level": found, "why": None}


def summary(labels: dict) -> dict:
    """Số cặp theo nhãn và theo mức trùng."""
    out = {"labels": {k: 0 for k in LABELS}, "levels": {k: 0 for k in (*LEVELS, None)}, "total": len(labels)}
    for item in labels.values():
        out["labels"][item["label"]] += 1
        out["levels"][item["level"]] += 1
    return out
