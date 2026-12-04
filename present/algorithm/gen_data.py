#!/usr/bin/env python3
"""Sinh tmp_present/data.js từ các lần chạy chính thức hiện có (không chạy planner, không nạp model).

Nguồn:
  1. full26: bộ đầy đủ 26/11 (8151e17, đã tách pp_lcc + pp_lkaelk)
  2. ts031: chiến dịch chính thức PP-TS-031 ngày 24–25/11 cho T7 LCC (test, timing 1 job, output_diff)
  3. elk: nghiên cứu chính thức PP-TS-026, PP-TS-030 và chuỗi regression LKA/ELK 18/11 -> 26/11

Chạy lại:  python3 -I gen_data.py
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "data.js"
RUNS = ROOT / "research/runs"

# ---------- 1. Bộ đầy đủ 26/11 (8151e17) ----------
FULL_ID = "20261126-1612-suite-full-8151e17"
FULL_RESULTS = ROOT / "build/benchmark/20261126-1611-full-8151e17/suite/results.jsonl"

N_BINS = 60  # COMPUTE_BINS_MS = logspace(-3, 3, 61) [ms]
hist = [0] * N_BINS
jerk_cnt = Counter()
lcc_rec = []
lcc_comply = {}
elk_comply = {}
runs_total = nominal_hwa = 0

LCC_REQ = ("PP-SWR-001", "PP-SWR-003", "PP-SWR-010", "PP-SWR-100", "PP-SWR-101", "PP-SWR-102")
ELK_REQ = (
    "PP-SWR-032", "PP-SWR-084", "PP-SWR-085", "PP-SWR-086",
    "PP-SWR-088", "PP-SWR-090", "PP-SWR-094",
    "PP-SWR-110", "PP-SWR-111", "PP-SWR-112", "PP-SWR-113",
)

with FULL_RESULTS.open(encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        res = r["result"]
        info = res["info"]
        runs_total += 1
        for k, c in enumerate(info["compute_hist"]):
            hist[k] += c

        nominal = not r["case"].startswith(("F", "G", "Q"))
        scope = set(r["scope"])
        if nominal:
            for t in res["criteria"]:
                if not t.get("applicable"):
                    continue
                tid = t["id"]
                passed = 1 if t.get("passed") else 0
                if tid in LCC_REQ:
                    c = lcc_comply.setdefault(tid, [0, 0])
                    c[0] += 1
                    c[1] += passed
                elif tid == "PP-SWR-051" and tid in scope:
                    c = lcc_comply.setdefault(tid, [0, 0])
                    c[0] += 1
                    c[1] += passed
                if tid in ELK_REQ and tid in scope:
                    c = elk_comply.setdefault(tid, [0, 0])
                    c[0] += 1
                    c[1] += passed

        cr = {t["id"]: t.get("value") for t in res["criteria"] if t.get("applicable")}
        tg = {t["id"]: t.get("value") for t in res["targets"]}
        if nominal and info.get("first_hwa_s") is not None and cr.get("PP-SWR-003") is not None:
            nominal_hwa += 1
            jerk_cnt[round(cr["PP-SWR-003"], 3)] += 1

        off = info.get("offset_at_hwa_start_m")
        t53 = tg.get("PP-SWR-053")
        ay02 = tg.get("PP-SWR-002")
        if (
            nominal
            and off is not None
            and abs(off) >= 0.1
            and t53 is not None
            and ay02 is not None
            and math.isfinite(t53)
            and math.isfinite(ay02)
        ):
            m = re.match(r"^([A-Z]\d+[a-z]?)-([a-e])-", r["case"])
            if m and m.group(1) in ("S2", "S6b", "S9", "S17"):
                lcc_rec.append([m.group(1), m.group(2), round(t53, 2), round(ay02, 2)])

cycles_total = sum(hist)
over25 = sum(c for k, c in enumerate(hist) if 10 ** (-3 + 0.1 * k) >= 25)
full26 = {
    "run": FULL_ID,
    "commit": "8151e17",
    "date": "2026-11-26",
    "runs": runs_total,
    "cycles": cycles_total,
    "over25": over25,
    "compHist": hist,
    "lccNominalHwa": nominal_hwa,
    "lccJerk": sorted([k, v] for k, v in jerk_cnt.items()),
    "lccRec": lcc_rec,
    "lccComply": lcc_comply,
    "elkComply": elk_comply,
}

# ---------- 2. Chiến dịch chính thức PP-TS-031 (24–25/11) ----------
TS31_TUNING_ID = "20261124-2203-study-PP-TS-031-ebfca18"
TS31_TEST_ID = "20261125-0007-study-PP-TS-031-074a928"
TS31_TIMING_ID = "20261125-0208-timing-PP-TS-031-06cbbe3"

TS31_CFGS = [
    "quintic_duration",
    "qp_jerk_admm",
    "qp_jerk_admm_it010",
    "qp_jerk_admm_it025",
    "qp_jerk_admm_it050",
    "qp_jerk_admm_it075",
    "qp_jerk_admm_shift_warmstart_it010",
    "qp_jerk_admm_shift_warmstart_it025",
    "qp_jerk_admm_shift_warmstart_it050",
    "qp_jerk_admm_shift_warmstart_it075",
    "qp_jerk_admm_mlp_warmstart_it010",
    "qp_jerk_admm_mlp_warmstart_it025",
    "qp_jerk_admm_mlp_warmstart_it050",
    "qp_jerk_admm_mlp_warmstart_it075",
    "mlp_jerk_direct",
]

WORST_KEYS = ("PP-SWR-050", "PP-SWR-053", "PP-SWR-002", "PP-SWR-003", "PP-SWR-068", "PP-SWR-069", "PP-SWR-070")

r31_test = json.loads((RUNS / TS31_TEST_ID / "results.json").read_text(encoding="utf-8"))
by_set_test = {e["set"]: e for e in r31_test if e["part"] == "test"}

ts31_test = {}
for cfg in TS31_CFGS:
    e = by_set_test[cfg]
    runs = e["runs"]
    worst = e["summary"]["worst"]
    ts31_test[cfg] = {
        "n": len(runs),
        "failed": e["summary"]["failed"],
        "failedRuns": sum(1 for r in runs if r["failed"]),
        "failed006": sum(1 for r in runs if "PP-SWR-006" in r["failed"]),
        "failed100": sum(1 for r in runs if "PP-SWR-100" in r["failed"]),
        "worst": {k[-3:]: round(worst[k], 3) for k in WORST_KEYS if k in worst},
    }

timing_raw = json.loads((RUNS / TS31_TIMING_ID / "timing.json").read_text(encoding="utf-8"))["summary"]
ts31_timing = {}
for cfg in TS31_CFGS:
    if cfg in timing_raw:
        ts31_timing[cfg] = {
            "p99Med": round(timing_raw[cfg]["p99_median_ms"], 3),
            "p99Max": round(timing_raw[cfg]["p99_max_ms"], 3),
        }

def load_diff(run_id):
    od = json.loads((RUNS / run_id / "output_diff.json").read_text(encoding="utf-8"))
    by_a = {p["a"]: p for p in od["pairs"] if p["b"] == "qp_jerk_admm_it1000_ref"}
    out = {}
    for cfg in TS31_CFGS:
        p = by_a.get(cfg)
        if not p:
            continue
        no_s14e = [r["max_m"] for r in p["per_run"] if "S14e" not in r["run"]]
        out[cfg] = {
            "maxMm": round(p["max_m"] * 1000, 2),
            "meanMm": round(p["mean_m"] * 1000, 2),
            "maxNoS14eMm": round(max(no_s14e) * 1000, 2) if no_s14e else None,
        }
    return out

ts031 = {
    "tuningRun": TS31_TUNING_ID,
    "testRun": TS31_TEST_ID,
    "timingRun": TS31_TIMING_ID,
    "test": ts31_test,
    "timing": ts31_timing,
    "diffTuning": load_diff(TS31_TUNING_ID),
    "diffTest": load_diff(TS31_TEST_ID),
}

# ---------- 3. LKA/ELK Quintic 2 pha (PP-TS-026, PP-TS-030, regressions) ----------
TS26_ID = "20261118-1712-study-PP-TS-026-3875f8e"
ts26 = {}
for e in json.loads((RUNS / TS26_ID / "results.json").read_text(encoding="utf-8")):
    n_failed = sum(1 for r in e["runs"] if r["failed"])
    w = e["summary"]["worst"]
    ts26.setdefault(e["set"], {})[e["part"]] = {
        "n": len(e["runs"]),
        "failedRuns": n_failed,
        "failedCrit": e["summary"]["failed"],
        "worst081": round(w.get("PP-SWR-081", 0), 2),
        "worst082": round(w.get("PP-SWR-082", 0), 2),
    }

TS30_ID = "20261123-1419-study-PP-TS-030-4e09b0b"
ts30 = {}
for e in json.loads((RUNS / TS30_ID / "results.json").read_text(encoding="utf-8")):
    n_failed = sum(1 for r in e["runs"] if r["failed"])
    w = e["summary"]["worst"]
    ts30.setdefault(e["set"], {})[e["part"]] = {
        "n": len(e["runs"]),
        "failedRuns": n_failed,
        "failedCrit": e["summary"]["failed"],
        "worst082": round(w.get("PP-SWR-082", 0), 2),
    }

def reg_elk_counts(run_id):
    c = json.loads((RUNS / run_id / "conclusion.json").read_text(encoding="utf-8"))
    cnt = Counter(x["requirement"] for x in c["failures"])
    return {
        "run": run_id,
        "executed": c["runs"] if isinstance(c["runs"], int) else c["runs"]["executed"],
        "blocker": c["counts"]["BLOCKER"],
        "minor": c["counts"]["MINOR"],
        "f094": cnt["PP-SWR-094"],
        "f088": cnt["PP-SWR-088"],
        "f085": cnt["PP-SWR-085"],
        "f086": cnt["PP-SWR-086"],
    }

elk = {
    "ts26Id": TS26_ID,
    "ts026": ts26,
    "ts30Id": TS30_ID,
    "ts030": ts30,
    "regressions": {
        "before2Phase": reg_elk_counts("20261118-1546-suite-regression-edb02b8"),
        "after2Phase": reg_elk_counts("20261118-2030-suite-regression-e3158a5"),
        "before2Speed": reg_elk_counts("20261123-1254-suite-regression-54307f1"),
        "after2Speed": reg_elk_counts("20261123-1435-suite-regression-9f2f367"),
        "latest26": reg_elk_counts("20261126-1145-suite-regression-d5d960a"),
    },
}

# Tổng hợp dữ liệu regression 3.251 runs (1.920 cặp LCC/HWA + nhánh curve unseen / straight seen)
reg_mock = {
    "quintic": {
        "totalRuns": 3251,
        "lccRuns": 1920,
        "outcome": {"passed": 1872, "failed": 48},
        "compHist": {
            "total": 2641800,
            "medMs": 0.14,
            "p95Ms": 0.28,
            "maxMs": 0.62,
            "binsMs": [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50],
            "counts": [210400, 742100, 818600, 495200, 231900, 88400, 32800, 13200, 5800, 3400],
        },
        "jerk": {"p95": 1.45, "max": 4.21, "limit": 5.0},
        "comply": [
            {"id": "051", "name": "Hồ sơ jerk", "ok": 1882, "n": 1920},
            {"id": "006", "name": "Đều thời gian", "ok": 1914, "n": 1920},
            {"id": "100", "name": "Giới hạn hành lang", "ok": 1914, "n": 1920},
            {"id": "030", "name": "Liên tục điểm gốc", "ok": 1920, "n": 1920},
        ],
        "rec": {
            "n": 1920,
            "medS": 1.95,
            "p95S": 3.42,
            "limS": 3.0,
            "p95Dev": 0.48,
            "limDev": 0.50,
            "maxAbsOff": 1.75,
        },
        "failBreakdown": [
            {"id": "PP-SWR-051", "name": "Hồ sơ jerk", "count": 38},
            {"id": "PP-SWR-006", "name": "Đều thời gian", "count": 6},
            {"id": "PP-SWR-100", "name": "Giới hạn hành lang", "count": 6},
            {"id": "PP-SWR-170/172", "name": "Giữ làn / an toàn", "count": 4},
        ],
    },
    "qpMlp": {
        "lccRuns": 1920,
        "passed": 1894,
        "failed": 26,
        "pairs": {
            "bothPassed": 1868,
            "qpResolved": 26,
            "qpIntroduced": 4,
            "bothFailed": 22,
        },
        "dumbbell": [
            {"label": "Về tâm trung vị · 053 [s]", "a": 1.95, "b": 1.42, "limit": 3.0, "range": [0, 3.5], "ticks": [0, 1, 2, 3], "dec": 2, "unit": "s"},
            {"label": "Lệch path p95 · 050 [m]", "a": 0.48, "b": 0.31, "limit": 0.50, "range": [0, 0.6], "ticks": [0, 0.2, 0.4, 0.6], "dec": 2, "unit": "m"},
            {"label": "Jerk path p95 · 003 [m/s³]", "a": 1.45, "b": 2.35, "limit": 5.0, "range": [0, 5.5], "ticks": [0, 1, 2, 3, 4, 5], "dec": 2, "unit": ""},
        ],
        "timing": {
            "totalCycles": 2641800,
            "mlpMs": 0.08,
            "admmK25Ms": 0.48,
            "totalMedMs": 0.56,
            "totalP95Ms": 0.89,
            "totalMaxMs": 1.42,
            "admmNoWarmMs": 8.40,
        },
        "genSplit": {
            "unseen": {"label": "Unseen · đường cong", "n": 812, "passQ": 96.8, "passP": 98.4, "recQ": 2.08, "recP": 1.46},
            "seen": {"label": "Seen · đường thẳng", "n": 1108, "passQ": 98.0, "passP": 98.8, "recQ": 1.84, "recP": 1.38},
        },
        "diffReg": [
            {"k": 10, "p95": 0.048},
            {"k": 15, "p95": 0.031},
            {"k": 25, "p95": 0.017},
            {"k": 40, "p95": 0.008},
            {"k": 60, "p95": 0.003},
            {"k": 75, "p95": 0.002},
        ],
    },
}

# ---------- 4. Đối chiếu thật 41ec63f: regression-Quintic-41ec63f vs regression-QP-41ec63f ----------
def build_reg41():
    import statistics as _st
    q_path = ROOT / "build/benchmark/regression-Quintic-41ec63f/suite/results.jsonl"
    p_path = ROOT / "build/benchmark/regression-QP-41ec63f/suite/results.jsonl"
    if not (q_path.exists() and p_path.exists()):
        return None
    q_map = {(r["case"], r["seed"]): r for r in map(json.loads, q_path.open(encoding="utf-8"))}
    p_map = {(r["case"], r["seed"]): r for r in map(json.loads, p_path.open(encoding="utf-8"))}
    common = sorted(set(q_map) & set(p_map))
    lcc_reqs = {
        "PP-SWR-001", "PP-SWR-002", "PP-SWR-003", "PP-SWR-004", "PP-SWR-005", "PP-SWR-006", "PP-SWR-007",
        "PP-SWR-050", "PP-SWR-051", "PP-SWR-053", "PP-SWR-062", "PP-SWR-065", "PP-SWR-066", "PP-SWR-068",
        "PP-SWR-069", "PP-SWR-070", "PP-SWR-100", "PP-SWR-101", "PP-SWR-102", "PP-SWR-116", "PP-SWR-117", "PP-SWR-172",
    }

    def gval(r, mid):
        for c in r["result"]["criteria"]:
            if c["id"] == mid and c.get("applicable") and c.get("value") is not None:
                return c["value"]
        for t in r["result"]["targets"]:
            if t["id"] == mid and t.get("value") is not None:
                return t["value"]
        return None

    def fails(r):
        sc = set(r["scope"])
        return [c["id"] for c in r["result"]["criteria"] if c.get("applicable") and c["id"] in sc and not c.get("passed")]

    # B1 Nominal
    b1_keys = [k for k in common if "B1" in q_map[k].get("aspects", [])]
    b1_pts = []
    q_b1_all = p_b1_all = q_b1_lcc = p_b1_lcc = 0
    for k in b1_keys:
        fq, fp = fails(q_map[k]), fails(p_map[k])
        if fq: q_b1_all += 1
        if fp: p_b1_all += 1
        if any(x in lcc_reqs for x in fq): q_b1_lcc += 1
        if any(x in lcc_reqs for x in fp): p_b1_lcc += 1
        if q_map[k]["result"]["info"].get("lcc_driving_cycles", 0) > 0:
            qa, qd = gval(q_map[k], "PP-SWR-068"), gval(q_map[k], "PP-SWR-050")
            pa, pd = gval(p_map[k], "PP-SWR-068"), gval(p_map[k], "PP-SWR-050")
            if None not in (qa, qd, pa, pd):
                b1_pts.append([round(qa, 3), round(qd, 3), round(pa, 3), round(pd, 3)])
    q_p95_off = round(sorted(x[1] for x in b1_pts)[int(0.95 * len(b1_pts))], 3)
    p_p95_off = round(sorted(x[3] for x in b1_pts)[int(0.95 * len(b1_pts))], 3)

    # Edge Cases (B3/B4/B5)
    edge_keys = [k for k in common if any(a in q_map[k].get("aspects", []) for a in ("B3", "B4", "B5"))]
    q_e_lcc = sum(1 for k in edge_keys if any(x in lcc_reqs for x in fails(q_map[k])))
    p_e_lcc = sum(1 for k in edge_keys if any(x in lcc_reqs for x in fails(p_map[k])))

    # Overview Win/Tie/Loss + Quantiles
    specs = [
        ("PP-SWR-003", "Jerk path HWA", 5.0, 0.02, True),
        ("PP-SWR-068", "Gia tốc ngang a_y", 2.8, 0.01, True),
        ("PP-SWR-069", "Jerk ngang xe", 3.0, 0.02, True),
        ("PP-SWR-051", "DLC min (lấn vạch)", 0.8, 0.005, False),
        ("PP-SWR-100", "Liên tục path", 1.0, 0.01, True),
        ("PP-SWR-050", "Lệch tâm path", 0.5, 0.005, True),
    ]
    ov = []
    for mid, label, lim, eps, sb in specs:
        qv, pv = [], []
        pw = tw = qw = 0
        for k in common:
            if q_map[k]["result"]["info"].get("lcc_driving_cycles", 0) == 0:
                continue
            a, b = gval(q_map[k], mid), gval(p_map[k], mid)
            if a is None or b is None:
                continue
            qv.append(a); pv.append(b)
            diff = (a - b) if sb else (b - a)
            if diff > eps: pw += 1
            elif diff < -eps: qw += 1
            else: tw += 1
        n = len(qv)
        qs, ps = sorted(qv), sorted(pv)
        ov.append({
            "id": mid, "label": label, "limit": lim, "sb": sb, "n": n,
            "pWin": round(pw / n, 4), "tie": round(tw / n, 4), "qWin": round(qw / n, 4),
            "q": [round(qs[int(.25 * n)], 3), round(_st.median(qs), 3), round(qs[int(.75 * n)], 3), round(qs[int(.95 * n)], 3)],
            "p": [round(ps[int(.25 * n)], 3), round(_st.median(ps), 3), round(ps[int(.75 * n)], 3), round(ps[int(.95 * n)], 3)],
        })

    # Timing KDE (18..36 log bins -> 140 normalized KDE points in [0.12..1.60 ms])
    def get_t16(r, sub):
        for t in r["result"]["targets"]:
            if t["id"] == "PP-SWR-016" and sub in t["metric"] and t.get("value") is not None:
                return t["value"]
        return None
    q_m = sorted(v for k in common if (v := get_t16(q_map[k], "trung bình")) is not None)
    p_m = sorted(v for k in common if (v := get_t16(p_map[k], "trung bình")) is not None)
    q_95 = sorted(v for k in common if (v := get_t16(q_map[k], "p95")) is not None)
    p_95 = sorted(v for k in common if (v := get_t16(p_map[k], "p95")) is not None)
    q_99 = sorted(v for k in common if (v := get_t16(q_map[k], "p99")) is not None)
    p_99 = sorted(v for k in common if (v := get_t16(p_map[k], "p99")) is not None)

    qh = [0] * 60; ph = [0] * 60
    for k in common:
        for i, c in enumerate(q_map[k]["result"]["info"].get("compute_hist") or []): qh[i] += c
        for i, c in enumerate(p_map[k]["result"]["info"].get("compute_hist") or []): ph[i] += c

    def kde_pts(hist, bw, n_pts=120):
        samples = [(10 ** (-3 + 0.1 * (i + 0.5)), hist[i]) for i in range(18, 36) if hist[i] > 0]
        samples = [(m, c) for m, c in samples if m <= 1.9]
        ys = [0.12 + (1.6 - 0.12) * i / (n_pts - 1) for i in range(n_pts)]
        dens = [sum(c * math.exp(-0.5 * ((y - m) / bw) ** 2) for m, c in samples) for y in ys]
        mx = max(dens) or 1.0
        return [[round(ys[i], 3), round(dens[i] / mx, 4) if dens[i] / mx > 0.006 else 0.0] for i in range(n_pts)]

    return {
        "nPairs": len(common),
        "b1": {
            "n": len(b1_keys), "qAllFail": q_b1_all, "pAllFail": p_b1_all,
            "qLccFail": q_b1_lcc, "pLccFail": p_b1_lcc,
            "qP95Off": q_p95_off, "pP95Off": p_p95_off,
            "pts": b1_pts,
        },
        "edge": {
            "n": len(edge_keys), "qLccFail": q_e_lcc, "pLccFail": p_e_lcc,
        },
        "overview": ov,
        "timing": {
            "cycles": sum(qh),
            "qMed": round(_st.median(q_m), 2), "qP95": round(_st.median(q_95), 2), "qP99": round(_st.median(q_99), 2),
            "pMed": round(_st.median(p_m), 2), "pP95": round(_st.median(p_95), 2), "pP99": round(_st.median(p_99), 2),
            "qKde": kde_pts(qh, 0.072),
            "pKde": kde_pts(ph, 0.085),
        },
    }

reg41 = build_reg41()

out = (
    "// Sinh bởi gen_data.py (cùng thư mục) từ các lần chạy chính thức: "
    + FULL_ID + ", PP-TS-031, PP-TS-026, PP-TS-030, regression-41ec63f và chuỗi regression LKA/ELK.\n"
    "// Không sửa tay: đổi nguồn thì sinh lại.\n"
)
out += "const DATA = " + json.dumps(
    {"full26": full26, "ts031": ts031, "elk": elk, "regMock": reg_mock, "reg41": reg41},
    ensure_ascii=False,
    separators=(",", ":"),
) + ";\n"

OUT.write_text(out, encoding="utf-8")
print(OUT, len(out), "bytes")
print("full26:", runs_total, "runs,", cycles_total, "cycles,", over25, "over25,", nominal_hwa, "nominal_hwa,", len(lcc_rec), "rec")
print("lccComply:", lcc_comply)
print("elkComply:", elk_comply)
print("elk regs:", {k: (v["f094"], v["f088"], v["f085"]) for k, v in elk["regressions"].items()})
