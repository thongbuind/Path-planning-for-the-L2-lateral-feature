# PP-PR-044 F02 e lúc LKA đang lái: LKA tiếp tục trên lane model nhảy, xe sang phía đối diện

| Mục | Nội dung |
|---|---|
| Trạng thái | Còn mở. Lỗi c0 giữ lâu hơn `T_confirm` được nhận như thay đổi thật, planner không phân biệt được |
| Mở ngày | 2026-11-14 |
| Requirement bị ảnh hưởng | PP-SWR-085; liên quan 121, 030 |
| Tái hiện | [20261114-1021-suite-regression-d7ed84c](../runs/20261114-1021-suite-regression-d7ed84c/report.md): F02-e-S4a_at_lka_activep0.2, VP-3, seed 1 |

## 1. Hiện tượng

| Lần chạy | Kết quả |
|---|---|
| 20261113-2341-suite-regression-1014d20 | LKA bị bỏ giữa chừng: trượt 030 (39 chu kỳ), 084 (−0,15 m), 090 |
| 20261114-1021-suite-regression-d7ed84c | LKA chạy tới COMPLETED, nhưng DLC phía đối diện −0,104 m: trượt 085 |

- Lỗi mới duy nhất trong phạm vi của lần chạy d7ed84c so với 1014d20.

**ELK ở full 5e4f572:** hiện tượng tương tự trên ELK, seed 1.

- `F02-e-S5a_at_elk_activep0.2-VP-5-ea248f5486c3`: PP-SWR-086 trượt, DTLE −0,338 m (ngưỡng −0,3 m); kèm PP-SWR-084, 090. Ở [40cc22b](../runs/20261117-2048-suite-full-40cc22b/report.md), ca cùng mã trượt PP-SWR-090, không trượt 086.
- `F02-e-S5a_at_elk_activep0-VP-4-4045ac31c3f6`: PP-SWR-084, 090.
- Hai ca LKA trên S4a trượt PP-SWR-084, 090 với giá trị như ở [9f2f367](../runs/20261123-1435-suite-regression-9f2f367/report.md).
- Chưa phân tích ca ELK; chưa biết có cùng nguyên nhân với phần LKA hay không.

## 2. Nguyên nhân

Chưa phân tích hết. Đã tách:

| Thư viện | PP-SWR-085 | a_y lớn nhất path LKA |
|---|---|---|
| d7ed84c | −0,104 m | 1,11 m/s² |
| d7ed84c, tắt bản sửa PP-PR-041 (lần chạy nháp) | −0,519 m | 1,34 m/s² |

- Không do PP-PR-041: bỏ bản sửa đó thì trượt nặng hơn.
- Xuất hiện cùng bản sửa PP-PR-037 (giữ can thiệp khi F02). Giả thuyết: c0 nhảy 0,3–1,0 m lúc LKA đang lái, path can thiệp lấy mẫu trên reference line đã dời, nên kéo xe về phía đối diện.

## 3. Cách sửa

Chưa quyết. Cần xem log: T2 có nhận bước nhảy (k_jump) không, và reference line của path can thiệp có dời theo c0 không.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| 20261118-2030-suite-regression-e3158a5 | F02 e còn trượt PP-SWR-051 (VP-5), 084, 090 |
| [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md) | F02 e: ELK VP-5 trượt PP-SWR-086 (−0,338 m); bốn lượt LKA, ELK trượt PP-SWR-084, 090 |
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | F02 e (lưới full): PP-SWR-094 trượt 4 lượt (0,361 đến 0,639 m), PP-SWR-084 trượt 4 lượt, PP-SWR-090 trượt 4, PP-SWR-086 trượt 1 lượt BLOCKER (`F02-e-S5a_at_elk_activep0.2-VP-5`, DTLE −0,338 m, ngưỡng −0,3 m). Mỗi ô (LKA, ELK × offset 0, 0,2 s) một lượt, seed 1 |
