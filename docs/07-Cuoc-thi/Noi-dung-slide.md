# Nội dung slide (dàn ý)

Dàn ý từng slide cho phần thuyết trình. Nội dung chi tiết lấy từ [Thuyết minh](Thuyet-minh.md); ba quy tắc viết ở đầu tài liệu đó cũng áp dụng ở đây.

> **Trạng thái:** dàn ý, viết ngày 11/11/2026. **Chưa biết thời lượng thuyết trình và giới hạn số slide** của ban tổ chức. Dàn ý dưới đây giả định khoảng 10 phút trình bày, 12 slide. Cần chỉnh theo thể lệ.

## Nguyên tắc

- Mỗi slide một ý, tiêu đề là một **câu khẳng định** chứ không phải nhãn. Ví dụ "Sổ bán hàng thấp hơn nhu cầu thật khi kệ trống", không phải "Vấn đề".
- Mở bằng ví dụ 30 túi rau. Người nghe nhớ câu chuyện, không nhớ công thức.
- Demo thật thuyết phục hơn ảnh chụp. Luôn có video quay sẵn để dự phòng.
- Slide có số liệu hoặc hình từ FreshRetailNet-50K phải có dòng ghi công ở chân slide.

## Dàn ý

| # | Tiêu đề (câu khẳng định) | Trên slide | Thời lượng | Tình trạng |
|---|---|---|---|---|
| 1 | Fresyn AI: ngày mai nhập bao nhiêu? | Tên, một câu mô tả, nhóm. | 20 giây | Làm được |
| 2 | Nhập sai hướng nào cũng mất tiền | Hai cột: nhập dư và nhập thiếu, kèm hậu quả. | 40 giây | Làm được |
| 3 | Kệ trống lúc 16 giờ, sổ chỉ ghi 30 túi | Hình minh họa một ngày bán: phần đã bán và phần khách muốn mua mà không có. | 60 giây | Làm được |
| 4 | Tin vào con số 30 thì mai lại hết hàng | Vòng lặp: nhập ít → hết sớm → dữ liệu thấp → dự báo thấp. | 40 giây | Làm được |
| 5 | Ba bước từ sổ bán hàng tới lượng nhập | Sơ đồ A → B → C, mỗi bước một dòng. | 60 giây | Làm được |
| 6 | Cùng mức giữa 36, hai mặt hàng cần nhập khác nhau | Bảng hai mặt hàng ổn định và thất thường. Vì sao cần nhiều mức dự báo. | 60 giây | Làm được (số giả định, ghi rõ) |
| 7 | Chủ cửa hàng đặt chi phí, hệ thống chọn mức nhập | Công thức α, ví dụ thiếu đắt gấp ba dư thì chọn mức 75%. | 50 giây | Làm được |
| 8 | Demo: từ tệp CSV tới gợi ý nhập | Demo trực tiếp hoặc video: tải tệp, xem hết hàng, đổi chi phí, lượng nhập đổi theo. | 120 giây | *[chờ Phase 8; có thể dùng demo dòng lệnh sau Phase 5]* |
| 9 | Trung bình 7 ngày có pinball thấp hơn B trên các ngày còn hàng | 164 chuỗi, một cửa hàng, bảy ngày. Trên 648 cặp còn hàng, WAPE của B là 0,3076 và của trung bình 7 ngày là 0,2957. Pinball của B cao hơn 4,9% (KTC 95% từ +0,7% đến +9,4%). Chân slide ghi Dingdong-Inc, FreshRetailNet-50K, CC BY 4.0. | 60 giây | [Số liệu ML-11](../04-Thuc-nghiem/Ket-qua/ml-11-164-chuoi.md) |
| 10 | Điều chúng tôi chưa biết | Dữ liệu chưa phải của Việt Nam, chưa đo ở cửa hàng thật, chưa tính tồn kho. | 40 giây | Làm được |
| 11 | Tiếp theo: khảo sát và thí điểm tại TP.HCM | Lộ trình rút gọn và mô hình kinh doanh giả thuyết. | 40 giây | Làm được |
| 12 | Cảm ơn | Liên hệ, ghi công dữ liệu, nguồn. | 10 giây | Làm được |

Tổng khoảng 10 phút.

## Slide dự phòng cho phần hỏi đáp

Không trình bày, chỉ mở khi được hỏi:

- Chi tiết cách phục hồi nhu cầu và ví dụ hết hàng ngắt quãng.
- Quy tắc không dùng dữ liệu tương lai.
- Kiến trúc hệ thống và bộ công nghệ.
- Giới hạn của dữ liệu chuẩn hóa.
- Các câu hỏi dễ gặp ở [Thuyết minh](Thuyet-minh.md#mục-giám-khảo-dễ-hỏi-nhất).

## Việc cần làm

- [ ] Lấy thể lệ: thời lượng, số slide, mẫu.
- [ ] Chọn người trình bày từng phần.
- [ ] Vẽ hình cho slide 3, 4, 5.
- [ ] Quay video demo dự phòng khi có bản chạy được.
