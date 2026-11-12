# Tài liệu kỹ thuật Fresyn AI

Thư mục này mô tả cách hệ thống Fresyn AI được thiết kế: các thành phần, ranh giới giữa chúng, hợp đồng tích hợp và những phần chưa quyết định. Người đọc là lập trình viên sắp nhận việc ở frontend, backend, học máy hoặc hạ tầng.

Nếu bạn chưa biết Fresyn AI giải bài toán gì, hãy đọc [Tổng quan dự án](../01-Tong-quan/Tong-quan-du-an.md) trước (khoảng 5 phút).

> **Hiện trạng nền trên `main` (kiểm tra ngày 11/11/2026, commit `ef54c6b`):** backend đã có nền chạy được: một endpoint `/health`, cấu hình cơ sở dữ liệu và một bài kiểm thử. Trên nhánh làm việc này đã có script khảo sát, CSV mẫu và validator ML; frontend và endpoint nghiệp vụ vẫn chưa có mã. Vì vậy phần lớn thư mục này vẫn là **tài liệu thiết kế**, không phải mô tả hệ thống đang chạy.

## Cách đọc nhãn trạng thái

Các nhãn phân biệt thiết kế với tiến độ triển khai.

| Nhãn | Nghĩa |
|---|---|
| **[Đã triển khai]** | Có mã chạy được trong kho, kèm đường dẫn file làm bằng chứng. Hiện chỉ nền backend mang nhãn này, xem bảng tình trạng bên dưới. |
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
| [Giao diện người dùng](Giao-dien-nguoi-dung.md) | Năm màn hình cần dữ liệu gì, xử lý trạng thái tải, rỗng, lỗi ra sao? |
| [Backend và API](Backend-va-API.md) | Backend chia lớp thế nào, hợp đồng request/response, lỗi, cách gọi phần học máy? |
| [Lưu trữ dữ liệu](Luu-tru-du-lieu.md) | Loại dữ liệu nào lưu ở đâu, các bảng dự kiến, migration? |
| [ERD PostgreSQL](Thiet-ke-ERD-PostgreSQL.md) | Bản đề xuất 11 bảng nào cần nhóm duyệt trước migration? |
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

Kiểm tra bằng cách liệt kê file và kích thước file trong kho. "Rỗng" nghĩa là file dài 0 byte.

| Thành phần | Bằng chứng trong kho | Tình trạng |
|---|---|---|
| Frontend | `FRESYN-frontend/package.json` rỗng. `src/api/`, `src/components/`, `src/pages/` chỉ có `.gitkeep`. | Chưa triển khai |
| Backend | BE-06 đã merge PR #7 ở `0757c0f`. Nhánh BE-07 có router/service/schema cho upload/status/active, sản phẩm/demand/stockouts/costs, health DB và setup STORE_ID. [Bàn giao BE-07](../../FRESYN-backend/BE-07-handoff.md). | BE-07 hoàn thành local, chờ commit/push và review; gợi ý/kịch bản hoãn, worker/công bố thuộc BE-08 |
| Học máy | Các gói mô hình A/B/C chưa có mã; `fresyn_ml.data` đã có mapper và validator trên nhánh làm việc. `configs/*.yaml` còn rỗng; `pyproject.toml`, script audit, validator và test đã có trên nhánh làm việc. `notebooks/`, `models/` chưa có mô hình. | Đã có nền dữ liệu; chưa có mô hình |
| Dữ liệu nghiên cứu | `FRESYN-ml/data/raw/` chứa snapshot đã kiểm hash trên máy phát triển, bị Git bỏ qua; không có dữ liệu gốc trong commit. | Chưa tải về kho |
| Cơ sở dữ liệu | BE-05 có 11 models, migration `0001` và Compose test riêng; PR #6 đã gộp ở `b15b6fe`. [Bàn giao BE-05](../../FRESYN-backend/BE-05-handoff.md). | BE-05 hoàn thành theo lộ trình backend |
| Đóng gói | Dockerfile backend build từ gốc repo và cài ML cùng source; image `fresyn-backend:be07` được kiểm tra HTTP/CLI/DB local. Compose dev và test chỉ có DB; frontend Dockerfile còn rỗng. | Backend đóng gói đạt local; chưa có triển khai công khai |
| CI | `Backend pytest` có PostgreSQL, vòng migration, cài ML cùng repo, chạy cả Backend/ML với `-W error`; BE-07 bổ sung `pip check`. BE-06 đã merge/review theo xác nhận người phụ trách. | Thay đổi BE-07 chưa push; chưa có kết quả GitHub cho PR này |
| Cấu hình chung | `.gitignore`, backend `.env.example` và `.dockerignore` gốc đã có nội dung. `.env.example`, `.gitleaks.toml` gốc còn rỗng. | Một phần |
| Kiểm thử | BE-07 chạy local 161 Backend + 28 ML test đạt với PostgreSQL; gồm HTTP, import/rollback/đồng thời, timeout và đọc khi công bố đổi; `-W error`, `CI=true`. | API thuộc phạm vi BE-07 đạt local; chưa thay thế tích hợp ML pipeline hoặc check GitHub |

Khi một phần được viết xong, người viết sửa dòng tương ứng trong bảng này và đổi nhãn ở tài liệu liên quan.

## Cài đặt và chạy dự án

Hướng dẫn thao tác thuộc thư mục `05-Huong-dan`, không lặp lại ở đây:

- [Cài đặt môi trường](../05-Huong-dan/Cai-dat-moi-truong.md)
- [Chạy dự án](../05-Huong-dan/Chay-du-an.md)

Hai file này đã có nội dung cho backend và phần học máy, kèm ghi chú lệnh nào đã được chạy thử. Phần frontend chưa có vì chưa có mã.

## Tài liệu liên quan ngoài thư mục này

- Dữ liệu: [Bộ dữ liệu FreshRetailNet-50K](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md), [Từ điển dữ liệu](../02-Du-lieu/Tu-dien-du-lieu.md), [Đặc tả CSV đầu vào cho MVP](../02-Du-lieu/Dac-ta-CSV-dau-vao.md).
- Đánh giá mô hình: [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md).
- Kiểm chứng giả định POS và vận hành thực tế trong [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).
- Từ chuyên môn: [Thuật ngữ](../01-Tong-quan/Thuat-ngu.md).
