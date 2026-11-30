# PP-PR-101 Bên chấm tính chu kỳ nhập làn là chọn sai chức năng

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa bên chấm, chờ hồi quy chính thức |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-030, 054; PP-SWR-142, 143, 145, 043, 124, 131, 132, 061, 018, 063, 153 đến 156 trong ca hết làn |
| Tái hiện | Chạy cục bộ `python3 -m eval.runner S42 a --seed 1` trên bản build `build/planner` (lần chạy nháp, không phải bằng chứng) |

## 1. Hiện tượng

S42 trượt PP-SWR-030 ở mọi chu kỳ nhập làn: 271 chu kỳ. PP-SWR-054 cũng trượt 232 chu kỳ. Cùng lúc LCC planner vẫn lái (619 trên 620 chu kỳ LCC ở REQUEST). PP-SWR-030 áp cho LKA/ELK planner (SRS mục 8, đầu bảng 030 đến 049).

## 2. Nguyên nhân

Khi stand-in nhập làn được chọn, `path_status.active_function` là `LANE_MERGE` và quỹ đạo là của stand-in. `over_refusal` (PP-SWR-030) so giá trị này với chức năng được chọn theo REQUEST, nên mọi chu kỳ nhập làn đều tính là sai. `switch_criteria` (PP-SWR-054) đọc `_hwa(c)`, cũng đòi `active_function == LCC`. Đây là lỗi bên chấm: output đang chấm là của stand-in, không phải của planner. PP-SWR-038 và 100 đến 102 đã đọc output LCC ghi song song (`_planner_continuity_cycle`), hai tiêu chí trên thì chưa.

Cùng lỗi ở PP-SWR-061, 018, 063 (cờ `lane_too_narrow` trên path hợp lệ) và 153 đến 156 (LongitudinalPlan): đã đọc output LCC song song. Cùng lỗi ở nhóm phản ứng khi mất đầu vào (`fault_reaction_criteria`: PP-SWR-142, 143, 145, 043, 124, 131, 132). Nhóm này chưa thấy trượt trong ca nào, nhưng có thể chấm stand-in thay cho planner nếu ca hết làn có lỗi đầu vào.

PP-SWR-177 trượt 39 chu kỳ ở S42a không cùng lỗi này: tiêu chí đọc `lcc_status` trực tiếp. Trong khoảng nhập làn, LCC planner báo `lcc_mode = COAST` dù lane model báo hai vạch MEASURED với độ tin 1,0. Bên chấm coi COAST khi lane khả dụng là sai. Chưa rõ planner từ chối vạch (do hình học khi xe cắt vạch) hay bên chấm thiếu điều kiện; 177 không thuộc phạm vi S42 và cùng số 39 chu kỳ như F27 d. Cần xem riêng, chưa kết luận (lần chạy nháp).

## 3. Cách sửa

Bên chấm đọc output planner ghi song song qua `_planner_continuity_cycle` trong `over_refusal`, trong PP-SWR-054 và trong `fault_reaction_criteria`. Chu kỳ nhập làn chấm theo LCC planner: lái thì là LCC, không lái thì là NONE. Không bỏ qua chu kỳ nhập làn, nên lỗi thật vẫn bị bắt: LKA hoặc ELK đã bắt đầu và còn REQUEST mà planner không lái, hay LCC planner từ chối khi LCC ở REQUEST, vẫn tính sai.

Các chỗ khác đọc `active_function` và `path_status` đã rà: PP-SWR-038 (đã xử lý), 034 đến 042 (đọc `intervention_status` và `lcc_status`), 061 (so hai chu kỳ cùng chức năng), 147 và 047 (đọc `_some_path_valid`, gồm output LCC), 062 và 063 (đo trên xe thật hoặc cờ `lane_too_narrow` do stand-in copy từ LCC). Các chỗ còn lại không chấm stand-in như planner: `_hwa` (chỉ loại chu kỳ nhập làn khỏi phép đo path và DLC, đó là phần của ADAS-LE), 055 đến 058 và 066.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| Chưa có | Test đơn vị `tests/eval/test_lane_merge_scoring.py` đạt. Chờ hồi quy chính thức để ghi Run ID |
