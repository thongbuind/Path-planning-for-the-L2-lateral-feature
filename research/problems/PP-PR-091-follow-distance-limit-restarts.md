# PP-PR-091 Giới hạn 30 m của FOLLOW đếm lại sau mỗi lần ngắt ngắn

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa 2026-11-26; xác nhận ở 8151e17 (full), chưa có hồi quy |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | PP-SWR-171 (M5), 172; dòng "Mất vạch làn mình" của Software Requirements Specification mục 5 |
| Tái hiện | `S22-b-VP-0-8164b3daec3e` seed 1, bộ sinh ca full của [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md). Số liệu dưới đây là lần chạy nháp, cây làm việc chưa commit |

## 1. Hiện tượng

- Xe mình và xe trước đi 50 km/h. Mất hai vạch làn mình từ 3,0 s trong 3,8 s.
- `lcc_mode` rời FOLLOW sang COAST trong 25 đến 50 ms ở 3,58 s, 5,43 s, 6,61 s, 6,68 s, rồi vào lại FOLLOW.
- Quãng bám xe cộng dồn trong một lần mất vạch khoảng 50 m. Phiên liên tục dài nhất khoảng 25 m.
- Bên chấm không quan sát được phiên FOLLOW 30 m nên ghi "không được chấm" ở cả 6 profile. Vì vậy chưa tiêu chí nào bắt được hiện tượng này.
- Tại các chu kỳ rời FOLLOW, vị trí ngang của xe trước trong `LeadTarget` dao động mạnh (từ −0,83 đến +0,78 m trong ca này).

## 2. Nguyên nhân

Đã đọc code:

- `pp_follow_commit` đặt quãng đã đi về 0 mỗi khi chu kỳ không ở FOLLOW (`planner/src/follow.c`).
- Điều kiện vào FOLLOW (`pp_follow_candidate` khi chưa active) không xét quãng đã bám trong lần mất vạch đó.
- Vì vậy sau khi chạm 30 m, planner cũng có thể vào lại ngay ở chu kỳ sau và đếm thêm 30 m.

Chưa kiểm: điều kiện nào (M1 hay M2) làm planner rời FOLLOW một chu kỳ. Giả thuyết là nhiễu vị trí xe trước.

Requirement: M5 ghi "quãng đường đã đi từ lúc vào FOLLOW < 30 m". Đọc đúng chữ thì đếm lại sau khi vào lại là đạt. Mục 5 ghi "tối đa 30 m" cho tình huống mất vạch.

## 3. Cách sửa

Quyết định A ở [PP-TS-033](../studies/PP-TS-033-follow-distance-scope/study.md): làm cả hai việc dưới đây. Planner cộng quãng của mọi chu kỳ ở FOLLOW, kể cả chu kỳ vào lại. Bên chấm đo như câu mới, dung sai 1 m cho sai số tích phân ego-motion.

| ID | Việc | Ghi chú |
|---|---|---|
| A | Software Requirements Specification: 30 m tính cho cả một lần mất vạch, chỉ đặt lại khi hai vạch làn mình đủ tin trở lại | Đổi requirement, cần quyết định. Bên chấm đo theo câu mới |
| B | Planner: cộng dồn quãng bám trong một lần mất vạch; đã đủ 30 m thì không vào lại | Chặt hơn câu hiện tại, đúng với mục 5 |

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| Lần chạy nháp 2026-11-26, cây làm việc chưa commit | S22 b: PP-SWR-171, 172 đạt cả 6 profile; PP-SWR-173 chấm được và đạt ở 5 profile; VP-5 vẫn chưa quan sát được 30 m |
| [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md) | S22 b: PP-SWR-171, 173 đạt 6/6; PP-SWR-172 trượt 1 lượt (VP-1): xe đi 30,35 m ở FOLLOW theo vận tốc thật |
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | Thư viện đã gồm `follow_dist_margin` (814b5b0). S22 b: PP-SWR-171, 172, 173 đạt 12/12 lượt. PP-SWR-172 chỉ còn trượt ở S30 e VP-1 (xem [PP-PR-104](PP-PR-104-s30e-follow-curve-departure.md)) |

## Phần còn lại sau lần chạy chính thức

- Planner so `loss_m` với 30 m trước khi cộng quãng của chu kỳ đang xét, và quãng theo ego-motion thấp hơn quãng thật khoảng 0,3 m.
- Đã sửa: không chạy FOLLOW ở chu kỳ mà `loss_m` cộng quãng chu kỳ đó đạt 30 m trừ `follow_dist_margin` (0,5 m). Unit test trong `tests/planner/c/test_follow.c`.
