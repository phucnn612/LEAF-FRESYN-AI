# Bảo mật

> Nhóm đã duyệt bản trình diễn cục bộ bằng dữ liệu mẫu, chưa có đăng nhập. Cổng PostgreSQL trong Compose chỉ mở ở `127.0.0.1`. `.gitignore` loại trừ `.env`, dữ liệu và mô hình.

## 1. Hệ thống cần bảo vệ gì

| Tài sản | Vì sao nhạy cảm | Mức độ |
|---|---|---|
| Lịch sử bán hàng của cửa hàng | Là thông tin kinh doanh: bán gì, bao nhiêu, khi nào. | Cao khi là dữ liệu cửa hàng thật. Không nhạy cảm khi là tệp trích từ FreshRetailNet-50K (dữ liệu công khai). |
| Chi phí dư, thiếu do chủ cửa hàng nhập | Lộ ra biên lợi nhuận. | Cao khi là số thật. |
| Secret của hệ thống | Mật khẩu cơ sở dữ liệu, khóa ký. | Cao. |
| Dữ liệu cá nhân người mua | **Không có.** Theo hồ sơ của nhóm, thiết kế không thu thập dữ liệu cá nhân người mua. Tệp CSV chỉ nên chứa lượng bán theo mặt hàng. | Xem mục 3 về kiểm tra cột lạ. |

## 2. Có cần đăng nhập trong MVP không

Đăng nhập trả lời một câu hỏi: ai được xem và ghi dữ liệu. Nhu cầu này phụ thuộc cách ứng dụng được chạy:

| Cách chạy | Ai truy cập được | Cần đăng nhập không |
|---|---|---|
| Ở máy cá nhân bằng Docker Compose, để phát triển và trình diễn | Chỉ người ngồi trước máy | Không |
| Trên mạng công khai, chỉ với dữ liệu công khai (tệp trích từ FreshRetailNet-50K) | Bất kỳ ai có đường dẫn | Không bắt buộc để bảo vệ dữ liệu. Nhưng người lạ có thể tải tệp lên và ghi đè bản trình diễn. |
| Trên mạng công khai với **dữ liệu cửa hàng thật** | Bất kỳ ai có đường dẫn | **Bắt buộc**, trước khi tải tệp thật đầu tiên lên. |

**[Đã chốt cho MVP]** Bản trình diễn chạy bằng Docker Compose tại máy với dữ liệu mẫu và chưa có đăng nhập. [QĐ-05](Quyet-dinh-ky-thuat.md).

- Phạm vi MVP là một điểm bán. Không có khái niệm nhiều người dùng hay nhiều vai trò để phân quyền.
- Bản trình diễn dùng dữ liệu công khai, vì chưa có dữ liệu cửa hàng Việt Nam.
- Làm đăng nhập đúng cách (lưu mật khẩu, phiên, đặt lại mật khẩu) tốn thời gian của tuần 3, tuần đã dồn nhiều việc nhất.

Điều kiện đi kèm: **không tải dữ liệu cửa hàng thật lên một bản chạy công khai chưa có kiểm soát truy cập.** Quy tắc này phải được nhắc lại trong hướng dẫn chạy dự án.

Khi tới giai đoạn [Thí điểm](../06-Lo-trinh/Thi-diem.md) với cửa hàng thật, kiểm soát truy cập là bắt buộc. Lúc đó nhóm chọn cơ chế (tài khoản và mật khẩu với JWT như danh sách dự kiến, hoặc cách khác) và ghi thành một quyết định kỹ thuật. Thiết kế hiện tại không cản việc thêm sau: các bảng đã có khóa cửa hàng (xem [Lưu trữ dữ liệu](Luu-tru-du-lieu.md)), và mọi endpoint đi qua một lớp router nên có một chỗ để chèn kiểm tra.

**Không mở rộng thành hệ thống nhiều tổ chức.** Quản lý nhiều điểm bán là hướng mở rộng sau thí điểm theo [Tổng quan dự án](../01-Tong-quan/Tong-quan-du-an.md), không thuộc MVP. Không thiết kế trước phân quyền theo tổ chức, cách ly dữ liệu giữa khách hàng hay vai trò quản trị.

