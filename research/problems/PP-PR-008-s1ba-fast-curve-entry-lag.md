# PP-PR-008 S1ba ở 130 km/h: path T7 A trễ so với a_y cần lúc vào cua

| Mục | Nội dung |
|---|---|
| Trạng thái | Còn mở. VP-0 seed 1 đạt ở 20261122-0758-suite-regression-591e3de, cần xác nhận đủ profile và seed |
| Mở ngày | 2026-11-11 |
| Requirement bị ảnh hưởng | PP-SWR-006 |
| Tái hiện | 20261111-1443-suite-regression-ef8bf4b, `S1b-a-VP-*` (speed 36,1 m/s, ACC off), seed 1, 2 |

## 1. Hiện tượng

- Cả 6 profile: a_y của path trong 0–1 s thấp hơn aysmax − epsilon_ay tới 0,53 m/s² ở điểm có a_y cần > aysmax.
- Ở 90 km/h (S1ba anchor) đạt.

**Full 5e4f572:** S1b a trượt PP-SWR-006 ở 3 lượt VP-0, seed 1, đều **ACC bật** (khác ca tái hiện ban đầu là ACC tắt). Không lượt S1b a nào trượt PP-SWR-005, 007, 030.

| Ca | Tốc độ [m/s] | `curvature_scale` | Phần dư 006 ở [40cc22b](../runs/20261117-2048-suite-full-40cc22b/report.md) [m/s²] | Ở 5e4f572 [m/s²] |
|---|---|---|---|---|
| `VP-0-37cc782177e5` | 35,9 | 0,86 | không có trong danh sách trượt | −0,24 |
| `VP-0-a4d17e6ba3b6` | 36,1 | 1,0 | −0,26 | −0,06 |
| `VP-0-ac0daf011b74` | 33,3 | 1,3 | −0,03 | −0,30 |

`VP-0-a4d17e6ba3b6` cùng `case_hash` với một ca của [9f2f367](../runs/20261123-1435-suite-regression-9f2f367/report.md): ở đó phần dư −0,19 m/s², nằm ngoài phạm vi chấm.

## 2. Nguyên nhân

- Clothoid vào cua ở 130 km/h: a_y cần tăng khoảng 2,4 m/s³, dưới giới hạn jerk của path.
- T7 A tạo quintic tới trạng thái cuối theo thời lượng, nên a_y của path tăng chậm hơn a_y cần: lúc điểm 1 s phía trước cần 2,84 m/s², path chỉ có 1,97 m/s².

## 3. Cách sửa

T7 C bám a_y cần vì ràng buộc a_y nằm trong cùng bài toán. Lần chạy nháp cùng ca: PP-SWR-006 đạt (+0,04 m/s²), nhưng PP-SWR-100 trượt theo PP-PR-006. Quyết định ở PP-TS-003.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|

Quan sát thêm ở [20261113-1803-suite-regression-3c31309](../runs/20261113-1803-suite-regression-3c31309/report.md): ca lấy mẫu `S1b-a-VP-0-693b15015bfa` (130 km/h, ACC tắt, camera 80 m) còn trượt PP-SWR-005 (mất path hoặc HWA trong cua gắt, từ 8,0 s), 006 (−0,14 m/s²), 030 (25 chu kỳ) và 100 (0,052 m). Cần xem vì sao path mất ở 8,0 s.

## Xác nhận 20261118-2030-suite-regression-e3158a5

| Run ID | Kết quả |
|---|---|
| 20261118-2030-suite-regression-e3158a5 | S1b a VP-0 còn trượt PP-SWR-005, 006, 007, 030 |
| [20261122-0758-suite-regression-591e3de](../runs/20261122-0758-suite-regression-591e3de/report.md) | S1b a 130 km/h, VP-0 seed 1 đạt PP-SWR-005, 006, 007 và 030. Phần dư của PP-SWR-006 là 0,10 m/s² |
| [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md) | S1b a trượt PP-SWR-006 3 lượt (VP-0, ACC bật), −0,06 đến −0,30 m/s² |

## Phân tích 2026-11-26

Lần chạy nháp trên ba ca còn trượt ở full 5e4f572. Hai kiểu thiếu a_y:

- Lúc vào cua, xe lệch vào trong: ở điểm a_y cần vừa vượt 2,5 m/s², path thấp hơn ngưỡng tới 0,19 m/s² (`a4d17e`).
- Khi xe đã ra khỏi làn và đang quay về, ở các điểm a_y cần 2,50 đến 2,54 m/s²: path 2,0 đến 2,29 m/s² (`ac0daf`).

Bản sửa curve preview của PP-PR-087 đưa phần dư của `a4d17e` từ −0,07 về −0,19 m/s², bằng mức khi không có curve preview. Cả hai mức đều trượt. Đã thử chỉ bỏ hỗ trợ ở điểm cua trong giới hạn: không giảm phần dư và làm S14 e, S1 a VP-3 trượt lại, nên không dùng.

Hướng tiếp theo cần quyết định thiết kế (generator hoặc cách ước lượng độ cong xem trước), không vá thêm bằng ngưỡng.

