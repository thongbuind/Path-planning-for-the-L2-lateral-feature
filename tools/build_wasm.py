#!/usr/bin/env python3
"""Biên dịch pp_lcc và pp_lkaelk thành mô-đun WebAssembly độc lập (build/wasm/pp_planner.{js,wasm})."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANNER_DIR = ROOT / "planner"
INTERFACES_C = ROOT / "interfaces" / "c"
BRIDGE_C = ROOT / "adapters" / "wasm" / "pp_wasm_bridge.c"
CALIBRATION_YAML = PLANNER_DIR / "calibration" / "calibration.yaml"
GEN_CALIBRATION = PLANNER_DIR / "calibration" / "gen_calibration.py"

VERSION = "0.3.0"
T7_NAME = "quintic_duration"
T7_HEADER = "generators/quintic_duration.h"

C_SOURCES = [
    "pp_math.c",
    "input_check.c",
    "latency.c",
    "reference_line.c",
    "curvature.c",
    "road_estimator.c",
    "stitching.c",
    "feasibility.c",
    "lateral_state.c",
    "output.c",
    "pp_core.c",
    "offset.c",
    "follow.c",
    "generators/t7_common.c",
    "generators/quintic.c",
    "generators/quintic_duration.c",
    "curve_preview.c",
    "lane_history.c",
    "selection.c",
    "intervention.c",
    "pp_lcc.c",
    "pp_lkaelk.c",
]

# Khớp mặc định của planner/cmake/build_planner.cmake (PP-TS-036 V6).
COMPILE_DEFINES = [
    "-DPP_USE_ROAD_ESTIMATOR=1",
    "-DPP_T5_YAW_MODE=1",
]

EXPORTED_FUNCTIONS = [
    "_pp_wasm_alloc",
    "_pp_wasm_free",
    "_pp_wasm_sizes",
    "_pp_wasm_lcc_state_size",
    "_pp_wasm_lcc_init",
    "_pp_wasm_lcc_step",
    "_pp_wasm_lcc_version",
    "_pp_wasm_lkaelk_state_size",
    "_pp_wasm_lkaelk_init",
    "_pp_wasm_lkaelk_step",
    "_pp_wasm_lkaelk_version",
]


def _git_commit() -> str:
    res = subprocess.run(
        ["git", "rev-parse", "--short=12", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    commit = res.stdout.strip() if res.returncode == 0 else ""
    if not commit:
        return "unknown"
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--", "planner", "interfaces/c"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if dirty.returncode != 0 or dirty.stdout.strip():
        commit += "-dirty"
    return commit


def generate_headers(gen_dir: Path) -> None:
    gen_dir.mkdir(parents=True, exist_ok=True)
    t7_path = gen_dir / "pp_t7_selected.h"
    t7_text = (
        f"/* Sinh từ tools/build_wasm.py: T7 của LCC là {T7_NAME}. */\n"
        f'#include "{T7_HEADER}"\n'
    )
    if not t7_path.exists() or t7_path.read_text(encoding="utf-8") != t7_text:
        t7_path.write_text(t7_text, encoding="utf-8")

    subprocess.run(
        [sys.executable, str(GEN_CALIBRATION), "--input", str(CALIBRATION_YAML), "--out-dir", str(gen_dir)],
        check=True,
    )

    cal_sha = hashlib.sha256(CALIBRATION_YAML.read_bytes()).hexdigest()[:12]
    commit = _git_commit()
    info_text = (
        "/* Sinh từ tools/build_wasm.py. */\n"
        "#ifndef PP_BUILD_INFO_H\n"
        "#define PP_BUILD_INFO_H\n"
        f'#define PP_BUILD_INFO_LCC "pp_lcc {VERSION} commit {commit} calibration {cal_sha} t7 {T7_NAME}"\n'
        f'#define PP_BUILD_INFO_LKAELK "pp_lkaelk {VERSION} commit {commit} calibration {cal_sha}"\n'
        "#endif\n"
    )
    info_path = gen_dir / "pp_build_info.h"
    if not info_path.exists() or info_path.read_text(encoding="utf-8") != info_text:
        info_path.write_text(info_text, encoding="utf-8")


def build(out_dir: Path, check_c_only: bool = False) -> None:
    gen_dir = out_dir / "generated"
    generate_headers(gen_dir)

    sources = [str(PLANNER_DIR / "src" / rel) for rel in C_SOURCES]
    sources.append(str(gen_dir / "pp_calibration.c"))
    sources.append(str(BRIDGE_C))

    includes = [
        f"-I{INTERFACES_C}",
        f"-I{PLANNER_DIR / 'src'}",
        f"-I{gen_dir}",
    ]

    if check_c_only:
        cc = shutil.which("clang") or shutil.which("cc")
        if not cc:
            raise SystemExit("Không tìm thấy clang/cc để kiểm tra biên dịch C.")
        for src in sources:
            subprocess.run(
                [cc, "-std=c11", "-fsyntax-only", "-Wall", "-Wextra", *COMPILE_DEFINES, *includes, src],
                check=True,
            )
        print(f"Kiểm tra cú pháp C thành công ({len(sources)} tệp).")
        return

    emcc = shutil.which("emcc")
    if not emcc:
        raise SystemExit(
            "Không tìm thấy emcc (Emscripten). Cài Emscripten (ví dụ: brew install emscripten "
            "hoặc kích hoạt emsdk) rồi chạy lại python3 tools/build_wasm.py."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    out_js = out_dir / "pp_planner.js"
    cmd = [
        emcc,
        "-O2",
        "-std=c11",
        *COMPILE_DEFINES,
        *includes,
        *sources,
        "-lm",
        "-sMODULARIZE=1",
        "-sEXPORT_NAME=createPpPlanner",
        "-sENVIRONMENT=worker,web,node",
        "-sALLOW_MEMORY_GROWTH=1",
        "-sINITIAL_MEMORY=16777216",
        f"-sEXPORTED_FUNCTIONS={','.join(EXPORTED_FUNCTIONS)}",
        "-sEXPORTED_RUNTIME_METHODS=HEAPU8,UTF8ToString",
        "-o",
        str(out_js),
    ]
    subprocess.run(cmd, check=True)
    print(f"Đã tạo WASM planner: {out_js} và {out_dir / 'pp_planner.wasm'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Biên dịch Path Planner C sang WebAssembly")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "wasm", help="Thư mục đầu ra")
    parser.add_argument("--check-c-only", action="store_true", help="Chỉ kiểm tra cú pháp C bằng clang/cc")
    args = parser.parse_args()
    build(args.out.resolve(), check_c_only=args.check_c_only)


if __name__ == "__main__":
    main()
