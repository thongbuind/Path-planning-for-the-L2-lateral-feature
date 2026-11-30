# PP-PR-095 G01 trên S4c: PP-SWR-094 vượt ngưỡng 3 mm sau khi tăng `T_end_margin`

| Mục | Nội dung |
|---|---|
| Trạng thái | `T_end_margin` 0,25 s đã chạy ở 8151e17: G01 S4c còn trượt 094 (4 lượt), 090 (4), 032 (28) |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | PP-SWR-094; liên quan 032, 090 |
| Tái hiện | [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md): `G01-S4c-VP-0-944a5944b2f0` seed 2 |

## 1. Hiện tượng

| Lần chạy | `T_end_margin` | Thời lượng LKA | PP-SWR-094 |
|---|---|---|---|
| Nháp, trước P4 | 0,1 s | 7,17 s | 0,099 m (đạt) |
| d5d960a | 0,3 s | 7,37 s | 0,103 m (ngưỡng 0,1 m) |

PP-SWR-032 trượt ở cả hai lần.

## 2. Nguyên nhân

Giả thuyết, chưa xác nhận bằng lần chạy đối chứng: can thiệp dài thêm 0,2 s nên có thêm một dao động do nhiễu. Lần quét P4 không có ca G01.

## 3. Cách sửa

Quét lại trên bộ chỉnh có ca ghép (lần chạy nháp): 22 ca hồi quy gồm G01 trên S1c và S4c, S4, S5, S12, S20, F01; seed 11 và 12, bộ hồi quy không dùng hai seed này.

| `T_end_margin` | PP-SWR-090 | PP-SWR-032 | PP-SWR-094 |
|---|---|---|---|
| 0,1 s | 5/32 | 7/27 | 0/32 |
| 0,2 s | 1/32 | 9/31 | 0/32 |
| 0,25 s | 0/32 | 10/32 | 0/32 |
| 0,3 s | 0/32 | 14/32 | 0/32 |

Chọn 0,25 s: không báo sớm, báo muộn ít hơn 0,3 s. PP-SWR-094 đạt ở mọi giá trị; trên G01 S4c giá trị tăng nhẹ theo `T_end_margin`, lớn nhất 0,083 m.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | Thư viện đã gồm `T_end_margin` 0,25 s (814b5b0). G01 S4c: PP-SWR-094 trượt 4 lượt, 0,101 đến 0,111 m (seed 2 VP-0, 1, 2 và seed 5), ngưỡng 0,10 m; PP-SWR-090 trượt 4, PP-SWR-032 trượt 28 |

## Phân tích ca còn vượt ngưỡng

Lần chạy nháp ở 0,25 s: PP-SWR-094 của `G01-S4c-VP-0-944a5944b2f0` seed 2 là 0,1015 m. Lỗi của ca: nhiễu và mất một vạch từ 4,0 s tới hết ca. Tâm làn suy ra từ một vạch và bề rộng nhớ lệch khoảng 0,1 m, path vượt qua tâm thật rồi quay lại. DLC tại đó giảm khoảng 0,1 m so với đỉnh. Giá trị sát ngưỡng ở mọi `T_end_margin` (0,099 đến 0,103 m), nên không chọn calibration theo ca này. Muốn sửa cần cải thiện tâm làn khi còn một vạch.
