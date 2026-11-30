# PP-PR-074 Vào lại FOLLOW chậm sau lỗi LeadTarget

| Mục | Nội dung |
|---|---|
| Trạng thái | F25 c, e đã sửa 2026-11-26; F25 d do M2 (nhiễu ×3); lần quét P4 không cho thấy khác biệt, giữ `trail_fit_max` |
| Mở ngày | 2026-11-18 |
| Requirement bị ảnh hưởng | PP-SWR-170 |
| Tái hiện | [20261118-1546-suite-regression-edb02b8](../runs/20261118-1546-suite-regression-edb02b8/report.md) |

## 1. Hiện tượng

F25: PP-SWR-170 trượt 8 lần.

## 2. Nguyên nhân

Giả thuyết, chưa xác nhận bằng trace: sau lỗi, điều kiện M1, M2 và độ dài vết chưa đạt ngay ở chu kỳ bên chấm coi là đủ điều kiện.

## 3. Cách sửa

Đã giữ vết qua frame lỗi (e3158a5), giảm từ 14 xuống 8. Phần còn lại cần xem bên chấm có nên tính M1, M2 không.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| 20261118-2030-suite-regression-e3158a5 | Còn trượt, mức MINOR |
| [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md) | F25 c, e đạt PP-SWR-170 ở 6/6 lượt; F25 d còn trượt 3 lượt (M2 dưới nhiễu ×3) |
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | F25 d trên S22 a: PP-SWR-170 trượt 3 lượt (VP-0, 1, 5), MINOR; F25 d còn lại không trượt |

## Phân tích 2026-11-26

Lần chạy nháp, đọc lý do từ chối trong planner:

| Ca | Lý do planner không vào lại FOLLOW |
|---|---|
| F25 c, e, VP-5 | M1: path lệch tâm làn gốc 0,20 đến 0,23 m so với giới hạn 0,20 m ở các điểm xa (2,3 đến 3,0 s) |
| F25 d | M2: sai số khớp vết 0,55 đến 0,93 m, trên `trail_fit_max` = 0,4 m |

M1 dùng định nghĩa Lệch ngang của path của Software Requirements Specification, đo trên đoạn 0–1 s. Planner kiểm cả 3 s. Đã sửa về 0–1 s, giới hạn giữ nguyên.
