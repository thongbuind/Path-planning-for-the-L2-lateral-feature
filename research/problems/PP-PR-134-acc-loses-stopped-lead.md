# PP-PR-134 ACC chạy thử mất mục tiêu khi xe trước đứng yên

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa, chờ xác nhận chính thức |
| Mở ngày | 2026-12-03 |
| Phạm vi | ACC chạy thử, S11 vòng kín |
| Tái hiện | S11b, VP-0, seed 1, ACC bật. Bundle gốc ở [PP-PR-133](PP-PR-133-s11b-rear-end-contact-hidden-by-pass.md) |

## 1. Hiện tượng

Trong đoạn xe trước đứng yên, ACC chạy thử đổi giữa FOLLOW và CRUISE khi xe thử còn đang tiến về phía mục tiêu. Đã quan sát va chạm ở S11b. Cần xác nhận thêm S11a.

## 2. Nguyên nhân

Khi xe trước dừng, `LeadSelector` loại mục tiêu ở các khung có `vx <= 0`. Khi cảm biến sót xe trước hoặc `ObjectList` bị trễ, bộ chọn giữ ID theo PP-PR-083 nhưng trả `None` cho ACC. ACC chuyển sang CRUISE trong các chu kỳ đó và có thể tăng tốc về phía xe đang dừng.

## 3. Cách sửa

- Xe đã chạy cùng chiều vẫn đủ điều kiện khi dừng. Kẹp tốc độ đo âm nhẹ về 0 và loại xe có `vx <= -MOVING_MPS`. Xe đang cắt ngang không được ghi nhận là xe đã chạy cùng chiều.
- Khi mất phát hiện hoặc `ObjectList` trễ, ngoại suy khoảng hở từng chu kỳ từ vận tốc tương đối trong cửa sổ `KEEP_S`. Bỏ dự báo khi hết hạn, khoảng hở về 0 hoặc có ứng viên khác.

## 4. Xác nhận

Regression test mô phỏng xe trước dừng rồi chạy lại, ở cả chế độ lý tưởng và có nhiễu vận tốc, xen kẽ khung bỏ sót và thiếu `ObjectList`. Các ca đối chứng kiểm tra hết hạn giữ track, khoảng hở hết, xe ngược chiều và xe cắt ngang rồi dừng.

Chờ lượt chạy chính thức S11 a–d với Quintic và QP.
