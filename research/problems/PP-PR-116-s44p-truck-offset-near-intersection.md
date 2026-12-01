# PP-PR-116 Độ lệch path khi xe tải và xe máy chạy cạnh ego trong S44p

| Mục | Nội dung |
|---|---|
| Trạng thái | Mở, chưa phân loại |
| Mở ngày | 2026-11-30 |
| Requirement bị ảnh hưởng | PP-SWR-055, 056, 058, 065, 066 |
| Tái hiện | S44p, VP-0, VP-1, VP-5, seed 1, cấu hình mặc định. Đối chiếu PP-PR-109. |

## 1. Hiện tượng cần tái hiện

Kiểm hướng và biên độ lệch của path trong pha xe tải ở gần và xe máy chiếm làn phía đối diện.

## 2. Nguyên nhân cần kiểm

Sai lệch có thể đến từ đường tham chiếu, từ phép chiếu vật thể lên đường đó, hoặc từ gốc đo của bộ chấm. Các nguyên nhân này có thể cùng xuất hiện.

## 3. Hướng sửa

Cố định cùng pose và cùng LaneModel trong replay vòng hở. Đổi ObjectList theo đối chứng có xe tải, có xe máy và có cả hai. Dùng tâm tuyến thật để đo chênh lệch path. Chỉ sửa phân loại hành lang và offset khi replay cho thấy phần đó tạo sai lệch.

## 4. Xác nhận

Đối chiếu S44p với S3b, S36 và S38 trên cùng yêu cầu. Chưa có lượt xác nhận chính thức.
