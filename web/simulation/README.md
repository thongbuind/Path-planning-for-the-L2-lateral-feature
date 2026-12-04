# Path Planner SIL, chạy thời gian thực

Web một khung để present Path Planner. Mỗi lần bấm **Chạy planner**, `libpp_lcc` và `libpp_lkaelk` thật chạy trong simulator SIL của repo, mỗi planner một lần `step` mỗi 25 ms theo đồng hồ thật. Từng chu kỳ được đẩy lên web ngay khi tính xong. Thông số nhảy theo từng chu kỳ, biểu đồ hiện dần. Không có dữ liệu thu sẵn.

## Chạy

```bash
python3 -m workbench.server
```

Chạy từ thư mục gốc của repo, rồi mở http://127.0.0.1:8793/ (đổi cổng bằng `--port`). Cần Python có numpy, scipy, pyyaml (đã đủ nếu chạy được benchmark của repo) và hai bộ thư viện `libpp_lcc`, `libpp_lkaelk` đã build trong `build/planner_ver_Quintic` và `build/planner_ver_QP`. Trang không chạy khi mở thẳng file `index.html`, vì cần server.

Trang mô phỏng trong web tài liệu (`python3 web/serve.py`, http://127.0.0.1:8770/simulation/) dùng cùng workbench: `serve.py` chuyển tiếp `/simulation/api/*` qua HTTP, nên workbench phải đang chạy.

Nếu thiếu thư viện Python, cài các phụ thuộc dự án bằng `python3 -m pip install -r requirements.txt` trong môi trường Python sử dụng để chạy server.

## Dùng

| Phần | Làm gì |
|---|---|
| Tình huống | Toàn bộ kịch bản của `benchmark/scenarios`, lọc theo chức năng, tìm theo chữ |
| Lỗi tiêm | Mọi loại lỗi của `benchmark/faults` với mọi mức; chọn nhiều lỗi cùng lúc; tổ hợp có sẵn (G01–G08, ví dụ G01 Đêm mưa, G03 Ra cửa hầm, G04 Công trường vạch tạm…); lỗi bắt đầu theo định nghĩa, khi LKA, ELK can thiệp hoặc khi LCC vào FOLLOW |
| Môi trường | Mặt đường ướt (μ 0,5), camera trễ 150 ms, nhiễu cảm biến vật thể ×1,5 |
| Xe, seed, ACC | VP-0 đến VP-5, seed 1 đến 999, chế độ ACC |
| Điều khiển | Tạm dừng và tiếp tục (Space), dừng, tốc độ 0,5×, 1×, 2×, tối đa. Khi đã tạm dừng hoặc chạy xong, kéo thanh thời gian hoặc bấm vào biểu đồ để xem lại |

Màn hình 2D nhìn từ trên xuống, xe hướng sang phải. Quỹ đạo 31 điểm (3 s) của planner đổi màu theo chức năng đang lái (LCC xanh, LKA cam, ELK lục). Nét đứt là path hợp lệ của planner không được arbitrator chọn. Vạch thật của đường vẽ xám, đúng kiểu sơn (liền, đứt 4 m vạch 8 m trống, kép, mép gờ liền, mép cỏ sỏi chấm thưa, và hình học riêng khi làn đổi bề rộng); vạch và mép đường mà lane model báo cho planner vẽ trắng, theo đúng `type` lane model báo (liền, đứt, kép, chưa rõ) và đứt cùng pha với vạch thật, đặt theo tư thế xe lúc camera chụp, nên thấy ngay nhiễu, mất vạch và dữ liệu cũ do lỗi tiêm gây ra. Tab **Kết quả** có số liệu đến thời điểm hiện tại, rồi tiêu chí và chỉ tiêu hiệu năng của evaluator khi lượt chạy kết thúc.

Ca có giao lộ (S44) vẽ thêm hình học thật của cả bốn nhánh (vạch, mép, gờ, gờ cong, vạch qua đường, vạch dừng, mặt đường lái được), đèn tín hiệu theo controller và pha, người đi bộ, xe hai bánh và xe tải đúng kích thước và hướng. Cảnh thu nhỏ để thấy ít nhất 30 m mỗi bên; bản đồ nhỏ hiện cả bốn nhánh. Công tắc **Phát hiện thô của camera** (góc trên trái, mặc định tắt) vẽ các phát hiện của camera: màu theo nhóm nhánh (cùng hướng xe hoặc ngang), vòng trắng quanh điểm vào phép fit L1, R1, dấu ✕ cho phát hiện nhận nhầm, hình thoi cho biên bị bẻ cong, kèm chú giải. Nhãn thật chỉ để xem, planner không nhận. Phát hiện thô chỉ gửi cho ca có giao lộ (thưa, 10 Hz); ca khác giữ nguyên luồng. Phát lại từ bundle dùng cùng luồng khung hình nên có cùng lớp này; bundle cũ không có giao lộ vẫn phát như trước.

## Màn hình của workbench

Thanh bên chia theo không gian làm việc; địa chỉ theo hash, mở thẳng được.

| Nhóm | Màn | Địa chỉ | Trạng thái |
|---|---|---|---|
| Thực thi | Chạy mới (trang mô phỏng ở trên) | `#/chay` | Đã có |
| Thực thi | Danh sách run: lọc theo thực thi, tìm, cột Kết luận riêng | `#/runs` | Đã có |
| Thực thi | Chi tiết run: danh tính, tiêu chí, phạm vi kết luận, thư viện SUT, tệp bundle và SHA256SUMS, ghim | `#/runs/<id>` | Đã có |
| Thực thi | Run con: đổi đúng một thứ, diff cấu hình, so với run cha | `#/runs/<id>/con` | Đã có; bảng giả thuyết chờ |
| Thực thi | Điều tra: trượt theo thời gian, lỗi trong ca, nguồn dữ liệu | `#/runs/<id>/dieu-tra` | Đã có |
| Thực thi | Phát lại từ bundle, không chạy planner; có thể tới thẳng thời điểm t | `#/phat/<id>[/<t>]` | Đã có |
| Đánh giá | Suite và regression, đọc `conclusion.json`, mở lại ca trượt | `#/suite` | Đã có |
| Đánh giá | So sánh và campaign | `#/review` | Backlog |
| Bằng chứng | Độ tin cậy: golden set, kiểm bên chấm | `#/tincay` | Một phần: Handbook chưa viết |
| Bằng chứng | Nền tảng: sơ đồ lớp, CI | `#/nentang` | Một phần |

Phần trong backlog hiện màn hình nói rõ sẽ có gì và hôm nay dùng được gì. Giao diện không tự tính kết luận; mọi số lấy từ bundle hoặc từ `conclusion.json`.

API chỉ đọc thêm cho các màn này: `GET /api/suites`, `/api/suites/<id>`, `/api/suites/<id>/report`, `/api/golden`, `/api/runs/<id>/bundle`; `/api/runs` kèm nguồn, kết luận, cờ ghim và giới hạn. `POST /api/runs/<id>/pin` ghim run (run ghim không bị dọn). `POST /api/runs/<id>/rerun` và `POST /api/suites/<id>/reopen` tạo run mới từ recipe đã ghi rồi so behavior checksum; nếu `case_hash` đã đổi thì run dừng và báo "ca đã đổi".

Bản web tĩnh không chứa workbench: `web/build-static.cjs` chỉ đưa lên trang hướng dẫn ở `web/simulation-static/`.

## Cách hoạt động

- `workbench/server.py`: tệp tĩnh của thư mục này và API lượt chạy (`/api/catalog`, `/api/runs`, `/api/runs/<id>/events`, `/control`, `/cancel`, `/files/<tên>`). Chỉ nghe ở 127.0.0.1.
- Lượt chạy thuộc về server, không thuộc về tab: đóng tab không dừng lượt chạy; mở lại trang thì nối tiếp lượt đang chạy. Dừng là hủy đúng lượt đó. Tối đa 2 lượt cùng lúc, lượt sau chờ.
- `eval/live.py`: worker của mỗi lượt. Dựng ca bằng `eval.case` như `eval.runner`, chạy `Harness` với observer: sau mỗi chu kỳ 25 ms lấy kết quả, chờ cho kịp đồng hồ thật rồi gửi một dòng JSON. Hết lượt chạy thì chấm bằng `eval.metrics`. Lệnh `catalog` đọc danh mục từ benchmark.
- Mỗi lượt để lại một bundle ở `build/runs/<run_id>/`: manifest, ca đã resolve, kết quả chấm, MCAP, luồng khung hình, log của worker, SHA256SUMS. Lượt lỗi vẫn để lại bundle, ghi trạng thái và lớp lỗi.
- Mô phỏng tất định theo seed: cùng cấu hình và seed thì cùng behaviour checksum như `eval.runner`, ở mọi tốc độ phát, kể cả khi tạm dừng. Riêng thời gian tính là đồng hồ thật của máy lúc chạy, nên có thể giật khi máy bận.
- Mã web nằm trong `web/simulation/` và không đọc mã nguồn; mọi thứ đi qua HTTP.

Ca trượt hiển thị đúng như evaluator chấm (ví dụ ELK vạch liền với nhiễu ×2,5 khi ELK can thiệp trượt PP-SWR-032). Ca ngoài benchmark (chồng nhiều lỗi tuỳ ý) vẫn được chấm theo các tiêu chí áp dụng, nhưng không thuộc bộ kiểm chính thức.
