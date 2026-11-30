# PP-PR-112 F21 b trên S5 a: mất path 10 chu kỳ cuối ca khi chỉ còn L2

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại, bằng chứng một lượt |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-147 (MINOR) 1 lượt |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): `F21-b-S5a_at_elk_activep0.2-VP-3-5ba800a3cc4e`, seed 1. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

- F21 b: mất hai vạch làn mình, chỉ còn L2, tới hết ca (`c1_duration_s` = −1). Ca chủ S5 a, bơm theo mốc ELK active cộng 0,2 s, nên bắt đầu khoảng 5,9 s (ELK active lúc 5,702 s); ca dài 17 s.
- 10 chu kỳ không có path trong khi còn biên đủ tin, lần đầu ở 16,752 s (tức cuối ca). Các lượt khác của F21 b (S1 a, S1 c ba profile mỗi ca, S4 a, S5 a offset 0) không trượt; ở S4 a và S5 a offset 0, tiêu chí 147 không áp dụng.
- ELK trước đó chạy 1,37 s (5,70 đến 7,05 s), không hoàn tất.

## 2. Nguyên nhân

Chưa phân tích. Giả thuyết: bộ nhớ bề rộng hoặc offset của làn mình hết hạn khoảng 10,85 s sau lần mất vạch (16,752 − 5,902 s). Chưa tìm hằng số tuổi bộ nhớ trong planner. Chưa biết vì sao S5 a offset 0 và S4 a không áp dụng 147.

## 3. Cách sửa

Chưa làm. Bước kiểm: MCAP của lượt này lúc 16,5 đến 17 s (`path_valid`, lane model, trạng thái bộ nhớ); và tìm hằng số tuổi bộ nhớ trong `planner/src/reference_line.c`, `lane_history.c`.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | 147: 1 lượt trượt trong họ F21 b |
