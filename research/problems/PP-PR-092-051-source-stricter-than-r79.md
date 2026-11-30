# PP-PR-092 PP-SWR-051 ghi nguồn R79 nhưng đo chặt hơn bài thử R79

| Mục | Nội dung |
|---|---|
| Trạng thái | Ghi nhận; không đổi ngưỡng |
| Mở ngày | 2026-11-26 |
| Requirement bị ảnh hưởng | PP-SWR-051 (cột nguồn); liên quan định nghĩa DLC |
| Tái hiện | Không cần lần chạy: đối chiếu văn bản |

## 1. Hiện tượng

| Văn bản | Đo tới đâu |
|---|---|
| ADAS Function Specification mục 5 (DLC dùng cho PP-SWR-051) | Mép ngoài lốp trước tới mép trong của vạch, như DTLE của Euro NCAP |
| UN R79 Annex 8, 3.2.1.2 | Mép ngoài lốp trước không vượt mép ngoài của vạch |
| Software Qualification Test Specification, bài R79 S1 (g) | Mép ngoài vạch |

PP-SWR-051 chấm chặt hơn bài thử R79 đúng bằng bề rộng vạch. Cột nguồn của requirement chỉ ghi R79 5.6.2.1.1.

## 2. Nguyên nhân

PP-SWR-051 dùng chung định nghĩa DLC với các requirement can thiệp. Cột nguồn không ghi phần chặt hơn.

## 3. Cách sửa

Không đổi ngưỡng: đổi sau khi đã thấy kết quả là trái quy tắc đánh giá độc lập, và chấm chặt hơn là phía an toàn. Việc còn lại: ghi ở cột nguồn của PP-SWR-051 rằng phép đo chặt hơn R79 Annex 8 theo bề rộng vạch. Làm ở lần sửa Software Requirements Specification kế tiếp.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
