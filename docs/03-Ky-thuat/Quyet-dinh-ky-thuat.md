# Quyết định kỹ thuật

Tài liệu này gom các lựa chọn kỹ thuật quan trọng vào một chỗ để nhóm duyệt. Mỗi quyết định ghi rõ bối cảnh, phương án được đề xuất, phương án bị loại và hệ quả.

> **Trạng thái:** mọi quyết định dưới đây đang ở trạng thái **Đề xuất** hoặc **Hoãn**. Chưa có quyết định nào được nhóm xác nhận, và chưa có quyết định nào được triển khai. Không coi chúng là đã chốt.

## Cách dùng

| Trạng thái | Nghĩa |
|---|---|
| **Đề xuất** | Tài liệu kỹ thuật đang viết theo phương án này. Chờ nhóm đồng ý hoặc đổi. |
| **Hoãn** | Chủ động chưa quyết, kèm điều kiện để quyết. |
| **Đã chốt** | Nhóm đã đồng ý. Ghi ngày và người xác nhận. |
| **Thay thế** | Đã bị một quyết định sau thay. Ghi mã quyết định mới. |

Khi nhóm duyệt, sửa cột trạng thái trong bảng tổng hợp và dòng "Trạng thái" của quyết định đó. Khi thêm quyết định mới, dùng mã kế tiếp và cùng khuôn. Không xóa quyết định cũ, kể cả khi bị thay.

## Bảng tổng hợp

