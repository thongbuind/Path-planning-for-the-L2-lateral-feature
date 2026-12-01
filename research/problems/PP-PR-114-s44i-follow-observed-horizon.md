# PP-PR-114 Tầm quan sát và chuyển FOLLOW khi xe dẫn đi thẳng qua giao lộ

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở, chờ xác nhận chính thức |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-018, 170 đến 176 |
| Tái hiện | S44i VP-0, VP-1, VP-5, seed 1, cấu hình ACC mặc định của kịch bản. Đối chứng S44j, k với xe trước rẽ. |

## 1. Hiện tượng cần tái hiện

Kiểm chu kỳ vào FOLLOW khi mất các biên dùng được. So `observed_horizon_s` với thời điểm path tới xe trước và thời điểm qua giới hạn tầm nhìn của frame lane model đang dùng.

## 2. Nguyên nhân cần kiểm

PP-SWR-018 quy định giới hạn theo lane model. Software Interface Control Document mục 6.1 quy định thời điểm tới xe trước khi FOLLOW. Hai mốc có thể cùng tồn tại trong pha chuyển tiếp. Tách việc công bố horizon khỏi việc chọn mode. Đối chiếu điều kiện V1 đến V6 và M1 đến M6 tại chu kỳ vào và rời FOLLOW trước khi kết luận nguyên nhân trễ.

## 3. Hướng sửa

Khi có tầm nhìn lane model của chu kỳ, xét chặn horizon FOLLOW bằng mốc đến sớm hơn trong hai mốc. Khi frame không cung cấp mốc tầm nhìn, dùng tới xe trước theo quy ước FOLLOW sau khi thống nhất với bên nhận Trajectory và bên chấm. Kiểm riêng hiệu lực LeadTarget, `target_id` của ACC, khả năng dựng path và chuyển mode.

## 4. Xác nhận

Chấm S44i, j, k cùng S22, S27, S30, S39 và F25. Giữ điều kiện vào, rời và ngân sách FOLLOW hiện hành. Chưa có lượt xác nhận chính thức.
