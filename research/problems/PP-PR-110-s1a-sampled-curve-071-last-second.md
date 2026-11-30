# PP-PR-110 S1 a lấy mẫu: PP-SWR-071 vượt 0,10 m ở 1 s cuối

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại (có thể là ca lấy mẫu hoặc phép đo) |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-071 (MINOR) 4 lượt |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md), seed 1. Các điểm lấy mẫu chỉ có trong full. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

PP-SWR-071: sau khi LCC đưa xe về tâm, tâm cầu sau phải cách tâm làn thật ≤ 0,10 m (đo ở 1 s cuối).

| Ca | Profile | 071 [m] | Tốc độ [m/s] | a_y cần lớn nhất [m/s²] |
|---|---|---|---|---|
| `S1-a-VP-0-7f05cc7c5b0e` | VP-0 | 1,970 | 36,1 | 5,216 |
| `S1-a-VP-0-c721ec1ac05c` | VP-0 | 0,105 | 21,9 | 2,221 |
| `S1-a-VP-4-7788843c893f` | VP-4 | 0,122 | 23,1 | 2,169 |
| `S1-a-VP-3-3794440fa360` | VP-3 | 0,151 | 25,2 | 2,326 |

- Ca đầu: a_y cần 5,2 m/s², cao hơn mọi giới hạn a_y. Lệch ngang `vehicle_offset_max_m` chỉ 0,003 m vì phép đo chỉ tính khi a_y cần ≤ aysmax. 071 đo 1,97 m ở 1 s cuối: xe đã ở ngoài tâm sau đoạn vượt giới hạn.
- Ca cuối là ca của [PP-PR-087](PP-PR-087-s1a-vp3-narrow-lane-departure.md); DLC của 051 đạt (+0,1475 m) nhưng 071 vượt 0,05 m.
- Ba ca còn lại vượt 071 từ 0,005 đến 0,051 m, a_y cần 2,2 đến 2,3 m/s².

## 2. Nguyên nhân

Chưa phân tích. Giả thuyết:

- Ca đầu cùng loại với [PP-PR-080](PP-PR-080-s14a-dlc-after-over-limit.md): chưa có luật cho đoạn hồi phục sau cua vượt giới hạn; 071 ghi "điều kiện danh định" nhưng điểm lấy mẫu này không danh định.
- Ba ca sát ngưỡng: chưa biết là sai số bám tâm ổn định hay dao động. Cần đọc d(t) cầu sau.

## 3. Cách sửa

Chưa làm. Bước kiểm: MCAP của `S1-a-VP-0-7f05cc7c5b0e`; và đọc d(t) của ba ca còn lại xem độ lệch ổn định hay dao động.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | S1 a: 071 trượt 4 lượt |
