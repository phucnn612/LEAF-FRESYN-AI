# Tài liệu kỹ thuật Fresyn AI

Thư mục này mô tả cách hệ thống Fresyn AI được thiết kế: các thành phần, ranh giới giữa chúng, hợp đồng tích hợp và những phần chưa quyết định. Người đọc là lập trình viên sắp nhận việc ở frontend, backend, học máy hoặc hạ tầng.

Nếu bạn chưa biết Fresyn AI giải bài toán gì, hãy đọc [Tổng quan dự án](../01-Tong-quan/Tong-quan-du-an.md) trước (khoảng 5 phút).

> **Hiện trạng (kiểm tra ngày 11/11/2026, commit `b44ce15`):** kho mã chưa có dòng mã nào chạy được. Mọi file mã nguồn và cấu hình đều rỗng, chỉ `docs/` có nội dung. Vì vậy toàn bộ thư mục này là **tài liệu thiết kế**, không phải mô tả hệ thống đang chạy.

## Cách đọc nhãn trạng thái

Mỗi nội dung trong thư mục này mang một trong bốn nhãn:

| Nhãn | Nghĩa |
|---|---|
| **[Đã triển khai]** | Có mã chạy được trong kho, kèm đường dẫn file làm bằng chứng. Hiện chưa có mục nào mang nhãn này. |
| **[Kế hoạch]** | Nhóm đã ghi trong hồ sơ dự thi hoặc trong các tài liệu `docs/` trước đó. |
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
| [Pipeline học máy](Pipeline-hoc-may.md) | Dữ liệu đi qua A, B, C thế nào, quy tắc thời gian, đặc trưng, lưu mô hình, tính tái lập? |
| [Mô-đun A: Phục hồi nhu cầu](Mo-dun-A-Phuc-hoi-nhu-cau.md) | Ước lượng nhu cầu bị bỏ lỡ khi hết hàng bằng cách nào? |
| [Mô-đun B: Dự báo nhu cầu](Mo-dun-B-Du-bao-nhu-cau.md) | Dự báo phân vị là gì, huấn luyện và suy luận ra sao? |
| [Mô-đun C: Quyết định nhập hàng](Mo-dun-C-Quyet-dinh-nhap-hang.md) | Từ chi phí dư/thiếu ra lượng nhập thế nào, cần kiểm tra điều kiện gì? |
| [Bảo mật](Bao-mat.md) | Có cần đăng nhập không, kiểm tra tệp CSV, quản lý secret? |
| [Kiểm thử và triển khai](Kiem-thu-va-trien-khai.md) | Kiểm thử gì ở đâu, hệ thống chạy gồm những gì, cấu hình nào? |
| [Quyết định kỹ thuật](Quyet-dinh-ky-thuat.md) | Những lựa chọn nào đang chờ nhóm xác nhận? |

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
| Backend | `FRESYN-backend/app/main.py` và `pyproject.toml` rỗng. `routers/`, `schemas/`, `services/` chỉ có `__init__.py` rỗng. | Chưa triển khai |
| Học máy | Sáu gói con trong `FRESYN-ml/src/fresyn_ml/` chỉ có `__init__.py` rỗng. `configs/*.yaml` và `pyproject.toml` rỗng. `notebooks/`, `scripts/`, `models/` trống. | Chưa triển khai |
| Dữ liệu nghiên cứu | `FRESYN-ml/data/raw/` chỉ có `.gitkeep`. | Chưa tải về kho |
| Cơ sở dữ liệu | Không có model, migration hay file SQL nào. | Chưa triển khai |
| Đóng gói | Hai `Dockerfile` và `FRESYN-infra/docker-compose.yml` rỗng. | Chưa triển khai |
| CI | `.github/workflows/` chỉ có `.gitkeep`. | Chưa triển khai |
| Cấu hình chung | `.env.example`, `.gitignore`, `.gitleaks.toml`, `.dockerignore` rỗng. | Chưa triển khai |
| Kiểm thử | `FRESYN-backend/tests/` và `FRESYN-ml/tests/` trống. | Chưa có bài kiểm thử nào |

Khi một phần được viết xong, người viết sửa dòng tương ứng trong bảng này và đổi nhãn ở tài liệu liên quan.

## Cài đặt và chạy dự án

Hướng dẫn thao tác thuộc thư mục `05-Huong-dan`, không lặp lại ở đây:

- [Cài đặt môi trường](../05-Huong-dan/Cai-dat-moi-truong.md)
- [Chạy dự án](../05-Huong-dan/Chay-du-an.md)

Hai file này hiện còn rỗng, vì chưa có gì để cài hay chạy. Chưa có lệnh nào trong dự án được chạy thử thành công.

## Tài liệu liên quan ngoài thư mục này

- Dữ liệu: [Bộ dữ liệu FreshRetailNet-50K](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md), [Từ điển dữ liệu](../02-Du-lieu/Tu-dien-du-lieu.md), [Đặc tả CSV đầu vào](../02-Du-lieu/Dac-ta-CSV-dau-vao.md). Hai file sau còn rỗng.
- Đánh giá mô hình: [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md).
- Việc chưa chốt ở cấp dự án: [Vấn đề còn bỏ ngỏ](../06-Lo-trinh/Van-de-con-bo-ngo.md).
- Từ chuyên môn: [Thuật ngữ](../01-Tong-quan/Thuat-ngu.md).
