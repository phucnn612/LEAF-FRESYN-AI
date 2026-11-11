# Khảo sát cửa hàng

**Vị trí trong lộ trình:** Phase 10, giai đoạn IV. Xem [Lộ trình tổng thể](Lo-trinh-tong-the.md) và [Giai đoạn mở rộng](Giai-doan-mo-rong.md#phase-10-khảo-sát-cửa-hàng).

**Thời gian:** dự kiến 1–3 tháng.

**Việc đầu tiên khi khảo sát:** xin một tệp xuất thật từ POS hoặc Excel của cửa hàng (đã được phép dùng). Hợp đồng CSV 0.1 chưa từng được thử với tệp như vậy, và Excel cài định dạng Việt Nam thường xuất dấu `;`, số `2,5` và ngày `01/06/2024`, những dạng mà hàm kiểm tra hiện từ chối. Xem [Rà soát hợp đồng dữ liệu](../02-Du-lieu/Ra-soat-hop-dong-du-lieu.md#5-phản-biện-và-đề-xuất-sửa).

Phỏng vấn cửa hàng ở TP.HCM để biết:

- Cửa hàng chốt đơn lúc nào, hàng thực tế đến lúc nào, và mặt hàng nào phải đặt theo bó hoặc theo thùng? Xin một ví dụ có lượng tồn còn bán được hôm sau và quy cách nhà cung cấp chấp nhận.
- POS có xuất được toàn bộ lịch sử không? Đối chiếu tên cột, dấu phân cách, số thập phân và ngày trong tệp mẫu với CSV 0.1. Ghi lại cả trường hợp phải chuyển đổi thủ công.
- Họ ghi nhận hết hàng ra sao, có ghi theo giờ không, và giờ mở và đóng cửa.
- POS ghi đơn vị ở đâu? Mã hàng có bị dùng lại hoặc đổi từ kg sang bó không? Đối chiếu hai lần xuất nếu cửa hàng cung cấp được.
- Với một mặt hàng cụ thể, cửa hàng ước tính được giá vốn, giá bán và giá thu hồi khi bán giảm giá không? Ghi cách họ ước tính một đơn vị dư hoặc thiếu để đối chiếu với giả định chi phí trong demo.

Bảng các câu hỏi cần trả lời và phần của hệ thống mà mỗi câu trả lời ảnh hưởng tới nằm ở [Giai đoạn mở rộng, Phase 10](Giai-doan-mo-rong.md#phase-10-khảo-sát-cửa-hàng).
