# Kịch bản video (dàn ý)

Dàn ý cho video giới thiệu sản phẩm. Ba quy tắc viết ở đầu [Thuyết minh](Thuyet-minh.md) cũng áp dụng ở đây.

> **Trạng thái:** dàn ý, viết ngày 11/11/2026. **Chưa biết yêu cầu của ban tổ chức** về thời lượng, định dạng và nội dung bắt buộc. Dàn ý giả định video khoảng 3 phút. Phần quay màn hình sản phẩm chờ có bản chạy được.

## Mục tiêu

Sau 3 phút, người xem hiểu ba điều: vấn đề là gì, Fresyn AI làm gì khác, và sản phẩm trông thế nào khi dùng.

## Phân cảnh

| # | Thời lượng | Hình | Lời (ý chính) | Tình trạng |
|---|---|---|---|---|
| 1 | 0:00–0:20 | Cửa hàng rau cuối buổi chiều, một kệ trống. | Mỗi tối, chủ cửa hàng phải quyết định ngày mai nhập bao nhiêu. Nhập nhiều thì bỏ hàng, nhập ít thì mất khách. | Quay được |
| 2 | 0:20–0:50 | Hình động: 30 túi rau bán hết lúc 16 giờ, khách đến sau ra về. Sổ ghi "30". | Hôm nay bán hết 30 túi lúc 4 giờ chiều. Sổ ghi 30. Nhưng những người đến sau thì sổ không ghi. *(Ví dụ minh họa.)* | Dựng được |
| 3 | 0:50–1:10 | Vòng lặp: nhập 30 → hết sớm → sổ ghi 30 → nhập 30. | Nếu tin con số đó, ngày mai lại nhập 30, lại hết sớm. Dữ liệu tự làm mình sai. | Dựng được |
| 4 | 1:10–1:40 | Sơ đồ ba bước A → B → C. | Fresyn AI làm ba việc: ước lượng phần nhu cầu bị bỏ lỡ, dự báo ngày mai ở nhiều mức, và chọn mức nhập theo chi phí của chính cửa hàng. | Dựng được |
| 5 | 1:40–2:30 | Quay màn hình: tải tệp CSV → biểu đồ hết hàng → màn hình gợi ý → kéo chi phí, số lượng nhập đổi. | Chủ cửa hàng tải tệp bán hàng lên, thấy mặt hàng nào bị đánh giá thấp, nhập chi phí và nhận gợi ý kèm lý do. Đổi chi phí, gợi ý đổi theo. | *[chờ Phase 8]* |
| 6 | 2:30–2:50 | Một bảng kết quả, có dòng ghi công dữ liệu. | Phương pháp được kiểm chứng trên bộ dữ liệu bán lẻ thực phẩm tươi công khai. | *[chờ số liệu Phase 6, 9]* |
| 7 | 2:50–3:00 | Tên sản phẩm, nhóm, trường. | Bước tiếp theo: khảo sát và thí điểm tại cửa hàng ở TP.HCM. | Dựng được |

## Lưu ý khi làm

- Cảnh 2 và 3 dùng số giả định: ghi chữ nhỏ "ví dụ minh họa" trên hình.
- Cảnh 5 quay bằng dữ liệu mẫu trích từ FreshRetailNet-50K: lượng bán là đơn vị chuẩn hóa, không lồng tiếng thành "kg" hay "nghìn đồng".
- Cảnh 6 không nói "tiết kiệm" hay "giảm lãng phí bao nhiêu phần trăm". Chỉ nói mức thay đổi so với phương pháp cơ sở trong mô phỏng, nếu có số.
- Cuối video hoặc phần mô tả có dòng ghi công: *Dữ liệu: FreshRetailNet-50K, Dingdong-Inc, CC BY 4.0.*
- Cảnh quay cửa hàng thật cần được chủ cửa hàng đồng ý, và không quay rõ mặt khách.

## Phương án khi chưa có giao diện

Nếu hạn tới trước Phase 8, cảnh 5 thay bằng quay màn hình dòng lệnh hoặc notebook chạy luồng CSV → lượng nhập (có sau Phase 5), kèm bản thiết kế màn hình. Nói rõ trong lời rằng giao diện đang được xây.

## Việc cần làm

- [ ] Lấy thể lệ: thời lượng, định dạng, hạn nộp.
- [ ] Chọn người lồng tiếng và người dựng.
- [ ] Viết lời đầy đủ từng cảnh sau khi chốt dàn ý.
- [ ] Xin phép quay tại một cửa hàng, hoặc dùng hình minh họa thay thế.
