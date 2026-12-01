# PP-PR-125 T_coast tính từ lần đo cuối T2 dùng, không phải từ lúc mất biên đủ tin

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; bản sửa đã vào repo và đạt unit test C, chưa commit, chờ lần chạy chính thức |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-124 |
| Tái hiện | Chưa có run ID chính thức. Unit test `test_coast_is_counted_from_the_last_boundary` trượt trên code tại commit 8f1d108 |

## 1. Hiện tượng

- Một biên vẫn đủ tin nhưng T2 không dùng được, ví dụ vạch bị loại ở kiểm nhất quán. T2 COAST. Khi biên này mất hẳn, `path_valid` về `false` sau chưa đủ `T_coast`.
- Giới hạn thời gian của `flare_hold` ([PP-PR-122](PP-PR-122-t2-flare-flag-noise.md)) gây lỗi tương tự khi chỉ còn vạch loe và đoạn đã quan sát đã hết.

## 2. Nguyên nhân

- T2 chỉ có một đồng hồ, tính từ lần cuối có reference line không phải COAST.
- PP-SWR-124 tính `T_coast` từ lúc lane model không còn biên đủ tin. Theo định nghĩa ở Software Requirements Specification mục 4, biên đủ tin chỉ xét status và confidence, không xét T2 có dùng được biên đó không.

## 3. Cách sửa

- Không còn biên đủ tin: tính `T_coast` từ lúc mất biên cuối.
- Còn biên đủ tin nhưng T2 không dùng được: tính `T_coast` từ lần cuối có reference line không phải COAST, như trước.
- Nếu chỉ đặt lại một đồng hồ khi thấy biên, biên chập chờn có thể giữ path vô hạn. Với hai cách tính trên, thời gian COAST không quá 2·`T_coast`. Unit test `test_flickering_boundary_does_not_extend_coast` kiểm giới hạn này.
- Không thêm parameter. LCC và LKA/ELK planner dùng chung cách tính này.
- Cần xem lại: Software Architectural Design Appendix A.4 chỉ tính dead reckoning trong 1 s. Trường hợp dài nhất ở trên có thể tới 2·`T_coast`.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
