"""Bộ sinh kịch bản riêng cho dữ liệu MLP luồng C (PP-TS-031).

- Họ hình học đường riêng (FAMILIES), không lấy từ benchmark. Cấu hình nhiễu lane model riêng (NOISE).
- Trong miền: tốc độ 40–100 km/h, VP-0/1/2, seed harness từ 100. Ngoài miền (chỉ để kiểm, báo riêng):
  110–130 km/h với VP-0/1/2, và 40–100 km/h với VP-3/5.
- Chia train/validation theo ô (họ đường, cấu hình nhiễu) trước khi trích cửa sổ: mỗi họ có đúng một cấu hình
  nhiễu ở validation, mỗi cấu hình nhiễu có ở validation ít nhất một họ; validation không có ô nào của train.
- Loại tường minh mọi kịch bản trùng một ca của regression plan hiện tại (và PP-T7 cũ): exclusion_signatures(), excluded().
"""

import argparse
import json
import math

import numpy as np

from common import OUT, ROOT, sha256_json  # noqa: F401  (ROOT nạp sys.path)

FAMILIES = ("straight_offset", "single_curve", "s_curve", "curvature_chain", "truck_offset", "follow_lead")
NOISE = {  # Không trùng mức F01 a/b/c (0,03/0,045/0,075).
    "N0": None,
    "N1": (0.02, 0.0012),
    "N2": (0.04, 0.0025),
    "N3": (0.06, 0.004),
}
NOISE_NAMES = tuple(NOISE)
# Ô validation: 6 họ × 4 mức nhiễu, bảo đảm mọi họ và mọi mức nhiễu đều có mặt ở validation.
VALIDATION_CELLS = {(f, NOISE_NAMES[i % 4]) for i, f in enumerate(FAMILIES)}
IN_PROFILES = ("VP-0", "VP-1", "VP-2", "VP-3", "VP-5")
OOD_PROFILES = ("VP-3", "VP-5")
SEED_IN = 100
SEED_OOD = 5000
MASTER_SEED = 100
DURATION_S = 20.0
R_MIN, R_MAX = 80.0, 3000.0


def _radius(rng, v: float) -> float:
    r_lo = max(R_MIN, (v * v) / 3.2)
    return float(math.exp(rng.uniform(math.log(r_lo), math.log(R_MAX))))


