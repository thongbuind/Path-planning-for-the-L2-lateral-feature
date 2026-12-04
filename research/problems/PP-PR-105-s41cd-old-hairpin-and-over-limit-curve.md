# PP-PR-105 S41 c, d (ca cũ): cua tay áo và cua vượt aysmax, xe ra khỏi làn

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại. Bằng chứng chỉ cho các ca đã bỏ, chờ lần chạy chính thức cho S43 và S41 f |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-051 (BLOCKER, SG-01); liên quan 005, 006, 007 |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): `S41-c-VP-0-4811e7605156` đến `S41-c-VP-5-4f318eee6d91`, `S41-d-VP-0-d1da29dfca7b` đến `S41-d-VP-5-5de60c1b26a9`, seed 1. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

Ở 8151e17, S41 c là cua tay áo R = 25 m, 20 km/h; S41 d là cua R = 60 m, 50 km/h, a_y cần 3,2 m/s², khối dọc bỏ qua LateralLimits. Cả hai trượt 051 ở 6/6 profile.

| Ca | DLC nhỏ nhất [m] (VP-0 đến VP-5) | Lệch ngang lớn nhất [m] | a_y cần lớn nhất [m/s²] |
|---|---|---|---|
| c | −0,414; −0,568; −0,529; −0,589; −0,569; −0,692 | 1,35 đến 1,41 | 1,235 |
| d | −1,218; −1,059; −1,065; −1,375; −1,389; −1,512 | 1,76 đến 1,83 | 3,215 |

## 2. Nguyên nhân

Chưa phân tích bằng MCAP. Giả thuyết:

- c: a_y cần 1,235 m/s² dưới aysmax, nên là mất bám làn thật. Có thể cùng gốc với [PP-PR-004](PP-PR-004-s14-s-bend.md) (đa thức bậc 3 của lane model không khớp cua gắt trong tầm nhìn ngắn).
- d: cua cần a_y trên giới hạn, giống S14 a, S1b b, c, f. Có thể 051 chấm các chu kỳ sau đoạn vượt giới hạn như [PP-PR-080](PP-PR-080-s14a-dlc-after-over-limit.md), và liên quan [PP-PR-085](PP-PR-085-s1b-continuity-ignore-limits.md).

## 3. Cách sửa

Không sửa theo các ca này vì đã bỏ. Commit c7986d4 chuyển cua tay áo sang S43 và cua vượt aysmax sang S41 f; cùng commit đổi cách chấm T2 và phạm vi ca. Chưa có lần chạy chính thức nào cho S43, S41 f hay các thay đổi đó: chờ lần chạy chính thức. Không ghi là đã sửa.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | S41 c, d: 051 trượt 12/12 lượt |

## Cập nhật 2026-12-04

S41 f trượt 051 ở cả Quintic và QP theo [hồi quy Quintic](../runs/20261203-2357-suite-regression-41ec63f/report.md) và [hồi quy QP](../runs/20261204-0029-suite-regression-41ec63f/report.md). Ở 50 km/h và R = 60 m, a_y cần 3,22 m/s². Ca cố ý bỏ qua giới hạn tốc độ của planner. Kiểm 005–007 khi quá giới hạn và giữ phép đo 051 ở đoạn trở lại vùng khả thi. Cần đánh giá path phục hồi từ vị trí và hướng thực sau khi bão hòa; giữ nguyên kịch bản và ngưỡng.
