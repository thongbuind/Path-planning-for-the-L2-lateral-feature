# PP-TS-037 Bộ ước lượng đường chọn vạch tin được bằng một cơ chế chung

| Mục | Nội dung |
|---|---|
| Trạng thái | Kế hoạch đã khóa, sửa lần 1 (thêm V3); V1, V2 bị loại bằng unit test; đang cài V3, chưa có lần chạy |
| Mở ngày | 2026-12-02 |
| Khóa ngày | 2026-12-02 |
| Quyết định ngày | — |
| Liên quan | PP-PR-128, 129, 122; PP-ADR-022; PP-TS-036 (V6); PP-SWR-051, 124, 147, 148, 016 |

## 1. Câu hỏi

- Quyết định cần đưa ra: khi hai vạch làn mình không còn cùng một hình dạng, bộ ước lượng đường (`road_estimator.c`) quyết định tin vạch nào bằng cơ chế nào.
- Lớp tình huống, theo hình học chứ không theo kịch bản:
  - Một vạch tách khỏi hình dạng làn về phía ngoài, nhanh hoặc chậm: gờ ngã tư, mũi tách lối ra, đầu làn rẽ.
  - Một vạch thu vào: làn kết thúc, nhập làn.
  - Cả hai vạch tách đều: làn mở rộng.
  - Lane model gán nhầm vạch: vạch cũ và vạch tạm, làn hỗn hợp.
  - Cờ loe của khâu kiểm tra vạch bật sai, bật muộn hoặc không bật.
- Vì sao cần:
  - PP-PR-128: vạch loe chậm hơn ngưỡng của từng khung thì bộ ước lượng trôi theo điểm giữa hai vạch. Khi khe đã mở rõ, cả hai vạch lệch gần bằng nhau so với đường dự báo đã trôi, nên không chọn được vạch nào.
  - Cơ chế hiện tại là nhiều lớp chồng lên nhau, mỗi lớp thêm vào để xử lý một ca. Vá thêm một lớp cho PP-PR-128 (bản dự báo sạch kèm bộ cộng dồn độ mở khe, đã cân nhắc ngày 2026-12-02) làm hệ thống rối thêm. Người phụ trách yêu cầu mọi thay đổi phải tổng quát trước khi thêm.

### Cơ chế hiện tại (V0)

| Lớp | Ở đâu | Núm chỉnh |
|---|---|---|
| Cờ loe của khâu kiểm tra vạch, giữ đường cũ khi chỉ còn vạch loe | `reference_line.c`, `boundary_flaring_outward`, `flare_hold` | `PP_FLARE_C2_MIN`, `PP_FLARE_C2_HOLD`, `PP_FLARE_C1_MIN`, `T_confirm`, phép so trên cùng đoạn với bộ ước lượng |
| Kiểm khe mở từng khung | `road_estimator.c`, `gap_opens` | `k_jump`, `sigma_mem0` |
| Chờ phân định rồi so NIS cộng dồn | `select_line` | `PP_ROAD_HOLD_S` 0,5 s, `PP_ROAD_RATIO_EARLY` 0,5, `PP_ROAD_RATIO` 0,75 |
| Hết giờ thì giữ cả hai (`settled`); cờ loe giữ đủ lâu thì nghi vạch đó | `select_line`, `chosen_line` | `PP_ROAD_HOLD_S` |
| Bỏ độ chắc chắn về hình dạng sau khi đã theo vạch sai | `relax` | `PP_ROAD_SIGMA_THETA_RELAX` |
| Xóa lựa chọn khi hai vạch song song lại | `select_line`, `parallel_s` | `PP_ROAD_HOLD_S` |
| Bỏ nghi khi vạch vắng lâu | `pp_road_update`, `absent_s` | `T_confirm` |

## 2. Phương án

