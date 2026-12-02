# PP-PR-126 Camera mô phỏng khớp cubic y(x) cho vạch quay ngược trong cua tay áo

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở; đã sửa simulator; chờ chạy chính thức và quyết định về PP-PR-132 (mục 4) |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | Chưa kết luận requirement trượt; liên quan các ca S43 (PP-SWR-001, 003, 050, 051, 067, 070) |
| Tái hiện | `LaneCamera._fit_points` trong `sim/sensors/lane_camera.py`: khớp cung tròn R = 23,25 m, tầm nhìn x từ 0 hoặc 6 m tới 25 m. Phép tính hình học, chưa có run ID chính thức |

## 1. Hiện tượng

- S43 có R xấp xỉ 25 m và tầm nhìn 25 m. Vạch phía trong có R xấp xỉ 23,25 m, nhỏ hơn tầm nhìn, nên một phần vạch quay ngược lại trong vùng nhìn.
- Trong phần này, một giá trị x ứng với hai điểm trên vạch. Phép khớp vẫn dùng cả hai.
- Đa thức thu được lệch hơn 1 m so với vạch ở đầu gần. Camera vẫn báo phương sai của camera thường: σ(c0) = 0,03 m, σ(c1) = 0,002, phương sai c2, c3 bằng 0.

## 2. Nguyên nhân

- `_fit_points` chỉ lọc điểm theo x trong `base_link`, không dừng ở điểm vạch bắt đầu quay ngược.
- Chỉ dừng ở 90° chưa đủ. Cubic y(x) vẫn không khớp tốt đoạn cung gần 90°, nên sai số đầu gần vẫn khoảng 1 m.
- Phương sai là hằng số, không phụ thuộc sai số của phép khớp.
- Interface Control Document mục 5.1 quy định cubic y(x) trong đoạn tầm nhìn đã quan sát. Tài liệu chưa nói cách chọn đoạn khi vạch quay ngược hoặc khi đa thức không khớp được.

## 3. Cách sửa

Đã chốt hướng sửa, chưa sửa code. Hướng sửa chia trách nhiệm theo ba vai trò.

**Lane Model (perception) bảo đảm P1–P4, ghi tại ICD 1.15 mục 5.1.**

| Mã | Đảm bảo |
|---|---|
| P1 | Chỉ báo phần vạch nằm trong FOV và bám liên tục từ gần ra xa |
| P2 | Cắt `view_range_end` tại chỗ cubic y(x) còn biểu diễn được vạch. Không gửi đa thức sai với `status` MEASURED |
| P3 | Trong tầm nhìn đã báo, sai số của đa thức nằm trong `variance`; `confidence` giảm khi đoạn ngắn hoặc khớp kém |
| P4 | Đoạn ngắn hơn độ dài tối thiểu thì báo LOST |

- HFOV, độ dài tối thiểu và mức tin cậy **cần chốt**. Nếu không có nguồn uy tín, ghi là nhóm tự thống nhất.

**Planner không đổi.**
- Planner dùng tầm nhìn, phương sai và độ tin cậy do Lane Model báo. Khi tầm nhìn ngắn, planner vẫn phải thoả PP-SWR-051 nếu tầm nhìn còn trên `t_view_hwa`.

**Simulator có hai chế độ.**

| Chế độ | Hành vi | Dùng cho |
|---|---|---|
| Lane Model danh nghĩa (mặc định) | Đúng P1–P4: lọc theo FOV, bám liên tục, cắt tầm nhìn khi sai số khớp vượt phương sai đã báo, tính phương sai từ sai số dư | Mọi ca, kể cả S43 |
| Lane Model lỗi (fault injection) | Vi phạm P1–P4: giữ đoạn vạch quay ngược, báo phương sai quá thấp, báo tầm nhìn dài hơn thực tế | Ca lỗi integrity riêng, nằm cùng nhóm lỗi perception, timing và integrity |

- Hành vi hiện tại của `LaneCamera._fit_points` được giữ lại thành chế độ lỗi. Đây không còn là hành vi mặc định.
- Nếu cần thêm kiểm tra hợp lý trong planner, ví dụ độ cong vượt giới hạn, kiểm tra đó phải áp dụng chung cho benchmark, không riêng cho S43.
- Hai chế độ này thay thế các phương án A, B, C trước đây. A trở thành P2, B trở thành P3, C bị loại.

**Đã làm (chưa commit)**
- `sim/sensors/lane_camera.py`: chế độ danh định theo P1–P4. FOV ngang 100°, sai lệch cho phép 0,09 m (3·σ_c0), đoạn tối thiểu 4 m; đều là mức nhóm tự thống nhất. Đầu gần vẫn theo `camera_view_start_m`. Khi không phải cắt, kết quả giống hệt cách khớp cũ.
- `sim/faults/lane.py`, `sim/harness.py`: lỗi `fit_unchecked` đưa camera về cách khớp cũ.
- Tài liệu: Interface Control Document 1.15, Software Qualification Test Specification 1.75, `benchmark/README.md`.
- Unit test: `tests/sim/test_sensors.py` (cua tay áo bị cắt, khớp không kiểm vẫn giữ khúc quay ngược, cua nhẹ không đổi, vạch ngang xe báo mất), `tests/sim/test_faults.py`.

**Phạm vi bị ảnh hưởng (tính từ hình học, view 80 m)**

| Bán kính cua | Đoạn vạch báo (L1) |
|---|---|
| 25 m | tới 18,6 m |
| 50 m | tới 35 m |
| 80 m | tới 53 m |
| 100 m | tới 64 m |
| từ 150 m | đủ 80 m, không đổi |

- Trong 119 file đường của benchmark, 29 file có đoạn cong R dưới 150 m: S30d, S41 a–g, S43 a–c, S44 a–s, và S41a trong S45. Mọi ca khác không đổi.
- Cua R 100 m với tầm nhìn 80 m trước đây khớp lệch tới 0,44 m; cua R 80 m lệch tới 1,9 m. Vậy lỗi không chỉ ở cua tay áo.

**Việc còn lại**
- Ca lỗi F29 (`fit_unchecked` trên S43 a, b, c) đã tạo trong `benchmark/faults/`, có dòng ở Software Qualification Test Specification mục 6 và truy vết ở PP-SWR-149. Chưa thêm vào suite regression và full.
- Chạy xác nhận mục 4: cần kế hoạch PP-TS-036 đã khóa, cây làm việc sạch và quyết định về PP-PR-132.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
| Chạy nháp 2026-12-02, cây chưa commit | Camera đúng P1–P4: S43 a–d trượt PP-SWR-051, xem PP-PR-132. Camera cũ (F29 a): S43 a–d đạt. Test đơn vị: 925 đạt |
