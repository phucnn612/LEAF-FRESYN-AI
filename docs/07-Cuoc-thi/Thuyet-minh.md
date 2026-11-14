# Thuyết minh dự thi (dàn ý)

Dàn ý cho bản thuyết minh của vòng tiếp theo cuộc thi AI in Economics 2026. Bản đã nộp ở vòng ý tưởng là tệp `Fresyn_AI_Thuyet_Minh_AIE2026(1).docx`, không nằm trong kho này.

> **Trạng thái:** dàn ý, viết ngày 11/11/2026. **Chưa biết yêu cầu của ban tổ chức cho vòng này** (số trang, mẫu, tiêu chí chấm, hạn nộp), nên cấu trúc dưới đây là đề xuất và cần chỉnh theo thể lệ. Các ô ghi *[chờ]* là nội dung chưa có vì chưa có kết quả.

## Ba quy tắc khi viết

1. **Phân biệt ba loại bằng chứng.** Sai số dự báo, chi phí mô phỏng trên lịch sử, và kết quả vận hành ở cửa hàng thật là ba thứ khác nhau. Dự án đã đo hai loại đầu trên dữ liệu lịch sử. Kết quả vận hành cần thí điểm tại cửa hàng.
2. **Không ghi con số chưa đo.** Không có tỷ lệ giảm lãng phí, mức tăng lợi nhuận hay số tiền tiết kiệm. Phần chưa làm dùng thì dự kiến. Ví dụ minh họa ghi rõ là giả định.
3. **Ghi công dữ liệu** ở mọi bảng và hình dùng FreshRetailNet-50K: Dingdong-Inc, CC BY 4.0. Dữ liệu này đã chuẩn hóa nên không quy ra kg hay tiền.

## Thông điệp chính

Một câu cần người đọc nhớ: *sổ bán hàng nói dối khi kệ trống, và Fresyn AI sửa điều đó trước khi dự báo, rồi để chủ cửa hàng quyết định theo chi phí của chính họ.*

## Dàn ý

