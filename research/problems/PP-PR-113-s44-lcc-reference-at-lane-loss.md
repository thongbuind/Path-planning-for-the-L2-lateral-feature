# PP-PR-113 LCC giữ đường tham chiếu cong khi mất biên tại giao lộ

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở, chờ xác nhận chính thức |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-051, 124, 147, 148, 177 |
| Tái hiện | S44f, g, h, VP-0, VP-1, VP-5, seed 1. Bắt đầu bằng S44f VP-0 cấu hình mặc định. Dùng S44h với ACC bật để đối chiếu pha mất biên. |

## 1. Hiện tượng cần tái hiện

- S44f: đường tham chiếu dùng trong COAST có thể làm xe đổi hướng trước khi path hết hiệu lực. Đối chiếu độ cong của path, góc lái và vị trí xe theo tuyến thẳng đã định trong ca.
- S44h: kiểm thời điểm mất từng biên, bắt đầu COAST, hết hiệu lực path và nhận lại biên. S44a, b, c dùng để kiểm chuyển LANE, INFERRED và COAST khi camera chập chờn.

## 2. Nguyên nhân cần kiểm

- T2 có thể chọn vạch loe hoặc đoạn ở xa làm nguồn cập nhật hình học gần xe. T5 thay hệ số độ cong và lưu kết quả để COAST dùng lại. Cần replay cùng đầu vào để xác định chu kỳ đường tham chiếu bắt đầu đổi hướng.
- Nhánh `flare_hold` dùng hình học lưu từ chu kỳ trước nhưng lấy tầm nhìn của vạch loe và đặt lại bộ đếm COAST. Bộ chấm PP-SWR-177 suy mode từ trạng thái và confidence của biên trong input. Cần đối chiếu cả nguồn hình học và điều kiện chấm.
- Lateral Controller chạy thử lấy điểm nhìn trước ở 0,5 s. Khi `observed_horizon_s` ngắn hơn, đối chiếu độ cong và điểm lấy mẫu của controller với phần path đã quan sát theo PP-ASM-021.

## 3. Hướng sửa

Kiểm hình học của biên trên phần quan sát chung đã bù ego-motion. Chọn biên còn biểu diễn hành lang hiện tại. Dùng biên xa để nối với đường gần đã có khi hai đoạn tương thích. Khi hết hỗ trợ hình học, COAST theo đường gần cuối cùng đủ tin và giữ giới hạn `T_coast`. Gắn mode và tầm quan sát với nguồn thật sự dựng path. Giữ tiêu chí chấm độc lập với trạng thái nội bộ planner.

## 4. Xác nhận

Chạy S44a đến h với cùng cấu hình và profile. Kiểm PP-SWR-051, 124, 147, 148, 177 và continuity theo PP-SWR-100 đến 102. Dùng S41, S43, F03, F06, F21 và F28 làm đối chứng cho cua thật, vạch sai hình và suy biên. Chưa có lượt xác nhận chính thức.
