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

## So sánh phân vị và chi phí trong MVP

Áp dụng [quy tắc phân vị của phương pháp cơ sở](Phuong-phap-co-so.md) cho hai dự báo điểm. ML chọn ngưỡng số ngày sai số và lưới phân vị trên các mốc lịch sử trước kỳ đánh giá cuối. Ghi lại cấu hình, số ngày hiệu chỉnh theo mã hàng và phương pháp, cùng tỷ lệ mã hàng–ngày có đủ kết quả để so sánh.

Dùng chung các cặp mã hàng–ngày giữa các phương pháp. Đo sai số dự báo và tỷ lệ nhu cầu quan sát nằm dưới từng phân vị trên ngày xác nhận còn hàng suốt giờ bán. Báo chi phí mô phỏng riêng cho nhóm này và cho nhóm có hết hàng với nhu cầu đã phục hồi. Đếm riêng ngày chưa biết trạng thái hoặc thiếu nhu cầu phục hồi. Với lượng bán `normalized`, báo chi phí theo kịch bản và mức thay đổi tương đối.

## Ba loại bằng chứng

Ba loại bằng chứng dưới đây khác nhau và không thay thế cho nhau:

1. **Sai số dự báo:** mô hình đoán sát đến đâu.
2. **Chi phí mô phỏng:** quyết định nhập tốn bao nhiêu khi chạy lại trên lịch sử.
3. **Kết quả vận hành:** hiệu quả đo ở cửa hàng thật. Loại này chỉ có sau thí điểm.
