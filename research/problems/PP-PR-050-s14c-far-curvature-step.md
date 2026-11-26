# PP-PR-050 S14 c: độ cong đầu xa của path đổi trong một chu kỳ

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-14 |
| Requirement bị ảnh hưởng | PP-SWR-100 |
| Tái hiện | [20261114-1952-suite-regression-0776bad](../runs/20261114-1952-suite-regression-0776bad/report.md): S14 c, mọi profile, seed 1; có từ [20261114-1021-suite-regression-d7ed84c](../runs/20261114-1021-suite-regression-d7ed84c/report.md) |

## 1. Hiện tượng

- PP-SWR-100 0,141 m tại 12,36 s ở cả 6 lượt; giá trị như ở d7ed84c.
- Log VP-0: một chu kỳ duy nhất, độ cong điểm cuối 0,00494 → 0,00449 1/m, lệch lớn nhất ở t = 2,9 s; chu kỳ sau lại ≤ 0,05 m.

**Nặng hơn ở 5e4f572:** sáu ca S14 c (VP-0 đến VP-5, seed 1) trượt PP-SWR-100, tỉ số lệch ngang trên ngưỡng 1,58 đến 1,64 tại 12,36 s. Cùng ca ở [9f2f367](../runs/20261123-1435-suite-regression-9f2f367/report.md) đạt với tỉ số 0,37 đến 0,38. Sáu ca S14 c khác đạt ở cả hai lần (0,11 lên 0,14 đến 0,15). Nghi commit `05102d4`, chưa phân tích.

## 2. Nguyên nhân

Chưa phân tích. Giả thuyết: lần T10 kiểm lại sau T4 cắt phần xa khi tốc độ của LongitudinalPlan đổi (S14 c có ACC đọc LateralLimits và xe khác lấn làn).

## 3. Cách sửa

Phân tích log: tốc độ trong Trajectory và lần cắt của T10 tại chu kỳ đó.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md) | Trượt: S14 c 6 lượt PP-SWR-100, tỉ số 1,58 đến 1,64 |
