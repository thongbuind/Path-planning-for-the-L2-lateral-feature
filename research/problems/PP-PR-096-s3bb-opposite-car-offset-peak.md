# PP-PR-096 S3b b vượt giới hạn lệch tâm khi có xe phía đối diện

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở |
| Mở ngày | 2026-11-26 |
| Requirement | PP-SWR-065 |
| Tái hiện | S3b b, VP-0, seed 1. Chạy `python3 -m eval.runner S3b b --seed 1` |

## Hiện tượng

Khi xe tải ngang hàng và xe con đang ngang hàng hoặc sắp ngang hàng ở làn bên kia, có điểm trên đoạn path 0–1 s lệch tâm thật quá 0,02 m.

Cách chấm cũ lấy trị tuyệt đối của độ lệch trung bình trên đoạn path. Cách chấm hiện tại lấy trị tuyệt đối lớn nhất trên đoạn đó theo PP-SWR-065.

## Kiểm tra tiếp

Đối chiếu chu kỳ có độ lệch lớn nhất với vị trí hai xe, lane model và path. Xác định thời điểm nhận xe con và mức lệch từ tâm làn planner đang dùng.

## Kết quả chính thức 8151e17

[20261126-1612-suite-full-8151e17](../runs/20261126-1612-suite-full-8151e17/report.md): S3b b trượt PP-SWR-065 (MINOR) ở 6/6 profile, seed 1, cùng giá trị 0,0232 m (ngưỡng 0,02 m). Giá trị trùng nhau giữa các profile; chưa phân tích nguyên nhân. Liên quan [PP-PR-109](PP-PR-109-066-large-vehicle-offset-both-bounds.md) (PP-SWR-066).
