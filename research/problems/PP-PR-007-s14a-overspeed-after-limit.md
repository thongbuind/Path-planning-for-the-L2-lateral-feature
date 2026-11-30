# PP-PR-007 S14a ở 130 km/h: xe ra khỏi đường sau đoạn vượt aysmax, PP-SWR-051 chấm khi đã ra ngoài

| Mục | Nội dung |
|---|---|
| Trạng thái | Phương án B đã vào SRS 1.17; S14 a VP-0 vẫn trượt ở e3158a5, còn mở |
| Mở ngày | 2026-11-11 |
| Requirement bị ảnh hưởng | PP-SWR-051 |
| Tái hiện | 20261111-1443-suite-regression-ef8bf4b, `S14-a-VP-*` (speed 36,1 m/s, ACC on), seed 1, 2 |

## 1. Hiện tượng

- Cả 6 profile: DLC nhỏ nhất −19 m (xe ra hẳn khỏi đường); PP-SWR-100 0,073 m.
- Ca sinh từ biên của dải tốc độ: 130 km/h vào cua R = 200 m, a_y cần 6,5 m/s².

**Full 5e4f572:** S14 a trượt PP-SWR-051 ở 5 lượt, đều ACC bật, seed 1.

| Ca | Tốc độ [m/s] | Làn [m] | DLC ở [40cc22b](../runs/20261117-2048-suite-full-40cc22b/report.md) [m] | DLC ở 5e4f572 [m] |
|---|---|---|---|---|
| `VP-0-704a3b4d5f13` | 36,1 | 5,5 | −24,06 | −0,77 |
| `VP-0-d20fa935d75d` | 36,1 | 2,5 | −22,57 | −0,61 |
| `VP-1-5474a3d546d9` | 36,1 | 3,5 | −22,95 | −0,05 |
| `VP-1-9319323adc3e` | 31,5 | 2,8 | không có trong danh sách trượt | −0,01 |
| `VP-2-3a522ed9f6de` | 35,0 | 5,0 | −14,92 | −0,75 |

Mức rời làn giảm nhiều so với 40cc22b nhưng chưa đạt. Giữa hai lần chạy có nhiều thay đổi, chưa tách được thay đổi nào tạo ra phần giảm. Regression 9f2f367 không chứa năm ca này.

## 2. Nguyên nhân

- Để vào cua với a_y ≤ aysmax cần v ≤ 22,4 m/s. Giảm từ 36,1 m/s ở 2 đến 3 m/s² cần khoảng 134–201 m; camera chỉ thấy khoảng 80 m.
- Khối dọc giảm tốc từ 3,5 s. Planner bật cờ giới hạn từ 4,0 s và giữ a_y ở aysmax (đúng PP-SWR-005, 006, 007). Xe trôi ra ngoài 3 m trước khi tốc độ đủ thấp.
- PP-SWR-051 chỉ chấm ở chu kỳ có a_y cần ≤ aysmax. Các chu kỳ đó tới khi xe đã ở ngoài làn, hệ quả của đoạn vượt giới hạn trước đó.

## 3. Cách sửa

Không phải lỗi path; là điều kiện áp dụng của requirement. Cần quyết định:

| Hướng | Nội dung |
|---|---|
| A | SRS: PP-SWR-051 không chấm từ lúc vượt aysmax tới khi xe đã về hẳn trong làn |
| B | Giữ SRS; ghi ca này là giới hạn đã biết của camera (ODD, R171 5.3.7.1.1.1) |

Quyết định: thongbui, 2026-11-13, chọn B. A che mọi lần xe rời làn sau đoạn vượt aysmax. Ca này cần khoảng 200 m để giảm tốc mà camera chỉ thấy khoảng 80 m.

Việc còn lại:

- Đã ghi giới hạn vào Software Requirements Specification mục 5. PP-SWR-051 giữ nguyên điều kiện chấm.
- Đối chiếu dải tốc độ sinh ca S14 với tiêu chuẩn thiết kế đường là câu hỏi riêng về phân bố ca. Ca đã ghi nhận vẫn được giữ để kiểm giới hạn planner và bộ dọc.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|

## Xác nhận 20261118-2030-suite-regression-e3158a5

| Run ID | Kết quả |
|---|---|
| 20261118-2030-suite-regression-e3158a5 | S14 a VP-0: một ca trượt PP-SWR-051 (−23,06 m), một ca trượt PP-SWR-030 |
| [20261125-2348-suite-full-5e4f572](../runs/20261125-2348-suite-full-5e4f572/report.md) | S14 a trượt PP-SWR-051 5 lượt, DLC −0,01 đến −0,77 m |
