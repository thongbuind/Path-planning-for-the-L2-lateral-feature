"""Ghi phiên bản simulator và trạng thái validation của từng model theo Simulation Handbook
(SIM-REQ-121).
"""

from dataclasses import dataclass

from eval import checksum
from eval.report_strings import translate
from execution import bundle

HANDBOOK = "docs/vi/simulation-handbook.md"
NOT_VALIDATED = "Chưa validation: không có dữ liệu xe thật"
NOT_VALIDATED_STAND_IN = "Chưa validation: stand-in theo đặc tả, không có khối thật để đối chiếu"


@dataclass(frozen=True)
class Model:
    id: str          # ID cũng là hậu tố của anchor hb-model-<id> trong Simulation Handbook.
    name: str
    validation: str
    validated: bool = False

    @property
    def anchor(self) -> str:
        return f"hb-model-{self.id}"


MODELS = (
    Model("vehicle", "Mô hình xe (bicycle, lốp tuyến tính, sáu vehicle profile)", NOT_VALIDATED),
    Model("controller", "Lateral Controller và EPS chạy thử", NOT_VALIDATED_STAND_IN),
    Model("acc", "ACC chạy thử", NOT_VALIDATED_STAND_IN),
    Model("adas", "Tài xế và Chức năng ADAS chạy thử", NOT_VALIDATED_STAND_IN),
    Model("arbitrator", "Arbitrator chạy thử (PP-ASM-022)", NOT_VALIDATED_STAND_IN),
    Model("camera", "Camera và lane model", NOT_VALIDATED),
    Model("objects", "Cảm biến đối tượng và traffic", NOT_VALIDATED),
    Model("timing", "Đồng hồ ECU, kênh truyền, lỗi timing", NOT_VALIDATED),
    Model("faults", "Fault injector", "Không áp dụng: không phải mô hình vật lý; kiểm bằng fault_hits và NEVER_S"),
)


def simulator_info(git: dict | None = None) -> dict:
    git = git or {}
    return {"commit": git.get("commit"), "dirty": git.get("dirty"),
            "checksum_version": checksum.VERSION, "bundle_schema": bundle.SCHEMA, "handbook": HANDBOOK,
            "models": [{"id": m.id, "name": m.name, "validation": m.validation, "validated": m.validated}
                       for m in MODELS]}


def simulator_text(info: dict | None = None, *, lang="vi") -> str:
    if info is None:
        from eval import provenance  # Import muộn vì provenance cũng import mô-đun này.
        info = simulator_info(provenance.git_state())
    commit = (info.get("commit") or "")[:7]
    version = (commit + ("-dirty" if info.get("dirty") else "")) if commit else translate(lang, "không có git")
    models = info.get("models") or []
    validated = sum(bool(m.get("validated")) for m in models)
    state = (translate(lang, "{validated}/{total} model đã validation", validated=validated, total=len(models)) if validated
             else translate(lang, "chưa model nào trong {total} model được validation với dữ liệu thật", total=len(models)))
    return translate(lang,
                     "commit {version} (simulator và bên chấm), {checksum}, {schema}; {state} (Simulation Handbook mục 9, 15)",
                     version=version, checksum=info.get("checksum_version"), schema=info.get("bundle_schema"), state=state)
