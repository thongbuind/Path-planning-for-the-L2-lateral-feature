"""Run from this repository with its Python dependencies, CMake and Matplotlib."""
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from adapters.sil.sil_planner import PlannerLibraries
from eval import metrics, output_diff, sweep, telemetry
from research.generators.bench import slots
from sim.harness import Harness

BASE = "quintic_duration"
DRIVER = "quintic_ay_sampling"
BUILD = ROOT / "build" / "lab" / "s24b-geometry"
GRID = [(transition, arc) for transition in (8, 14, 20, 32) for arc in (2, 10, 20)]
CONTROL = (20, 10)


def scenario(transition, arc, loop):
    source = sweep.load_run(["S24", "b"], object_list_on_empty_road=True)
    approach, entry, middle, exit_curve, straight = source.segments
    # Compensate on the far straight so road length, cue and starting station stay fixed.
    trailing = straight.length + entry.length + middle.length + exit_curve.length - 2 * transition - arc
    segments = (approach, replace(entry, length=transition), replace(middle, length=arc),
                replace(exit_curve, length=transition), replace(straight, length=trailing))
    return replace(source, segments=segments, loop=loop)


def simulate(geometry, loop, seed):
    logs = {}
    for name in (BASE, DRIVER):
        planner = PlannerLibraries.at(BUILD / name / "build")
        if name == DRIVER:
            planner = telemetry.Recording(planner)
        logs[name] = Harness(scenario(*geometry, loop), planner, seed).run()
    assert len(planner.records) == len(logs[DRIVER].cycles)
    records = np.asarray(planner.records)
    applied = (records[:, 0] > 0) & (records[:, 1] == 0)
    return logs, applied, telemetry.summary(planner.records), records[:, 1].astype(int)


def path_peaks(cycle):
    pts = cycle.lcc_trajectory.points
    t = np.array([p.time_from_start for p in pts])
    ay = np.array([p.longitudinal_velocity_mps**2 * p.curvature for p in pts])
    lag = round(metrics.JERK_WINDOW_S / np.median(np.diff(t)))
    return max(abs(ay)), max(abs((ay[lag:] - ay[:-lag]) / (t[lag:] - t[:-lag])))


def screen(geometry):
    logs, applied, tm, _ = simulate(geometry, "open", 1)
    base, driver = logs[BASE], logs[DRIVER]
    diff = output_diff.compare_runs(output_diff.cycle_outputs(base), output_diff.cycle_outputs(driver))
    assert diff["cycles"] == len(base.cycles) == len(driver.cycles) and diff["digest_mismatch"] == 0
    assert np.array_equal(base.rear, driver.rear)
    gains = []
    for i in np.flatnonzero(applied):
        a, b = base.cycles[i], driver.cycles[i]
        if not all(c.lcc_status.path_valid and c.lcc_trajectory.header.valid for c in (a, b)):
            continue
        a_ay, a_jerk = path_peaks(a)
        b_ay, b_jerk = path_peaks(b)
        gains.append(dict(t_us=a.t0_us, ay_gain=a_ay - b_ay, jerk_delta=b_jerk - a_jerk))
    qualified = [g["ay_gain"] for g in gains if g["ay_gain"] >= 0.05 and g["jerk_delta"] <= 0.10]
    row = dict(transition_m=geometry[0], arc_m=geometry[1], seed=1, applied=int(applied.sum()),
               t7_cycles=tm["cycles"], fallback=tm["fallback_codes"], qualified=len(qualified),
               sum_qualified_gain=sum(qualified), compared=diff, applied_path_deltas=gains)
    print("open", geometry, "applied", row["applied"], "qualified", len(qualified), flush=True)
    return row


def vehicle_trace(log):
    t = np.asarray(log.t_us) * 1e-6
    dt = np.median(np.diff(t))
    sos = butter(metrics.R79_FILTER_ORDER, metrics.R79_FILTER_HZ, fs=1 / dt, output="sos")
    ay, _ = sosfilt(sos, log.a_y, zi=sosfilt_zi(sos) * log.a_y[0])
    stations, offsets = [], []
    hint = None
    for x, y, _ in log.rear:
        p = log.road.project(x, y, hint)
        hint = p.s
        stations.append(p.s)
        offsets.append(p.d)
    cycle_t = np.array([c.t0_us for c in log.cycles]) * 1e-6
    driving = metrics._cycle_mask_at(t, cycle_t, np.array([metrics._hwa(c) for c in log.cycles]))
    return dict(t=t, s=np.array(stations), d=np.array(offsets), ay=ay, active=driving)