def _geometry(family: str, rng, v: float, lane: float) -> tuple[list, dict]:
    """Đoạn đường (kind, length, curvature_end) và tham số riêng của họ."""
    need = v * DURATION_S + 250.0
    extra = {}
    sign = 1.0 if rng.random() < 0.5 else -1.0
    if family == "straight_offset":
        segs = [("straight", need + 200.0, 0.0)]
        extra["start_offset_m"] = float(sign * rng.uniform(0.1, 0.85))
        extra["start_heading_rad"] = float(math.radians(rng.uniform(-3.0, 3.0)))
        extra["hold_until_hwa"] = bool(rng.random() < 0.7)
    elif family == "single_curve":
        k = sign / _radius(rng, v)
        lead = rng.uniform(60.0, 220.0)
        clo = rng.uniform(30.0, 160.0)
        segs = [("straight", lead, 0.0), ("clothoid", clo, k), ("arc", rng.uniform(80.0, 400.0), k),
                ("clothoid", rng.uniform(30.0, 160.0), 1e-12), ("straight", need, 0.0)]
    elif family == "s_curve":
        k1, k2 = sign / _radius(rng, v), -sign / _radius(rng, v)
        segs = [("straight", rng.uniform(60.0, 200.0), 0.0), ("clothoid", rng.uniform(15.0, 120.0), k1),
                ("arc", rng.uniform(5.0, 250.0), k1), ("clothoid", rng.uniform(10.0, 80.0), 1e-12),
                ("clothoid", rng.uniform(15.0, 120.0), k2), ("arc", rng.uniform(5.0, 250.0), k2),
                ("clothoid", rng.uniform(15.0, 120.0), 1e-12), ("straight", need, 0.0)]
    elif family == "curvature_chain":
        segs = [("straight", rng.uniform(40.0, 150.0), 0.0)]
        k = 0.0
        k_lim = min(1.0 / R_MIN, 3.2 / max(v * v, 25.0))
        for _ in range(int(rng.integers(4, 8))):
            k = float(np.clip(k + rng.normal(0.0, 1.0 / 500.0), -k_lim, k_lim))
            segs.append(("clothoid", rng.uniform(30.0, 150.0), k if abs(k) > 1e-9 else 1e-12))
            if rng.random() < 0.5:
                segs.append(("arc", rng.uniform(20.0, 200.0), segs[-1][2]))
        segs += [("clothoid", rng.uniform(40.0, 120.0), 1e-12), ("straight", need, 0.0)]
    elif family == "truck_offset":
        k = 0.0 if rng.random() < 0.5 else sign / max(_radius(rng, v), 400.0)
        segs = [("straight", rng.uniform(60.0, 200.0), 0.0)]
        if k:
            segs += [("clothoid", rng.uniform(60.0, 150.0), k), ("arc", need, k)]
        else:
            segs += [("straight", need, 0.0)]
        side = 1.0 if rng.random() < 0.5 else -1.0
        extra["truck"] = dict(s0=float(rng.uniform(35.0, 120.0)), d=float(side * (lane + rng.uniform(-0.4, 0.15))),
                              slower=float(rng.uniform(0.5, min(9.0, max(1.5, v - 3.0)))),
                              width=float(rng.uniform(2.3, 2.55)))
    elif family == "follow_lead":
        k = 0.0 if rng.random() < 0.5 else sign / rng.uniform(450.0, R_MAX)
        segs = [("straight", rng.uniform(50.0, 140.0), 0.0)]
        if k:
            segs += [("clothoid", rng.uniform(50.0, 120.0), k), ("arc", need, k)]
        else:
            segs += [("straight", need, 0.0)]
        extra["lead"] = dict(s0=float(rng.uniform(24.0, 42.0)), d=float(rng.uniform(-0.2, 0.2)),
                             slower=float(rng.uniform(-0.5, min(2.0, max(0.5, v - 4.0)))))
        t1 = float(rng.uniform(5.0, 8.0))
        d1 = float(rng.uniform(1.6, 2.8))
        extra["lose_all"] = [[t1, d1], [t1 + d1 + float(rng.uniform(2.5, 4.5)), float(rng.uniform(1.5, 2.5))]]
    else:
        raise ValueError(family)
    return [(kind, float(length), float(kappa)) for kind, length, kappa in segs], extra


def sample(index: int, rng, family: str, noise: str, split: str, ood: str | None = None) -> dict:
    if ood == "speed":
        v_kmh, profile = rng.uniform(140.0, 155.0), str(rng.choice(IN_PROFILES))
    elif ood == "profile":
        v_kmh, profile = rng.uniform(25.0, 120.0), str(rng.choice(OOD_PROFILES))
    elif family == "follow_lead":
        # pp_follow_candidate chỉ cho phép FOLLOW khi v < 60 km/h (PP_FOLLOW_SPEED_MAX_MPS).
        v_kmh, profile = rng.uniform(25.0, 56.0), str(rng.choice(IN_PROFILES))
    else:
        v_kmh, profile = rng.uniform(20.0, 135.0), str(rng.choice(IN_PROFILES))
    v = v_kmh / 3.6
    lane = float(rng.uniform(2.65, 5.2))
    segs, extra = _geometry(family, rng, v, lane)
    if family == "follow_lead":
        acc = "on"
        acc_set = float(v)
    else:
        acc = str(rng.choice(["off", "on", "ignore_limits"], p=[0.4, 0.4, 0.2]))
        acc_set = float(np.clip(v + rng.uniform(-7.0, 7.0), 5.5, 37.5)) if acc == "on" and rng.random() < 0.7 else None
    if ood == "profile" and family != "follow_lead":
        extra["start_offset_m"] = float((1.0 if rng.random() < 0.5 else -1.0) * rng.uniform(0.95, 1.2))
    loop = "open" if rng.random() < 0.2 else "closed"
    # Tài xế override ngắn (1–2 lần, 0,3–1,2 s): chu kỳ start_from_car, không có path cũ, rồi bắt lại path.
    overrides = []
    if family != "follow_lead" and rng.random() < 0.5:
        t = rng.uniform(4.0, 9.0)
        for _ in range(int(rng.integers(1, 3))):
            dur = rng.uniform(0.3, 1.2)
            overrides.append([float(t), float(dur)])
            t += dur + rng.uniform(2.0, 6.0)
        overrides = [o for o in overrides if o[0] + o[1] < DURATION_S - 2.0]
    seed = (SEED_OOD if ood else SEED_IN) + index
    return dict(id=f"{'ood' if ood else 'g'}{index:04d}", family=family, noise=noise, split=split, ood=ood,
                seed=int(seed), speed_mps=float(v), profile=profile, lane_width=lane, acc=acc,
                acc_set_mps=acc_set, loop=loop, segments=segs, overrides=overrides, **extra)


