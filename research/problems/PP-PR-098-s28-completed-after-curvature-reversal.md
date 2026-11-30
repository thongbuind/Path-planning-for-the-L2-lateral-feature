# PP-PR-098 S28 báo COMPLETED sớm sau điểm đổi chiều cong

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-26 |
| Requirement | PP-SWR-090 |
| Tái hiện | S28a và S28c, VP-0, seed 1. Chạy `python3 -m eval.runner S28 a --seed 1` hoặc thay a bằng c |

## Hiện tượng

Với hướng trôi ra ngoài cua thứ nhất, LKA hoặc ELK vẫn can thiệp khi xe qua điểm đổi chiều cong. Bên chấm báo COMPLETED trước khi điều kiện kết thúc theo ground truth giữ đủ `T_end_hold`.

## Kiểm tra tiếp

Đối chiếu độ lệch tâm, v_lat theo làn, hướng chuyển động và a_y thêm vào trong cửa sổ trước COMPLETED. So mốc từ ground truth và mốc suy từ dữ liệu planner nhận.

## Kết quả chính thức 8151e17

[20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): PP-SWR-090 trượt (MINOR) ở S28 a 46 lượt và S28 c 5 lượt trong phạm vi, seed 1, VP-0 đến VP-4. Chưa phân tích nguyên nhân.