def closed(geometry, seed, open_stations, save=False):
    logs, applied, tm, codes = simulate(geometry, "closed", seed)
    row = dict(transition_m=geometry[0], arc_m=geometry[1], seed=seed,
               applied=int(applied.sum()), t7_cycles=tm["cycles"], fallback=tm["fallback_codes"])
    arrays = {}
    scope = sweep.scope_of(sweep.load_suite("PP-T7"), ["S24", "b"])
    for name, log in logs.items():
        result = metrics.evaluate(log)
        targets = {t.id: t.value for t in result.targets}
        trace = vehicle_trace(log)
        peak_idx = np.argmax(np.where(trace["active"], abs(trace["ay"]), -np.inf))
        row[name] = dict(ay=targets["PP-SWR-068"], jerk=targets["PP-SWR-069"], dlc=targets["PP-SWR-070"],
                         peak_s=float(trace["s"][peak_idx]), driving_cycles=result.info["lcc_driving_cycles"],
                         failed=sorted({c.id for c in result.criteria if c.id in scope and c.applicable and not c.passed}))
        assert np.isclose(abs(trace["ay"][peak_idx]), row[name]["ay"], rtol=1e-9)
        arrays.update({name+"_"+k: v for k, v in trace.items()})
        if name == DRIVER:
            cycle_t = np.array([c.t0_us for c in log.cycles]) * 1e-6
            cycle_s = np.interp(cycle_t, trace["t"], trace["s"])
            row["at_open_activations"] = []
            for station in open_stations:
                nearest = np.abs(cycle_s - station).argmin()
                row["at_open_activations"].append(dict(open_s=station, closed_s=cycle_s[nearest],
                                                      fallback=int(codes[nearest])))
            marks_t = np.array([c.t0_us * 1e-6 for c, use in zip(log.cycles, applied) if use])
            arrays["applied_t"] = marks_t
            arrays["applied_s"] = np.interp(marks_t, trace["t"], trace["s"])
            row["applied_stations_m"] = arrays["applied_s"].tolist()
    if save:
        np.savez_compressed(OUT / f"closed-seed-{seed}.npz", **arrays)
    print("closed", geometry, seed, "applied", row["applied"], flush=True)
    return row


def open_detail(geometry, row):
    logs, applied, _, _ = simulate(geometry, "open", 1)
    log = logs[DRIVER]
    trace = vehicle_trace(log)
    times = [c.t0_us * 1e-6 for c, on in zip(log.cycles, applied) if on]
    stations = np.interp(times, trace["t"], trace["s"]).tolist()
    if row["applied_path_deltas"]:
        best = max(row["applied_path_deltas"], key=lambda g: g["ay_gain"])
        i = next(i for i, c in enumerate(log.cycles) if c.t0_us == best["t_us"])
        paths = {}
        for name, run in logs.items():
            pts = run.cycles[i].lcc_trajectory.points
            paths[name] = dict(t=[p.time_from_start for p in pts], y=[p.pose.y for p in pts],
                               ay=[p.longitudinal_velocity_mps**2 * p.curvature for p in pts])
        row["example"] = dict(**best, paths=paths)
    return stations


def main():
    for name, config in [(BASE, {"PP_T7": BASE}), (DRIVER, {"PP_T7": "lab", "PP_T7_LAB": DRIVER,
                                                          "PP_T7_TELEMETRY": "ON"})]:
        config["Python3_EXECUTABLE"] = sys.executable
        sweep._build(sweep.CalSet(name, {}, tuple(config.items())), BUILD / name)
    workers = min(2, slots.total())
    with slots.hold(workers, "S24b geometry"):
        with ProcessPoolExecutor(workers) as pool:
            rows = list(pool.map(screen, GRID))
        # Count final-path gains surviving T4/T10, then their sum, then activations.
        best = max(rows, key=lambda r: (r["qualified"], r["sum_qualified_gain"], r["applied"]))
        selected = (best["transition_m"], best["arc_m"])
        print("selected", selected, flush=True)
        stations = open_detail(selected, best)
        closed_rows = [closed(case, seed, stations if case == selected else [], save=case == selected)
                       for case in dict.fromkeys([CONTROL, selected]) for seed in (1, 2)]
    report = dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  base=BASE, driver=DRIVER, speed_mps=20, radius_m=180, entry_s_m=200, profile="VP-0",
                  selected=selected, open_rows=rows, closed_rows=closed_rows)
    (OUT / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    from plot import plot
    plot(OUT, report)


if __name__ == "__main__":
    main()