def to_scenario(spec: dict):
    from sim.faults.lane import LaneFault
    from sim.scenario import Scenario
    from sim.world.road import Segment
    from sim.world.traffic import TrafficSpec
    faults = []
    if NOISE[spec["noise"]] is not None:
        c0, c1 = NOISE[spec["noise"]]
        faults.append(LaneFault(kind="noise", sigma_c0=c0, sigma_c1=c1))
    for t0, dur in spec.get("lose_all", ()):
        faults.append(LaneFault(kind="lose_all", start_s=t0, duration_s=dur))
    traffic = ()
    if "truck" in spec:
        t = spec["truck"]
        traffic = (TrafficSpec(id=1, s0=t["s0"], d=t["d"], speed=max(1.0, spec["speed_mps"] - t["slower"]),
                               length=12.0, width=t["width"], kind="TRUCK"),)
    elif "lead" in spec:
        t = spec["lead"]
        traffic = (TrafficSpec(id=1, s0=t["s0"], d=t["d"], speed=max(2.0, spec["speed_mps"] - t["slower"]),
                               length=4.8, width=1.9, kind="CAR"),)
    events = []
    if spec.get("overrides"):
        from interfaces import CancelReason, ElkReason, FunctionRequest, RequestState, Side
        from sim.stand_ins.scripted import RequestEvent
        hwa = FunctionRequest(RequestState.REQUEST, Side.NONE, math.inf, ElkReason.NONE, CancelReason.NONE)
        off = FunctionRequest(RequestState.OFF, Side.NONE, math.inf, ElkReason.NONE, CancelReason.NONE)
        for t, dur in spec["overrides"]:
            events.append(RequestEvent(round(t * 1e6), (hwa, off, off), True))
            events.append(RequestEvent(round((t + dur) * 1e6), (hwa, off, off), False))
    return Scenario(name=f"mlp-{spec['id']}", request_events=tuple(events),
                    segments=tuple(Segment(k, l, c) for k, l, c in spec["segments"]),
                    lane_width=spec["lane_width"], speed_mps=spec["speed_mps"], profile=spec["profile"],
                    duration_s=DURATION_S, start_offset_m=spec.get("start_offset_m", 0.0),
                    start_heading_rad=spec.get("start_heading_rad", 0.0),
                    hold_until_hwa=spec.get("hold_until_hwa", False), acc=spec["acc"],
                    acc_set_mps=spec.get("acc_set_mps"), loop=spec["loop"],
                    lane_faults=tuple(faults), traffic=traffic, object_list_on_empty_road=True,
                    notes={"expected_outcome": "drive"})


# --- Loại các ca của regression (và PP-T7 cũ) ---------------------------------------------------------

