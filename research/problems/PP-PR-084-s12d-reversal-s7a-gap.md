# PP-PR-084 S12 d: DLC giảm lại sau LKA trong mưa; S7 a VP-0: khoảng cách tới xe ngược chiều 0,287 m

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-23 |
| Requirement bị ảnh hưởng | PP-SWR-094, 088 |
| Tái hiện | [20261123-1435-suite-regression-9f2f367](../runs/20261123-1435-suite-regression-9f2f367/report.md): `S12-d-VP-*` seed 1 (094 = 0,117 đến 0,133 m, sáu profile); `S7-a-VP-0-ea43d4a89263` seed 1 (088 = 0,287 m) |

## 1. Hiện tượng

- S12 d là S4b d dưới mưa: LKA trong cua R = 250 m, chỉ còn 0,5 m/s² trong giới hạn LKA, nhiễu camera ban đêm. Không có xe làn bên, nên không thuộc phần PP-TS-030 sửa.
- S7 a VP-0 (xe ngược chiều): khoảng cách ngang nhỏ nhất 0,287 m, dưới 0,3 m. Bộ chỉnh của PP-TS-030 có S7 a đạt; ca hồi quy có hash khác (seed nhiễu khác).

Full 5e4f572 (S12 d chạy 10 seed):

- PP-SWR-094 trượt 12 lượt: seed 1 ở cả sáu profile (0,117 đến 0,133 m); seed 7 ở VP-0, 2, 3, 4, 5 (0,101 đến 0,104 m); seed 4 ở VP-1 (0,170 m). Các seed khác đạt.
- PP-SWR-088 trượt 3 ca S7 a: `VP-0-2a44e41e22f2` 0,282 m, `VP-0-ea43d4a89263` 0,287 m, `VP-1-61a8dc2dcbb6` 0,265 m.

## 2. Nguyên nhân

Chưa phân tích.

## 3. Cách sửa

Chưa làm.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md) | S12 d trượt PP-SWR-094 12 lượt; S7 a trượt PP-SWR-088 3 lượt |
