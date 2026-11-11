# Bộ dữ liệu FreshRetailNet-50K

Nhóm dự kiến phát triển và kiểm thử ban đầu trên **FreshRetailNet-50K**, bộ dữ liệu bán lẻ thực phẩm tươi do Dingdong-Inc công bố (giấy phép CC BY 4.0).

- 50.000 chuỗi cửa hàng–sản phẩm, 898 cửa hàng ở 18 thành phố tại Trung Quốc.
- Mỗi chuỗi có 90 ngày huấn luyện và 7 ngày đánh giá.
- Có lượng bán theo giờ, trạng thái còn/hết hàng theo giờ, khuyến mãi, ngày lễ và thời tiết.

## Giới hạn cần biết

- Lượng bán đã được chuẩn hóa, nên chưa quy được ra kg hay số túi.
- Thiếu giá vốn, giá bán và dữ liệu hàng hỏng, nên chưa quy được kết quả ra tiền tiết kiệm hay lượng thực phẩm tránh lãng phí.
- Dữ liệu từ Trung Quốc. Việc áp dụng cho cửa hàng Việt Nam cần dữ liệu và khảo sát riêng.
- Số mã hàng chưa thống nhất giữa các nguồn (865 theo trang dữ liệu, 863 theo bài báo). Cần kiểm đếm trên bản đã tải.

## Ghi công

Khi dùng bộ dữ liệu trong báo cáo, kho mã, demo và đồ thị cần ghi công Dingdong-Inc và giấy phép CC BY 4.0. Nguồn: [Dingdong-Inc, FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K).

Ý nghĩa từng trường sẽ nằm ở [Từ điển dữ liệu](Tu-dien-du-lieu.md).
