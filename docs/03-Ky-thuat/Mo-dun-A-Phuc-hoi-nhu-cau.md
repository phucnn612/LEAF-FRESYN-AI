# Mô-đun A: Phục hồi nhu cầu của ngày đã qua

Mô-đun này ước lượng phần nhu cầu bị bỏ lỡ trong những giờ hết hàng, như ví dụ 30 túi rau trong [Tổng quan dự án](../01-Tong-quan/Tong-quan-du-an.md).

Nhóm dự kiến so sánh ba cách:

1. Tỷ lệ tích lũy theo giờ (cách trong ví dụ túi rau).
2. Mô hình LightGBM học trên các giờ còn hàng để ước lượng các giờ hết hàng.
3. Phương pháp đối chứng của tác giả bộ dữ liệu FreshRetailNet-50K.

Kết quả luôn phải lớn hơn hoặc bằng lượng đã bán. Phần ước lượng mang tính bất định, vì lượt mua bị bỏ lỡ không để lại giao dịch nào để kiểm đếm.
