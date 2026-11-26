# PP-PR-097 S27a báo trễ vào FOLLOW sau khi đổi xe dẫn

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-26 |
| Requirement | PP-SWR-170 |
| Tái hiện | S27a, VP-0, seed 1. Chạy `python3 -m eval.runner S27 a --seed 1` |

## Hiện tượng

Trong một đoạn mất vạch, xe dẫn đầu rời làn và ACC chọn xe con thứ hai. Sau khi LeadTarget và mục tiêu ACC đã đồng bộ, bên chấm báo một lần vào lại FOLLOW muộn hơn một chu kỳ.

## Kiểm tra tiếp

Planner dựng lại chuỗi điểm bám khi nhận ID mới. Cần xác định thời điểm đủ điều kiện M1 và M2 trên lần đổi mục tiêu, rồi đối chiếu với mốc bên chấm dùng cho PP-SWR-170.
