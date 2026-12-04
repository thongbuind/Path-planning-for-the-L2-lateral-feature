#!/usr/bin/env python3
"""Đóng gói mã nguồn Python (interfaces, adapters, sim, eval, benchmark) thành py-bundle.zip cho trình duyệt."""

from __future__ import annotations

import argparse
import json
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PACKAGE_DIRS = [
    "interfaces",
    "adapters",
    "sim",
    "eval",
    "execution",
    "benchmark/scenarios",
    "benchmark/faults",
    "benchmark/roads",
    "benchmark/combinations",
]

EXTRA_FILES = [
    "planner_ver_Quintic/calibration/calibration.yaml",
    "planner_ver_QP/calibration/calibration.yaml",
]

EXCLUDE_FILES = {
    "eval/presentation.py",
}

EXCLUDE_PARTS = {"__pycache__", ".pytest_cache", ".git", ".DS_Store"}


def _should_skip(rel: Path) -> bool:
    if any(part in EXCLUDE_PARTS for part in rel.parts):
        return True
    if rel.suffix == ".pyc" or rel.name == ".DS_Store":
        return True
    rel_posix = rel.as_posix()
    if rel_posix in EXCLUDE_FILES:
        return True
    if rel_posix.startswith("adapters/wasm/"):
        return True
    return False


def pack_bundle(out_zip: Path) -> int:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel_dir in PACKAGE_DIRS:
            base = ROOT / rel_dir
            if not base.exists():
                continue
            for path in sorted(base.rglob("*")):
                if not path.is_file():
                    continue
                rel = path.relative_to(ROOT)
                if _should_skip(rel):
                    continue
                zf.write(path, arcname=rel.as_posix())
                count += 1
        for rel_file in EXTRA_FILES:
            path = ROOT / rel_file
            if path.is_file():
                zf.write(path, arcname=rel_file)
                count += 1
    return count


def try_write_catalog(out_json: Path) -> bool:
    sys.path.insert(0, str(ROOT))
    try:
        import numpy  # noqa: F401
        import yaml  # noqa: F401
        from eval import live

        # Giảm bớt lỗi khi chưa build thư viện native: eval.live.catalog() tự fallback pp.
        cat = live.catalog()
        if isinstance(cat.get("pp"), str) and cat["pp"].startswith("không đọc được"):
            cat["pp"] = "pp_lcc 0.3.0 wasm | pp_lkaelk 0.3.0 wasm"
        out_json.write_text(json.dumps(live.sanitize(cat), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        return True
    except Exception:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Đóng gói py-bundle.zip cho GitHub Pages")
    parser.add_argument("--out", type=Path, required=True, help="Thư mục đầu ra (ví dụ web/dist/simulation/wasm)")
    parser.add_argument("--skip-catalog", action="store_true", help="Không tạo catalog.json tĩnh")
    args = parser.parse_args()

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / "py-bundle.zip"
    count = pack_bundle(zip_path)
    size_kb = os.path.getsize(zip_path) / 1024.0
    print(f"Đã đóng gói {count} tệp vào {zip_path} ({size_kb:.1f} KB)")
    if not args.skip_catalog:
        cat_path = out_dir / "catalog.json"
        if try_write_catalog(cat_path):
            print(f"Đã tạo danh mục tĩnh: {cat_path}")
        else:
            print("Bỏ qua catalog.json tĩnh (Python hiện tại chưa có PyYAML); trình duyệt sẽ lấy danh mục từ Pyodide.")


if __name__ == "__main__":
    main()
