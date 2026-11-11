# Vấn đề còn bỏ ngỏ

Các điểm sau chưa được quyết định và cần nhóm xác nhận.

## Về dự án và lộ trình

- **Ngày hạn dự thi.** Mới biết là sắp đến, chưa có ngày. Cần để rà lại [các mốc trình diễn](Lo-trinh-tong-the.md#4-khi-hạn-dự-thi-gần-ba-mốc-trình-diễn).
- Trưởng nhóm, vai trò của từng thành viên và người hướng dẫn. Cột "Người phụ trách" trong [bảng theo dõi](Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái) đang để trống.
- Phase backend và phase chung được gộp thế nào, ai là người ra yêu cầu chuyển phase (xem [đối chiếu với lộ trình backend](Lo-trinh-tong-the.md#6-đối-chiếu-với-lộ-trình-backend)).
- Nguồn theo dõi trạng thái phase và quyết định: đề xuất mỗi trạng thái chỉ ghi ở một nơi ([QĐ-12](../03-Ky-thuat/Quyet-dinh-ky-thuat.md)), chờ nhóm duyệt.
- Giá bán, ngân sách và đối tác.

## Về nghiệp vụ

- Định dạng tệp CSV cho cửa hàng Việt Nam và cách xử lý khi cửa hàng không ghi nhận hết hàng.
- Quy tắc xử lý hàng tồn từ hôm trước, thời gian giao hàng và quy cách đặt theo thùng.

## Về kỹ thuật

- Các endpoint API, cấu trúc cơ sở dữ liệu, đăng nhập và hạ tầng triển khai. Các lựa chọn đang chờ duyệt nằm ở [Quyết định kỹ thuật](../03-Ky-thuat/Quyet-dinh-ky-thuat.md).
- **Ai viết phần kiểm tra tệp CSV.** Đề xuất: nhóm dữ liệu và ML chốt quy tắc và viết một hàm dùng chung trong `fresyn_ml`, backend áp dụng và trả lỗi ([QĐ-11](../03-Ky-thuat/Quyet-dinh-ky-thuat.md)). Chờ nhóm duyệt.
- **Duyệt ERD.** Bản đề xuất 11 bảng nằm trên nhánh `docs/backend-roadmap`, chưa có trên `main` và chưa phải lược đồ được duyệt. Duyệt cùng kết quả Phase 1, theo bốn điểm:
  - **Mã mặt hàng qua nhiều lần tải:** mã có ổn định không, có bị dùng lại cho mặt hàng khác không, và khi đơn vị bán đổi thì chi phí đã đặt xử lý thế nào.
  - **Dữ liệu hết hàng bị thiếu:** ERD đề xuất ba trạng thái (hết hàng, còn hàng, không biết) và không xếp ngầm "không biết" vào nhóm không che khuất. [Mô-đun A, mục 7](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md#7-khi-không-đủ-dữ-liệu) đã được sửa theo cách của ERD (ba trạng thái); chờ nhóm duyệt.
  - **Bộ dữ liệu và lượt xử lý đang dùng:** chạy lại tạo lượt mới hay dùng lại lượt cũ, và khi một bộ có nhiều lượt thành công thì lượt nào được hiển thị. ERD đề xuất chạy lại tạo lượt mới, khác sơ đồ trạng thái trong [Backend và API](../03-Ky-thuat/Backend-va-API.md#vòng-đời-một-lượt-xử-lý).
  - **Tập bảng tối thiểu** đủ cho bản trình diễn đầu tiên.

## Sau đợt rà soát dữ liệu (11/11/2026)

Chi tiết ở [Rà soát hợp đồng dữ liệu](../02-Du-lieu/Ra-soat-hop-dong-du-lieu.md).

- Cờ hết hàng ngoài khung giờ bán 6 đến 21 có phải là giờ đóng cửa không (cần đo trên cả mẫu 50 chuỗi và nhiều cửa hàng).
- Sửa hàm kiểm tra CSV: hiệu năng, giới hạn số lỗi trả về, quy tắc cho `1_000`, `1e3`, `+2`.
- Người dùng Việt Nam có xuất được CSV theo hợp đồng 0.1 không: dấu `;`, số `2,5`, ngày `01/06/2024`.
- Mười quyết định Backend và ML (tên sản phẩm, nhận diện mã, đơn vị, tín hiệu hết hàng, múi giờ, làm tròn, bản chụp đầy đủ, retry, lưu phân vị, nơi kiểm tra CSV).
