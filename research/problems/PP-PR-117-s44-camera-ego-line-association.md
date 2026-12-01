# PP-PR-117 Camera giao lộ gán sai biên làn và giảm nhầm độ tin cậy vạch thẳng

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở, chờ xác nhận chính thức |
| Mở ngày | 2026-12-01 |
| Requirement bị ảnh hưởng | PP-SWR-051. Lỗi ở mô hình cảm biến của bên đánh giá; kết quả S44 trước khi sửa không đủ căn cứ để kết luận về planner. |
| Tái hiện | S44h, VP-0, seed 1, cấu hình mặc định. Chưa có run ID chính thức. |

## 1. Hiện tượng

- Ở nhánh đi, xe lắc quanh tâm làn khi làn thẳng.
- R1 trong lane model là vạch ngoài của làn bên phải. Cặp L1, R1 rộng hơn 5,5 m.
- Độ tin cậy của vạch thẳng giảm theo `nose_conf_scale` khi xe chếch hướng hơn 1°.

## 2. Nguyên nhân

- Gán vạch: `MAX_OWN_LINE_M` giới hạn khoảng cách từ xe tới từng vạch, không giới hạn bề rộng của cặp L1, R1. Khi camera chưa phát hiện nét đứt của R1, vạch ngoài làn bên cạnh được nhận làm R1. Vạch đúng xuất hiện sau đó không thay được R1 đang có track. Interface Control Document mục 5.1 quy định L1, R1 là hai biên làn đang chạy.
- Độ tin cậy: phần cong của vạch được xác định theo góc giữa vạch và trục xe, nên hướng xe làm đổi độ tin cậy của vạch thẳng. S44h chỉ khai báo giảm độ tin cậy ở phần vạch cong.

## 3. Cách sửa

- Khi nhận vạch mới làm L1 hoặc R1, `sim/sensors/junction_camera.py` kiểm bề rộng cặp L1, R1 trên đoạn nhìn thấy, không ngoại suy. Bề rộng là khoảng cách ngang nhỏ nhất giữa hai vạch.
- Cặp rộng hơn 5,5 m: giữ vạch gần xe hơn. Vạch xa đang giữ slot chuyển ra L2 hoặc R2 nếu slot đó trống, nếu không thì bỏ. Vạch mới phải đủ điểm và chiều dài để thành track thì mới được thay vạch đang có.
- Phần cong của vạch xác định theo góc so với hướng thân của chính vạch đó (trung vị hướng các đoạn), không theo hướng xe.
- Không đổi tham số của kịch bản, giá trị ngưỡng và tiêu chí chấm. `BENT_DEG` đổi gốc đo từ trục xe sang hướng thân vạch.
- Giới hạn: kiểm tra này không phát hiện cặp sai rộng tối đa 5,5 m, ví dụ hai làn hẹp 2,5 m. Hướng thân vạch chỉ đúng khi phần lớn vạch thẳng, như các nhánh do `sim/world/junction_gen.py` sinh ra.

## 4. Xác nhận

| Run ID | Kết quả |
|---|---|
