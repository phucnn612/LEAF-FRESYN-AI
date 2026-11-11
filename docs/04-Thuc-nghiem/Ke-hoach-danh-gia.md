# Kế hoạch đánh giá

Nhóm dự kiến kiểm chứng bốn câu hỏi:

| Câu hỏi | Cách kiểm chứng |
|---|---|
| Có phục hồi đúng phần bị che khuất không? | Lấy những ngày còn hàng cả ngày, giả vờ hết hàng ở một giờ nào đó, giấu phần bán sau giờ đó rồi xem mô-đun A phục hồi sát đến đâu. |
| Phục hồi có giúp dự báo tốt hơn không? | So với ba cách cơ sở: trung bình 7 ngày gần nhất, cùng ngày tuần trước, và LightGBM học thẳng trên lượng bán. Đo bằng MAE, WAPE và bias. |
| Dự báo có dẫn đến lượng nhập hợp lý hơn không? | Chạy lại quyết định trên lịch sử (*backtest*) với cùng quy tắc và cùng chi phí cho mọi phương pháp. Thử mức phân vị từ 0,3 đến 0,9. |
| Kết quả có ổn định không? | Tách theo nhóm sản phẩm và mức độ hết hàng, ghi rõ nhóm nào tốt lên, nhóm nào kém đi. |

## Quy tắc thời gian

Tại mỗi lần giả lập chốt nhập, chỉ được dùng dữ liệu đã biết tới thời điểm đó. Ví dụ, thời tiết thực đo của ngày mai là thông tin tương lai và không được dùng.

## Ba loại bằng chứng

Ba loại bằng chứng dưới đây khác nhau và không thay thế cho nhau:

1. **Sai số dự báo:** mô hình đoán sát đến đâu.
2. **Chi phí mô phỏng:** quyết định nhập tốn bao nhiêu khi chạy lại trên lịch sử.
3. **Kết quả vận hành:** hiệu quả đo ở cửa hàng thật. Loại này chỉ có sau thí điểm.
