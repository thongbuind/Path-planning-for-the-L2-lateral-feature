"""Luồng Workbench cho ca có giao lộ: hình học, phát hiện thô, đèn; ca khác giữ nguyên."""

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from adapters.sil.sil_planner import PlannerLibraries
from eval import live, live_junction as LJ, openx
from sim.sensors.junction_camera import RawFrame
from sim.world import junction_gen as gen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
import junction_fixture as jf  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "build" / "baseline-planner"


@pytest.fixture(scope="module")
def planner(tmp_path_factory):
    if not BASELINE.is_dir():
        pytest.skip("no build/baseline-planner")
    from eval import planner_choice
    return planner_choice.resolve(BASELINE)


def _run(planner, folder, spec=None, **kwargs):
    path = jf.write(folder, spec or gen.JunctionSpec(signals=True), duration=3.0, start_s=100.0, ego_speed=11.0,
                    camera={"level": "clean", "bend_side": "off"}, **kwargs)
    sc = openx.load_scenario(path)
    msgs = []
    h = live.make_harness(sc, planner, 1, emit=msgs.append)
    log = h.run()
    recipe = {}
    return h, sc, log, live.init_message(h, recipe, planner, 1), [m for m in msgs if m.get("type") == "f"]


@pytest.fixture(scope="module")
def junction_run(planner, tmp_path_factory):
    folder = tmp_path_factory.mktemp("jn")
    actors = [("route", dict(name="Cross", roads=["4", "c40s", "2"], s=100, t=-1.75, speed=8.0)),
              ("walker", dict(name="Ped", trajectory=[(0, -20, 150), (1, -20, 150), (3, -20, 140)]))]
    signals = [("g", 1.5, {"sg1": "green"}), ("r", 10, {"sg1": "red"})]
    return _run(planner, folder, actors=actors, signals=signals)


def test_init_has_all_four_legs_and_a_closed_surface(junction_run):
    _, _, _, init, _ = junction_run
    jn = init["jn"]
    legs = {jn["legs"][p[0]] for p in jn["p"]}
    assert {"approach", "exit", "left", "right"} <= legs
    classes = {jn["cls"][p[1]] for p in jn["p"]}
    assert {"lane_line", "edge_line", "centre_line", "stop_line", "crosswalk_bar", "curb", "curb_return"} <= classes
    ring = jn["surf"]
    xs, ys = ring[0::2], ring[1::2]
    # Vòng mặt đường phủ cả bốn nhánh: trải dài theo cả hai trục.
    assert max(xs) - min(xs) > 250 and max(ys) - min(ys) > 250
    assert init["tr"]["kinds"] == ["CAR", "OTHER"]
    assert init["tr"]["dims"][1] == [0.6, 0.6]


