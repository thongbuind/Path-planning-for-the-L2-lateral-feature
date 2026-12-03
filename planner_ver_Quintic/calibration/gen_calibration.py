#!/usr/bin/env python3
"""Sinh calibration theo đơn vị SI và kiểm giới hạn để biên dịch vào thư viện (PP-ADR-013)."""

import argparse
import math
from pathlib import Path

import yaml

UNITS = {"deg": ("rad", math.pi / 180.0), "ms": ("s", 1e-3)}
BANNER = "Sinh từ planner_ver_Quintic/calibration/gen_calibration.py."


def _si(value: float, unit: str) -> tuple[float, str]:
    si_unit, factor = UNITS.get(unit, (unit, 1.0))
    return float(value) * factor, si_unit


def _f(value: float) -> str:
    return f"{value!r}F"


def generate(params: dict) -> tuple[str, str]:
    header = [f"/* {BANNER} */", "", "#ifndef PP_CALIBRATION_H", "#define PP_CALIBRATION_H", "",
              "#include <stdbool.h>", "#include <stdint.h>", "", "typedef struct {"]
    values, checks = [], []
    for name, spec in params.items():
        value, unit = _si(spec["value"], spec.get("unit", "-"))
        integer = spec.get("integer", False)

        def literal(number: float) -> str:
            if not integer:
                return _f(number)
            if not 0 <= number <= 0xFFFFFFFF or not number.is_integer():
                raise SystemExit(f"{name}: expected a uint32_t value")
            return f"UINT32_C({int(number)})"

        kind = "uint32_t" if integer else "float"
        header.append(f"    {kind} {name}; /* [{unit}] {spec.get('source', '')} */")
        values.append(f"    .{name} = {literal(value)},")
        conditions = [] if integer else [f"isfinite(cal->{name})"]
        for key, op in (("min", ">="), ("max", "<="), ("gt", ">"), ("lt", "<")):
            if key in spec:
                limit, _ = _si(spec[key], spec.get("unit", "-"))
                conditions.append(f"(cal->{name} {op} {literal(limit)})")
        if "gt_param" in spec:
            other = spec["gt_param"]
            if other not in params:
                raise SystemExit(f"{name}: gt_param {other} is not a parameter")
            conditions.append(f"(cal->{name} > cal->{other})")
        if conditions:
            checks.append("    ok = ok && " + " && ".join(conditions) + ";")
    header += ["} pp_calibration_t;", "",
               "extern const pp_calibration_t pp_calibration;", "",
               "bool pp_calibration_check(const pp_calibration_t *cal);", "",
               "#endif", ""]
    source = [f"/* {BANNER} */", "", "#include <math.h>", "#include <stddef.h>", "",
              '#include "pp_calibration.h"', "",
              "const pp_calibration_t pp_calibration = {"] + values + ["};", "",
              "bool pp_calibration_check(const pp_calibration_t *cal)", "{",
              "    bool ok = (cal != NULL);",
              "    if (ok) {"] + ["    " + c for c in checks] + ["    }", "    return ok;", "}", ""]
    return "\n".join(header), "\n".join(source)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    params = yaml.safe_load(args.input.read_text(encoding="utf-8"))["parameters"]
    header, source = generate(params)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "pp_calibration.h").write_text(header, encoding="utf-8")
    (args.out_dir / "pp_calibration.c").write_text(source, encoding="utf-8")


if __name__ == "__main__":
    main()
