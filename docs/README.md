# Tài liệu dự án Fresyn AI

Đây là mục lục của thư mục `docs/`. Nếu bạn mới tham gia, hãy đọc [Tổng quan dự án](01-Tong-quan/Tong-quan-du-an.md) trước.

> Một số file vẫn là khung trống và sẽ được viết dần.

## 01. Tổng quan

Dự án là gì, giải quyết vấn đề gì và cho ai.

- [Tổng quan dự án](01-Tong-quan/Tong-quan-du-an.md): bài toán, ba mô-đun, phạm vi MVP và lộ trình.
- [Mô hình kinh doanh](01-Tong-quan/Mo-hinh-kinh-doanh.md): khách hàng, nguồn thu, kênh tiếp cận và chi phí.
- [Thuật ngữ](01-Tong-quan/Thuat-ngu.md): giải thích các từ chuyên môn dùng trong dự án.
- [Phân công vai trò](01-Tong-quan/Phan-cong-vai-tro.md): ai phụ trách và ai duyệt từng mảng. Cột tên đang chờ nhóm điền.

## 02. Dữ liệu

Dữ liệu đầu vào, ý nghĩa từng trường và cách kiểm tra.

- [Bộ dữ liệu FreshRetailNet-50K](02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md): nguồn, phiên bản, giấy phép và giới hạn.
- [Từ điển dữ liệu](02-Du-lieu/Tu-dien-du-lieu.md): tên, kiểu và ý nghĩa của từng trường.
- [Đặc tả CSV đầu vào](02-Du-lieu/Dac-ta-CSV-dau-vao.md): định dạng tệp mà cửa hàng tải lên.
- [Kiểm tra chất lượng dữ liệu](02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md): kết quả kiểm tra mẫu 50 chuỗi và các quy tắc phát hiện dữ liệu thiếu, sai hoặc trùng.
- [Rà soát hợp đồng dữ liệu](02-Du-lieu/Ra-soat-hop-dong-du-lieu.md): bằng chứng, mười quyết định Backend và ML, phản biện sau khi đối chiếu với mã.

## 03. Kỹ thuật

Hệ thống được thiết kế và xây dựng thế nào.

- [Mục lục kỹ thuật](03-Ky-thuat/README.md): phạm vi, lộ trình đọc theo vai trò và bảng tình trạng triển khai. Bắt đầu từ đây.
- [Kiến trúc hệ thống](03-Ky-thuat/Kien-truc-he-thong.md): các thành phần, ranh giới và luồng xuyên suốt từ CSV tới gợi ý nhập.
- [Bộ công nghệ](03-Ky-thuat/Bo-cong-nghe.md): đánh giá từng công nghệ, cái nào cần ngay và cái nào để sau.
- [Giao diện người dùng](03-Ky-thuat/Giao-dien-nguoi-dung.md): thiết kế bốn màn hình ưu tiên, hợp đồng tích hợp và màn hình kịch bản hoãn.
- [Backend và API](03-Ky-thuat/Backend-va-API.md): cấu trúc Backend, API đang có, vòng đời run và định dạng lỗi.
- [Lưu trữ dữ liệu](03-Ky-thuat/Luu-tru-du-lieu.md): dữ liệu được lưu trong MVP và các đề xuất lưu trữ về sau.
- [ERD PostgreSQL](03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md): 11 bảng đã triển khai ở BE-05; theo dõi thay đổi schema cùng migration.
- [Data Contract Backend–ML](03-Ky-thuat/Data-Contract-Backend-ML.md): bảng làm việc, trạng thái thiếu và tác động đến ERD.
- [Pipeline học máy](03-Ky-thuat/Pipeline-hoc-may.md): quy tắc thời gian, huấn luyện, lưu mô hình và tính tái lập.
- [Mô-đun A: Phục hồi nhu cầu](03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md): ước lượng nhu cầu bị bỏ lỡ khi hết hàng.
- [Mô-đun B: Dự báo nhu cầu](03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md): dự báo nhu cầu ngày mai theo nhiều mức phân vị.
- [Mô-đun C: Quyết định nhập hàng](03-Ky-thuat/Mo-dun-C-Quyet-dinh-nhap-hang.md): chọn lượng nhập theo chi phí dư và thiếu.
- [Bảo mật](03-Ky-thuat/Bao-mat.md): nhu cầu đăng nhập, kiểm tra tệp CSV và quản lý secret.
- [Kiểm thử và triển khai](03-Ky-thuat/Kiem-thu-va-trien-khai.md): kiểm thử từng phần, các thành phần khi chạy và cấu hình.
- [Quyết định kỹ thuật](03-Ky-thuat/Quyet-dinh-ky-thuat.md): các phương án nhóm đã chốt cho MVP và các lựa chọn còn chờ.

