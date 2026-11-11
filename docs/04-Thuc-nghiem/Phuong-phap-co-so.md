# Phương pháp cơ sở cho MVP

Nhóm duyệt ngày 11/11/2026 cách so sánh ba phương pháp trên cùng mã hàng, ngày đích, lưới phân vị và cặp chi phí. Đây là đặc tả cho thực nghiệm.

| Phương pháp | Dự báo cho ngày T |
|---|---|
| Trung bình 7 ngày | Lấy trung bình lượng bán quan sát từ T−7 đến T−1. Thiếu một ngày trong cửa sổ thì đánh dấu thiếu dự báo. |
| Cùng ngày tuần trước | Dùng lượng bán quan sát của ngày T−7. Nếu thiếu ngày đó, đánh dấu thiếu dự báo. |
| LightGBM học trực tiếp trên lượng bán | Dự báo các phân vị trên cùng lưới với mô hình dùng nhu cầu phục hồi. Giữ cùng mốc huấn luyện và các đặc trưng có thể biết tại mốc đó để đánh giá ảnh hưởng của bước phục hồi. |

## Từ dự báo điểm đến phân vị

Với hai phương pháp đầu, tính riêng cho từng mã hàng và từng phương pháp. Gọi `p(T)` là dự báo điểm lập khi kết thúc ngày T−1.

1. Lấy các ngày lịch sử `d < T` đã biết còn hàng trong suốt khung giờ bán và có dự báo điểm `p(d)` lập chỉ từ dữ liệu trước ngày d.
2. Với mỗi ngày đủ điều kiện, tính `e(d) = lượng_bán(d) − p(d)`. Loại ngày có giờ hết hàng hoặc chưa biết trạng thái khỏi tập sai số.
3. Với từng mức α của lưới chung, trả `max(0, p(T) + phân_vị_α(tập sai số))` và ghi số ngày sai số đã dùng. Ví dụ, dự báo điểm 20 túi và phân vị 75% của sai số là +3 túi thì phân vị 75% cho T là 23 túi.
4. Khi thiếu dự báo điểm hoặc thiếu số ngày sai số tối thiểu, ghi lý do và để trống phân vị. ML chọn ngưỡng tối thiểu và lưới bằng backtest theo thời gian trên phần lịch sử trước tập đánh giá cuối, rồi giữ cố định khi báo cáo kết quả.

Khi so sánh chi phí, dùng các cặp mã hàng–ngày mà mọi phương pháp đều có kết quả. Báo cả số cặp so sánh được và tổng số cặp trong kỳ đánh giá. Kiểm tra quy tắc thời gian bằng cách thay đổi dữ liệu từ T trở đi rồi xác nhận dự báo cho T và số ngày sai số dùng cho T vẫn giữ nguyên.
