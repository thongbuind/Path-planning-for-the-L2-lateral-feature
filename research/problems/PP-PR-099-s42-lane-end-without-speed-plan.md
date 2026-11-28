# PP-PR-099 Xe lao vào đoạn hết làn trong S42

- Tái hiện bằng replay S42a ở 72 km/h. Ở cụm frame trong ảnh review, LCC còn dẫn xe theo làn đang thu hẹp. Tín hiệu đổi làn chỉ xuất hiện sau khi xe dịch ngang.
- Nhả LCC không thay đổi tốc độ trong ca `acc=off`. Chỉ số PP-SWR-051 kết thúc khi LCC thôi lái và không quan sát được diễn tiến sau đó.
- Bằng chứng cần thu gồm vùng thân xe, mốc hết khoảng dừng và lệnh phanh đã thực thi. Xem PP-TS-035.
- Khi thêm stand-in nhập làn, giữ việc chấm PP-SWR-038 và PP-SWR-100 đến 102 trên output của planner C. Trước đó bên chấm đọc nhầm path được chọn của stand-in như output planner C. Đánh giá xe hết làn giữ nguyên phép đo trên đường thật.
