# PP-TS-033 Giới hạn 30 m của FOLLOW tính cho đoạn nào

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã quyết |
| Mở ngày | 2026-11-26 |
| Khóa ngày | — |
| Quyết định ngày | 2026-11-26 |
| Liên quan | PP-SWR-170 đến 173; PP-PR-091 |

## 1. Câu hỏi

- Quyết định cần đưa ra: M5 "< 30 m" tính cho một phiên FOLLOW hay cho cả một lần mất vạch làn mình.
- Vì sao cần: mỗi lần FOLLOW bị ngắt một chu kỳ, quãng 30 m được đếm lại; planner bám xe khoảng 50 m trong một lần mất vạch ([PP-PR-091](../../problems/PP-PR-091-follow-distance-limit-restarts.md)).

## 2. Phương án

| ID | Phương án | Cách cài | Ghi chú |
|---|---|---|---|
| V0 | Từ lúc vào FOLLOW | — | Giới hạn không có hiệu lực khi FOLLOW ngắt quãng |
| A | Tổng quãng đi ở FOLLOW từ lần gần nhất hai vạch L1, R1 đủ tin | Planner cộng dồn, đặt lại khi hai vạch đủ tin; bên chấm đo như vậy | Đúng giới hạn "tối đa 30 m" của mentor |
| C | Chỉ sửa planner | — | SRS và bên chấm không kiểm được |

## 3. Cách đánh giá

Không chạy so sánh phương án: đây là sửa lỗ hổng của giới hạn an toàn. Tác động đo bằng hồi quy.

## 4. Lần chạy

| Run ID | Phương án | Ghi chú |
|---|---|---|

## 5. Kết quả

Số đo làm căn cứ ở PP-PR-091 (lần chạy nháp).

## 6. Đề xuất

A.

## 7. Quyết định

- Người quyết, ngày: thongbui, 2026-11-26
- Chọn: A
- Lý do: giới hạn 30 m là điều kiện của mentor cho một tình huống mất vạch.
- Đưa vào: Software Requirements Specification mục 8.13, M5 (1.29); Software Detailed Design mục T12; `planner/src/follow.c`; `eval/metrics.py`
- Hồi quy: [20261126-1145-suite-regression-d5d960a](../../runs/20261126-1145-suite-regression-d5d960a/report.md)