| Mã | Quyết định | Trạng thái | Ảnh hưởng tới |
|---|---|---|---|
| [QĐ-01](#qđ-01-backend-gọi-fresyn_ml-như-một-thư-viện) | Backend gọi `fresyn_ml` như một thư viện, xử lý nền trong cùng tiến trình | Đề xuất | Backend, ML, hạ tầng |
| [QĐ-02](#qđ-02-postgresql-cho-dữ-liệu-vận-hành) | PostgreSQL cho dữ liệu vận hành | Đề xuất | Backend, hạ tầng |
| [QĐ-03](#qđ-03-lưu-dãy-phân-vị-tính-c-theo-yêu-cầu) | Lưu dãy phân vị, tính C theo yêu cầu ở backend | Đề xuất | Mọi phần |
| [QĐ-04](#qđ-04-mô-hình-b-học-từ-dữ-liệu-cửa-hàng-tải-lên) | Mô hình B học từ dữ liệu cửa hàng tải lên | Đề xuất | ML, backend |
| [QĐ-05](#qđ-05-mvp-chưa-có-đăng-nhập) | MVP chưa có đăng nhập | Đề xuất | Backend, frontend, bảo mật |
| [QĐ-06](#qđ-06-dùng-fetch-không-dùng-axios-xgboost-chỉ-để-so-sánh) | Dùng `fetch`, không dùng Axios. XGBoost chỉ để so sánh | Đề xuất | Frontend, ML |
| [QĐ-07](#qđ-07-mỗi-tệp-tải-lên-là-một-bản-chụp-đầy-đủ) | Mỗi tệp tải lên là một bản chụp đầy đủ, thay bộ cũ | Đề xuất | Backend, frontend |
| [QĐ-08](#qđ-08-phục-hồi-ngày-d-chỉ-dùng-dữ-liệu-trước-d) | Phục hồi ngày D chỉ dùng dữ liệu trước D | Đề xuất | ML |
| [QĐ-09](#qđ-09-chưa-chọn-nền-tảng-triển-khai) | Chưa chọn nền tảng triển khai | Hoãn | Hạ tầng |
| [QĐ-10](#qđ-10-ngày-mai-là-ngày-liền-sau-ngày-cuối-trong-dữ-liệu) | "Ngày mai" là ngày liền sau ngày cuối trong dữ liệu | Đề xuất | ML, backend, frontend |
| [QĐ-11](#qđ-11-quy-tắc-kiểm-tra-dữ-liệu-viết-một-lần-trong-fresyn_ml-backend-áp-dụng) | Quy tắc kiểm tra dữ liệu viết một lần trong `fresyn_ml`, backend áp dụng | Đề xuất | Dữ liệu, ML, backend |
| [QĐ-12](#qđ-12-mỗi-trạng-thái-chỉ-ghi-ở-một-nơi) | Mỗi trạng thái chỉ ghi ở một nơi | Đề xuất | Cả nhóm |

---

## QĐ-01. Backend gọi `fresyn_ml` như một thư viện

**Trạng thái:** Đề xuất.

**Bối cảnh:** backend cần chạy A, B (nặng, khi tải tệp) và C (nhẹ, mỗi yêu cầu). Hồ sơ của nhóm nêu tách xử lý dữ liệu, phục hồi, dự báo và quyết định, nhưng không nói chúng chạy ở đâu.

**Phương án đề xuất:** backend cài `fresyn_ml` như một gói Python và gọi hàm trực tiếp. A và B chạy nền trong cùng tiến trình với API, trạng thái ghi vào cơ sở dữ liệu.

**Phương án bị loại:** tiến trình worker riêng với hàng đợi (thêm Redis hoặc RabbitMQ), hoặc dịch vụ ML riêng qua HTTP. Cả hai thêm thành phần phải chạy và theo dõi mà MVP một cửa hàng chưa cần.

**Hệ quả:** lượt xử lý nặng dùng chung CPU với API. Backend khởi động lại thì lượt đang chạy mất, phải đánh dấu thất bại để người dùng chạy lại.

**Xem lại khi:** đo thấy một lượt xử lý kéo dài quá mức chấp nhận hoặc làm API không phản hồi.

**Chi tiết:** [Kiến trúc hệ thống, mục 3](Kien-truc-he-thong.md#3-backend-gọi-phần-học-máy-thế-nào).

## QĐ-02. PostgreSQL cho dữ liệu vận hành

**Trạng thái:** Đề xuất.

**Bối cảnh:** ứng dụng cần giữ dữ liệu đã nhập, kết quả xử lý và chi phí giữa các lần mở. Hồ sơ của nhóm ghi PostgreSQL là lựa chọn có điều kiện.

**Phương án đề xuất:** PostgreSQL, truy cập qua SQLAlchemy, thay đổi lược đồ qua Alembic. Bộ dữ liệu nghiên cứu **không** vào cơ sở dữ liệu này.

**Phương án bị loại:** SQLite. Đủ cho lượng dữ liệu của một cửa hàng và không cần chạy máy chủ, nhưng là một tệp trên đĩa, nên mất trên nền tảng không giữ đĩa. Dùng SQLite ở máy cá nhân và PostgreSQL khi triển khai thì có nguy cơ lỗi do khác biệt giữa hai hệ.

**Hệ quả:** mỗi thành viên làm backend cần chạy PostgreSQL (qua Docker Compose). Hai tuần đầu chưa cần.

**Xem lại khi:** nhóm quyết định bản trình diễn chỉ chạy ở máy cá nhân và muốn giảm việc cài đặt. Vì dùng SQLAlchemy, đổi sang SQLite ít tốn công nếu không dùng tính năng riêng của PostgreSQL.

**Chi tiết:** [Lưu trữ dữ liệu](Luu-tru-du-lieu.md), [Bộ công nghệ, mục 3.6](Bo-cong-nghe.md#36-postgresql-và-đăng-nhập-giải-quyết-nhu-cầu-gì-lúc-này).

## QĐ-03. Lưu dãy phân vị, tính C theo yêu cầu

**Trạng thái:** Đề xuất.

**Bối cảnh:** người dùng đổi chi phí nhiều lần trên màn hình gợi ý và so sánh kịch bản, và cần thấy kết quả ngay.

**Phương án đề xuất:** mô-đun B dự báo một lưới mức phân vị cố định và lưu vào cơ sở dữ liệu. Mỗi lần đổi chi phí, backend đọc dãy đã lưu và gọi mô-đun C. Backtest cũng lưu phân vị theo từng ngày để tính lại chi phí mô phỏng mà không chạy lại mô hình.

**Phương án bị loại:**
- Chạy mô hình ở đúng mức α mỗi lần đổi chi phí: chậm, và buộc phải giữ tệp mô hình luôn sẵn.
- Tính C ở frontend: nhanh nhất, nhưng công thức phải viết hai lần bằng hai ngôn ngữ, dễ lệch nhau.

**Hệ quả:** α nằm giữa hai mức của lưới phải nội suy. α ngoài lưới lấy mức biên kèm cảnh báo. Phải chọn lưới đủ dày.

**Chi tiết:** [Kiến trúc hệ thống, mục 4](Kien-truc-he-thong.md#4-luồng-xuyên-suốt), [Mô-đun C, mục 3](Mo-dun-C-Quyet-dinh-nhap-hang.md#3-công-thức-và-vì-sao-đúng).

## QĐ-04. Mô hình B học từ dữ liệu cửa hàng tải lên

**Trạng thái:** Đề xuất. **Đây là quyết định cần nhóm thảo luận nhất**, vì hồ sơ chưa đề cập và nó ảnh hưởng tới cả kiến trúc lẫn thông điệp của dự án.

**Bối cảnh:** nghiên cứu làm trên FreshRetailNet-50K, còn ứng dụng nhận tệp CSV của một cửa hàng. Chưa có tài liệu nào nói mô hình phục vụ cửa hàng đó được huấn luyện trên dữ liệu nào.

**Phương án đề xuất:** mỗi lần tải tệp, huấn luyện mô hình trên chính dữ liệu của cửa hàng, dùng danh sách đặc trưng và siêu tham số đã chọn trong nghiên cứu.

**Phương án bị loại:** dùng mô hình huấn luyện sẵn trên FreshRetailNet-50K. Lượng bán của bộ đó đã nhân với một hệ số không công bố nên thang đo không khớp với đơn vị của cửa hàng, và dữ liệu đến từ thị trường khác. Dùng được thì cần thêm bước chuẩn hóa từng chuỗi và một thực nghiệm chứng minh mô hình chuyển sang được, cả hai chưa có trong kế hoạch.

**Hệ quả:** ứng dụng phải huấn luyện, nên thời gian và bộ nhớ của lượt xử lý lớn hơn. Cửa hàng có ít dữ liệu hoặc mặt hàng mới cần cách dự phòng. Vai trò của nghiên cứu trên FreshRetailNet-50K là chọn và kiểm chứng **phương pháp**, không phải cung cấp mô hình.

**Xem lại khi:** đo thấy huấn luyện trong ứng dụng quá chậm, hoặc dữ liệu một cửa hàng quá ít để mô hình tốt hơn phương pháp cơ sở.

**Chi tiết:** [Pipeline học máy, mục 5](Pipeline-hoc-may.md#5-huấn-luyện-và-suy-luận).

## QĐ-05. MVP chưa có đăng nhập

**Trạng thái:** Đề xuất.

**Bối cảnh:** danh sách công nghệ có "JWT và băm mật khẩu" ở dạng dự kiến. MVP phục vụ một điểm bán.

**Phương án đề xuất:** không làm đăng nhập trong MVP. Điều kiện: không tải dữ liệu cửa hàng thật lên một bản chạy công khai.

**Phương án bị loại:** làm đăng nhập bằng tài khoản và JWT ngay. Tốn thời gian của tuần 3 mà chưa có người dùng thứ hai hay dữ liệu thật để bảo vệ.

**Hệ quả:** nếu bản trình diễn đặt trên mạng, bất kỳ ai có đường dẫn đều tải tệp và ghi đè được. Kiểm soát truy cập trở thành bắt buộc trước giai đoạn thí điểm.

**Chi tiết:** [Bảo mật, mục 2](Bao-mat.md#2-có-cần-đăng-nhập-trong-mvp-không).

## QĐ-06. Dùng `fetch`, không dùng Axios. XGBoost chỉ để so sánh

**Trạng thái:** Đề xuất.

**Bối cảnh:** danh sách công nghệ có Axios cạnh TanStack Query, và "LightGBM hoặc XGBoost".

**Phương án đề xuất:** frontend gọi API bằng `fetch` qua một hàm bọc nhỏ. Mô hình trong ứng dụng là LightGBM. XGBoost, nếu dùng, chỉ xuất hiện trong thực nghiệm so sánh.

**Lý do:** giảm số thư viện phải học và bảo trì. Phần giá trị chính của Axios (bộ chặn để gắn token) chưa có chỗ dùng khi chưa có đăng nhập. Hai thư viện cây tăng cường giải cùng một việc.

**Xem lại khi:** có đăng nhập, hoặc cần thanh tiến độ tải tệp.

**Chi tiết:** [Bộ công nghệ, mục 3.1 và 3.2](Bo-cong-nghe.md#3-trả-lời-các-câu-hỏi-đánh-giá).

## QĐ-07. Mỗi tệp tải lên là một bản chụp đầy đủ

**Trạng thái:** Đề xuất.

**Bối cảnh:** hồ sơ nói người dùng tải lịch sử bán từ POS hoặc Excel, không nói lần tải thứ hai xử lý thế nào.

**Phương án đề xuất:** mỗi tệp chứa toàn bộ lịch sử. Tệp mới xử lý thành công thì thành bộ dữ liệu đang dùng, thay bộ cũ. Chi phí đã đặt cho mặt hàng được giữ lại.

**Phương án bị loại:** nối thêm dữ liệu ngày mới vào lịch sử cũ. Sát với cách dùng hằng ngày hơn, nhưng phải xử lý ngày trùng, sửa dữ liệu cũ và khoảng trống giữa các lần tải.

**Hệ quả:** để có gợi ý cho ngày mai, người dùng phải xuất lại toàn bộ lịch sử từ POS mỗi ngày. Chấp nhận được cho trình diễn, **có thể không chấp nhận được cho dùng thật hằng ngày**. Cần hỏi trong khảo sát cửa hàng.

**Chi tiết:** [Lưu trữ dữ liệu, mục 4](Luu-tru-du-lieu.md#4-quy-tắc-ghi-dữ-liệu).

## QĐ-08. Phục hồi ngày D chỉ dùng dữ liệu trước D

**Trạng thái:** Đề xuất.

**Bối cảnh:** quy tắc thời gian của nhóm yêu cầu cả hồ sơ mua theo giờ và thống kê phục vụ phục hồi tôn trọng mốc chốt nhập, nhưng không nói cách thực hiện.

**Phương án đề xuất:** nhịp mua dùng để phục hồi ngày D chỉ tính từ các ngày trước D.

**Phương án bị loại:** tính lại nhịp mua cho từng mốc chốt, dùng mọi dữ liệu tới mốc đó. Dùng được nhiều dữ liệu hơn cho các ngày đầu, nhưng mỗi mốc backtest cần một bảng nhu cầu phục hồi riêng, dễ nhầm và dễ rò rỉ.

**Hệ quả:** một bảng nhu cầu phục hồi dùng được cho mọi mốc. Những ngày đầu của lịch sử có ít dữ liệu để học nhịp mua, phải dùng cách dự phòng.

**Chi tiết:** [Mô-đun A, mục 5](Mo-dun-A-Phuc-hoi-nhu-cau.md#5-quy-tắc-thời-gian).

## QĐ-09. Chưa chọn nền tảng triển khai

**Trạng thái:** Hoãn.

**Bối cảnh:** danh sách công nghệ nêu Vercel kết hợp Render hoặc Railway ở dạng dự kiến.

**Lý do hoãn:** chưa biết thời gian và bộ nhớ của một lượt xử lý. Gói miễn phí của Render có dịch vụ ngủ sau 15 phút, đĩa không bền và cơ sở dữ liệu hết hạn sau 30 ngày. Railway chưa được tra cứu.

**Trong lúc chờ:** phát triển và trình diễn bằng Docker Compose ở máy cá nhân.

**Điều kiện để quyết:** có số đo của một lượt xử lý thật, biết bản trình diễn có cần đường dẫn công khai không, và biết ngày thi.

**Chi tiết:** [Bộ công nghệ, mục 3.7](Bo-cong-nghe.md#37-phương-án-triển-khai-có-hợp-không), [Kiểm thử và triển khai, mục 3](Kiem-thu-va-trien-khai.md#3-các-thành-phần-khi-chạy).

## QĐ-10. "Ngày mai" là ngày liền sau ngày cuối trong dữ liệu

**Trạng thái:** Đề xuất.

**Bối cảnh:** sản phẩm trả lời "ngày mai nhập bao nhiêu", nhưng dữ liệu vào hệ thống qua tệp tải lên chứ không theo thời gian thực. Thời điểm chủ cửa hàng chốt đơn và thời gian giao hàng chưa được biết.

**Phương án đề xuất:** ngày được dự báo là ngày liền sau ngày cuối cùng có trong tệp. Giả định cửa hàng chốt đơn sau khi kết thúc ngày bán, và hàng về trước giờ mở cửa hôm sau.

**Hệ quả:** nếu tệp cũ (ngày cuối cách hôm nay vài ngày), gợi ý là cho một ngày đã qua. Giao diện phải hiển thị rõ ngày được dự báo. Nếu cửa hàng chốt đơn giữa ngày hoặc giao hàng mất hơn một ngày, giả định này sai và mô-đun B phải dự báo xa hơn.

**Xem lại khi:** có kết quả [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).

**Chi tiết:** [Kiến trúc hệ thống, mục 6](Kien-truc-he-thong.md#6-giả-định-ảnh-hưởng-tới-kiến-trúc), [Pipeline học máy, mục 4](Pipeline-hoc-may.md#4-quy-tắc-thời-gian).

## QĐ-11. Quy tắc kiểm tra dữ liệu viết một lần trong `fresyn_ml`, backend áp dụng

**Trạng thái:** Đề xuất. Do người phụ trách backend nêu khi rà kế hoạch ngày 11/11/2026.

**Bối cảnh:** [Kế hoạch MVP](../06-Lo-trinh/Ke-hoach-MVP.md) đặt "bộ kiểm tra tệp" ở Phase 1 do mảng Dữ liệu và ML phụ trách, còn [Backend và API](Backend-va-API.md) giao backend kiểm tra CSV khi tải lên. Hai tài liệu không nói ai viết phần nào, nên có nguy cơ hai bên cùng viết hoặc không bên nào viết.

**Phương án đề xuất:** nhóm dữ liệu và ML chốt quy tắc, backend áp dụng và trả lỗi cho tệp người dùng gửi. Việc kiểm tra chia ba lớp:

| Lớp | Kiểm tra gì | Ai chốt quy tắc | Mã nằm ở | Khi không đạt |
|---|---|---|---|---|
| 1. An toàn tệp | Kích thước, mã hóa ký tự, đúng là CSV, đọc được, giới hạn số dòng và cột. | Backend | `FRESYN-backend` | Từ chối tệp, mã `file_rejected`. |
| 2. Hợp đồng dữ liệu | Cột bắt buộc, kiểu, định dạng ngày, khóa trùng, giá trị âm, giờ ngoài 0 đến 23. | Dữ liệu và ML | `fresyn_ml.data`: một hàm nhận bảng đã đọc, trả danh sách lỗi theo dòng, cột và mã lỗi. | Backend gọi hàm này, trả `422` với mã `csv_invalid` và danh sách lỗi. |
| 3. Đủ dữ liệu cho mô hình | Lịch sử quá ngắn, thiếu tín hiệu hết hàng, ngày không phục hồi được. | ML | `fresyn_ml`, trong lượt xử lý. | Không từ chối tệp. Trả cảnh báo theo mặt hàng. |

Lớp 2 là phần dùng chung: script nghiên cứu và backend gọi cùng một hàm, nên một tệp được nghiên cứu chấp nhận thì ứng dụng cũng chấp nhận. Danh sách mã lỗi của lớp 2 do `fresyn_ml` định nghĩa; backend giữ nguyên mã và thêm câu thông báo cho người dùng.

**Phương án bị loại:**
- Backend tự viết lại quy tắc theo tài liệu: hai bản dễ lệch nhau, và mỗi lần đổi quy tắc phải sửa hai nơi.
- `fresyn_ml` nhận thẳng tệp tải lên: kéo việc xử lý tệp không tin cậy vào thư viện, trái với ranh giới "`fresyn_ml` không biết về HTTP".

**Hệ quả:** hàm kiểm tra lớp 2 là đầu ra của Phase 1 và backend phụ thuộc vào nó để làm phần nhập CSV. Bài kiểm thử quy tắc đặt ở `FRESYN-ml/tests/`; kiểm thử của backend chỉ lo lớp 1 và việc chuyển lỗi thành phản hồi.

**Còn phải thống nhất:** tên hàm, khuôn của một lỗi (dòng, cột, mã lỗi, giá trị sai), và danh sách mã lỗi ban đầu.

## QĐ-12. Mỗi trạng thái chỉ ghi ở một nơi

**Trạng thái:** Đề xuất. Do người phụ trách backend nêu khi rà kế hoạch ngày 11/11/2026.

**Bối cảnh:** dự án có hai lộ trình (lộ trình chung và lộ trình backend trên nhánh `docs/backend-roadmap`), mỗi bên có bảng trạng thái và bộ từ trạng thái riêng. Trạng thái của cùng một việc đã lệch nhau: lộ trình chung ghi nền backend đã rà soát và gộp, lộ trình backend ghi cùng việc đó là đang chờ rà soát. Các quyết định cũng được nhắc ở nhiều tài liệu.

**Phương án đề xuất:**

| Thông tin | Nơi duy nhất ghi trạng thái | Các nơi khác |
|---|---|---|
| Trạng thái phase chung (0 đến 15) | [Lộ trình tổng thể, mục 7](../06-Lo-trinh/Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái) | Dẫn liên kết, không chép lại. |
| Trạng thái phase backend chi tiết (01 đến 11) | Lộ trình backend | Bảng chung không chép trạng thái backend; dòng Phase 0 và Phase 7 dẫn liên kết sang. |
| Trạng thái quyết định kỹ thuật | Tài liệu này | Nhắc mã quyết định (QĐ-xx), không ghi "đã duyệt" hay "chờ duyệt". |
| Câu hỏi chưa đủ thông tin | [Vấn đề còn bỏ ngỏ](../06-Lo-trinh/Van-de-con-bo-ngo.md) | Dẫn liên kết. |

Một bộ từ trạng thái dùng chung cho mọi bảng:

| Dùng chung | Tương ứng trong lộ trình backend |
|---|---|
| Chưa bắt đầu | NOT STARTED |
| Đang làm | IN PROGRESS |
| Bị chặn | BLOCKED |
| Chờ rà soát | PENDING REVIEW |
| Xong | COMPLETED |

Quy tắc đóng phase: người phụ trách ghi bằng chứng và ngày vào đúng một bảng, một thành viên khác xác nhận. Phase chung có phase backend con chỉ được ghi "Xong" khi các phase con liên quan đã "Xong".

**Phương án bị loại:** gộp hai lộ trình thành một tệp. Lộ trình backend có bằng chứng kiểm tra và kế hoạch chi tiết mà các mảng khác không cần đọc; gộp lại làm bản đồ chung khó dùng.

**Hệ quả:** khi gộp nhánh `docs/backend-roadmap` cần làm các việc trong [danh sách đồng bộ](../06-Lo-trinh/Lo-trinh-tong-the.md#6-đối-chiếu-với-lộ-trình-backend). Các câu hỏi ở mục 5 của bản ERD, khi được chốt, chuyển thành quyết định trong tài liệu này.

---

## Các điểm chưa đủ thông tin để đề xuất

Những điểm sau không có trong bảng vì chưa có cơ sở để đề xuất phương án. Chúng cần thông tin từ nhóm hoặc từ khảo sát:

| Điểm | Thiếu gì | Ai có thể trả lời |
|---|---|---|
| Quy tắc tồn kho chuyển ngày | Hàng nào còn bán được sau mấy ngày | Khảo sát cửa hàng |
| Thời gian giao hàng | Theo mặt hàng, theo nhà cung cấp | Khảo sát cửa hàng |
| Quy cách đặt hàng | Thùng, bó, đơn vị tối thiểu | Khảo sát cửa hàng |
| Đặc tả tệp CSV | Cột nào bắt buộc, tên gì, định dạng gì | Người phụ trách dữ liệu, sau khi xem tệp xuất từ POS thật |
| Xử lý khi không có nhật ký hết hàng | Cửa hàng thật ghi nhận hết hàng thế nào | Khảo sát cửa hàng |
| Cách biến dự báo điểm của phương pháp cơ sở thành phân vị | Chưa được đặc tả trong kế hoạch đánh giá | Người phụ trách ML |
| Cách chủ cửa hàng ước tính chi phí dư và thiếu | Họ nghĩ về chi phí này thế nào | Khảo sát cửa hàng |
| Ý nghĩa giá trị 1 trong `hours_stock_status` | Trang bộ dữ liệu không nói rõ | Kiểm tra trên dữ liệu ở tuần 1 |
