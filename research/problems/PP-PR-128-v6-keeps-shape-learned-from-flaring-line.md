# PP-PR-128 V6 giữ hình dạng đường đã học từ vạch loe

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; chưa sửa; chuyển sang PP-TS-037 |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-051 |
| Tái hiện | S44f seed 3, 4 và S44g seed 3, 6, VP-0, V6. Chưa có run ID chính thức |

## 1. Hiện tượng

- Trước giao lộ, V6 học một phần độ cong từ vạch loe. Khi COAST, path cong về phía vạch đó.
- Sau đó path mất và xe mô phỏng chạy tiếp mà không có ai lái. Khi LCC hoạt động lại, xe có thể đã ra ngoài làn.
- Cùng lớp lỗi ngoài giao lộ, thấy ở S46 (thêm ngày 2026-12-02, lượt nháp `check_case --run`, seed 1, planner hiện tại):
  - S46 a, b, c, e trượt PP-SWR-051 và 060. Ở a (lối ra vát 3°), xe trôi dần theo điểm giữa hai vạch từ đầu đoạn vát, tới mũi tách đã lệch hơn nửa làn, rồi vào hẳn làn lối ra (DLC phía mở rộng −2,8 m). Ở e (1°) cũng vậy, chậm hơn.
  - S46 d (đầu làn rẽ trái, vát 8:1, 50 km/h) và S47 a–e (làn mở rộng hai bên) đạt.

## 2. Nguyên nhân

- Vạch loe được dùng một mình khi vạch kia không được đo. Ở S44g, trước khi có cờ, V6 còn lấy trung bình hai vạch.
- Khi loại vạch loe, V6 ngừng dùng vạch này nhưng vẫn giữ độ cong đã học. Phương sai đã nhỏ nên vạch còn lại sửa không hết, còn phần ngoài tầm nhìn được kéo dài theo prior.
- Nếu vạch loe đã kéo đường dự báo theo nó, phép so NIS có thể nghi nhầm vạch đúng. Đã thấy ở unit test trên đường tự dựng.
- Ở S44g, sai số này cùng cỡ với độ không chắc chắn của V6, nên chưa tách được phần do nhiễu.
- Thử riêng bộ ước lượng trên đường thẳng tự dựng (chương trình chẩn đoán, không phải benchmark): khi một vạch loe chậm và cờ loe đến sau lúc vạch bắt đầu loe trong tầm nhìn, khe giữa hai vạch mở nhưng phép so NIS không chỉ ra được vạch sai, vì đường dự báo đã bị kéo về giữa hai vạch. Bộ ước lượng chốt dùng cả hai và đi theo trung điểm, nên tâm làn lệch về phía vạch loe khoảng một nửa độ mở. Vạch loe nhanh thì NIS chỉ đúng vạch. Khi vạch loe đã bị nghi, lúc mất vạch đường nhớ gần như không lệch.

## 3. Cách sửa

- Đã thử bỏ độ cong ngoài đoạn hai vạch cùng xác nhận, rồi suy lại theo prior. Unit test vẫn trượt vì V6 chọn nhầm vạch trước khi bỏ phần đã học, nên không giữ bản sửa này.
- Đã cân nhắc rồi bỏ (2026-12-02): giữ một bản dự báo chưa dùng phép đo của vạch nào từ lần cuối hai vạch khớp nhau, kèm bộ cộng dồn độ mở khe, rồi chọn và quay về theo bản đó. Bản này chỉ chồng thêm một lớp phát hiện lên các lớp đang có, nên không đủ tổng quát.
- Cơ chế chọn vạch được xét lại toàn bộ trong [PP-TS-037](../studies/PP-TS-037-line-selection-by-hypothesis/study.md).
- Ca đối chứng phải có cua thật bị gắn cờ sai.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