| ID | Phương án | Cách cài | Ghi chú |
|---|---|---|---|
| V0 | Bản hiện tại | — | Mốc so sánh |
| V1 | Chọn theo giả thuyết | `cmake: {PP_ROAD_SELECT: hypothesis}` | Thay mọi lớp của bộ ước lượng trong bảng trên bằng một cơ chế |
| V2 | Chỉ khâu kiểm tra vạch quyết định | `cmake: {PP_ROAD_SELECT: flag}` | Bộ ước lượng bỏ hẳn phần chọn vạch, chỉ theo `line_ok` và cờ loe. Kiểm xem lớp chọn trong bộ ước lượng có cần không |
| V3 | V1 sửa ba lỗi cấu trúc | `cmake: {PP_ROAD_SELECT: hypothesis}` | Thêm khi sửa kế hoạch lần 1 (mục 2, "Sửa kế hoạch lần 1"). Thay V1 trong mã |

V1 và V2 bị loại theo tiêu chí 2 trước khi chạy benchmark (mục 5). Mã của hai phương án ở commit e8867b3, không còn trong mã hiện tại.

### V1: chọn theo giả thuyết

- Ba giả thuyết, mỗi giả thuyết là một trạng thái đầy đủ của bộ ước lượng (lệch ngang, hướng, bias yaw rate, độ cong từng ô):
  - H2: cả hai vạch thuộc làn; bề rộng là một phần của trạng thái, đổi chậm.
  - HL: chỉ vạch trái thuộc làn.
  - HR: chỉ vạch phải thuộc làn.
- Mỗi khung:
  - Dự báo cả ba theo chuyển động xe.
  - Cập nhật mỗi giả thuyết bằng vạch nó tin.
  - Cộng log độ hợp lý của từng giả thuyết, có quên dần với hằng số thời gian τ.
  - Vạch mà một giả thuyết không tin vẫn được tính vào độ hợp lý của giả thuyết đó qua một mật độ "vạch lạ" rộng. Nhờ vậy ba giả thuyết so trên cùng dữ liệu.
- Đường đưa ra là đường của giả thuyết có xác suất cao nhất. Chuyển giả thuyết có xác suất chuyển p_switch mỗi giây, đóng vai trò độ trễ.
- Giả thuyết yếu lâu được gieo lại từ giả thuyết đang thắng, để ba trạng thái không trôi xa nhau.
- Cờ loe của khâu kiểm tra vạch vào như một hệ số nghiêng độ hợp lý về giả thuyết bỏ vạch đó, không phải công tắc.
- Thông tin phân biệt "một vạch loe" với "làn mở rộng" hay "đường cong dần": tốc độ đổi bề rộng làn và độ trơn của độ cong. Làn thật mở rộng chậm (ví dụ 1,5 m trên 100 m ở S6b). Đường thật không đổi độ cong đột ngột. Một gờ loe làm khe mở nhanh hơn nhiều. Phần này phải được study cho thấy bằng số, không phải giả định.
- Núm chỉnh: bốn núm dưới đây thay bảy núm và bộ đếm của bộ ước lượng ở bảng V0. Giá trị đặt từ lập luận vật lý trước khi chạy, không chỉnh theo kết quả:

| Núm | Giá trị | Lập luận |
|---|---|---|
| `road_hyp_tau_s` | 1,0 s | Vạch tách phải được nhận ra khi còn ở phía trước. Tầm nhìn 40 m ở 25 m/s cho 1,6 s; τ ngắn hơn để chứng cứ trong tầm nhìn quyết định. 1,0 s vẫn gộp khoảng 20 khung camera (20 Hz) để lọc nhiễu |
| `road_hyp_switch_per_s` | 0,05 /s | Vạch thuộc làn đổi nhiều nhất khoảng một lần mỗi 20 s: làn rẽ, lối ra cách nhau từ cỡ một dãy nhà (khoảng 300 m ở 50 km/h) trở lên. Nhóm tự thống nhất |
| `road_hyp_sigma_out_m` | 2,75 m | Vạch không thuộc làn có thể nằm bất kỳ đâu trong một làn: nửa bề rộng làn lớn nhất 5,5 m (mentor) |
| `road_hyp_sigma_wdot_mps` | 0,45 m/s | Tốc độ dời vạch theo thiết kế: vát nhập làn L = W·S (ft, mph) ở từ 45 mph trở lên (MUTCD Table 6C-4) cho tốc độ ngang v/S, khoảng 0,45 m/s ở mọi tốc độ. Lối ra vát 2–5° ở 90 km/h dời 0,87–2,2 m/s. Chọn nhầm HL hoặc HR khi làn mở rộng thật vẫn giữ xe trong làn (chỉ lệch tâm hơn); chọn nhầm H2 khi có lối ra thì xe trôi ra ngoài. Vì vậy σ đặt đúng tốc độ thiết kế, không rộng hơn. S46 e (1°, 0,44 m/s) nằm sát ranh giới này |

