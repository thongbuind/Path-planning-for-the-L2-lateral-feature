#!/usr/bin/env python3
"""Biên dịch cả planner_ver_Quintic và planner_ver_QP thành mô-đun WebAssembly độc lập."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTERFACES_C = ROOT / "interfaces" / "c"
BRIDGE_C = ROOT / "adapters" / "wasm" / "pp_wasm_bridge.c"
VERSION = "1.0.0"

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

CORE_SOURCES = [
    "core/input.c",
    "core/input_check.c",
    "core/latency.c",
    "core/association.c",
    "core/road.c",
    "core/output.c",
    "core/instance.c",
    "core/feasibility.c",
    "core/path_control.c",
    "core/stitching.c",
    "geometry/pp_math.c",
    "geometry/ref_geometry.c",
    "geometry/lateral_state.c",
    "geometry/quintic.c",
]

SHARED_LCC_SOURCES = [
    "lcc/pp_lcc.c",
    "lcc/source_mode.c",
    "lcc/lateral_target.c",
    "lcc/coast_path.c",
    "lcc/follow.c",
    "lcc/offset.c",
]

LKAELK_SOURCES = [
    "lkaelk/pp_lkaelk.c",
    "lkaelk/selection.c",
    "lkaelk/intervention.c",
    "lkaelk/corridor.c",
    "lkaelk/intervention_path.c",
]


@dataclass(frozen=True)
class PlannerTarget:
    folder: str
    t7_name: str
    output_name: str
    export_name: str
    extra_sources: tuple[str, ...]


TARGETS = (
    PlannerTarget(
        folder="planner_ver_Quintic",
        t7_name="quintic_duration",
        output_name="pp_planner_quintic",
        export_name="createPpPlannerQuintic",
        extra_sources=(
            "lcc/generate.c",
            "lcc/cont_feas.c",
            "generator/quintic_duration.c",
        ),
    ),
    PlannerTarget(
        folder="planner_ver_QP",
        t7_name="qp_jerk_admm_mlp_warmstart",
        output_name="pp_planner_qp",
        export_name="createPpPlannerQp",
        extra_sources=(
            "lcc/plan.c",
            "generator/qp_candidate.c",
            "generator/qp.c",
            "generator/shift.c",
            "generator/mlp_features.c",
            "generator/mlp_infer.c",
        ),
    ),
)


def _git_commit(folder: str) -> str:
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
        ["git", "status", "--porcelain", "--", folder, "interfaces/c", "adapters/wasm"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if dirty.returncode != 0 or dirty.stdout.strip():
        commit += "-dirty"
    return commit


def generate_headers(target: PlannerTarget, gen_dir: Path) -> None:
    planner_dir = ROOT / target.folder
    cal_yaml = planner_dir / "calibration" / "calibration.yaml"
    gen_cal = planner_dir / "calibration" / "gen_calibration.py"
    gen_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [sys.executable, str(gen_cal), "--input", str(cal_yaml), "--out-dir", str(gen_dir)],
        check=True,
    )
    cal_sha = hashlib.sha256(cal_yaml.read_bytes()).hexdigest()[:12]
    commit = _git_commit(target.folder)
    info_text = (
        "/* Sinh từ tools/build_wasm.py. */\n"
        "#ifndef PP_BUILD_INFO_H\n"
        "#define PP_BUILD_INFO_H\n"
        f'#define PP_BUILD_INFO_LCC "pp_lcc {VERSION} commit {commit} calibration {cal_sha} t7 {target.t7_name}"\n'
        f'#define PP_BUILD_INFO_LKAELK "pp_lkaelk {VERSION} commit {commit} calibration {cal_sha}"\n'
        "#endif\n"
    )
    info_path = gen_dir / "pp_build_info.h"
    if not info_path.exists() or info_path.read_text(encoding="utf-8") != info_text:
        info_path.write_text(info_text, encoding="utf-8")


def build_target(target: PlannerTarget, out_dir: Path, check_c_only: bool = False) -> None:
    planner_dir = ROOT / target.folder
    gen_dir = out_dir / "generated" / target.folder
    generate_headers(target, gen_dir)

    src_root = planner_dir / "src"
    rel_sources = [*CORE_SOURCES, *SHARED_LCC_SOURCES, *LKAELK_SOURCES, *target.extra_sources]
    sources = [str(src_root / rel) for rel in rel_sources]
    sources.append(str(gen_dir / "pp_calibration.c"))
    sources.append(str(BRIDGE_C))

    includes = [
        f"-I{INTERFACES_C}",
        f"-I{gen_dir}",
        f"-I{src_root / 'core'}",
        f"-I{src_root / 'geometry'}",
        f"-I{src_root / 'lcc'}",
        f"-I{src_root / 'lkaelk'}",
        f"-I{src_root / 'generator'}",
    ]

    if check_c_only:
        cc = shutil.which("clang") or shutil.which("cc")
        if not cc:
            raise SystemExit("Không tìm thấy clang/cc để kiểm tra biên dịch C.")
        for src in sources:
            subprocess.run(
                [cc, "-std=c11", "-fsyntax-only", "-Wall", "-Wextra", *includes, src],
                check=True,
            )
        print(f"Kiểm tra cú pháp C {target.folder} thành công ({len(sources)} tệp).")
        return

    emcc = shutil.which("emcc")
    if not emcc:
        raise SystemExit(
            "Không tìm thấy emcc (Emscripten). Cài Emscripten (ví dụ: brew install emscripten "
            "hoặc kích hoạt emsdk) rồi chạy lại python3 tools/build_wasm.py."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    out_js = out_dir / f"{target.output_name}.js"
    cmd = [
        emcc,
        "-O2",
        "-std=c11",
        *includes,
        *sources,
        "-lm",
        "-sMODULARIZE=1",
        f"-sEXPORT_NAME={target.export_name}",
        "-sENVIRONMENT=worker,web,node",
        "-sALLOW_MEMORY_GROWTH=1",
        "-sINITIAL_MEMORY=16777216",
        "-sSTACK_SIZE=131072",
        f"-sEXPORTED_FUNCTIONS={','.join(EXPORTED_FUNCTIONS)}",
        "-sEXPORTED_RUNTIME_METHODS=HEAPU8,UTF8ToString",
        "-o",
        str(out_js),
    ]
    subprocess.run(cmd, check=True)
    print(f"Đã tạo WASM planner: {out_js} và {out_dir / (target.output_name + '.wasm')}")


def build(out_dir: Path, check_c_only: bool = False) -> None:
    for target in TARGETS:
        build_target(target, out_dir, check_c_only=check_c_only)


def main() -> None:
    parser = argparse.ArgumentParser(description="Biên dịch Path Planner C (Quintic & QP) sang WebAssembly")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "wasm", help="Thư mục đầu ra")
    parser.add_argument("--check-c-only", action="store_true", help="Chỉ kiểm tra cú pháp C bằng clang/cc")
    args = parser.parse_args()
    build(args.out.resolve(), check_c_only=args.check_c_only)


if __name__ == "__main__":
    main()
