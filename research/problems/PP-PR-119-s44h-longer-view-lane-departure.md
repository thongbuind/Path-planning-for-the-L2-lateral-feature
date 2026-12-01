# PP-PR-119 Xe ra khỏi làn khi chạy S44h với tầm nhìn 40 m và 80 m

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở, chưa phân loại |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-051 |
| Tái hiện | S44h, VP-0, seed 1, chỉ đổi `camera_view_m` thành 40 hoặc 80. Cấu hình này không thuộc suite. Chưa có run ID chính thức. |

## 1. Hiện tượng

Xe ra khỏi làn trước khi kết thúc case. Hiện tượng có cả trước và sau bản sửa PP-PR-117.

## 2. Nguyên nhân

Chưa phân tích. Cần tách lane model, đường tham chiếu khi mất biên (liên quan PP-PR-113) và chuyển động của xe khi path không hợp lệ.

## 3. Cách sửa

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
