# PP-PR-139 Va chạm ở các ca giới hạn quyền can thiệp trong SIL

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở ở cấp ADAS và SIL |
| Mở ngày | 2026-12-04 |
| Phạm vi | S8 late, S8b a/b/f, S8c c/d, S3b e |
| Tái hiện | [Quintic](../runs/20261203-2357-suite-regression-41ec63f/report.md#trượt-cấp-hệ-thống), [QP](../runs/20261204-0029-suite-regression-41ec63f/report.md#trượt-cấp-hệ-thống), seed 1 |

## 1. Hiện tượng

| Ca | Lượt | Quan sát |
|---|---:|---|
| S8 late | 3 | ELK từ chối đúng PP-SWR-089. Yêu cầu đến sau khi lốp đã qua vạch quá 0,3 m |
| S8b a/b/f | 13 | Không có REQUEST. Xe sau giữ tốc độ đóng khe tới lúc chạm |
| S8c c/d | 2 | Ca c không can thiệp. Ca d tiếp xúc khi LKA còn ACTIVE, trước driver override |
| S3b e VP-5 | 1 | Xe ego tại tâm làn. Hộp xe tải bên phải lấn vào hộp ego khoảng 0,05 m khi ngang hàng |

Hai lượt F20 có cơ chế riêng ở [PP-PR-111](PP-PR-111-f20a-elk-cut-collision-without-criterion.md).

## 2. Cách kiểm và xử lý

- S8 late giữ phép thử từ chối yêu cầu muộn. Kiểm thời điểm phát yêu cầu bằng ca nominal và đo va chạm cấp hệ thống.
- S8b giữ phép thử quyền can thiệp. Xác nhận giả định phanh của xe sau với ca đối chứng có tốc độ phản ứng. Dùng cùng khoảng hở, tốc độ ban đầu và ngưỡng can thiệp.
- S8c d tách mốc bắt đầu động tác đánh lái của tài xế, lúc thân xe chạm và lúc ADAS nhận override. Kiểm độ khả thi của đường tránh trong khoảng còn quyền lái và thời gian truyền tín hiệu.
- S3b e xác nhận với người phụ trách benchmark đây là ca xe tải lấn làn hay ca xe tải vượt trong làn bên. Giữ ca hiện tại để tái hiện hình học chồng lấn.

## 3. Xác nhận

Giữ nguyên ca và `SIM-VEHICLE-CONTACT` trong kết quả hệ thống. Chờ duyệt điều kiện của các ca đối chứng trước khi đổi bộ kiểm.