def test_surface_is_the_curb_loop_with_open_box(junction_run):
    _, sc, _, init, _ = junction_run
    ring = init["jn"]["surf"]
    pts = list(zip(ring[0::2], ring[1::2]))
    area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    # Bốn nhánh rộng 14 m dài ~131 m, cộng hộp 38 m x 38 m trừ bốn góc bo: khoảng 8 300 m².
    assert 7500 < abs(area) < 9000
    centre = (150.0, 5.3)
    n = 0
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (a[1] > centre[1]) != (b[1] > centre[1]):
            if a[0] + (centre[1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) > centre[0]:
                n += 1
    assert n % 2 == 1  # điểm tâm giao lộ nằm trong vòng


def test_frames_carry_raw_detections_of_every_leg_and_signal_changes(junction_run):
    _, _, _, init, frames = junction_run
    jn = init["jn"]
    raws = [f["raw"] for f in frames if "raw" in f]
    assert raws
    legs = {jn["legs"][d[0]] for _, dets in raws for d in dets}
    assert {"approach", "left", "right"} <= legs
    dets = [d for _, ds in raws for d in ds]
    # Có điểm vào phép fit (used) và phát hiện không vào slot nào, kèm lý do.
    assert any(d[4] >= 0 and d[5] for d in dets)
    assert any(d[4] < 0 and len(d) == 8 for d in dets)
    assert all(len(d[6]) % 2 == 0 and len(d[6]) // 2 <= LJ.RAW_MAX_POINTS for d in dets)
    sg = [f["sg"] for f in frames if "sg" in f]
    assert [s[0][1] for s in sg] == ["g", "r"]
    assert sg[0][0][2] == [["sg1", "green"]]
    assert "sg" in frames[0]


def test_raw_frame_is_transformed_to_world(planner):
    class D:
        leg, klass, guess, confused, bend = "left", "lane_line", "long", False, True
        import numpy as np
        points = np.array([[1.0, 0.0], [2.0, 0.0]], dtype=np.float32)
        used = np.array([True, False])
        slot, reason = -1, "heading"
    frame = RawFrame(5, (D,), ())
    stamp, dets = LJ.raw_part(frame, (10.0, 20.0, math.pi / 2))
    assert stamp == 5
    assert dets == [[2, LJ.CLASSES.index("lane_line"), 0, 2, -1, 1, [10.0, 21.0, 10.0, 22.0], "heading"]]


def test_message_size_per_frame(junction_run):
    _, _, _, init, frames = junction_run
    sizes = [len(json.dumps(f, separators=(",", ":"))) for f in frames]
    base = [len(json.dumps({k: v for k, v in f.items() if k not in ("raw", "sg")}, separators=(",", ":"))) for f in frames]
    extra = [a - b for a, b in zip(sizes, base)]
    print("init bytes", len(json.dumps(init)), "frame mean", sum(sizes) / len(sizes), "extra mean",
          sum(extra) / len(extra), "extra max", max(extra))
    assert len(json.dumps(init["jn"], separators=(",", ":"))) < 60_000
    assert sum(extra) / len(extra) < 4000 and max(extra) < 20_000


# ---------- viewer: chạy scene.js với canvas giả ----------

SMOKE = Path(__file__).with_name("viewer_smoke.js")


def _smoke(tmp_path, lines):
    if shutil.which("node") is None:
        pytest.skip("no node")
    path = tmp_path / "stream.ndjson"
    path.write_text("\n".join(json.dumps(m, default=float) for m in lines), encoding="utf-8")
    out = subprocess.run(["node", str(SMOKE), str(path)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_viewer_draws_a_junction_stream(junction_run, tmp_path):
    _, _, _, init, frames = junction_run
    info = _smoke(tmp_path, [init, *frames])
    assert info["junction"] and info["raw"] > 0 and info["sg"] == 2
    assert info["calls"]["fill"] > 0 and info["calls"]["arc"] > 0


def test_viewer_still_plays_an_old_bundle(junction_run, tmp_path):
    """Bundle định dạng cũ: không có lớp giao lộ (jn ở init, raw và sg ở frame)."""
    _, _, _, init, frames = junction_run
    old_init = {k: v for k, v in init.items() if k != "jn"}
    old_frames = [{k: v for k, v in f.items() if k not in ("raw", "sg")} for f in frames]
    info = _smoke(tmp_path, [old_init, *old_frames])
    assert not info["junction"] and info["frames"] == len(frames) and info["raw"] == 0 and info["sg"] == 0


def test_viewer_sources_parse():
    if shutil.which("node") is None:
        pytest.skip("no node")
    for js in sorted((ROOT / "web" / "simulation" / "js").glob("*.js")):
        subprocess.run(["node", "--check", str(js)], check=True)


def test_viewer_names_for_s44():
    text = (ROOT / "web" / "simulation" / "js" / "ui.js").read_text(encoding="utf-8")
    assert "S44:'Đi thẳng qua ngã tư'" in text
    for name in ("Vạch trái cong ở đầu dải phân cách", "Vạch trái cong dần rồi mất hết vạch", "Như v, vạch phải chập chờn"):
        assert name in text


def test_new_layers_do_not_reach_the_planner(junction_run, planner):
    """Cùng ca, cùng seed: chạy có bộ dựng khung hiển thị (raw, sg, nhãn thật) và chạy trần cho cùng
    behavior checksum, nên các lớp mới không đổi gì ở đầu vào planner."""
    from eval import checksum
    from sim.harness import Harness
    h, sc, log, _, _ = junction_run
    bare = Harness(sc, planner, 1).run()
    assert checksum.behavior_checksum(bare) == checksum.behavior_checksum(log)
