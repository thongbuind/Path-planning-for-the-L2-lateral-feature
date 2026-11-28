# PP-TS-035 Phối hợp dọc và ngang khi làn kết thúc

- Câu hỏi. Xe có thể nhập hoặc dừng trước khi mất hành lang đang chạy không.
- V0. LCC giữ làn và báo `lane_too_narrow`. Khối dọc nhận giới hạn theo độ cong.
- V1. Khối chức năng chạy thử chọn đường đi và tốc độ theo một kế hoạch. Dự trữ quãng dừng trong lúc chờ khoảng trống.
- Chấm theo thân xe và chuyển động thật qua hết lần nhập hoặc dừng. Ca chỉnh và ca kiểm xem `plan.yaml`.
