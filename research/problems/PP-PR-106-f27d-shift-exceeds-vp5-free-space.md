# PP-PR-106 F27 d: vạch dạt 0,6 m, VP-5 chỉ còn 0,5 m khoảng trống

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; câu hỏi thiết kế ca (bên chấm), chưa quyết |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-051 (BLOCKER, SG-01); F27 còn thuộc 050, 121 |
| Tái hiện | [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): `F27-d-S1a-VP-5-74b9ae259a38` (DLC −0,067 m), `F27-d-S1c-VP-5-da1214451301` (−0,049 m), seed 1. Lệnh như [PP-PR-103](PP-PR-103-s29-outer-line-mixed-lane-departure.md) |

## 1. Hiện tượng

- F27 d: cả hai vạch dạt dần 0,6 m trong 3 s rồi về ngay (`fault_value` 0,6, `fault_ramp_s` 3,0, `fault_duration_s` 4,0, vạch L1, R1 trong `benchmark/faults/F27.anchors.xosc`). Mức do nhóm tự thống nhất (SQTS).
- Khoảng trống thật mỗi bên (`free_space_each_side_m` trong kết quả): VP-0 0,80 m, VP-1 0,77 m, VP-5 0,50 m.
- Lệch ngang lớn nhất của xe: S1a 0,566 (VP-0), 0,570 (VP-1), 0,565 (VP-5); S1c 0,541, 0,564, 0,535. Chỉ VP-5 vượt khoảng trống 0,5 m nên trượt; VP-0, VP-1 đạt.
- 6 lượt F27 d trượt PP-SWR-177 ngoài phạm vi chấm (39 chu kỳ mỗi lượt).

## 2. Nguyên nhân

Đã kiểm trong file: độ dạt 0,6 m lớn hơn khoảng trống 0,5 m của VP-5. Hai vạch dạt cùng nhau nên lane model vẫn hợp lệ và phân biệt không được với làn thật dịch sang bên. Planner nào bám lane model cũng đi theo, khoảng 0,54 đến 0,57 m. Với VP-5 điều đó chắc chắn đè vạch.

Giả thuyết: không có lỗi riêng của planner ở đây. Chưa kiểm bằng MCAP.

## 3. Cách sửa

Chưa làm; không sửa ca sau khi thấy kết quả. Câu hỏi cho lead: giữ 0,6 m và ghi là giới hạn đã biết của VP-5; hay đổi mức (khi đó ghi lý do, mở khóa và chạy lại mọi phương án); hay đòi planner giới hạn tốc độ dạt ngang của path (ramp 3 s tương ứng 0,2 m/s). Tương tự [PP-PR-009](PP-PR-009-f03c-whole-lane-shift.md) (F03 c).

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| [20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md) | F27 d trên S1a, S1c: 051 trượt ở VP-5, đạt ở VP-0, VP-1 |
