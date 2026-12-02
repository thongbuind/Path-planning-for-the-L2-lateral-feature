# PP-PR-132 LCC lắc ngang quanh tâm làn trong cua tay áo khi Lane Model chỉ báo phần quan sát được

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; S43 nằm trong ODD nên là việc của planner; bên chấm đã kiểm, đúng; chưa tìm nguyên nhân |
| Mở ngày | 2026-12-02 |
| Requirement bị ảnh hưởng | PP-SWR-051, 070; liên quan 050, 149 |
| Tái hiện | `python3 -m eval.runner S43 a`, seed 1, VP-0, lần chạy nháp sau khi sửa PP-PR-126 (cây làm việc chưa commit, chưa có run ID chính thức) |

## 1. Hiện tượng

- Sau khi camera mô phỏng giữ đúng P1–P4 (PP-PR-126), S43 a, b, c, d đều trượt PP-SWR-051.
- S43a: DLC nhỏ nhất so với làn thật là −1,18 m, độ lệch của xe lớn nhất 1,80 m, a_y của xe lớn nhất 1,98 m/s².
- Độ lệch ngang của trục sau, đo trên đường của bên chấm: trước t = 11 s (đoạn thẳng và đầu cung) không quá 0,14 m. Từ t = 11 s tới hết ca, d dao động giữa −1,77 và +1,80 m, 10 lần đổi dấu, nửa chu kỳ trung vị 1,2 s. Xe không rời đường; xe lắc qua lại quanh tâm làn.
- Cùng ca với lỗi F29 a (camera cũ báo cả đoạn quay ngược): đạt, DLC +0,51 m. S43 b, c, d cũng đạt với F29 a (+0,51, +0,45, +0,51 m).
- Đoạn vạch báo ở S43 ngắn lại còn khoảng 16–21 m. LCC giữ `lcc_mode` = 1 suốt ca. Từ t ≈ 13 s hai vạch ngoài của một phía bị Lane Model báo LOST, từ t ≈ 15 s thêm vạch trong cùng phía đó; chỉ còn hai vạch phía kia MEASURED.
- Ngoài S43, S41 f trượt PP-SWR-051 cả với camera cũ (−0,99 m) lẫn camera mới (−0,99 m), nên không do thay đổi này. Chưa chạy hết các ca khác trong 29 đường bị ảnh hưởng.

## 2. Nguyên nhân

Chưa tìm. Đã xác định:

- **ODD:** Software Requirements Specification 1.35 cố ý đưa S43 vào phạm vi kiểm chứng LCC; mục 5 không giới hạn bán kính cua. Tầm nhìn 16–21 m ở 5,6 m/s là 3 giây nhìn trước, trên `t_view_hwa` = 1,5 s, nên cổng tầm nhìn không rút LCC. a_y cần khoảng 1,2 m/s², xa aysmax. Vậy S43 nằm trong ODD và kết quả mong đợi `drive` đúng.
- **Bên chấm đúng:** phép chiếu của bên chấm dùng đường đã đưa về làn của xe (`lane_relative`); chiếu trên đường thô cho số sai (tôi đã thử sai một lần). Với đường đúng, DLC nhỏ nhất theo từng chu kỳ cỡ −1,26 m, khớp với −1,18 m của tiêu chí. `judged_051` chỉ loại chu kỳ LCC không lái, ghi đè của tài xế và a_y cần quá aysmax; không loại chu kỳ lệch.
- Phép chiếu của bên chấm chưa đáng tin cho S43d (cua phải): d ra tới ±25 m, nên số đo d của S43d trong mục này không dùng được.

- **Path cong hơn làn thật.** Trong lượt nháp trên, từ cuối đoạn clothoid tới hết đoạn đo, độ cong của path LCC lớn hơn độ cong tâm làn thật suốt cả đoạn, kể cả trước lúc xe bắt đầu lắc. Path chỉ dài khoảng 16–17 m, nằm trong tầm nhìn đã báo, nên phần bị cong quá nằm ngay trong đoạn camera thấy.

Giả thuyết cần kiểm tiếp, chưa có bằng chứng:
- Khi hai vạch cùng một phía mất, tâm làn suy từ hai vạch phía kia và bề rộng làn nhớ; sai số này kích dao động. Dao động bắt đầu quanh t = 11–12 s, trước lúc vạch báo LOST ở 13 s, nên có thể còn nguyên nhân khác ở tầm nhìn ngắn (T4, T5 hoặc V6).
- Dao động chu kỳ khoảng 2,4 s giống kiểu hiện tượng của PP-PR-118 (xe lắc quanh tâm làn khi camera kém), cần so sánh.

## 3. Cách sửa

Chưa sửa. Việc cần làm theo thứ tự:
1. Tìm nguyên nhân ở planner bằng log S43a: so tâm làn planner dùng với tâm làn thật theo thời gian, và theo số vạch MEASURED. Sửa cơ chế chung, không sửa riêng cho S43.
2. PP-TS-036 đã có S43 a, d trong bộ ca; nếu nguyên nhân nằm ở bộ ước lượng đường thì V0 đến V6 so sánh được ở đó.
3. Kiểm phép chiếu của bên chấm cho S43d (cua phải), vì d ra ngoài khoảng hợp lý.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
