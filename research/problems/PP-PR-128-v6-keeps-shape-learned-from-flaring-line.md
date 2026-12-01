# PP-PR-128 V6 giữ hình dạng đường đã học từ vạch loe

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa sửa |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-051 |
| Tái hiện | S44f seed 3, 4 và S44g seed 3, 6, VP-0, V6. Chưa có run ID chính thức |

## 1. Hiện tượng

- Trước giao lộ, V6 học một phần độ cong từ vạch loe. Khi COAST, path cong về phía vạch đó.
- Sau đó path mất và xe mô phỏng chạy tiếp mà không có ai lái. Khi LCC hoạt động lại, xe có thể đã ra ngoài làn.

## 2. Nguyên nhân

- Vạch loe được dùng một mình khi vạch kia không được đo. Ở S44g, trước khi có cờ, V6 còn lấy trung bình hai vạch.
- Khi loại vạch loe, V6 ngừng dùng vạch này nhưng vẫn giữ độ cong đã học. Phương sai đã nhỏ nên vạch còn lại sửa không hết, còn phần ngoài tầm nhìn được kéo dài theo prior.
- Nếu vạch loe đã kéo đường dự báo theo nó, phép so NIS có thể nghi nhầm vạch đúng. Đã thấy ở unit test trên đường tự dựng.
- Ở S44g, sai số này cùng cỡ với độ không chắc chắn của V6, nên chưa tách được phần do nhiễu.

## 3. Cách sửa

- Đã thử bỏ độ cong ngoài đoạn hai vạch cùng xác nhận, rồi suy lại theo prior. Unit test vẫn trượt vì V6 chọn nhầm vạch trước khi bỏ phần đã học, nên không giữ bản sửa này.
- Hướng tiếp theo: so hai vạch với đường dự báo chưa dùng phép đo của vạch nào từ lần cuối hai vạch khớp nhau, rồi tiếp tục từ đường đó với vạch được chọn.
- Ca đối chứng phải có cua thật bị gắn cờ sai.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
