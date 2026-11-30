# PP-PR-102 Chấm FOLLOW và phạm vi theo biến thể đổi sau khi đã có kết quả, không ghi lý do

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã quyết, đã sửa bên chấm, chờ lần chạy chính thức |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-170 đến 173 (V2, M1); phạm vi chấm của mọi requirement có biến thể trong ngoặc ở cột Kiểm chứng |
| Tái hiện | Số liệu chính thức chỉ có ở `20261126-1612-suite-full-8151e17`. Các lần chạy lại dưới đây là chạy nháp để dò, không phải bằng chứng |

## 1. Hiện tượng

Commit c7986d4 (2026-11-28) đổi bốn quy tắc chấm sau khi kết quả 8151e17 (2026-11-26) đã có, không ghi lý do ở đâu:

1. V2 của FOLLOW dùng `LeadTarget.gap` thay cho khe hở thật.
2. M1 lúc vào FOLLOW dùng path LCC thật phát ra (`_follow_entry_path_ok`) thay cho độ lệch ngang của xe trước.
3. `srs_scope(family, anchor)` thu hẹp theo biến thể trong ngoặc ở cột Kiểm chứng.
4. Cùng commit thêm chấm hết làn (xem PP-PR-101).

Hệ quả ở 8151e17: 119 dòng (requirement, họ, biến thể) hết phạm vi; 3 lần chạy trượt BLOCKER (PP-SWR-051, S30 e) và 6 lần trượt MINOR (066 S38 d, 170 S30 i) rời khỏi kết luận. 11 lần chạy BLOCKER PP-SWR-171 của S22 a (ca lấy mẫu) là kết quả chính thức của 8151e17.

## 2. Nguyên nhân và bằng chứng (chạy nháp, build 8151e17 và HEAD, simulator HEAD)

Trên cùng log, so bên chấm cũ (8151e17) với bên chấm mới. Bên chấm cũ trên simulator HEAD tái hiện đúng các lỗi chính thức; planner cũ và mới cho cùng số chu kỳ FOLLOW trên 4 ca đại diện. Khác biệt đến từ bên chấm.

- S22 a, 11 lần chạy lấy mẫu: bên chấm cũ trượt cả 11 (PP-SWR-171). Bên chấm mới sạch 9, còn 2 ca VP-5 trượt 171 một chu kỳ: path phát ở chu kỳ vào FOLLOW lệch từ 0,2 m trở lên, đây là kết quả của planner. Nguyên nhân cũ: bên chấm so độ lệch của xe trước (0,5 m) với 1,25 lần giới hạn M1 (0,25 đến 0,40 m), trong khi M1 của SRS nói về độ lệch của path.
- S30 i, j: bên chấm cũ trượt 170 vì khe hở thật vừa qua 2 m hoặc 50 m trong khi `LeadTarget.gap` planner nhận chưa qua. Bên chấm mới sạch.
- S30 k: bên chấm cũ trượt 171 (planner vào FOLLOW 6 chu kỳ khi nhiễu làm `gap` xuống dưới 50 m). Bên chấm mới trượt 170 một chu kỳ, cùng hành vi planner. 170 không thuộc phạm vi k ở cột Kiểm chứng.
- S30 e, PP-SWR-051: DLC âm (-0,17, -0,95, -1,36 m ở VP-3, 4, 5). Chạy lại với bản build hiện tại cho -0,17 m ở cả hai bên chấm. Đây là xe rời làn thật, bị loại khỏi phạm vi do thu hẹp theo biến thể.
- Sai số `LeadTarget.gap` so với khe hở thật trên các lần chạy nháp: từ -2,8 đến +2,0 m, lệch trung bình theo profile từ -0,36 đến +0,09 m. S30 j và k cách 50 m chỉ 1,5 m nên nhiễu quyết định kết quả. Không đổi hai ca này lúc này.

## 3. Quyết định

1. V2 dùng `LeadTarget.gap`: GIỮ. SRS V2 ghi đúng trường này và đó là giá trị planner nhận. Không có requirement nào chấm sai số của trường này, nên chỉ báo cáo, không ảnh hưởng kết luận: `info.follow_gap_error_max_m`, `follow_gap_truth_outside_cycles`, `follow_gap_cycles` trên các chu kỳ FOLLOW. Khe hở thật dùng định nghĩa cũ (trục trước cộng 1,0 m).
2. M1 lúc vào dùng path đã phát: GIỮ. Giới hạn là min(0,8 m, một nửa khoảng trống làn trừ `dlc_offset_min`), so sánh chặt, cửa sổ 1 s (`DEVIATION_WINDOW_S`, cùng cửa sổ PP-SWR-050). SRS M1 không ghi cửa sổ; 1 s là quy ước của bên chấm. Path thiếu, không hợp lệ hoặc không hữu hạn không bao giờ thành đạt. Test cả hai hướng ở `tests/eval/test_follow_m1.py`.
3. PP-SWR-172: M1 và phần "có path bám hợp lệ" của M2 vào điều kiện duy trì (`keep_ok`), vì chấm được qua path LCC phát ra, với một chu kỳ phản ứng như các điều kiện khác. Phần "hai vạch vẫn mất" của M2 chưa thêm: PP-SWR-174 đã chấm khi hai vạch đủ tin trở lại, với ba chu kỳ liên tiếp. Đưa vào 172 sẽ siết dung sai đó ngầm, nên cần người quyết định. Không đổi ngưỡng nào.
4. Phạm vi theo biến thể: SỬA. Biến thể trong ngoặc là ca thiết kế để thử requirement, không miễn quy tắc cho biến thể khác. Requirement BLOCKER và MAJOR (theo `severity.level`) chấm cả họ như ở 8151e17. Requirement MINOR giữ thu hẹp theo biến thể. Ca lấy mẫu không có anchor nên không thu hẹp (ghi ở SQTS). Độ phủ tách riêng, chỉ tính biến thể được thiết kế (`coverage_scope`).
   Kiểm trên số liệu 8151e17: trong 2.468 cặp (lần chạy, requirement) được khôi phục, 1.078 không áp dụng, 1.006 không phát ra, 381 đạt và 3 trượt (cả ba là 051 S30 e, lỗi thật). Không thấy tiêu chí nào cho kết quả sai ở biến thể mà điều kiện của nó sai.

## 4. Không chứng minh được

- Mọi con số ở mục 2 là chạy nháp. Không có kết luận nào đổi được coi là xác nhận cho tới khi có lần chạy chính thức.
- Chưa so planner cũ và mới trên S30 e và S38 d.
- MCAP không đọc lại được nên không chấm lại từ MCAP; việc so sánh là chạy lại đúng file ca của lần chạy chính thức.
- Hai điểm cần người quyết định: cửa sổ 1 s cho M1, và có đưa "hai vạch vẫn mất" của M2 vào 172 hay không.

## 5. Xác nhận

| Run ID | Kết quả |
|---|---|
| Chưa có | Chờ lần chạy chính thức sau thay đổi |
