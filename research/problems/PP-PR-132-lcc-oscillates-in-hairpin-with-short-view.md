# PP-PR-132 LCC lắc ngang quanh tâm làn trong cua tay áo khi Lane Model chỉ báo phần quan sát được

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; S43 nằm trong ODD nên là việc của planner; bên chấm đã kiểm, đúng; đã tìm nguyên nhân (bộ xem trước độ cong); bản sửa đã vào repo và đạt unit test C, chưa commit; regression nháp xong, chưa có lượt mốc để so |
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

Bộ xem trước độ cong (`curve_preview.c`, `pp_curve_preview_update`) đo sai độ dốc của độ cong khi đường đã quay nhiều so với xe. Nó lấy `scale · half · y'''` của cubic tâm làn, tức chỉ đạo hàm bậc ba. Trên cung tròn, y''(x) tăng theo x chỉ vì đường nghiêng dần, dù độ cong không đổi. Độ dốc đúng của độ cong theo x là (y'''·g − 3·y'·y''²)/g^2,5 với g = 1 + y'² (theo quãng đường thì chia thêm √g, như `point_on_cubic` dùng cho node). Ở S43a lúc 9 s (tầm nhìn 0–19 m, giữa đoạn y' ≈ 0,41), hai số hạng gần bằng nhau (khoảng 0,0025 mỗi số hạng), nên độ dốc thật gần 0; bộ xem trước bỏ số hạng thứ hai nên thấy cua đang siết dần và ước lượng độ cong phía trước 0,066–0,087 thay vì 0,040. Bước hỗ trợ cua (`pp_curve_preview_support`, áp trong `pp_feasibility_limit_candidate`) đổi ước lượng đó thành sàn gia tốc ngang và ép độ cong path ở 10–15 m lên 0,078, đúng trần a_y của bước hỗ trợ ở 20 km/h. Path cắt vào trong cua, xe theo path rời tâm làn, rồi dao động.

Bằng chứng (lượt nháp S43a seed 1, trễ camera 0, thư viện planner có in chẩn đoán dựng trong thư mục tạm, không phải benchmark):
- Đường tham chiếu đưa vào bộ sinh path đúng: độ cong ở 0, 5, 10, 15 m là 0,038–0,041 suốt đoạn cung. Path quintic vừa sinh cũng bám đúng tham chiếu.
- Sau bước giới hạn candidate có hỗ trợ cua, độ cong ở 10 và 15 m lên 0,047–0,078; bước nối path cũ và giới hạn cuối giữ nguyên mức đó. Path trong log là path sau các bước này.
- Sửa riêng số hạng độ dốc như trên trong bản thử: path bám 0,039–0,042, độ lệch ngang của xe so với tham chiếu ở trong ±0,15 m từ 9 s tới 23 s.
- Lượt nháp so trước và sau sửa công thức (seed 1, thư viện thử trong thư mục tạm): S43 a, b, c đổi từ trượt PP-SWR-051 (DLC −1,18, −1,17, −1,12 m) sang đạt (+0,52 m); S43d từ trượt (−41,2 m, số đo bị ảnh hưởng bởi phép chiếu của bên chấm) sang đạt (+0,52 m). S41a (+0,64 m) và S45a (+0,45 m) không đổi. Thêm S41 b–g, S1 a–g: S41c đổi từ trượt (−1,11 m) sang đạt (+0,52 m); S41 d, f trượt cả trước lẫn sau (−0,99 m trước, −0,99 và −1,00 m sau), tức không do bản sửa; 11 ca còn lại đạt với DLC giống hệt trước. Bước hỗ trợ cua cũng là chỗ của [PP-PR-124](PP-PR-124-curve-support-floor-at-aysmax.md) (mức sàn), nên khi sửa cần chạy lại cả unit test của PR đó.
- Bản thử chỉ sửa số hạng độ dốc vẫn ước lượng cao hơn thật khoảng 40 % trong sim (hỗ trợ 0,4–0,8 m/s², ứng với độ cong khoảng 0,057) và 10–19 % trong unit test cung R 25 m. Cùng gốc: phép khớp cubic cho y''(giữa) bằng trung bình có trọng số của y''(x) thật, mà y'' = κ·g^1,5 thay đổi theo x trên đường nghiêng, trong khi code chỉ chia cho g ở điểm giữa. Ngoài ra lưới đặt theo x trong khi path tra theo quãng đường.

Các khâu đã loại trừ:

- **ODD:** Software Requirements Specification 1.35 cố ý đưa S43 vào phạm vi kiểm chứng LCC; mục 5 không giới hạn bán kính cua. Tầm nhìn 16–21 m ở 5,6 m/s là 3 giây nhìn trước, trên `t_view_hwa` = 1,5 s, nên cổng tầm nhìn không rút LCC. a_y cần khoảng 1,2 m/s², xa aysmax. Vậy S43 nằm trong ODD và kết quả mong đợi `drive` đúng.
- **Bên chấm đúng:** phép chiếu của bên chấm dùng đường đã đưa về làn của xe (`lane_relative`); chiếu trên đường thô cho số sai (tôi đã thử sai một lần). Với đường đúng, DLC nhỏ nhất theo từng chu kỳ cỡ −1,26 m, khớp với −1,18 m của tiêu chí. `judged_051` chỉ loại chu kỳ LCC không lái, ghi đè của tài xế và a_y cần quá aysmax; không loại chu kỳ lệch.
- Phép chiếu của bên chấm chưa đáng tin cho S43d (cua phải): d ra tới ±25 m, nên số đo d của S43d trong mục này không dùng được.

- **Path cong hơn làn thật.** Trong lượt nháp trên, từ cuối đoạn clothoid tới hết đoạn đo, độ cong của path LCC lớn hơn độ cong tâm làn thật suốt cả đoạn, kể cả trước lúc xe bắt đầu lắc. Path chỉ dài khoảng 16–17 m, nằm trong tầm nhìn đã báo, nên phần bị cong quá nằm ngay trong đoạn camera thấy.

- Thử riêng bộ ước lượng trên cua R 25 m tự dựng, tầm nhìn tới 16–20 m, camera khớp bậc 2 hoặc 3, có nhiễu, có mất một vạch (chương trình chẩn đoán, không phải benchmark): độ cong ước lượng lệch không quá khoảng 5 % và không lệch về một phía. Vậy phần lõi của bộ ước lượng không giải thích được path cong quá; cần xem đầu vào camera mới và khâu kiểm tra, chọn vạch trong lượt chạy thật.

- Lượt nháp ghi đầu vào camera (S43a seed 1, camera P1–P4, trễ camera 100 ms): L1, R1 đều MEASURED, độ tin 1,0, tầm nhìn 19–24 m. Path LCC cong hơn vạch camera 1,5–1,9 lần ngay từ lúc xe còn gần tâm làn, nên độ cong bị khuếch đại bên trong planner. Lượt nháp cùng ca với trễ camera 0 ms cho path cong gần như y hệt, nên bước bù trễ camera không phải nguyên nhân.
- Phát hiện phụ trong cùng lượt: khâu kiểm tra vạch bật cờ loe cho R1 từ 8,26 s trên cung tròn R 25 m, dù vạch không loe. Bộ ước lượng không nghi vạch đó nên không ảnh hưởng ca này, nhưng là cờ sai cần xem riêng.

- Đọc lại log của lượt nháp trễ 100 ms (S43a seed 1), đổi path sang tọa độ thế giới: độ cong ghi trong từng điểm path khớp với độ cong tính từ chính hình học các điểm đó, nên bước đổi Frenet sang Cartesian không sai. Công thức độ cong của cubic và của node có chia (1 + y'²)^1,5. Path lệch vào phía trong cua so với tâm làn thật ngay từ khi xe còn gần tâm làn: ở điểm 15 m, lệch 0,26 m lúc t = 8,0 s, 0,71 m lúc 9,0 s, 2,1 m lúc 10,0 s. Xe chỉ bắt đầu rời tâm làn sau đó.
- Bộ ước lượng đường chạy riêng trên hình học kiểu S43a (thẳng, clothoid 20 m, cung R 25 m, tầm nhìn 16–22,5 m, có nhiễu, bậc 2 và 3): độ cong đúng 0,040 trong khoảng 0,002, không phép đo nào bị bỏ hay vượt cổng. Nạp lại đúng các vạch L1, R1 mà camera sim gửi trong S43a cùng chuyển động thật: cũng ra 0,040–0,041. Chuyển động xe planner nhận khớp chuyển động thật tới khoảng 0,001° mỗi khung.

Giả thuyết đã có trước khi tìm ra nguyên nhân, giữ để kiểm lại sau khi sửa:
- Khi hai vạch cùng một phía mất, tâm làn suy từ hai vạch phía kia và bề rộng làn nhớ; sai số này kích dao động. Dao động bắt đầu quanh t = 11–12 s, trước lúc vạch báo LOST ở 13 s, nên có thể còn nguyên nhân khác ở tầm nhìn ngắn (T4, T5 hoặc V6).
- Dao động chu kỳ khoảng 2,4 s giống kiểu hiện tượng của PP-PR-118 (xe lắc quanh tâm làn khi camera kém), cần so sánh.

## 3. Cách sửa

Đã sửa trong repo, chưa commit. `pp_curve_preview_update` đưa độ nghiêng vào mô hình đo thay cho việc chia một hệ số ở điểm giữa:
- Trọng số của mỗi mẫu trong hai phép đo (độ cong giữa đoạn và độ dốc) nhân thêm g(x)^1,5 của cubic tại mẫu đó; giá trị quan sát là y''(giữa) và y''' thô của cubic. Như vậy mô hình đo khớp với đẳng thức của phép khớp bình phương tối thiểu trên đường nghiêng, sửa cả số hạng độ dốc lẫn phần ước lượng cao còn lại.
- Mỗi mẫu đặt vào lưới theo quãng đường dọc vạch (tích phân √g), không theo x. Điều kiện đoạn quan sát nằm trong lưới cũng kiểm theo quãng đường.
- Sàn nhiễu `sigma_kappa_min` đổi sang đơn vị y'' bằng cùng hệ số nghiêng tại điểm giữa.
- Unit test mới `test_tilted_circle_is_not_tightening` (hai chiều cua): cubic khớp từ cung R 25 m trên 0–19 m, độ cong xem trước ở 0–20 m nằm trong 10 % của 1/R. Bản cũ trượt test này; bản chỉ sửa số hạng độ dốc cũng trượt (0,044–0,048). Cả 20 test C đạt.

Lượt nháp với bản sửa cuối (thư viện build từ repo, seed 1): S43 a–d và S41c đạt (+0,52 m); S41 d, f vẫn trượt như trước sửa (−0,99, −1,00 m); S41 a, b, e, g, S45a, S1 a–g đạt với DLC giống trước sửa.

Regression nháp ngày 2026-12-02 (thư viện chỉ có bản sửa này, chưa có PP-PR-129; bộ regression, 5 tiến trình): 85/1.908 lượt trượt, 87 trượt ngoài phạm vi, 0 lỗi chạy. Phần lớn lượt trượt là PP-SWR-032, 090, 094 của LKA và ELK (F01 c, F26, G01, S12). Chưa có lượt mốc cùng commit mà không có bản sửa, nên chưa tách được lượt nào do bản sửa. Lần chạy chính thức gần nhất (d5d960a, 2.310 lượt) khác cả bộ ca lẫn planner, không so trực tiếp được.

Việc còn lại theo thứ tự:
1. Chạy lại các lượt trượt bằng thư viện cùng commit nhưng không có bản sửa, để tách lượt do bản sửa; rồi lần chạy chính thức.
2. Xem riêng cờ loe sai của R1 trên cung tròn.
3. Kiểm phép chiếu của bên chấm cho S43d (cua phải), vì d ra ngoài khoảng hợp lý.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
