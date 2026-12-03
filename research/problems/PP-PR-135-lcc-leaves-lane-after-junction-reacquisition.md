# PP-PR-135 LCC lệch khỏi làn sau khi hoạt động lại ở giao lộ

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã sửa trên Quintic và QP. Qua unit test và hai lượt tái hiện, chờ hồi quy chính thức |
| Mở ngày | 2026-12-03 |
| Requirement | PP-SWR-051 |
| Tái hiện | S44f, vòng kín, VP-0 seed 2 và VP-1 seed 1. So trên cùng kịch bản hồi quy đã sinh với planner trước khi tách hai bản, build từ `e8867b3` |

## Hiện tượng

Khi LCC hoạt động lại ở cuối giao lộ, xe còn trong làn. Sau khi LCC phát path hợp lệ, xe lệch dần sang phải và trượt PP-SWR-051. Quan sát này bổ sung cho [PP-PR-131](PP-PR-131-lcc-steers-hard-when-resuming-after-junction.md).

| Profile, seed | DLC thấp nhất, planner trước khi tách | DLC thấp nhất, Quintic | DLC thấp nhất, QP |
|---|---:|---:|---:|
| VP-0, 2 | +0,558 m | −0,198 m | +0,474 m |
| VP-1, 1 | +0,539 m | +0,487 m | −2,827 m |

Quintic VP-0 bắt đầu có path lệch phải lúc khoảng 13,2 s, khi trục sau chỉ lệch tâm −0,025 m. QP VP-1 có path lệch phải rõ từ khoảng 13,6 s, khi trục sau lệch −0,249 m, sau đó xen kẽ LANE và COAST.

## Nguyên nhân và cách sửa

Trong hai lượt chẩn đoán T5, prior đã hết hạn trước frame 13,115 s (Quintic) và 13,158 s (QP). T2 báo MERGE khi các biên mới bắt đầu cách xe khoảng 9 m. `can_reacquire` bác seed trong frame đó. Nhánh cập nhật phép đo vẫn nhận seed và xóa cờ hết hạn, tạo reference với độ cong tại xe lần lượt là −0,0072 và −0,0077 m⁻¹.

Khi prior hết hạn, T5 bỏ bước cập nhật phép đo và ngừng xuất đường dự báo chỉ từ vạch loe. T5 khởi tạo lại khi seed qua điều kiện phục hồi hiện hành. Test hợp đồng phủ mất biên, nhận frame MERGE và khôi phục khi cặp biên được xác nhận. Test trượt với mã trước khi sửa trên cả hai bản.

## Xác nhận

| Run ID | Kết quả |
|---|---|
| Lượt nháp ghép cặp | S44f VP-0 seed 2, Quintic đạt PP-SWR-051 với DLC +0,565 m. S44f VP-1 seed 1, QP đạt với DLC +0,422 m. PP-SWR-054 ghi thêm 2 và 8 chu kỳ mất path tương ứng khi T5 chờ seed đủ điều kiện |
| | Chưa có lần chạy chính thức |
