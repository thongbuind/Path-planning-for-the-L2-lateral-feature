# PP-PR-130 S44 chưa thử đúng tình huống ngã tư của mentor

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; biến thể, seed, SRS và tiêu chí chấm đã sửa trong repo, chờ lần chạy chính thức. Mốc 1° chưa chấm ở S44f, S44g |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-054, 072, 073, 074, 124 |
| Tái hiện | Đầu vào, không cần planner: `python3 -m eval.s44_probe S44 f g h t u v w x`. Hành vi: S44f seed 3, S44g seed 1 và 3, S44c seed 1, VP-0. Chưa có run ID chính thức |

## 1. Hiện tượng

- **Vạch cong quá nhẹ.** Trong ảnh mentor, ở T+0 vạch trái lệch ngang khoảng 23 m và hướng cuối vạch khoảng 79°. Đầu vào camera seed 1: S44f lệch tối đa 0,61 m và 12°, S44g 4,0 m và 48°. Lúc cong nhất, độ tin cậy của cả hai đã dưới `conf_ego`, nên S44 chưa có vạch vừa cong mạnh vừa đủ tin.
- **Thừa biến thể.** 18 biến thể, nhiều biến thể thử xe khác, đèn hoặc ghi đè, là những ý mentor không nêu. S44c cho nhận nhầm vạch qua đường thành vạch làn, trong khi mentor nói trường hợp này không xảy ra.
- **Thiếu seed.** Camera giao lộ có mất mẫu và nhiễu theo seed, nhưng bộ chạy xếp vào loại không nhiễu nên chỉ chạy seed 1. Các lượt S44f, g trượt PP-SWR-051 đã biết nằm ở seed khác (PP-PR-128).
- **Thiếu tiêu chí 1°.** Mentor yêu cầu báo tài xế trước khi vô lăng lệch quá 1° về phía giao lộ. Ở S44f và S44g, vô lăng vượt 1° trước cả khi COAST bắt đầu, và trước khi `path_valid = false`. Vì vậy, rút ngắn `T_coast` hoặc báo lúc COAST vẫn muộn.
- **Không chấm độ trôi sau khi LCC tắt.** PP-SWR-051 chỉ chấm khi LCC đang lái. S44c seed 1 có góc lái lớn lúc LCC còn lái, sau đó xe trôi vì simulator không có tài xế, nhưng ca vẫn đạt.

## 2. Nguyên nhân

- S44f chỉ mô phỏng đầu dải phân cách rộng 1,2 m. S44g chỉ theo một đoạn ngắn của gờ cong.
- `eval/generate.py` chỉ coi `fit_noise` và lỗi nhiễu là nguồn nhiễu.
- SRS chưa có yêu cầu về mốc 1° và chưa có yêu cầu giữ LCC khi còn vạch tốt. Bài chấm chỉ bắt lỗi thứ hai qua kiểm tra từ chối thừa.
- PP-SWR-124 chỉ xét trạng thái và độ tin cậy, nên không rõ `T_coast` tính từ đâu khi chỉ còn vạch cong. PP-SWR-054 còn bắt giữ path dưới 60 km/h cả khi đã mất mọi biên, mâu thuẫn với PP-SWR-124.
- Chưa rõ vì sao xe đánh lái ở S44c.

## 3. Cách sửa

| Việc | Trạng thái |
|---|---|
| Giữ b, f, g; thêm t–x theo hình T-3 đến T+0 (`sim/sensors/line_sweep.py`). Chọn theo ý của mentor, không theo kết quả của planner | Đã sửa |
| 15 biến thể khác chuyển sang `S44.retired.anchors.xosc`. Kịch bản nạp ra không đổi, nên PP-PR-113 đến 119 và PP-TS-036 vẫn chạy lại được | Đã sửa |
| Camera giao lộ, trừ mức `clean`, được tính là có nhiễu khi chọn seed | Đã sửa |
| Mốc 1° (PP-SWR-072): trừ góc vô lăng của lượt đối chứng cùng seed, trong đó vạch không cong. Nhiễu của vạch cong dùng luồng riêng để hai lượt trùng nhiễu | Đã sửa cho u, v, w, x |
| Mốc 1° ở f, g | Chưa làm. Nhiễu của camera giao lộ thay đổi theo vị trí xe nên hai lượt không trùng nhiễu. Nếu gắn nhiễu theo từng điểm thì các seed tái hiện của PP-PR-128 không còn dùng được; làm sau khi xử lý PP-PR-128 |
| Giữ LCC khi còn vạch tốt (PP-SWR-073). Chỉ còn vạch cong theo giao lộ thì được, nhưng không bắt buộc, tính `T_coast` từ lúc đó (PP-SWR-124). PP-SWR-054 loại trừ điều kiện của PP-SWR-124, 142 đến 145 | Đã sửa |
| Xe còn trong làn 1 s sau khi path mất ở giao lộ (PP-SWR-074). Không chấm lâu hơn, vì simulator không có tài xế | Đã sửa |
| Tìm nguyên nhân đánh lái ở S44c | Chưa làm |

- Ca chỉ còn vạch cong đủ tin từ T-3 không thuộc bộ chấm. Ca này khó hơn mô tả của mentor, khó phân biệt với cua thật, và SRS chưa quy định kết quả mong đợi. Chỉ dùng ca này để chẩn đoán khi sửa PP-PR-128, kèm ca cua thật làm đối chứng.
- PP-SWR-147 và 148 không thêm S44f và S44g. Với `conf_inferred` = 0,8, đầu vào của hai ca này (seed 1–4 và 6) chỉ có 2–4 frame không có vạch làn mình đủ tin mà còn biên khác đủ tin. Các frame này ở cuối giao lộ, khi trục sau xe vẫn còn trong hộp giao lộ.
- Vạch cong theo giao lộ được xác định bằng cách so với làn thật, không dùng cơ chế của planner. Ở đầu vào seed 1–3, cách này nhận ra vạch cong ở u–x liên tục từ trước T-3 tới sát T+0, và không gắn vạch nào ở t và f. S44g có 2–4 frame. S44b chỉ có 5 frame ở seed 2 do nhiễu; điều này chỉ nới PP-SWR-073, 124 và kiểm tra từ chối thừa.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| | Chưa có lần chạy chính thức |