| # | Mục | Nội dung chính | Nguồn trong kho | Tình trạng |
|---|---|---|---|---|
| 1 | Tóm tắt | Bài toán, giải pháp, điểm khác biệt, tình trạng hiện tại, trong nửa trang. | [Tổng quan dự án](../01-Tong-quan/Tong-quan-du-an.md) | Viết được |
| 2 | Vấn đề kinh tế | Nhập dư và nhập thiếu đều mất tiền. Quyết định lặp lại mỗi ngày cho từng mặt hàng. Bối cảnh lãng phí thực phẩm ở khâu bán lẻ. | Tổng quan, [Tài liệu tham khảo](../99-Ghi-chu/Tai-lieu-tham-khao.md) | Viết được. Con số của UNEP cần đối chiếu lại với báo cáo gốc trước khi dùng |
| 3 | Vì sao dữ liệu bán hàng đánh lừa | Nhu cầu bị che khuất, ví dụ 30 túi rau, vòng lặp nhập ít rồi hết sớm. | Tổng quan, [Mô-đun A](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md) | Viết được |
| 4 | Giải pháp | Ba mô-đun A, B, C. Vì sao dự báo phân vị chứ không phải một con số. Công thức chọn lượng nhập theo chi phí. | [Mô-đun B](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md), [Mô-đun C](../03-Ky-thuat/Mo-dun-C-Quyet-dinh-nhap-hang.md) | Viết được |
| 5 | Sản phẩm | Năm màn hình, luồng từ CSV tới gợi ý, đổi chi phí thấy ngay kết quả. | [Giao diện người dùng](../03-Ky-thuat/Giao-dien-nguoi-dung.md) | Viết được phần thiết kế. Ảnh chụp màn hình *[chờ Phase 8]* |
| 6 | Dữ liệu | FreshRetailNet-50K, cách chọn tập con, kết quả kiểm tra, giới hạn. | [Bộ dữ liệu](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md), [Kiểm tra chất lượng](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md) | Viết được |
| 7 | Phương pháp kiểm chứng | Bốn câu hỏi, giả lập hết hàng, phương pháp cơ sở, backtest, quy tắc không dùng dữ liệu tương lai. | [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md) | Viết được |
| 8 | Kết quả | Sai số phục hồi, so sánh dự báo với phương pháp cơ sở, chi phí mô phỏng theo kịch bản. | [Bảng kết quả ML-11](../04-Thuc-nghiem/Ket-qua/ml-11-164-chuoi.md) | Đã có số liệu dự báo và chi phí mô phỏng |
| 9 | Giá trị kinh tế và mô hình kinh doanh | Người dùng đầu tiên, nguồn thu giả thuyết, kênh tiếp cận. | [Mô hình kinh doanh](../01-Tong-quan/Mo-hinh-kinh-doanh.md) | Tài liệu nguồn mới có 3 dòng, cần viết thêm trước |
| 10 | Giới hạn | Dữ liệu từ Trung Quốc và đã chuẩn hóa. Chưa có dữ liệu cửa hàng Việt Nam. Chưa tính tồn kho, giao hàng, quy cách. Kiểm chứng phục hồi có thể lạc quan. | [Giới hạn khi trình diễn](../05-Huong-dan/Huong-dan-su-dung.md#7-giới-hạn-cần-nói-rõ-khi-trình-diễn), [Diễn giải ML-11](../04-Thuc-nghiem/Ket-qua/Dien-giai-ML11.md) | Viết được |
| 11 | Lộ trình | MVP, khảo sát, thí điểm, mở rộng. | [Lộ trình tổng thể](../06-Lo-trinh/Lo-trinh-tong-the.md) | Viết được |
| 12 | Nhóm | Thành viên và phân công. | [Phân công vai trò](../01-Tong-quan/Phan-cong-vai-tro.md) | *[chờ nhóm điền]* |
| 13 | Tài liệu tham khảo và ghi công | Nguồn đã dẫn, giấy phép dữ liệu. | [Tài liệu tham khảo](../99-Ghi-chu/Tai-lieu-tham-khao.md) | Viết được |

## Mục giám khảo dễ hỏi nhất

Chuẩn bị sẵn câu trả lời trong bài, không chờ bị hỏi:

| Câu hỏi | Hướng trả lời |
|---|---|
| Khác gì nghiên cứu đã có? | Nghiên cứu trước đã có quy trình phục hồi rồi dự báo. Đóng góp của nhóm là đưa nó thành công cụ chủ cửa hàng dùng được từ đầu đến cuối, và đối chứng cả về chi phí chứ không chỉ sai số. |
| Dữ liệu Trung Quốc có dùng được cho Việt Nam không? | Chưa biết, và nhóm không khẳng định là có. Dữ liệu này để kiểm chứng phương pháp. Khảo sát và thí điểm ở TP.HCM là bước kiểm tra. |
| Tiết kiệm được bao nhiêu? | Chưa đo được. Bộ dữ liệu không có giá và đã chuẩn hóa. Nhóm trình bày mức thay đổi so với phương pháp cơ sở trong mô phỏng. |
| Phần nhu cầu phục hồi có đáng tin không? | Là ước lượng. Kiểm chứng bằng cách giấu dữ liệu ở ngày còn hàng, và nhóm nêu rõ cách này có thể lạc quan. |
| Chủ cửa hàng lấy chi phí dư và thiếu ở đâu? | Họ tự đặt và thử các kịch bản. Cách giúp họ ước tính là câu hỏi của đợt khảo sát. |

## Việc cần làm trước khi viết bản đầy đủ

- [ ] Lấy thể lệ vòng này: mẫu, số trang, tiêu chí chấm, hạn nộp.
- [ ] Viết thêm [Mô hình kinh doanh](../01-Tong-quan/Mo-hinh-kinh-doanh.md).
- [ ] Đối chiếu số liệu lãng phí thực phẩm với báo cáo UNEP gốc.
- [ ] Thống nhất tên nhóm: tài liệu trong kho ghi LEAF, hồ sơ vòng ý tưởng ghi FreshStock.


## Kết quả đánh giá ML-11

Đánh giá 164 chuỗi tại một cửa hàng trong tuần 26/06–02/07/2024. Năm phương pháp có đủ dự báo phân vị trên 1.140 trong 1.148 cặp mặt hàng–ngày.

- Trên 648 cặp còn hàng chung, WAPE của B là 0,3076 và của trung bình 7 ngày là 0,2957. Pinball của B cao hơn 4,9% (khoảng tin cậy bootstrap 95% theo mặt hàng từ +0,7% đến +9,4%).
- Trên 447 cặp hết hàng có ước lượng nhu cầu, chi phí mô phỏng của B thấp hơn trung bình 7 ngày 36,3% ở α = 0,9. Mô-đun A tạo cả nhãn huấn luyện của B và ước lượng dùng để chấm các ngày này.
- Mẫu 164 chuỗi bao gồm mẫu 50 chuỗi và dùng cùng tuần đánh giá. Khoảng tin cậy phản ánh biến thiên theo mặt hàng trong tuần đó. Ngưỡng phục hồi của A từng được khảo sát trên mẫu có chứa tuần đánh giá. LightGBM trên lượng bán có cả nhãn và số dòng huấn luyện khác B, nên phép so sánh chưa xác định được tác động riêng của phục hồi. Chưa có số đo vận hành tại cửa hàng.

Nguồn dữ liệu Dingdong-Inc, FreshRetailNet-50K, CC BY 4.0. [Bảng kết quả ML-11](../04-Thuc-nghiem/Ket-qua/ml-11-164-chuoi.md)