## 04. Thực nghiệm

Cách kiểm chứng và kết quả thu được.

- [Kế hoạch đánh giá](04-Thuc-nghiem/Ke-hoach-danh-gia.md): câu hỏi cần trả lời, chỉ số và cách chia dữ liệu.
- [Phương pháp cơ sở](04-Thuc-nghiem/Phuong-phap-co-so.md): các cách tính đơn giản dùng làm mốc so sánh.
- [Nhật ký thực nghiệm](04-Thuc-nghiem/Nhat-ky-thuc-nghiem.md): mỗi lần chạy đã thử gì và ra sao.
- [Diễn giải ML-11](04-Thuc-nghiem/Ket-qua/Dien-giai-ML11.md): kết luận dùng cho báo cáo, khoảng tin cậy và giới hạn kết quả lịch sử.
- [Kết quả](04-Thuc-nghiem/Ket-qua/): bảng số và đồ thị của từng lần chạy, gồm [ML-11, 164 chuỗi](04-Thuc-nghiem/Ket-qua/ml-11-164-chuoi.md) và [ML-12, phục hồi nhu cầu](04-Thuc-nghiem/Ket-qua/ml-12-phuc-hoi.md).

## 05. Hướng dẫn

Cách cài đặt, chạy và đóng góp vào dự án.

- [Cài đặt môi trường](05-Huong-dan/Cai-dat-moi-truong.md): cài backend và phần học máy, kèm lỗi thường gặp.
- [Chạy dự án](05-Huong-dan/Chay-du-an.md): lệnh chạy backend, kiểm thử và script khảo sát, kèm lệnh nào đã kiểm chứng.
- [Quy ước đóng góp](05-Huong-dan/Quy-uoc-dong-gop.md): quy tắc Git cho người và AI agent: chuẩn bị nhánh, commit, push, mở PR, rà soát và gộp.
- [Hướng dẫn sử dụng](05-Huong-dan/Huong-dan-su-dung.md): dành cho chủ cửa hàng dùng ứng dụng: chuẩn bị tệp, nhập dữ liệu, xem gợi ý và phân tích hết hàng.

## 06. Lộ trình

Kế hoạch từng giai đoạn và những việc chưa quyết.

- [Lộ trình tổng thể](06-Lo-trinh/Lo-trinh-tong-the.md): bản đồ 16 phase, phần làm song song, thứ tự cắt khi gần hạn, bảng theo dõi. Bắt đầu từ đây.
- [Kế hoạch MVP](06-Lo-trinh/Ke-hoach-MVP.md): Phase 0 đến 9, từng việc và tiêu chí xong, tới bản dự thi.
- [Lộ trình backend](06-Lo-trinh/Lo-trinh-backend.md): 11 phase chi tiết của backend, có cổng duyệt schema.
- [Lộ trình ML](06-Lo-trinh/Lo-trinh-ML.md): ML-01 đến ML-12, từng bước của khung đánh giá, mô-đun A, B, C và pipeline.
- [Lộ trình frontend](06-Lo-trinh/Lo-trinh-frontend.md): sáu bước triển khai Phase 8, kèm ngày công, model, mức nỗ lực và skill thiết kế.
- [Bàn giao BE-06](../FRESYN-backend/BE-06-handoff.md): CSV import, bằng chứng kiểm thử đồng thời/rollback, đo hiệu năng và điều kiện gộp PR.
- [Bàn giao BE-07](../FRESYN-backend/BE-07-handoff.md): API không cần gọi ML, STORE_ID, lệnh khởi tạo cửa hàng, deadline import và bằng chứng kiểm thử.
- [Bàn giao BE-08](../FRESYN-backend/BE-08-handoff.md): pipeline ML nền, công bố/retry/restart, recommendation, kiểm thử và PR description.
- [Bàn giao BE-09](../FRESYN-backend/BE-09-handoff.md): CORS, cấu hình origin, flow/error contract cho Frontend và điều kiện nghiệm thu còn lại.
- [Bàn giao BE-10](../FRESYN-backend/BE-10-handoff.md): kiểm thử/an toàn Backend, sửa multipart bị cắt, audit secret/dependency, benchmark và phần chờ Frontend.
- [Rà soát Backend–ML trước BE-11](03-Ky-thuat/Ra-soat-Backend-ML-truoc-BE11.md): sáu lỗi đã tái hiện/sửa, 474 tests, QĐ-04 đã chốt, số đo ML/Docker và điều kiện còn lại.
- [Rà soát độc lập Backend–ML](03-Ky-thuat/Ra-soat-doc-lap-Backend-ML.md): reviewer riêng, bằng chứng kiểm tra và phạm vi đóng trạng thái.
- [Ngưỡng hiệu năng MVP](03-Ky-thuat/Nghiem-thu-hieu-nang-MVP.md): phạm vi đo, số liệu bổ sung và trạng thái xác nhận ngưỡng.
- [Nghiệm thu máy thứ hai](05-Huong-dan/Nghiem-thu-may-thu-hai.md): một lệnh Docker/PG cô lập và mẫu biên bản cần điền.
- [Rà soát tổng thể sau BE-11](03-Ky-thuat/Ra-soat-tong-the-sau-BE11.md): kiểm tra hợp đồng đầu ra ML, đối chiếu business/tài liệu và giới hạn nghiệm thu.
- [Bàn giao BE-11](../FRESYN-backend/BE-11-handoff.md): smoke image/CI, demo API, cấu hình Frontend và checklist nghiệm thu UI.
- [Vận hành Backend Docker local](../FRESYN-infra/README.md): Compose một worker 2 CPU/2 GiB, build/migration/khởi tạo và dừng/restart; Frontend còn chờ.
- [Khảo sát cửa hàng](06-Lo-trinh/Khao-sat-cua-hang.md): các giả định về POS và vận hành cần xác minh ở Phase 10.
- [Thí điểm](06-Lo-trinh/Thi-diem.md): Phase 11, kế hoạch dùng thử ở cửa hàng thật.
- [Giai đoạn mở rộng](06-Lo-trinh/Giai-doan-mo-rong.md): Phase 10 đến 15, nền đã đặt sẵn và điều kiện bắt đầu.

