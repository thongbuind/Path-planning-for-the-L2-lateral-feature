# PP-PR-115 Gốc đo DLC có thể đổi làn theo camera trong S44

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở, chờ xác nhận chính thức |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-051, 070. S44s đồng thời kiểm PP-SWR-039, 040. |
| Tái hiện | S44s, VP-0, seed 1, cấu hình mặc định. So vị trí xe và DLC theo tuyến ego với DLC của báo cáo và Workbench tại đoạn vào giao lộ. |

## 1. Hiện tượng cần tái hiện

DLC trong báo cáo có thể nhảy khi hệ tọa độ đo đổi gốc sang làn kề. Kiểm riêng vị trí xe theo ground truth và điểm đầu path khi tài xế ghi đè hoặc trả quyền lái.

## 2. Nguyên nhân cần kiểm

`sim/harness.py` lưu thay đổi chỉ số làn theo camera. `eval/metrics.py` dùng các mốc đó để dịch gốc đo DLC. Camera giao lộ có thể cập nhật chỉ số khi giá trị ngoại suy của một track tại xe đổi dấu. Cần tái hiện chính xác frame đầu tiên đổi chỉ số.

## 3. Hướng sửa

Bên chấm lấy hành lang và tuyến ego từ ground truth của kịch bản đi thẳng. Các ca thực sự đổi làn dùng hành lang ground truth theo yêu cầu của ca. Camera chỉ cung cấp input cho planner và tín hiệu để phân tích lỗi nhận dạng.

## 4. Xác nhận

Kiểm S44s với pha ghi đè, sau đó đối chiếu với S17 có xe đổi làn thật. Chưa có lượt xác nhận chính thức.
