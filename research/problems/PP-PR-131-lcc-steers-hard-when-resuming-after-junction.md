# PP-PR-131 LCC đánh lái nhiều khi hoạt động lại ở cuối giao lộ

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa tìm nguyên nhân, chưa kết luận là lỗi |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | Chưa kết luận; liên quan PP-SWR-051, 052 |
| Tái hiện | S44f và S44g, seed 1, VP-0, V6: đoạn sau khi LCC hoạt động lại. Chưa có run ID chính thức |

## 1. Hiện tượng

Khi camera thấy lại biên làn ở cuối giao lộ, LCC hoạt động lại. Ở S44f và S44g, lúc đó trục sau xe vẫn còn trong hộp giao lộ. Ở S44f và S44g, vô lăng quay nhiều hơn rõ rệt so với S44t, v, w, x.

## 2. Nguyên nhân

Chưa tìm. Cần tách ba khả năng:

- Xe lệch tâm hoặc lệch hướng sau khi path mất, vì simulator không có tài xế. Nếu chỉ do nguyên nhân này thì đánh lái để về tâm là hành vi bình thường.
- Đường V6 nhớ từ trước giao lộ còn sai khi có vạch mới ([PP-PR-128](PP-PR-128-v6-keeps-shape-learned-from-flaring-line.md)).
- Vạch phía ra của giao lộ lúc mới thấy có sai số lớn.

## 3. Cách sửa

Chưa có. So trạng thái xe lúc LCC hoạt động lại và path đầu tiên của mỗi ca trước khi chọn hướng sửa.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| | Chưa có lần chạy chính thức |
