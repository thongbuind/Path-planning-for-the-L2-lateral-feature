# PP-PR-089 F12 g, F21 a và d lúc LKA, ELK: bên chấm tính sai PP-SWR-030

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa bên chấm; chờ lần chạy chính thức |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | PP-SWR-030; liên quan 045, 145, 147 |
| Tái hiện | [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md): seed 1, 12 lượt: `F12-g-S4a_at_lka_*`, `F12-g-S5a_at_elk_*` (4 lượt); `F21-a-*`, `F21-d-*` lúc LKA, ELK (8 lượt). Có từ [40cc22b](../runs/20261117-2048-suite-full-40cc22b/report.md); regression không chứa các ca này |

## 1. Hiện tượng

- F12 g (FunctionRequests ngừng 1 s trong lúc can thiệp): bên chấm ghi `có REQUEST nhưng thiếu path can thiệp hợp lệ`. PP-SWR-048 đạt.
- F21 a, d (mất hai vạch làn mình, còn biên khác): 399 đến 462 chu kỳ chức năng đang lái khác chức năng chọn theo PP-SWR-030, từ 5,45 đến 6,05 s. PP-SWR-147 đạt.

## 2. Nguyên nhân

Bên chấm sai ở cả hai nhóm. Đã chạy lại từng ca và đọc trạng thái từng chu kỳ.

| Nhóm | Quan sát | Requirement planner làm đúng | Bên chấm sai ở đâu |
|---|---|---|---|
| F12 g | LKA đang ACTIVE, FunctionRequests ngừng 1 s: planner ngắt LKA; sau khi có lại, state vẫn REQUEST và planner không bắt đầu lại | PP-SWR-145, 045 | Đòi path cho cửa sổ REQUEST sau khoảng mất |
| F21 a, d | LKA, ELK đang ACTIVE, mất cả hai vạch làn mình: planner ngắt can thiệp (PP-SWR-047 không có vi phạm) | PP-SWR-047 | Phép chấm PP-SWR-030 đòi tiếp tục can thiệp |

## 3. Cách sửa

Sửa `eval/metrics.py` theo requirement, không theo hành vi planner:

- Cửa sổ REQUEST nối tiếp sau khi mất FunctionRequests mà state chưa rời REQUEST: không đòi path (PP-SWR-045).
- Khi chỉ còn biên ngoài làn đang chạy: PP-SWR-030 không đòi LKA, ELK; planner còn giữ LKA thì vẫn bị tính. Chu kỳ có ELK mép đường không chấm, vì PP-SWR-047 cho phép nhưng không bắt buộc.
- Thêm 4 test trong `tests/eval/`. Hai test của lỗi trượt trên bản cũ, hai test đối chứng đạt trên cả hai bản.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| Lần chạy nháp 2026-11-26, cây làm việc chưa commit | 12 ca F12 g và F21 a, d lúc LKA, ELK không còn trượt |
| [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md) | F21 a, d đạt PP-SWR-030 và 147. Các ca ghép lên LKA, ELK chỉ có trong full, chưa xác nhận |
