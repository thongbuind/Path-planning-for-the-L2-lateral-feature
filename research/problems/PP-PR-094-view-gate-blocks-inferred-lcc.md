# PP-PR-094 LCC không bật lại khi mất hai vạch làn mình kèm tầm ngắn

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa simulator; ca tái hiện chưa chạy chính thức |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | PP-SWR-147, 051; khối Chức năng ADAS chạy thử |
| Tái hiện | Ghép F21 a và F22 f trên S1a (phân tích live run 2026-11-26) |

## 1. Hiện tượng

- Sau khi tầm nhìn ngắn, LCC rời REQUEST và không trở lại. Xe không được lái và ra khỏi đường. Chỉ PP-SWR-147 trượt.
- Planner vẫn suy ra tâm làn từ biên ngoài, lệch tâm thật dưới 0,02 m tới 75 m.

## 2. Nguyên nhân

Điều kiện tầm nhìn của khối Chức năng ADAS chạy thử chỉ đọc L1, R1. Mất cả hai vạch thì thời gian nhìn trước bằng 0, dù ADAS Function Specification cho LCC lái theo tâm làn suy ra từ biên ngoài.

## 3. Cách sửa

Tầm nhìn tính trên hai biên làn đang dùng: vạch làn mình, mất cả hai thì vạch làn bên hoặc mép đường (`sim/stand_ins/hwa_view_gate.py`; ADAS Function Specification mục 7). Thêm test.

Chưa xử lý: planner xoá offset của vạch ngoài sau khi xe sang làn khác nên path mất sau `T_coast` (chỉ xảy ra khi không ai lái).

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1145-suite-regression-d5d960a](../runs/20261126-1145-suite-regression-d5d960a/report.md) | F22 đạt PP-SWR-051 ở 54/54 lượt, PP-SWR-017 ở 6/6. Ca ghép F21 a với F22 f không có trong bộ, chưa xác nhận |
