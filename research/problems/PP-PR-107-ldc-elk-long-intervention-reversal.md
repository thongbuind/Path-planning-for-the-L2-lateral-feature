# PP-PR-107 S31 đến S33 (Euro NCAP LDC): ELK kéo dài, DLC giảm lại và báo COMPLETED muộn

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa phân loại (giả thuyết: planner, ELK) |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-094 (BLOCKER, SG-01) 64 lượt; PP-SWR-032 (MINOR) 85 lượt |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): ví dụ `S32-ldc-ptw-overtaking-120-7-VP-0-288e307b0b77` (094 = 0,186 m), `S33-d-VP-0-7b824e65bb55` (0,138 m), `S31-ldc-ptw-oncoming-100-3-VP-0-a4a5249f00e8` (0,131 m), `S33-ldc-car-overtaking-110-3-VP-1-062d04d8d342` (032); seed 1. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

- Lưới Euro NCAP LDC có 768 lượt (S31 96, S32 288, S33 384); ELK với xe máy hoặc ô tô ngược chiều, đang vượt. Seed 1, sáu profile.
- PP-SWR-094 trượt 64 lượt, 0,102 đến 0,186 m so với 0,10 m: S31 1, S32 38 (đang vượt 33, có xi-nhan 4, S32 c 1), S33 25 (đang vượt 23, ngược chiều 1, S33 d 1).
- Trong 62 lượt thuộc lưới (không tính S32 c, S33 d), theo tốc độ xe mình: 80 km/h 1, 90 km/h 6, 100 km/h 12, 110 km/h 17, 120 km/h 26. Theo v_lat (0,2 đến 0,7 m/s): 0,7 m/s 30, 0,2 m/s 14, 0,3 đến 0,6 m/s 18. Theo profile: VP-0 27, VP-1 6, VP-2 10, VP-3 8, VP-4 8, VP-5 3.
- S32 đang vượt: thời lượng ELK của các lượt trượt 094 là 5,07 đến 6,12 s (trung bình 5,63 s, 33 lượt); lượt đạt 1,47 đến 5,54 s (trung bình 3,37 s, 183 lượt).
- PP-SWR-032 (không báo COMPLETED trong `T_end_late`) trượt 85 lượt (81 trong lưới, 2 ở S32 c, 2 ở S33 d); 81 lượt của lưới theo profile VP-1 39, VP-5 26, VP-0 10, còn lại 10.
- Mọi lượt này `no_impact = true`: không va chạm với xe mục tiêu.

## 2. Nguyên nhân

Giả thuyết, chưa đọc MCAP: ELK kéo dài trên 5 s ở tốc độ cao thì có thêm một dao động DLC, như giả thuyết trong [PP-PR-095](PP-PR-095-g01-s4c-reversal-after-end-margin.md) (can thiệp dài hơn có thêm một dao động). Thời lượng chênh nhau rõ giữa lượt đạt và trượt ở S32, nhưng chưa biết nguyên nhân làm ELK dài.

Chưa tách: 032 trượt ở VP-1, VP-5 (nhiều) có liên quan thời lượng hay do định nghĩa `T_end_late` ở tốc độ cao ([PP-PR-073](PP-PR-073-completed-under-noise.md)). Lưới này mới có từ 6b95fb1, chưa có lần chạy chính thức nào trước 8151e17.

## 3. Cách sửa

Chưa làm. Bước kiểm: lấy MCAP của `S32-ldc-ptw-overtaking-120-7-VP-0` đọc d(t) và DLC phía ELK sau khi bắt đầu hồi phục; xem vì sao ELK kéo dài trên 5 s trong ca thường 3 s.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | 094: 64 lượt; 032: 85 lượt |

## Cập nhật 2026-12-04

S32 c và S33 d VP-0 vẫn trượt 094 ở [hồi quy QP](../runs/20261204-0029-suite-regression-41ec63f/report.md). Lần giảm DLC xảy ra sau khi đường hồi phục gần tâm và ELK còn ACTIVE. Đánh giá lại đoạn về nhanh của PP-TS-030 cùng giữ khoảng hở xe mục tiêu và thời hạn COMPLETED. Cần xác nhận trên các ca ELK vật thể khác trước khi chốt calibration.
