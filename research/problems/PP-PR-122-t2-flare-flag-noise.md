# PP-PR-122 Cờ vạch loe của T2 bật vì nhiễu và giữ đường không giới hạn thời gian

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; bản sửa đã vào repo và đạt unit test C, chưa commit, chờ lần chạy chính thức |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-124; liên quan 051, 060, 067, 123, 147 |
| Tái hiện | S44h, VP-0, seed 1 với các phương án của PP-TS-036 làm thay đổi reference line; S43a với `camera_view_start_m: 6`. Chưa có run ID chính thức. Unit test ở mục 3 |

## 1. Hiện tượng

- Trước giao lộ, camera chỉ còn thấy đoạn vạch ngắn. T2 có thể đánh dấu một vạch thẳng là đang loe.
- Khi camera không thấy gần xe, cờ có thể bật do phần vạch ngoại suy về xe.
- Trước cua gấp, vạch phía ngoài cua bị gắn cờ dù cả vạch đi vào trong.
- Cờ này làm T2 bỏ biên ngoài cùng phía dù còn đủ tin. COAST bắt đầu sớm nên `path_valid` về `false` sớm hơn PP-SWR-124 cho phép.
- Khi chỉ còn vạch đang loe, T2 giữ đường cũ (`flare_hold`) mà không tính vào `T_coast`. Planner vẫn báo mode LANE dù reference line không được cập nhật theo phép đo mới.

## 2. Nguyên nhân

- Cờ loe so c1, c2 với ngưỡng cố định, không xét phương sai mà lane model báo.
- Khi đoạn fit ngắn, nhiễu c2 có thể lớn hơn ngưỡng. Nhiễu c1 và c2 còn ngược chiều nhau, giống dạng cờ loe tìm, nên dùng cả hai điều kiện không loại được báo sai.
- Phép so lấy c1, c2 tại x = 0. Khi camera chỉ thấy từ xa, ngoại suy về x = 0 khuếch đại sai số của phép khớp.
- Điều kiện cờ chỉ xét đầu gần. Khi đường chỉ cong ở cuối đoạn, cubic khớp cho đầu gần độ cong ngược dấu. Vạch ngoài cua vì thế giống vạch loe, còn vạch loe muộn lại khó bị phát hiện. Với đa thức bậc hai, hiện tượng này hiếm hơn nhiều.
- Chuyển động sai của reference line có thể làm cờ loe bật ở chu kỳ khác. Vì vậy phương án không đổi T2 vẫn có thể làm thay đổi thời điểm COAST.
- `flare_hold` chưa có giới hạn thời gian. Software Detailed Design chưa mô tả cờ loe và trạng thái này.

## 3. Cách sửa

Áp dụng cho mọi phương án của PP-TS-036, không thêm parameter:

| Phần | Quy tắc | Unit test |
|---|---|---|
| Chỗ so | So ở điểm gần xe nhất mà cả hai cùng thấy | `test_lines_are_compared_where_they_are_seen`, `test_flare_is_judged_where_the_line_is_seen` |
| Bật cờ | Thêm điều kiện vạch tách dần ra ngoài trên đoạn cùng thấy. Không có đoạn cùng thấy thì giữ cách xét cũ | `test_bend_ahead_is_not_a_flare` |
| Giữ đường | Chỉ khi trước xe còn đoạn đã quan sát và đường không phải suy ra. Hết đoạn đó thì dùng biên ngoài ở phía không loe, hoặc COAST tối đa `T_coast` ([PP-PR-125](PP-PR-125-t-coast-counted-from-last-used-measurement.md)) | `test_flare_hold_ends_with_the_seen_road`, `test_outer_boundary_replaces_an_expired_hold` |
| Không còn đường để so | Giữ kết quả so gần nhất. Xóa khi đổi làn, khi vạch mất quá `T_confirm`, hoặc khi hai vạch dùng được và song song | `test_flare_hold_ends_with_the_seen_road` |

Chỉ V6:

- Ngưỡng bật cờ lấy giá trị lớn hơn giữa ngưỡng hiện tại và `k_jump` lần độ lệch chuẩn c2 mà lane model báo.
- Tắt cờ theo trung bình có trọng số 1/phương sai, quên dần theo `T_confirm` (`test_flare_flag_needs_evidence_to_clear`).
- So vạch với đường dự báo trên cùng đoạn. Phép so này chỉ chặn cờ mới, không dùng để tắt cờ, vì bộ ước lượng có thể đã cong theo gờ thật.
- Đã loại hai cách: chỉ so trên cùng đoạn, và dùng `c2_min` làm ngưỡng của phép so này. Cả hai có thể bỏ sót gờ thật. Cách hiện tại được chọn sau khi đã thấy S44f, S44h, nên hai ca này không phải kiểm chứng độc lập.

Giới hạn còn lại:

- Khớp cubic vẫn có thể làm cờ bật muộn hoặc bỏ sót gờ chỉ loe ở cuối tầm nhìn.
- Khi chỉ thấy một vạch, gờ có thể giống cua thật. Phép so với một đường dự báo chưa đủ để phân biệt.

Cần quyết định: vạch đang loe có được coi là biên đủ tin không, và mode nào được báo khi giữ đường.

- Với V6, điều kiện dịch ra ngoài dùng sai khác chiếu trên cùng đoạn khi có. Quy tắc này thêm sau khi xem S43a với tầm nhìn từ 6 m, nên ca đó không kiểm chứng độc lập cho nó.
- Cách tính `T_coast` khi vạch loe vẫn đủ tin theo PP-PR-125.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
