# PP-PR-121 T2 dùng khoảng cách đã nhớ của một biên ngoài cho biên khác

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; bản sửa đã vào repo và đạt unit test C, chưa commit, chờ lần chạy chính thức; cần làm rõ PP-SWR-147 |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-051, 148; liên quan 147 |
| Tái hiện | S44h, VP-0, seed 1, kéo dài tới 32 s: ngay sau giao lộ, trước khi có vạch làn mình. Chưa có run ID chính thức. Unit test `inference_forgets_another_boundary` trượt trên code trước khi sửa. |

## 1. Hiện tượng

- Sau giao lộ, lane model chưa có vạch làn mình nhưng đã có mép đường trái đủ tin. LCC planner báo path hợp lệ ở mode INFERRED, với tâm làn suy ra nằm về phía phần đường ngược chiều.
- Tâm này nhảy giữa nhiều vị trí khi mép trái và mép phải lần lượt đủ tin.

## 2. Nguyên nhân

- T2 nhớ khoảng cách từ mỗi biên ngoài tới tâm làn theo slot (L2, R2, mép trái, mép phải), không theo biên đã đo.
- Khoảng cách không hết hạn khi track của biên bị bỏ sau `T_confirm`. Phương sai chỉ tăng `q_mem` mỗi giây, nên sau nhiều giây T2 vẫn coi nó là chính xác.
- Mép đường trước giao lộ ở gần làn. Mép đường xuất hiện sau giao lộ vào cùng slot nhưng là mép khác và ở xa hơn. T2 trừ khoảng cách cũ nên ra tâm sai.
- Software Detailed Design mục 5 bước 4 chưa ghi khi nào khoảng cách hết hiệu lực.

## 3. Cách sửa

- Bản thử: `update_outer` trong `planner/src/reference_line.c` xóa khoảng cách khi track của biên đó bị bỏ, hoặc khi T2 nhận biên ở vị trí khác. T2 học lại khi cả hai vạch làn mình cùng đủ tin.
- Áp dụng cho mọi phương án của PP-TS-036, không theo kịch bản và không thêm tham số.
- Hệ quả: khi biên ngoài mất quá `T_confirm` rồi hiện lại mà chưa có vạch làn mình, LCC không suy tâm làn từ khoảng cách cũ. `path_valid` có thể là `false` lâu hơn trước.
- Cần làm rõ PP-SWR-147: câu hiện tại yêu cầu giữ `path_valid = true` khi còn một biên khác đủ tin, cả khi chưa biết khoảng cách từ biên đó tới tâm làn. Đề xuất chỉ áp dụng khi khoảng cách này còn hiệu lực hoặc hai mép xác định được làn. Chưa đổi Software Requirements Specification và evaluator.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