## 3. Kiểm tra tệp CSV

Tệp tải lên là đầu vào duy nhất từ bên ngoài, nên là nơi cần cẩn thận nhất. Các kiểm tra dưới đây là **[Đề xuất]** về mặt an toàn. Quy tắc về nội dung (cột nào bắt buộc, kiểu gì) thuộc [Kiểm tra chất lượng dữ liệu](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md).

| Kiểm tra | Vì sao |
|---|---|
| Giới hạn kích thước tệp, từ chối trước khi đọc hết vào bộ nhớ | BE-06 chốt tối đa 20 MiB/tệp ngày 12/11/2026; đọc nhiều nhất giới hạn cộng một byte để phát hiện vượt. |
| Giới hạn số dòng và số cột | BE-06 chốt 100.000 dòng dữ liệu không tính header, tối đa 53 cột theo CSV 0.1. |
| Chỉ nhận tệp văn bản CSV với mã hóa ký tự đã định, từ chối tệp nhị phân hoặc tệp nén | Tránh xử lý thứ không phải dữ liệu bảng. |
| Đọc bằng thư viện đọc CSV với kiểu cột khai báo trước. Không thực thi nội dung tệp. | Dữ liệu chỉ là dữ liệu. |
| Không dùng tên tệp người dùng gửi làm đường dẫn lưu. Tự sinh tên, giữ tên gốc như một trường văn bản. | Tên tệp có thể chứa ký tự đường dẫn để ghi ra ngoài thư mục cho phép. |
| Chỉ nhận các cột có trong CSV 0.1; cột lạ khiến validator từ chối toàn bộ tệp, không âm thầm bỏ cột. | Giữ đúng hợp đồng CSV đã duyệt và tránh lưu dữ liệu không liên quan, gồm cả thông tin cá nhân người mua. |
| Thông báo lỗi chỉ nói về nội dung tệp | Không lộ đường dẫn máy chủ hay chi tiết nội bộ. |
| Chỉ cho một lượt xử lý chạy tại một thời điểm | Tránh việc gửi tệp liên tục làm nghẽn máy chủ. |

BE-07 còn giới hạn toàn bộ body multipart ở 20 MiB + 64 KiB trước khi parse,
chỉ nhận một trường file, không tin `Content-Length` hay MIME tệp. Ngân sách
import mặc định 120 giây; lỗi trước commit rollback, không trả timeout rồi bỏ
thread tiếp tục ghi. Các bước CPU chỉ kiểm tra tại mốc, không bị ngắt tức thì.
Các lần đọc/validate của yêu cầu cạnh tranh vẫn có thể chạy trước khi lấy khóa;
khóa DB không giới hạn tổng CPU/RAM cho các bước đó. Theo lựa chọn người phụ
trách ngày 12/11/2026, [Compose Backend](../../FRESYN-infra/docker-compose.backend.yml)
giới hạn container ở 2 CPU/2 GiB không swap, một worker. Nhiều request vẫn có
thể làm đầy giới hạn và khiến container bị dừng; chưa có hard timeout/cancel
riêng từng run ML. Cách dừng/restart và phạm vi kiểm chứng ở
[hướng dẫn hạ tầng](../../FRESYN-infra/README.md); venv không có giới hạn Docker.
BE-10 từ chối multipart chưa có dấu kết thúc hoàn chỉnh, kể cả khi đã đọc xong
một file trước đó; đóng cả file tạm dở dang, trả 400 trước khi ghi database.

Nếu sau này có chức năng **xuất** dữ liệu ra CSV để mở bằng Excel, cần xử lý các ô bắt đầu bằng `=`, `+`, `-`, `@` để tránh bị hiểu là công thức. MVP chưa có chức năng xuất.

## 4. Secret và cấu hình

**Secret** là giá trị phải giữ kín, ví dụ mật khẩu cơ sở dữ liệu.

Tình trạng các tệp bảo vệ (cập nhật BE-10 ngày 12/11/2026):

