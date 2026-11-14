# Tài liệu kỹ thuật Fresyn AI

Thư mục này mô tả cách hệ thống Fresyn AI được thiết kế: các thành phần, ranh giới giữa chúng, hợp đồng tích hợp và những phần chưa quyết định. Người đọc là lập trình viên sắp nhận việc ở frontend, backend, học máy hoặc hạ tầng.

Nếu bạn chưa biết Fresyn AI giải bài toán gì, hãy đọc [Tổng quan dự án](../01-Tong-quan/Tong-quan-du-an.md) trước (khoảng 5 phút).

> **Hiện trạng 13/11/2026:** `main` tại `ffe2a42` có API, PostgreSQL, pipeline ML và hạ tầng bàn giao Backend. Nhánh `feat/frontend` (PR #15) thêm ứng dụng React đã chạy với Backend thật và lệnh demo một bước. Xem [bàn giao BE-11](../../FRESYN-backend/BE-11-handoff.md) cho phía Backend và [bàn giao Frontend](../../FRESYN-frontend/FE-handoff.md) cho giao diện.

## Cách đọc nhãn trạng thái

Các nhãn phân biệt thiết kế với tiến độ triển khai.

| Nhãn | Nghĩa |
|---|---|
| **[Đã triển khai]** | Có mã chạy được trong kho, kèm đường dẫn file làm bằng chứng. Backend và ML đã có mã; xem bằng chứng cùng phạm vi ở bảng tình trạng bên dưới. |
| **[Đã chốt cho MVP]** | Nhóm đã duyệt thiết kế cho bản trình diễn một cửa hàng ngày 11/11/2026. Tiến độ lập trình theo dõi riêng. |
| **[Kế hoạch]** | Nhóm đã ghi trong hồ sơ dự thi hoặc trong các tài liệu trước đó. |
| **[Đề xuất]** | Được đưa ra lần đầu trong bộ tài liệu kỹ thuật này, kèm lý do. Chưa được nhóm xác nhận. |
| **[Chưa quyết định]** | Còn thiếu thông tin hoặc cần nhóm chọn. Không được lập trình như thể đã chốt. |

Các đề xuất quan trọng được gom lại ở [Quyết định kỹ thuật](Quyet-dinh-ky-thuat.md) để nhóm duyệt một lần.

## Mục lục

| Tài liệu | Trả lời câu hỏi |
|---|---|
| [Kiến trúc hệ thống](Kien-truc-he-thong.md) | Hệ thống gồm những phần nào, phần nào làm gì, một yêu cầu đi qua đâu, việc nào chạy lúc nào? |
| [Bộ công nghệ](Bo-cong-nghe.md) | Dùng công nghệ nào, vì sao, cái nào cần ngay và cái nào để sau? |
| [Giao diện người dùng](Giao-dien-nguoi-dung.md) | Các màn hình cần dữ liệu gì, xử lý trạng thái tải, rỗng, lỗi ra sao? |
| [Backend và API](Backend-va-API.md) | Backend chia lớp thế nào, hợp đồng request/response, lỗi, cách gọi phần học máy? |
| [Lưu trữ dữ liệu](Luu-tru-du-lieu.md) | Loại dữ liệu nào lưu ở đâu, các bảng dự kiến, migration? |
| [ERD PostgreSQL](Thiet-ke-ERD-PostgreSQL.md) | 11 bảng và các ràng buộc nào đã triển khai ở BE-05? |
| [Data Contract Backend–ML](Data-Contract-Backend-ML.md) | Cột và giá trị thiếu đi qua Backend/ML thế nào? |
| [Pipeline học máy](Pipeline-hoc-may.md) | Dữ liệu đi qua A, B, C thế nào, quy tắc thời gian, đặc trưng, lưu mô hình, tính tái lập? |
| [Mô-đun A: Phục hồi nhu cầu](Mo-dun-A-Phuc-hoi-nhu-cau.md) | Ước lượng nhu cầu bị bỏ lỡ khi hết hàng bằng cách nào? |
| [Mô-đun B: Dự báo nhu cầu](Mo-dun-B-Du-bao-nhu-cau.md) | Dự báo phân vị là gì, huấn luyện và suy luận ra sao? |
| [Mô-đun C: Quyết định nhập hàng](Mo-dun-C-Quyet-dinh-nhap-hang.md) | Từ chi phí dư/thiếu ra lượng nhập thế nào, cần kiểm tra điều kiện gì? |
| [Bảo mật](Bao-mat.md) | Có cần đăng nhập không, kiểm tra tệp CSV, quản lý secret? |
| [Kiểm thử và triển khai](Kiem-thu-va-trien-khai.md) | Kiểm thử gì ở đâu, hệ thống chạy gồm những gì, cấu hình nào? |
| [Quyết định kỹ thuật](Quyet-dinh-ky-thuat.md) | Nhóm đã chốt phương án nào cho MVP, còn nội dung nào đang đề xuất hoặc hoãn? |

## Lộ trình đọc theo vai trò

Mọi vai trò đều đọc [Kiến trúc hệ thống](Kien-truc-he-thong.md) trước, sau đó:

| Vai trò | Đọc tiếp theo thứ tự | Thư mục làm việc |
|---|---|---|
| **Frontend** | [Giao diện người dùng](Giao-dien-nguoi-dung.md) → [Backend và API](Backend-va-API.md) (mục hợp đồng) → [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md) (để hiểu con số hiển thị) | `FRESYN-frontend/` |
| **Backend** | [Backend và API](Backend-va-API.md) → [Lưu trữ dữ liệu](Luu-tru-du-lieu.md) → [Pipeline học máy](Pipeline-hoc-may.md) (mục giao diện gọi) → [Bảo mật](Bao-mat.md) | `FRESYN-backend/` |
| **AI/ML** | [Pipeline học máy](Pipeline-hoc-may.md) → [Mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md) → [Mô-đun B](Mo-dun-B-Du-bao-nhu-cau.md) → [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md) → [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md) | `FRESYN-ml/` |
| **Hạ tầng** | [Bộ công nghệ](Bo-cong-nghe.md) → [Kiểm thử và triển khai](Kiem-thu-va-trien-khai.md) → [Bảo mật](Bao-mat.md) → [Lưu trữ dữ liệu](Luu-tru-du-lieu.md) | `FRESYN-infra/`, `.github/` |

## Bảng tình trạng triển khai

| Thành phần | Bằng chứng trong kho | Phạm vi hiện tại |
|---|---|---|
| Frontend | `FRESYN-frontend/` (Vite, React), [bàn giao Frontend](../../FRESYN-frontend/FE-handoff.md). | Nhập CSV, sản phẩm, gợi ý nhập, phân tích hết hàng; chạy với Backend thật. Màn hình kịch bản hoãn. |
| Backend | `app/routers/`, `app/services/`; [hợp đồng API](Backend-va-API.md). | Health, upload CSV, chạy nền, trạng thái, retry, công bố snapshot, đọc kết quả, lưu chi phí và gợi ý nhập. |
| Học máy | `FRESYN-ml/src/fresyn_ml/`, `configs/`, `tests/`, `reports/`. | A/B/C, LightGBM phân vị, dự phòng và backtest. Kết quả thực nghiệm có phạm vi riêng. |
| Dữ liệu và lưu trữ | CSV mẫu trong `FRESYN-ml/tests/fixtures/`, 11 models và migration `0001`. | PostgreSQL lưu dữ liệu vận hành và kết quả ML. Bộ nghiên cứu gốc tải riêng. |
| Docker | [Compose và hướng dẫn vận hành](../../FRESYN-infra/README.md). | Chạy Backend và PostgreSQL cục bộ. |
| CI | `backend-tests.yml`, `ml-tests.yml`, `security-checks.yml`. | Có cấu hình kiểm thử, migration, smoke image và kiểm tra bảo mật. |
| Nghiệm thu | [Rà soát sau BE-11](Ra-soat-tong-the-sau-BE11.md). | Có bằng chứng local cho API/ML/PostgreSQL. Còn chờ UI E2E và demo toàn hệ thống. |

## Cài đặt và chạy dự án

Hướng dẫn thao tác thuộc thư mục `05-Huong-dan`, không lặp lại ở đây:

- [Cài đặt môi trường](../05-Huong-dan/Cai-dat-moi-truong.md)
- [Chạy dự án](../05-Huong-dan/Chay-du-an.md)

Hai file này đã có nội dung cho backend và phần học máy, kèm ghi chú lệnh nào đã được chạy thử. Cách chạy frontend ở [FRESYN-frontend/README.md](../../FRESYN-frontend/README.md) và [bàn giao Frontend](../../FRESYN-frontend/FE-handoff.md).

## Tài liệu liên quan ngoài thư mục này

- Dữ liệu: [Bộ dữ liệu FreshRetailNet-50K](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md), [Từ điển dữ liệu](../02-Du-lieu/Tu-dien-du-lieu.md), [Đặc tả CSV đầu vào cho MVP](../02-Du-lieu/Dac-ta-CSV-dau-vao.md).
- Đánh giá mô hình: [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md).
- Kiểm chứng giả định POS và vận hành thực tế trong [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).
- Từ chuyên môn: [Thuật ngữ](../01-Tong-quan/Thuat-ngu.md).
