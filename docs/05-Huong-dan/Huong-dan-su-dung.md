# Hướng dẫn sử dụng

Hướng dẫn cho người dùng giao diện web của Fresyn AI: chủ cửa hàng, giám khảo hoặc thành viên nhóm chạy demo. Cách khởi động hệ thống ở [Chạy dự án, mục demo](Chay-du-an.md#demo-trên-trình-duyệt).

> Bản MVP phục vụ **một cửa hàng**, chưa có đăng nhập và chỉ chạy trên máy cá nhân. Dữ liệu mẫu lấy từ FreshRetailNet-50K (Dingdong-Inc, CC BY 4.0). Lượng bán trong dữ liệu này đã được chuẩn hóa, nên giao diện ghi "đơn vị chuẩn hóa" thay cho kg hay túi.

## 1. Chuẩn bị tệp

Mỗi lần tải lên là **toàn bộ lịch sử** của cửa hàng; bộ dữ liệu mới thay bộ cũ khi xử lý xong. Mỗi dòng là một mã hàng trong một ngày. Các cột bắt buộc là `product_code`, `date` (dạng `YYYY-MM-DD`), `sale_qty` (dấu chấm thập phân) và `quantity_unit`. Hai nhóm cột theo giờ là tùy chọn: `hour_sale_00` đến `hour_sale_23` và `hour_stockout_00` đến `hour_stockout_23`, trong đó `1` là hết hàng, `0` là còn hàng, ô trống là chưa biết. Thiếu cột giờ thì hệ thống vẫn chạy nhưng không ước lượng được phần nhu cầu bị che khuất.

Tệp chỉ nhận 730 ngày gần nhất tính từ ngày mới nhất trong tệp, tối đa 20 MiB và 100.000 dòng. Đặc tả đầy đủ ở [Đặc tả CSV đầu vào](../02-Du-lieu/Dac-ta-CSV-dau-vao.md). Tệp mẫu để thử: `FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv`.

## 2. Nhập dữ liệu

1. Mở **Nhập dữ liệu** trên thanh điều hướng (ở điện thoại là thanh tab dưới đáy), chọn tệp CSV hoặc kéo thả tệp vào khung.
2. Nếu tệp sai, trang hiện bảng **Lỗi trong tệp theo dòng và cột** kèm cột **Cách sửa**. Sửa tệp rồi tải lại; dữ liệu đang dùng không bị thay đổi.
3. Nếu tệp hợp lệ, hệ thống xử lý nền: phục hồi nhu cầu, dự báo, kiểm tra kết quả. Trang liệt kê năm bước, đánh dấu bước nào đã xong và bước nào đang chạy. Nếu tải lại trang giữa chừng, trang tiếp tục theo dõi đúng lượt đó (trong cùng tab). Với tệp mẫu, việc này mất vài giây; tệp lớn có thể mất tới khoảng một phút.
4. Nếu lượt xử lý thất bại, bấm **Chạy lại**. Kết quả của lần thành công trước vẫn được giữ và hiển thị trong lúc đó.

Khi xong, bấm **Xem đơn nhập ngày mai**. Khối **Dữ liệu đang dùng** (dưới form) cho biết tên tệp, số dòng, số mặt hàng và khoảng ngày của bộ dữ liệu đang phục vụ.

## 3. Chọn mặt hàng

Trang **Sản phẩm** liệt kê mọi mặt hàng của bộ dữ liệu đang dùng. Tìm theo tên hoặc mã, đổi thứ tự bằng ô **Sắp xếp**, rồi chọn một mặt hàng để mở hai thẻ **Gợi ý nhập** và **Hết hàng**.

## 4. Gợi ý nhập

Thẻ này trả lời câu hỏi "ngày mai nên có bao nhiêu hàng". "Ngày mai" là ngày liền sau ngày cuối trong tệp, không phải ngày hôm nay theo lịch.

- **Chi phí của bạn:** nhập chi phí khi dư một đơn vị (hàng hỏng, giảm giá) và chi phí khi thiếu một đơn vị (mất lãi, mất khách). Chỉ cần tỷ lệ giữa hai số đúng; đơn vị tiền không quan trọng. Gõ `6000`, không gõ `6.000`.
- Khi bạn ngừng gõ, mức hàng nên có được tính lại ngay để xem thử. Bấm **Lưu chi phí** để giữ cặp chi phí cho lần sau.
- Thiếu càng đắt so với dư thì mức gợi ý càng cao, vì hệ thống chọn mức dự báo cao hơn.
- Dải dự báo bên dưới cho thấy nhu cầu có thể nằm ở đâu, từ mức thấp tới mức cao.
- Dòng phương pháp cho biết dự báo đến từ đâu. Mỗi lượt xử lý, hệ thống tự chọn giữa **mô hình LightGBM** và **trung bình 7 ngày gần nhất** theo phương pháp nào sai ít hơn ở những ngày còn hàng gần nhất. Mặt hàng có quá ít lịch sử dùng **cách dự phòng**; mặt hàng thiếu dữ liệu hơn nữa sẽ không có gợi ý, kèm lý do.

Mức gợi ý **chưa trừ tồn kho**, **chưa làm tròn theo thùng/bó** và giả định hàng về trước giờ mở cửa. Đây là mức hàng nên có trên kệ, không phải lệnh đặt hàng.

## 5. Phân tích hết hàng

Thẻ **Hết hàng** cho thấy:

- **Lượng bán và nhu cầu theo ngày:** cột xanh là lượng đã bán (số đo); phần cam là nhu cầu ước lượng thêm ở những ngày hết hàng sớm. Ngày thiếu tín hiệu hết hàng được đánh dấu riêng.
- **Giờ nào hay hết hàng** và **Thứ nào hay hết hàng:** tỷ lệ hết hàng tính trên những giờ có thông tin.

Phần ước lượng thêm là kết quả của mô hình, không phải số đo. Đừng dùng nó như doanh số thật.

## 6. Đơn nhập cho cả cửa hàng

Trang **Đơn nhập** là nơi dùng hằng ngày: một bảng mức hàng nên có cho ngày kế tiếp của **mọi mặt hàng**, không phải mở từng mặt hàng.

- Ba ô trên cùng cho biết bao nhiêu mặt hàng đã có mức nên có, bao nhiêu chưa có chi phí và bao nhiêu chưa đủ dữ liệu. Lọc bằng các nút Tất cả / Chưa có chi phí / Chưa có gợi ý, hoặc tìm theo tên hay mã (không cần gõ dấu).
- Mặt hàng chưa có chi phí hiện "Chưa đặt chi phí" thay cho một số tự điền, vì mức hàng chỉ tính được khi biết chi phí dư và thiếu.
- **Đặt chi phí chung:** nhập một cặp chi phí rồi bấm lưu để áp cho mọi mặt hàng chưa có chi phí **cùng một đơn vị bán** (chi phí theo kg khác chi phí theo bó, nên chọn từng đơn vị). Muốn đổi cả những mặt hàng đã có chi phí thì chọn **Ghi đè**, trang sẽ nói rõ bao nhiêu mặt hàng bị thay. Nếu lưu dở dang vì lỗi, trang báo đã lưu bao nhiêu và dừng ở mặt hàng nào; bấm lưu lại để làm tiếp.
- **In đơn nhập** mở hộp thoại in của trình duyệt với bố cục gọn, chữ tối trên nền trắng. **Tải CSV** tải về tệp `don-nhap-NGÀY.csv` mở được bằng Excel, chỉ gồm các mặt hàng đã có mức nên có.
- Nếu bạn lưu chi phí cho một mặt hàng ở trang Gợi ý, trang sẽ mời áp cặp chi phí đó cho các mặt hàng cùng đơn vị còn thiếu.

Các mức này **chưa trừ tồn kho** và **chưa làm tròn theo thùng/bó**, như ở trang Gợi ý.

## 7. Giới hạn cần nói rõ khi trình diễn

- Chưa có số đo ở cửa hàng thật, nên không có con số tiết kiệm hay giảm lãng phí.
- Dữ liệu mẫu từ một chuỗi bán lẻ ở Trung Quốc và đã chuẩn hóa.
- Màn so sánh kịch bản đang hoãn.
- Kết quả đánh giá phương pháp ở [Diễn giải ML-11](../04-Thuc-nghiem/Ket-qua/Dien-giai-ML11.md).