## 07. Cuộc thi

Tài liệu nộp cho AI in Economics 2026.

- [Thuyết minh](07-Cuoc-thi/Thuyet-minh.md): bài thuyết minh dự thi. Tạm để trống.
- [Nội dung slide](07-Cuoc-thi/Noi-dung-slide.md): nội dung từng slide. Tạm để trống.
- [Kịch bản video](07-Cuoc-thi/Kich-ban-video.md): phân cảnh và lời. Tạm để trống.

## 08. MVP+ (đề xuất, chưa phê duyệt)

- [Mục lục MVP+](08-MVP-plus/README.md): hiện trạng, đích đến, các tài liệu thiết kế và quyết định cần duyệt.
- [Gap analysis](08-MVP-plus/Gap-analysis.md): bằng chứng repo, phần tái sử dụng, điểm lệch và rủi ro.
- [Yêu cầu chức năng và API](08-MVP-plus/Yeu-cau-chuc-nang.md): luồng nghiệp vụ, trạng thái, validation, capability và 15 tình huống nghiệm thu.
- [Kiến trúc dữ liệu](08-MVP-plus/Kien-truc-du-lieu.md): canonical facts, ERD đề xuất, chống trùng và migration an toàn.
- [Thiết kế AI](08-MVP-plus/Thiet-ke-AI.md): rule-based mapping, xác nhận của người dùng, điều kiện dùng LLM và nối với ML hiện tại.
- [Lộ trình P1–P7](08-MVP-plus/Lo-trinh-phat-trien.md): phụ thuộc, đầu ra, tiêu chí chuyển phase và rủi ro.
- [Design Review Phase 02](08-MVP-plus/Design-review-Phase-02.md) và [Resolution Tracking](08-MVP-plus/Resolution-tracking.md): 12 findings, phương án xử lý và điều kiện phê duyệt trước implementation.
- [Nhật ký quyết định MVP+](08-MVP-plus/Quyet-dinh-MVP-plus.md): phạm vi đã chốt ngày 17/11/2026 và các mặc định tạm chờ xác nhận ở P2.
- [Đặc tả fixture P1](08-MVP-plus/Fixture-P1.md): bộ file mô phỏng CSV/XLSX, ground truth và kịch bản kiểm chứng.

## 99. Ghi chú

- [Tài liệu tham khảo](99-Ghi-chu/Tai-lieu-tham-khao.md): bài báo, bộ dữ liệu và nguồn đã dẫn.
- [Biên bản họp](99-Ghi-chu/Bien-ban-hop/): mỗi buổi họp một file.

## Quy ước đặt tên

- Tên thư mục và file viết tiếng Việt không dấu, nối bằng gạch ngang, ví dụ `Tu-dien-du-lieu.md`.
- Thư mục cấp một có số thứ tự ở đầu để giữ đúng thứ tự đọc.
- Khi thêm file mới, hãy thêm một dòng vào mục lục này.
