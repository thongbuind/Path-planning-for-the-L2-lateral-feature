# PP-PR-089 F12 g, F21 a và d lúc LKA, ELK: trượt PP-SWR-030; chưa rõ lỗi ở planner hay bên chấm

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | PP-SWR-030; liên quan 045, 145, 147 |
| Tái hiện | [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md): seed 1, 12 lượt: `F12-g-S4a_at_lka_*`, `F12-g-S5a_at_elk_*` (4 lượt); `F21-a-*`, `F21-d-*` lúc LKA, ELK (8 lượt). Có từ [40cc22b](../runs/20261117-2048-suite-full-40cc22b/report.md); regression không chứa các ca này |

## 1. Hiện tượng

- F12 g (FunctionRequests ngừng 1 s trong lúc can thiệp): bên chấm ghi `có REQUEST nhưng thiếu path can thiệp hợp lệ`. PP-SWR-048 đạt.
- F21 a, d (mất hai vạch làn mình, còn biên khác): 399 đến 462 chu kỳ chức năng đang lái khác chức năng chọn theo PP-SWR-030, từ 5,45 đến 6,05 s. PP-SWR-147 đạt.

## 2. Nguyên nhân

Chưa phân tích log. Hai giả thuyết nằm ở bên chấm, cần kiểm trước khi sửa planner:

- F12 g: phép kiểm trong `eval/metrics.py` tính mọi chu kỳ phase ACTIVE mà path không hợp lệ, và mọi REQUEST không có đoạn can thiệp. PP-SWR-145 lại đòi planner dừng khi FunctionRequests quá timeout, PP-SWR-045 cấm bắt đầu lại trước khi state rời REQUEST rồi quay lại. Cùng dạng với [PP-PR-053](PP-PR-053-eval-030-ignores-045.md).
- F21: `expected_outcome = drive` của ca lỗi được dùng cho cả ca LKA, ELK. PP-ASM-027 chỉ nói LCC planner đi theo tâm làn suy ra khi mất hai vạch. Cần xác định SRS có đòi LKA, ELK tiếp tục can thiệp trong tình huống này không.

## 3. Cách sửa

Chưa làm. Nếu bên chấm sai thì sửa theo SRS, không theo hành vi planner. Nếu SRS chưa quy định thì đưa câu hỏi về SRS.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