| Tệp | Hiện trạng | Ghi chú |
|---|---|---|
| `.gitignore` | Đã có: tệp `.env`, môi trường ảo, `build/`, `node_modules/`, nội dung của `FRESYN-ml/data/` và `FRESYN-ml/models/`. | Bổ sung mỗi khi có thư mục sinh tệp mới. Kho đã ở trên GitHub, nên tệp lỡ đưa lên là đã công khai. |
| `.env.example` | `FRESYN-backend/.env.example` có `DATABASE_URL` với mật khẩu chỉ dùng ở máy cá nhân. Tệp ở gốc kho còn rỗng. | Chỉ ghi tên biến và giá trị dùng ở máy cá nhân, không ghi secret thật. Danh sách biến ở [Kiểm thử và triển khai, mục 4](Kiem-thu-va-trien-khai.md#4-cấu-hình). |
| Cấu hình `.gitleaks.toml` | BE-10 bật rule mặc định, không allowlist | Gitleaks 8.30.1 không phát hiện secret trong 32 commit local và working tree theo rule đã chạy; `.env`/dữ liệu bị ignore không nằm trong bản xuất working tree. Chưa có kết quả CI BE-10. |

BE-10 thêm workflow security quét lịch sử Git và advisory cho 46 dependency
công khai khóa trong constraints; không phát hiện advisory tại lần kiểm tra.
Gói ML local không được tra PyPI. Các số này không thay cho kiểm soát secret
hoặc chứng minh không có lỗ hổng. Phạm vi, lệnh và giới hạn ở
[bàn giao BE-10](../../FRESYN-backend/BE-10-handoff.md).

Quy tắc:

- Secret chỉ nằm trong biến môi trường hoặc tệp `.env` không đưa lên git. Không viết vào mã, tệp cấu hình YAML, notebook hay tài liệu.
- Mỗi môi trường (máy cá nhân, bản triển khai) có secret riêng.
- Lỡ đưa secret lên git thì coi như đã lộ: đổi secret đó, không chỉ xóa khỏi lịch sử.
- Nhật ký của backend không ghi nội dung tệp tải lên và không ghi secret.

## 5. Các điểm khác

| Điểm | Đề xuất |
|---|---|
| Truy cập giữa các nguồn gốc (CORS) | Backend chỉ cho phép địa chỉ của frontend, không mở cho mọi nguồn. |
| Kết nối | Khi triển khai lên mạng, dùng HTTPS. Các nền tảng thuê ngoài thường cấp sẵn. |
| Cơ sở dữ liệu | Không mở cổng ra mạng công khai. Chỉ backend kết nối. |
| Truy vấn | Dùng tham số hóa của SQLAlchemy, không ghép chuỗi SQL từ dữ liệu người dùng. |
| Thư viện phụ thuộc | Khóa phiên bản. Việc này cũng phục vụ tính tái lập (xem [Pipeline học máy, mục 7](Pipeline-hoc-may.md#7-tính-tái-lập-và-từ-notebook-sang-pipeline)). |
| Giấy phép dữ liệu | Không phải vấn đề bảo mật nhưng là nghĩa vụ: ghi công Dingdong-Inc và giấy phép CC BY 4.0 ở mọi nơi dùng bộ dữ liệu. Xem [Bộ dữ liệu](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md). |

## 6. Bất thường phát hiện trong kho

Phần hướng dẫn Codex trong `CLAUDE.md` từng nhắc tới một dự án khác (`AROS-backend/.env`, "patient data", RLS, "tenant isolation"). Các chỗ đó đã được sửa cho đúng Fresyn ngày 11/11/2026. Tệp vẫn tham chiếu `.codex/config.toml`, là tệp không có trong kho.

## 7. Vấn đề còn bỏ ngỏ

- Cơ chế kiểm soát truy cập nếu chuyển sang dữ liệu thật hoặc triển khai công khai; MVP cục bộ với dữ liệu mẫu đã chốt chưa có đăng nhập theo QĐ-05.
- Ngưỡng tải và giới hạn tổng tài nguyên cho triển khai ngoài bản trình diễn cục bộ.
- Thời gian giữ tệp CSV gốc và dữ liệu đã nhập, và cách xóa khi chủ cửa hàng yêu cầu. Cần chốt trước thí điểm.
