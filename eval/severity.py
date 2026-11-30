"""Mức độ lỗi lấy từ cột Type trong SRS theo SQTS 8.4."""

import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRS = ROOT / "docs" / "vi" / "path-planner-software-requirements-specification.md"

BLOCKER, MAJOR, MINOR = "BLOCKER", "MAJOR", "MINOR"
ORDER = {BLOCKER: 0, MAJOR: 1, MINOR: 2, None: 3}
EXECUTION_FAULT = "execution"

_ROW = re.compile(r"^\|\s*(PP-SWR-\d{3})\s*\|(.*)\|\s*$")


@lru_cache(maxsize=None)
def requirement_types(path: Path = SRS) -> dict[str, str]:
    types = {}
    header = None
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "ID":
            header = cells
            continue
        match = _ROW.match(line.strip())
        if match and header and "Type" in header:
            types[match.group(1)] = cells[header.index("Type")]
    return types


_CODE = r"\b([SFQ]\d+[a-z]?)\b"
_REFERENCE = re.compile(_CODE + r"(?: \(([^()]*)\))?")
_VARIANTS = re.compile(r"[a-z](?:[–-][a-z])?(?:,\s*[a-z](?:[–-][a-z])?)*")


def _variant_list(detail: str) -> frozenset[str] | None:
    if not _VARIANTS.fullmatch(detail):
        return None
    variants = set()
    for item in detail.split(","):
        item = item.strip()
        variants.update(chr(letter) for letter in range(ord(item[0]), ord(item[-1]) + 1))
    return frozenset(variants)


@lru_cache(maxsize=None)
def verification(path: Path = SRS) -> dict[str, tuple[dict[str, frozenset[str] | None], bool, bool]]:
    out = {}
    header = None
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "ID":
            header = cells
            continue
        match = _ROW.match(line.strip())
        if match and header and "Kiểm chứng" in header:
            cell = cells[header.index("Kiểm chứng")]
            refs: dict[str, frozenset[str] | None] = {}
            for code, detail in _REFERENCE.findall(cell):
                variants = _variant_list(detail)
                if code in refs:
                    previous = refs[code]
                    variants = None if previous is None or variants is None else previous | variants
                refs[code] = variants
            # Giữ phạm vi hiện có của mã nằm trong mô tả hoặc chỉ dẫn ca chủ.
            for code in re.findall(_CODE, cell):
                refs.setdefault(code, None)
            out[match.group(1)] = (refs, "mọi kịch bản" in cell, "mọi lỗi" in cell)
    return out


def _in_scope(rid, refs, every, every_fault, family, anchor, designed):
    if every or (every_fault and family.startswith("F")):
        return True
    if family not in refs:
        return False
    variants = refs[family]
    if anchor is None or variants is None or anchor in variants:
        return True
    # Biến thể trong ngoặc là ca được thiết kế để thử requirement, không miễn trừ quy tắc an toàn hay
    # pháp lý cho biến thể khác. Chỉ requirement MINOR mới thu hẹp theo biến thể.
    return not designed and level(rid) in (BLOCKER, MAJOR)


def srs_scope(family: str, anchor: str | None = None, *, designed: bool = False) -> set[str]:
    """Phạm vi chấm kết luận. `designed=True` trả các biến thể được thiết kế cho requirement, dùng cho độ phủ."""
    return {rid for rid, (refs, every, every_fault) in verification().items()
            if _in_scope(rid, refs, every, every_fault, family, anchor, designed)}


def safety_goals(check_id: str) -> list[str]:
    kind = requirement_types().get(check_id, "")
    return [w.strip() for w in kind.split(",") if w.strip().startswith("SG-")]


def level(check_id: str) -> str | None:
    """C3 chỉ ảnh hưởng cờ Tích hợp được; performance target không có mức lỗi."""
    if check_id == EXECUTION_FAULT or check_id.startswith(("C1.", "C2.")):
        return BLOCKER
    if check_id.startswith("C3."):
        return None
    kind = requirement_types().get(check_id)
    if kind is None:
        raise KeyError(f"{check_id} is not in the Software Requirements Specification")
    words = {w.strip() for w in kind.split(",")}
    if "Safety" in words or "Interface" in words or any(w.startswith("SG-") for w in words):
        return BLOCKER
    if "Regulatory" in words:
        return MAJOR
    if "Functional" in words:
        return MINOR
    return None
