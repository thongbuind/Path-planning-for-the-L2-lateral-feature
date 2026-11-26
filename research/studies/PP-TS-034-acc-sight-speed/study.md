# PP-TS-034 Tốc độ theo tầm nhìn của khối dọc chạy thử

| Mục | Nội dung |
|---|---|
| Trạng thái | Đã quyết |
| Mở ngày | 2026-11-26 |
| Khóa ngày | — |
| Quyết định ngày | 2026-11-26 |
| Liên quan | Software Qualification Test Specification 4.7, 6 (F22); ADAS Function Specification `t_view_hwa`; PP-SWR-051, 149 |

## 1. Câu hỏi

- Khối dọc chạy thử giới hạn tốc độ theo tầm nhìn thế nào, tính tầm nhìn nào, và LCC được bật với thời gian nhìn trước bao nhiêu.
- Vì sao cần: ACC chạy thử chỉ hãm theo cua và xe trước. LCC được lái ở tầm 40 m tới 144 km/h (`t_view_hwa` = 1,0 s).

## 2. Nguồn

| Văn bản | Nội dung dùng | Phạm vi áp dụng |
|---|---|---|
| UN R157 5.2.3.2, 7.1, 7.1.3 | Chỉnh tốc độ theo cua và thời tiết; hình học đường và giao thông phải thấy tới tầm phát hiện; giảm tốc khi tầm nhìn thấp. Tầm tối thiểu 46 m ở 60 km/h | Lái tự động (ALKS); không bắt buộc với xe mức 2 |
| UN R157 từ loạt sửa đổi cho 130 km/h | 130 m ở 120 km/h, 150 m ở 130 km/h, dựa trên giảm tốc 5 m/s² | Đọc qua tài liệu thứ cấp; chưa đọc được các hàng 70 đến 110 km/h |
| Công ước Viên về giao thông đường bộ, Điều 13 | Người lái phải dừng được trong đoạn nhìn thấy | Người lái |
| UN R171 5.3.7.1.1.1 | Chỉnh tốc độ theo độ cong | Mức 2; không có quy định tầm nhìn |
| AASHTO, TCVN 5729 | Tầm nhìn dừng xe thiết kế đường 230 đến 250 m ở 120 km/h | Thiết kế đường |
| openpilot, Autoware | Giới hạn theo gia tốc ngang; Autoware có thêm giảm tốc ở vùng che khuất (bản thử nghiệm) | Tham khảo |

## 3. Phương án

| Quy tắc | D cần ở v [m/s] | v tối đa ở 40 m | v tối đa ở 80 m |
|---|---|---|---|
| A: khớp R157 | v²/10 + 0,04·v + 17,5 | 53 km/h | 89 km/h |
| B: phanh êm của ACC | v·1 s + v²/7 | 49 km/h | 74 km/h |
| C: người lái AASHTO | v·2,5 s + v²/6,8 | 36 km/h | 59 km/h |

Tầm nhìn: nhỏ hơn của vạch camera và cảm biến vật thể, hoặc chỉ cảm biến vật thể. Ca ACC tắt: giữ và gắn nhãn, bật ACC, hoặc hạ tốc độ kịch bản. `t_view_hwa`: giữ 1,0 s, nâng 1,5 s, hoặc dùng quy tắc tầm nhìn.

## 4. Cách đánh giá

Không chạy so sánh phương án: chọn theo nguồn. Tác động đo bằng hồi quy sau khi đưa vào.

## 5. Lần chạy

| Run ID | Phương án | Ghi chú |
|---|---|---|

## 6. Kết quả

## 7. Đề xuất

A, tầm nhỏ hơn của hai, giữ ca ACC tắt và gắn nhãn, `t_view_hwa` = 1,5 s.

## 8. Quyết định

- Người quyết, ngày: thongbui, 2026-11-26
- Chọn: A; tầm nhỏ hơn của hai; ca ACC tắt giữ nguyên và gắn nhãn; `t_view_hwa` = 1,5 s; F22 b, c đổi tầm ngắn từ 30 m thành 40 m
- Lý do: khối dọc không được chạy nhanh hơn mức dừng được trong đoạn nhìn thấy. Ca ACC tắt giữ làm phép thử tài xế đè tốc độ. F22 b, c giữ ý "tầm ngắn, LCC vẫn lái".
- Đưa vào: Software Qualification Test Specification 4.7, 6; ADAS Function Specification mục 13; Simulation Handbook 9.3; `sim/`; `eval/`; `benchmark/faults/F22`
- Hồi quy: [20261126-1145-suite-regression-d5d960a](../../runs/20261126-1145-suite-regression-d5d960a/report.md)
