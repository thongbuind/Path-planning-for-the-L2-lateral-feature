# PP-TS-032 Điều kiện kết thúc đo góc nào

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã quyết |
| Mở ngày | 2026-11-26 |
| Khóa ngày | — |
| Quyết định ngày | 2026-11-26 |
| Liên quan | PP-SWR-032, 084, 090, 094; PP-PR-093 |

## 1. Câu hỏi

- Quyết định cần đưa ra: điều kiện "góc lệch ≤ `heading_end`" của Điều kiện kết thúc đo góc nào.
- Vì sao cần: ở cua gắt, góc thân xe lệch hướng làn bằng góc trượt cầu sau, nên điều kiện không thể thoả ([PP-PR-093](../../problems/PP-PR-093-end-condition-heading-in-curves.md)).

## 2. Phương án

| ID | Phương án | Cách cài | Ghi chú |
|---|---|---|---|
| V0 | Góc thân xe so với hướng làn | — | Không thoả được ở cua gắt |
| A | Góc giữa hướng chuyển động của tâm trục sau và hướng làn | Planner và bên chấm cộng góc trượt atan(v_y/v) | Đúng mục đích "xe đi song song làn" |
| B | Nới `heading_end` | calibration | Phụ thuộc vehicle profile và a_y; quá lỏng trên đường thẳng |

## 3. Cách đánh giá

Không chạy so sánh phương án. V0 sai vì lý do vật lý, không phụ thuộc kết quả benchmark. Tác động đo bằng hồi quy sau khi đưa vào.

## 4. Lần chạy

| Run ID | Phương án | Ghi chú |
|---|---|---|

## 5. Kết quả

Số đo làm căn cứ nằm ở PP-PR-093 (lần chạy nháp): 346/346 chu kỳ gần tâm không thoả điều kiện góc ở R = 250 m, 25 m/s; góc thân trung vị 1,08°, hướng chuyển động 0,12°.

## 6. Đề xuất

A.

## 7. Quyết định

- Người quyết, ngày: thongbui, 2026-11-26
- Chọn: A
- Lý do: điều kiện phải thoả được khi xe bám đúng làn. `heading_end` giữ nguyên giá trị.
- Đưa vào: Software Requirements Specification mục 4 (1.29); Software Detailed Design mục T9; `planner/src/intervention.c`; `eval/metrics.py`
- Hồi quy: [20261126-1145-suite-regression-d5d960a](../../runs/20261126-1145-suite-regression-d5d960a/report.md)

Lưu ý: quyết định được đưa ra sau khi đã thấy ca S12 d trượt. Căn cứ là phép phân tích góc trượt ở trên, không phải số ca đạt.
