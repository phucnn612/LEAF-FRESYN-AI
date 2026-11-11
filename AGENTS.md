# AGENTS.md

Hướng dẫn giảm các lỗi lập trình thường gặp của mô hình ngôn ngữ. Kết hợp với hướng dẫn riêng của dự án khi cần.

**Đánh đổi:** Ưu tiên thận trọng hơn tốc độ. Với việc đơn giản, hãy tự cân nhắc.

## 1. Suy nghĩ trước khi viết mã

**Nêu rõ giả định, điều chưa hiểu và các đánh đổi.**

Trước khi triển khai:

- Nói rõ các giả định. Nếu chưa chắc, hãy hỏi.
- Nếu có nhiều cách hiểu, hãy trình bày các cách đó trước khi chọn.
- Nếu có cách đơn giản hơn, hãy nói rõ. Phản biện khi có lý do.
- Nếu có điểm chưa rõ, hãy dừng, nêu cụ thể điểm đó và hỏi.

## 2. Ưu tiên sự đơn giản

**Viết lượng mã tối thiểu đủ giải quyết vấn đề. Tránh làm trước theo phỏng đoán.**

- Chỉ làm các tính năng được yêu cầu.
- Tránh tạo lớp trừu tượng cho mã chỉ dùng một lần.
- Chỉ thêm tính linh hoạt hoặc tùy chọn cấu hình khi được yêu cầu.
- Bỏ qua xử lý lỗi cho các tình huống không thể xảy ra.
- Nếu đã viết 200 dòng mà 50 dòng là đủ, hãy viết lại.

Tự hỏi liệu một kỹ sư giàu kinh nghiệm có thấy cách làm quá phức tạp không. Nếu có, hãy đơn giản hóa.

## 3. Giới hạn phạm vi thay đổi

**Chỉ sửa phần cần thiết và dọn những gì thay đổi của bạn khiến dư thừa.**

Khi sửa mã hiện có:

- Tránh chỉnh mã, chú thích hoặc định dạng ở phần lân cận.
- Giữ nguyên những phần đang hoạt động và nằm ngoài yêu cầu.
- Theo phong cách hiện có, kể cả khi bạn thường viết khác.
- Nếu thấy mã không dùng đến nằm ngoài phạm vi, hãy báo lại và giữ nguyên.

Khi thay đổi của bạn làm một phần không còn được dùng:

- Xóa các import, biến hoặc hàm trở nên dư thừa do thay đổi của bạn.
- Giữ mã dư thừa đã có từ trước, trừ khi được yêu cầu xóa.

Mỗi dòng thay đổi phải liên quan trực tiếp đến yêu cầu của người dùng.

## 4. Làm việc theo mục tiêu kiểm chứng được

**Đặt tiêu chí hoàn thành và kiểm tra đến khi đạt.**

- “Thêm kiểm tra dữ liệu” → “Viết kiểm thử cho đầu vào sai và sửa đến khi đạt”.
- “Sửa lỗi” → “Viết kiểm thử tái hiện lỗi và sửa đến khi đạt”.
- “Tái cấu trúc X” → “Đảm bảo kiểm thử đạt trước và sau khi sửa”.

Với việc có nhiều bước, nêu kế hoạch ngắn:

```
1. [Bước] → kiểm chứng bằng [phép kiểm tra]
2. [Bước] → kiểm chứng bằng [phép kiểm tra]
3. [Bước] → kiểm chứng bằng [phép kiểm tra]
```

Tiêu chí cụ thể giúp bạn tự kiểm tra và tiếp tục. Tiêu chí mơ hồ như “làm cho chạy được” khiến bạn phải hỏi lại nhiều lần.

Hướng dẫn này có hiệu quả khi diff ít thay đổi thừa, ít phải viết lại do làm quá phức tạp và các câu hỏi được đặt trước khi triển khai.

## Graphify

Khi bắt đầu phiên, kiểm tra `graphify-out/graph.json`. Nếu có, dùng
`graphify query` để định hướng khi tìm hiểu kiến trúc, luồng dữ liệu,
hoặc quan hệ giữa các tệp. Đối chiếu với mã và tài liệu trước khi sửa.

Nếu chưa có đồ thị, tiếp tục làm việc trực tiếp với repo. Chạy
`/graphify` để tạo đồ thị cục bộ khi cần, hoặc `/graphify --update`
để cập nhật sau khi mã hoặc tài liệu thay đổi đáng kể.