Nguồn MUTCD Table 6C-4: [MDT taper guidance](https://ftp.mdt.mt.gov/other/webdata/external/const/wzsm/taper-diversion-guidance.pdf), [Delaware MUTCD 6C.08](https://regulations.justia.com/states/delaware/title-2/2000/2400/2402/part-6/chapter-6c/section-6c-08). Góc lối ra vát và tỷ lệ vát làn rẽ: Software Qualification Test Specification Appendix A.
- Chi phí: ba trạng thái, khoảng 33 KB tĩnh, ba lần cập nhật mỗi khung. Phải đo thời gian tính (PP-SWR-016) trên cùng máy với V0.
- Rủi ro:
  - Mật độ vạch lạ và phương sai đổi bề rộng quyết định kết quả. Đặt sai thì hoặc chậm phát hiện vạch loe, hoặc bỏ nhầm vạch ở làn mở rộng thật.
  - Ba trạng thái có thể khác nhau ở COAST và khi đổi làn. Phải quy định rõ giả thuyết nào sống sót.

### Cách cài V1 (2026-12-02, trước mọi lần chạy)

Những điểm kế hoạch chưa nói, chốt khi cài, trước khi chạy unit test hay benchmark:

| Điểm | Cách cài |
|---|---|
| Đường đưa ra | `road` của `pp_core` là bản chép của giả thuyết thắng; phần còn lại của `pp_core` không đổi |
| So độ hợp lý | Chỉ ở frame thấy cả hai vạch trên một đoạn chung đủ dài. Ba giả thuyết tính trên cùng dữ liệu: (trái, phải) đổi biến sang (trung bình, khe) cho H2, sang (vạch tin, khe) cho HL, HR; định thức của phép đổi bằng 1 |
| Khe theo H2 | Bề rộng nhớ của khâu kiểm tra vạch (`sigma_mem0`) cộng độ dốc bề rộng dọc đường có độ lệch chuẩn `road_hyp_sigma_wdot_mps` / v. Mỗi thành phần hình dạng của khe được mang cả độ dốc đó. Bề rộng không thành trạng thái riêng |
| Khe theo HL, HR | Vạch kia là vạch lạ, độ lệch chuẩn `road_hyp_sigma_out_m` ở mọi điểm của đoạn |
| Cờ loe | Cờ chỉ ở vạch i trừ ln 2 mỗi frame vào giả thuyết chỉ tin vạch i. Không tác động H2 |
| Quên dần, đổi giả thuyết | Điểm cộng dồn nhân exp(-dt/τ) mỗi frame. Sàn của giả thuyết thua là ln(p_switch·dt) so với giả thuyết thắng; giả thuyết khác phải vượt hẳn giả thuyết đang thắng mới thay |
| Gieo lại | Khi HL hoặc HR thắng, giả thuyết nằm ở sàn lấy trạng thái của giả thuyết thắng. Khi H2 thắng, HL và HR giữ trạng thái riêng theo vạch của mình, trừ khi vạch đó vắng. Khi đổi làn hay bắt đầu lại, cả ba lấy trạng thái của đường |
| Cập nhật | Mỗi giả thuyết dùng vạch nó tin, không có lớp chọn nào khác. Khi không thấy vạch làn mình, cả ba dùng tâm suy từ biên ngoài |
| Chặn số | Tốc độ dưới 1 m/s tính như 1 m/s |

### Sửa kế hoạch lần 1 (2026-12-02, trước mọi lần chạy benchmark)

Lý do: V1 trượt test sẵn có của `pp_core` (mục 5). Vết điểm từng giả thuyết theo từng frame cho thấy ba lỗi cấu trúc, không phải lỗi giá trị núm:

| Lỗi của V1 | Thấy ở | Sửa trong V3 |
|---|---|---|
| Phép cập nhật chặn ảnh hưởng của frame vượt cổng, còn điểm cộng dồn thì không. Khi cả hai vạch cùng nhảy (lane model gán nhầm làn), trung bình hai vạch ít nhiễu nên bị phạt gấp đôi một vạch (log độ hợp lý −10 866 so với −3 598 ở frame đầu); giả thuyết một vạch thắng và bị kéo lệch nhanh hơn | Test lane model gán nhầm làn: 0,104 m, ngưỡng 0,1 m; V0 0,083 m | Điểm cộng dồn theo cùng cổng `k_jump` với phép cập nhật: trong cổng tính bình phương như cũ, vượt cổng chỉ tăng tuyến tính |
| Không có lựa chọn "không vạch nào thuộc làn". Hai gờ loe về hai phía thì giả thuyết của gờ loe muộn hơn thắng và theo gờ đó | Test hai gờ ngã tư: 0,18 m, ngưỡng 0,15 m | Thêm giả thuyết thứ tư: chỉ dự báo, coi cả hai vạch là vạch lạ. Khi nó thắng, đường chạy theo dự báo như khi không thấy vạch; quá `T_coast` thì cơ chế mất đường sẵn có xử lý |
| Gieo lại chép trạng thái của giả thuyết thắng đè lên giả thuyết thua còn đang thấy vạch của mình; ba trạng thái thành một, không giả thuyết nào giành lại được | Test hai gờ ngã tư: sau lần đổi, cả ba cùng lệch −0,086 m | Chỉ gieo lại khi giả thuyết không còn dữ liệu của mình (vạch nó tin vắng, trạng thái hỏng) hoặc khi đổi làn, bắt đầu lại |

Không đổi: tiêu chí loại, xếp hạng, suite, seed, giá trị bốn núm. V3 không thêm núm nào.

Giới hạn:
- Ba sửa trên xuất phát từ unit test, là test phát triển. Kết quả benchmark của suite này chưa ai thấy.
- Chỉ sửa một lần. V3 trượt tiêu chí 2 thì đóng study, giữ V0, ghi PP-PR-128 là giới hạn đã biết.
- Không sửa ca "làn mở rộng đều" của unit test mới (V1 chọn một vạch, lệch 0,74 m). Hiểu σ_ẇ là tốc độ của từng vạch thì ca này qua, nhưng đó là đổi cách hiểu một con số sau khi thấy kết quả. Rủi ro này đã ghi ở mục 2: vạch tách chậm một bên và làn mở rộng thật không phân biệt được bằng hình học trong tầm nhìn.
- Benchmark chỉ chạy V0 và V3.

### Đã cân nhắc, không đưa vào

- Bản dự báo sạch kèm bộ cộng dồn độ mở khe: thêm một lớp phát hiện thứ ba, thêm ngưỡng, thêm cơ chế quay về. Chỉ vá được lớp vạch loe chậm, không gộp được lớp nào đang có.

## 3. Cách đánh giá (khóa trong plan.yaml)

Khóa ngày 2026-12-02.

| Mục | Nội dung |
|---|---|
| Tiêu chí loại 1 | Có lượt (kịch bản, seed) mà V0 đạt một requirement trong phạm vi suite còn phương án trượt |
| Tiêu chí loại 2 | Trượt một unit test đã có của bộ ước lượng hoặc của `pp_core` |
| Xếp hạng | Số requirement trượt, rồi Software Qualification Test Specification mục 9; báo cả lượt tốt lên và xấu đi; số núm chỉnh và số trạng thái của cơ chế chọn; thời gian tính phân vị 99 % |
| Bộ kiểm | Suite `PP-TS-037`: 55 dòng, seed 1 và 2, 110 lượt mỗi phương án. Nhóm ca ở mục 3.1 |
| Ngân sách chỉnh | Không chỉnh theo kết quả. Núm của V1 đặt từ lập luận vật lý ở mục 2, ghi vào `plan.yaml` |
| Coi như ngang nhau khi | Như PP-TS-036: PP-SWR-050 0,005 m, PP-SWR-051 0,01 m |

### 3.1 Bộ ca

| Nhóm | Ca | Vì sao |
|---|---|---|
| Vạch tách ở ngã tư | S44 b, f, g, t–x, theo seed của regression | Ca của mentor; vạch cong dần, mất vạch, cờ loe |
| Làn mở rộng, làn dừng khẩn cấp mở rộng | S6b | Vạch ngoài tách chậm nhưng không phải gờ |
| Gán nhầm vạch | S29, F27, F02 | Vạch nhảy giữa hai vị trí |
| Vạch thu vào | S42 | Làn kết thúc; không được giữ vạch cũ qua chỗ làn hết |
| Mất vạch, còn biên ngoài | F04, F21 | Cơ chế chọn không được làm hỏng đường suy từ biên ngoài |
| Đối chứng cua | S1, S41, S43, S45, F22 | Hai vạch cùng cong; cơ chế chọn không được bỏ nhầm vạch |
| Một vạch tách khỏi làn, ngoài giao lộ | S46 a–e | Lối ra dạng vát tách 1–5°, đầu làn rẽ 8:1; e ở ranh giới với làn mở rộng thật |
| Làn mở rộng đều hai bên | S47 a–e | Cả hai vạch tách; cơ chế chọn không được bỏ vạch nào |

S46 và S47 được thêm vào benchmark ngày 2026-12-02, trước khi cài V1, để V1 không được chỉnh theo chính các ca này. Kèm theo: camera của simulator báo vạch sơn gần nhất theo hình học, không theo số hiệu làn (Simulation Handbook mục 9.6). Thay đổi này làm R2 của S6b b có vạch ở đoạn lối ra; các đường khác không đổi.

Unit test của bộ ước lượng cho mọi phương án: vạch loe với độ cong 0,001 đến 0,01; cờ loe bật sớm, muộn hoặc không bật; làn mở rộng đều; cua R 300, 150, 80 m có cờ loe sai.

## 4. Lần chạy

| Run ID | Phương án | Ghi chú |
|---|---|---|

## 5. Kết quả

### 5.1 Unit test của V1, V2 (commit e8867b3, chưa chạy benchmark)

Test sẵn có của `pp_core` (`test_core_road`), tiêu chí 2:

| Phương án | Check trượt | Chi tiết |
|---|---|---|
| V0 | 0 | — |
| V1 | 4 | Lane model gán nhầm làn 0,104 m (ngưỡng 0,1); hai gờ ngã tư 0,18 m ở cả ba lần chạy của test (ngưỡng 0,15) |
| V2 | 11 | Gờ thật: có frame bị loại hoặc coast; hai gờ 0,34 m và 1,31 m; tâm suy từ vạch làn bên (PP-PR-129) lệch 14,6 m và không lần nào dùng tâm suy |

`test_reference_line` qua ở cả hai chế độ. Test sẵn có của bộ ước lượng qua ở cả ba.

Ca so sánh mới của `test_road_estimator` (chỉ báo cáo, không thuộc tiêu chí 2):

| Ca | V0 | V1 | V2 |
|---|---|---|---|
| Một vạch loe hoặc vát, có cờ | đạt | đạt; vát 1° lệch tạm 0,2–0,6 m | đạt; loe c2 0,01 với cờ muộn lệch tạm 3,3 m |
| Một vạch loe hoặc vát, không cờ | theo trung điểm, lệch 1–15,7 m | loe: giữ tâm; vát 5°: đúng; vát 1–3°: nhiễu quyết định, có lần lệch 3,5 m | như V0 |
| Làn mở rộng đều 1,5 m trên 100 m, 25 m/s | đạt | trượt, chọn một vạch, 0,74 m | đạt |
| Làn mở rộng đều, cờ sai một bên | trượt 0,78 m | trượt 0,78 m | trượt 0,78 m |
| Cua R 300, 150, 80 m, cờ sai | đạt | đạt | đạt |

Kết luận: V1, V2 bị loại theo tiêu chí 2. V2 trả lời câu hỏi của nó: lớp chọn vạch trong bộ ước lượng là cần thiết.

## 6. Đề xuất

## 7. Quyết định

- Người quyết, ngày:
- Chọn:
- Lý do:
- Đưa vào: PP-ADR-…, SDD mục …, calibration …, SRS …
- Hồi quy: run ID
