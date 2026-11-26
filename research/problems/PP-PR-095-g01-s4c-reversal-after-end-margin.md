# PP-PR-095 G01 trên S4c: PP-SWR-094 vượt ngưỡng 3 mm sau khi tăng `T_end_margin`

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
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

Chưa làm. Chạy đối chứng hai giá trị trên G01, rồi quét lại với bộ chỉnh có ca ghép.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