def exclusion_signatures(plan: dict | None = None) -> tuple[list[dict], dict]:
    """Chữ ký mọi ca của regression plan hiện tại, cộng mọi lượt và anchor của PP-T7 cũ. Quy tắc loại và nhãn
    seen/unseen của regression dùng chung bench/overlap.py. Không dựng được chữ ký của một ca thì dừng: thà
    không có dữ liệu còn hơn dữ liệu có thể trùng."""
    import overlap
    from eval import generate, loader, openx, sweep
    plan = plan if plan is not None else generate.plan("regression")
    by_case = overlap.plan_signatures(plan)
    missing = sorted(case for case, sig in by_case.items() if sig is None)
    if missing:
        raise RuntimeError(f"cannot build the signature of {len(missing)} regression cases, first {missing[0]}")
    unique = {json.dumps(sig, sort_keys=True): sig for sig in by_case.values()}
    sigs = list(unique.values())
    regression = len(sigs)
    suite = sweep.load_suite("PP-T7")
    families = set()
    for part in ("tuning", "test"):
        for run in suite[part]["runs"]:
            sigs.append(overlap.signature(sweep.load_run(run)))
            families.add(sweep.split_run(run)[0][0])
    for fam in sorted(families):
        for variant in openx.anchors(ROOT / "benchmark" / "scenarios" / f"{fam}.xosc"):
            sigs.append(overlap.signature(loader.load(fam, variant)))
    plan_hash = sha256_json({"cases": [[c["id"], c["parameters"]] for c in plan["cases"]]})
    return sigs, {"regression_cases": len(plan["cases"]), "regression_signatures": regression,
                  "regression_plan_sha256": plan_hash, "pp_t7_signatures": len(sigs) - regression}


def excluded(spec: dict, sigs: list[dict]) -> bool:
    """Trùng một ca regression hay PP-T7 (overlap.excluded): cùng ca, cùng anchor, hoặc cùng hình học cong."""
    import overlap
    return overlap.excluded(overlap.signature(to_scenario(spec)), sigs)


def manifest(per_cell: int, ood_count: int, plan: dict | None = None) -> dict:
    rng = np.random.default_rng(MASTER_SEED)
    sigs, info = exclusion_signatures(plan)
    specs, rejected = [], []
    index = 0
    for family in FAMILIES:
        for noise in NOISE_NAMES:
            split = "validation" if (family, noise) in VALIDATION_CELLS else "train"
            made = 0
            while made < per_cell:
                spec = sample(index, rng, family, noise, split)
                index += 1
                if excluded(spec, sigs):
                    rejected.append(spec["id"])
                    continue
                specs.append(spec)
                made += 1
    ood_rng = np.random.default_rng(MASTER_SEED + 1)
    for i in range(ood_count):
        family = FAMILIES[i % len(FAMILIES)]
        noise = NOISE_NAMES[(i // len(FAMILIES)) % len(NOISE_NAMES)]
        spec = sample(i, ood_rng, family, noise, "ood", "speed" if i % 2 == 0 else "profile")
        if excluded(spec, sigs):
            rejected.append(spec["id"])
            continue
        specs.append(spec)
    return {"master_seed": MASTER_SEED, "families": list(FAMILIES), "noise": {k: v for k, v in NOISE.items()},
            "validation_cells": sorted(map(list, VALIDATION_CELLS)), "exclusion": info,
            "excluded": rejected, "scenarios": specs}


def leaks(m: dict, plan: dict | None = None) -> list[str]:
    """Id các kịch bản của manifest trùng một ca của regression plan hiện tại (rỗng nếu manifest còn sạch)."""
    sigs, _ = exclusion_signatures(plan)
    return [spec["id"] for spec in m["scenarios"] if excluded(spec, sigs)]


def provenance_record(m: dict, manifest_sha256: str, weights_sha256: str) -> dict:
    """Hồ sơ huấn luyện ghi cạnh weights.h: bench/overlap.py đọc nó để gắn nhãn seen/unseen."""
    import overlap
    return {"format": overlap.FORMAT, "weights_sha256": weights_sha256, "manifest_sha256": manifest_sha256,
            "master_seed": m["master_seed"], "exclusion": m.get("exclusion"),
            "scenarios": [{"id": s["id"], "split": s["split"], "family": s["family"], "noise": s["noise"],
                           "seed": s["seed"], "signature": overlap.signature(to_scenario(s))}
                          for s in m["scenarios"]]}


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the scenario manifest of the MLP data")
    parser.add_argument("--per-cell", type=int, default=6)
    parser.add_argument("--ood", type=int, default=16)
    parser.add_argument("--out", default=str(OUT / "manifest.json"))
    args = parser.parse_args()
    m = manifest(args.per_cell, args.ood)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=1)
    by = {}
    for s in m["scenarios"]:
        by[s["split"]] = by.get(s["split"], 0) + 1
    print(f"{args.out}: {by}; excluded: {len(m['excluded'])}; hash {sha256_json(m)[:12]}")


if __name__ == "__main__":
    main()
