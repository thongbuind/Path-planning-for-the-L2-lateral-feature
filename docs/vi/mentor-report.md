# Mentor Report tuần 3

| Mục | Nội dung |
|---|---|
| Mã tài liệu | `PP-MR` |
| Phiên bản | 1.8 |
| Trạng thái | BL1 |
| Tác giả | thongbui |
| Người review |   |
| Cập nhật | 2026-11-27 |

## 1. Tổng quan {#summary-scope}

Dự án có hai path planner C11 chạy trong Software-in-the-Loop (SIL). LCC planner giữ làn và có thể bám vết xe trước khi mất vạch. LKA/ELK planner sinh path can thiệp khi xe lệch làn. Mỗi planner chạy độc lập ở 40 Hz. Arbitrator của hệ thống chọn path gửi sang Lateral Controller. SIL dùng arbitrator chạy thử.

**2. Technical Documents**

| Tài liệu | Nội dung |
|---|---|
| [ADAS Function Specification](technical-documents/?doc=adas-function-specification&lang=vi) | Điều kiện yêu cầu LCC, LKA, ELK, tài xế ghi đè và cảnh báo. |
| [Software Requirements Specification](technical-documents/?doc=path-planner-software-requirements-specification&lang=vi) | ODD, giới hạn, yêu cầu cho từng planner và phương pháp kiểm chứng từng mã `PP-SWR`. |
| [Interface Control Document](technical-documents/?doc=path-planner-interface-control-document&lang=vi) | Hai nhóm hàm C API, input dùng chung, input riêng và output của hai planner. |
| [Software Architectural Design](technical-documents/?doc=path-planner-software-architectural-design&lang=vi) · [Software Detailed Design](technical-documents/?doc=path-planner-software-detailed-design&lang=vi) | Luồng xử lý mỗi 25 ms. Thuật toán T1–T12, trạng thái và calibration parameter. |
| [Architecture Decision Records](technical-documents/?doc=path-planner-architecture-decision-records&lang=vi) | Căn cứ tách hai planner, bám vết xe trước và chọn path can thiệp hai pha. |
| [Hazard Analysis and Risk Assessment](technical-documents/?doc=path-planner-hazard-analysis-and-risk-assessment&lang=vi) | Hazard, safety goal, ASIL đề xuất và điều kiện kích hoạt SOTIF. |
| [Software Qualification Test Specification](technical-documents/?doc=path-planner-software-qualification-test-specification&lang=vi) · [Kiểm unit và tích hợp unit](technical-documents/?doc=path-planner-software-qualification-test-specification&lang=vi#uts-scope) | Ca SIL, fault injection và tiêu chí đạt theo requirement. Ca kiểm từng unit C và tích hợp giữa các unit. |

## 3. Framework {#summary-system}

| Phần | Dùng để |
|---|---|
| Interface và SIL adapter | Sinh C header và kiểu Python từ schema chung. Nạp `libpp_lcc` và `libpp_lkaelk` qua `ctypes`, cấp state riêng cho từng planner. |
| Sinh ca | Từ OpenSCENARIO và OpenDRIVE, chọn biến thể, profile xe và seed theo `smoke`, `regression` hoặc `full`. Manifest giữ bộ ca và định danh thư viện để chạy lại đúng cấu hình hoặc so hai bản build. |
| Chạy và chấm | Chạy B0 trước suite. Chấm từng planner qua input và output theo Interface Control Document, cùng số đo xe mô phỏng khi tiêu chí cần ground truth. Báo cáo chỉ ra mã `PP-SWR`, ca, seed và thời điểm trượt nếu đo được. |
| Xem kết quả | Workbench chạy một ca, phát lại hoặc so hai lần chạy. Bộ chạy lưu MCAP cho các lượt trượt trong phạm vi chấm để xem timeline. CLI, suite và Workbench dùng chung lõi thực thi. |

[Simulation Workbench](simulation/?lang=vi) · [Simulation Runbook](https://github.com/thongbuind/Path-planning-for-the-L2-lateral-feature/blob/main/docs/vi/simulation-runbook.md)

## 4. Software-in-the-Loop (SIL) {#summary-sil}

- **Vòng hở.** Xe đi theo chuyển động định sẵn để các bản planner nhận cùng điều kiện và có thể so trực tiếp path.
- **Vòng kín.** Arbitrator chạy thử chọn path LKA/ELK khi đang có can thiệp và quỹ đạo hợp lệ. Các chu kỳ còn lại dùng path LCC. Lateral Controller và EPS chạy thử lái mô hình xe bicycle. Bên chấm đo DLC và phản ứng của xe trên ground truth. Jerk và continuity của path đo trên output của planner.
- **Input và cấu hình xe.** Bộ lập lịch có bước 1 ms. SIL mô phỏng trễ, nhiễu, mất message và lỗi counter/CRC. Chế độ B lấy yêu cầu can thiệp từ ground truth để chấm planner. Chế độ A dùng tín hiệu mô phỏng để kiểm thời điểm kích hoạt. VP-0 đến VP-5 dùng cùng bộ calibration và truyền thông số riêng qua `VehicleConfig`.
- **Khối dọc chạy thử.** ACC đọc `LateralLimits` để giảm tốc trước cua và trả `LongitudinalPlan`. Khi dùng giới hạn ngang, ACC còn giới hạn tốc độ theo tầm nhìn. Các ca tài xế đè tốc độ vẫn được chạy và báo cáo có nhãn vượt tốc độ theo tầm nhìn.

Chín model trong Simulation Handbook chưa được đối chiếu với dữ liệu xe thật. Kết quả dưới đây áp dụng cho cấu hình SIL đã chạy. [Simulation Handbook](https://github.com/thongbuind/Path-planning-for-the-L2-lateral-feature/blob/main/docs/vi/simulation-handbook.md#15-validation-hb-validation)

## 5. Path Planner {#summary-design}

Hai planner kiểm input, bù trễ lane model theo ego-motion, dựng reference line, sinh path, nối với path trước và kiểm tính khả thi. Mỗi planner phát `Trajectory` gồm 31 điểm trong 3 s, kèm `observed_horizon_s` để xác định đoạn nằm trong tầm quan sát.

| Planner | Cách làm | Output riêng |
|---|---|---|
| LCC | Quintic giữ hoặc đưa xe về tâm làn. Khi có xe lớn ở làn bên, path có thể dời trong phần hành lang còn trống. Khi vào cua, planner gửi giới hạn tốc độ cho khối dọc. | `LccStatus`, `LateralLimits` |
| LCC khi mất vạch | Còn một vạch thì dùng bề rộng đã nhớ. Còn vạch làn bên hoặc mép đường đủ tin thì suy tâm làn. Khi mất các biên và xe trước đủ điều kiện, dựng reference line từ vết ô tô hoặc xe tải. Giới hạn FOLLOW là 30 m cộng dồn cho một lần mất vạch. Khi không đủ điều kiện bám xe, có thể dùng path cũ trong thời gian COAST. | `lcc_mode`, `follow_distance` trong `LccStatus` |
| LKA/ELK | Chọn LKA hoặc ELK từ yêu cầu ADAS. Khi xe đang trôi ra, path quintic chặn đà trước rồi đưa xe về tâm. Chốt hành lang lúc bắt đầu can thiệp và xác nhận biên nhảy trước khi dời hành lang ra xa. Báo `COMPLETED` khi các điều kiện ổn định giữ đủ lâu. | `InterventionStatus` với pha riêng cho LKA và ELK |

## 6. Benchmark {#summary-verification}

Bộ ca hiện tại có giữ làn, bám xe, can thiệp, bàn giao và lỗi input, với lưới ca theo UN R79, UN R171, EU ELKS và Euro NCAP trong phạm vi planner. Nhóm đường Việt Nam có làn hỗn hợp ô tô và xe máy, xe tải lấn làn, đường chỉ còn mép và đèo có tầm nhìn ngắn. S42 kiểm giữ làn và cờ `lane_too_narrow` khi làn ego thu về 0. S42 nằm ngoài bộ ca đã chạy ngày 26/11. [Danh mục ca](technical-documents/?doc=path-planner-software-qualification-test-specification&lang=vi#benchmark-scenarios)

Lần `full` ngày 26/11 dùng hai thư viện ở commit `8151e17`, calibration `9639a9e96d39` và generator LCC `quintic_duration`. Kết quả **Không đạt** với **527 lượt trượt trong phạm vi chấm**, **4 lượt chưa chấm** và **0 lỗi thực thi**. Bên chấm ghi **137 vi phạm BLOCKER** và **433 vi phạm MINOR**. Một lượt có thể trượt nhiều tiêu chí. Bốn lượt chưa chấm là S9(a) chạy riêng LCC, thiếu điều kiện chấm `PP-SWR-181`. [Benchmark dashboard](benchmark/?lang=vi)

Hồ sơ lần chạy là `20261126-1612-suite-full-8151e17`. Báo cáo SIL ghi simulator và bên chấm là `8151e17-dirty`. Manifest lưu cùng hồ sơ ghi `dirty: false`.

| Kết quả | Số đo và ca cần xem |
|---|---|
| B0 · Tích hợp | Hai thư viện qua các phép kiểm bắt buộc. Kiểm tất định và chạy xen kẽ cho output giống từng bit qua 400 chu kỳ. `C1.layout` chưa đối chiếu được phiên bản schema từ thư viện. |
| `PP-SWR-094` · DLC sau khi bắt đầu hồi phục | **87 BLOCKER.** Sau khi xe bắt đầu hồi phục, DLC phía can thiệp giảm lại quá 0,10 m từ mức tốt nhất đã đạt. Nhiều lượt tập trung ở S32 và S33, hai nhóm ELK với xe máy hoặc ô tô ở làn bên. |
| `PP-SWR-051` · Giữ làn khi đủ điều kiện | **31 BLOCKER.** Có DLC âm ở S29 làn hỗn hợp, S41 đường đèo và một số ca vạch hoặc tầm nhìn sai. |
| `PP-SWR-171` · Điều kiện bám xe | **16 BLOCKER.** LCC báo FOLLOW khi có điều kiện vào hoặc duy trì FOLLOW chưa thỏa. |
| `PP-SWR-032` và `PP-SWR-090` · Kết thúc LKA/ELK | **176 MINOR** do báo `COMPLETED` muộn và **87 MINOR** do báo sớm theo tiêu chí của lần chạy. |
| B8 · Thời gian tính trên máy SIL | 5,78 triệu chu kỳ, gồm adapter. p95 ≤ 1,58 ms, p99 ≤ 2,51 ms theo cận trên của khoảng thống kê. Mẫu lớn nhất khoảng 1.260 ms. |
