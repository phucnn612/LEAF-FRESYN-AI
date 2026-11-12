# Bàn giao BE-05 — PostgreSQL schema

Trạng thái ngày 12/11/2026: **BE-05 hoàn thành**, PR #6 đã gộp vào main ở
`b15b6fe`. Git history đã được đối chiếu; người phụ trách xác nhận cả hai check
CI xanh và PR được thành viên khác duyệt. CI/review được ghi theo xác nhận này,
không phải kết quả truy vấn GitHub API độc lập.

## Phạm vi đã triển khai

- [11 SQLAlchemy models](app/models/entities.py) theo [ERD BE-04](../docs/03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md): PK, FK ghép, CHECK, unique, partial index và kiểu số PostgreSQL.
- [Migration 0001](alembic/versions/0001_create_initial_business_schema.py), tạo/gỡ FK vòng dataset–run bằng lệnh riêng. Alembic đã nạp models vào metadata.
- [Compose test](../FRESYN-infra/docker-compose.test.yml) dùng container/database/user riêng, cổng local `55433`, dữ liệu tmpfs.
- [Fixtures PostgreSQL](tests/conftest.py), [kiểm thử database](tests/test_database.py) và [kiểm thử DDL](tests/test_models.py).
- [Workflow Backend pytest](../.github/workflows/backend-tests.yml) thêm PostgreSQL service, vòng migration và pytest đầy đủ; giữ nguyên tên check.

## Bằng chứng local

Môi trường: Python 3.14.7, PostgreSQL 17.11, SQLAlchemy 2.1.8, Alembic 1.20.1.

| Kiểm tra | Kết quả |
|---|---|
| Upgrade → downgrade → upgrade trên database test | Đạt; schema cuối ở revision `0001`. |
| Alembic check | Không có upgrade operation mới. |
| Kiểm thử backend với URL PostgreSQL test | 49 passed: 47 ca DB, 1 health, 1 DDL. |
| Chuỗi lệnh CI với `CI=true` tại local | Migration và 49 test đạt; thiếu URL test bị từ chối thay vì skip. YAML workflow đã kiểm tra cú pháp. |
| Kiểm tra dữ liệu sau rollback test | 11 bảng nghiệp vụ không còn hàng dữ liệu test. |
| Cảnh báo còn lại | Starlette/TestClient liên quan httpx; các test vẫn đạt. |

Lệnh tái lập và lưu ý downgrade xóa dữ liệu nằm trong [README](README.md).
Kết quả local không thay thế kết quả CI trên GitHub runner.

## Ranh giới cần người duyệt biết

- Kiểm thử DB xác nhận khóa, constraints, nullable, số thập phân, JSON và chỉ mục dataset active; không chứng minh service công bố kết quả hay xử lý hai yêu cầu đồng thời.
- Một FK cùng dataset không bảo đảm run đã `succeeded`. Kiểm tra trạng thái, đủ lưới phân vị, `recovered_qty >= sale_qty` giữa bảng và xung đột đơn vị giữa bản chụp vẫn thuộc service theo ERD.
- Chưa có import CSV, CRUD API, pipeline ML hoặc seed dữ liệu cửa hàng. Múi giờ trong fixture chỉ là giá trị test, chưa xác lập cấu hình cửa hàng thật.
- Downgrade về base xóa 11 bảng nghiệp vụ và dữ liệu; chỉ thử chuỗi hạ/nâng schema trên database test có thể tạo lại.
- Không đặt URL test thì pytest local skip các ca PostgreSQL. CI bắt buộc URL riêng, thiếu biến thì báo lỗi.

## Điều kiện đóng phase

- [x] Có models và migration theo đặc tả BE-04 trên main.
- [x] Migration và kiểm thử constraints đã chạy đạt trên PostgreSQL local.
- [x] Đã cấu hình PostgreSQL integration tests và vòng migration trong CI.
- [x] `Backend pytest` và `ML pytest` của PR chạy đạt trên GitHub, theo xác nhận người phụ trách ngày 12/11/2026.
- [x] PR được thành viên khác duyệt; người phụ trách cho phép đóng BE-05 và bắt đầu BE-06.
- [x] PR #6 được gộp vào main ở `b15b6fe`; lộ trình backend được cập nhật.

## Nội dung PR gợi ý

Tiêu đề: `feat(backend): implement BE-05 PostgreSQL schema`

### Thay đổi gì

Triển khai 11 SQLAlchemy models và migration đầu tiên theo BE-04. Thêm PostgreSQL
test riêng, 47 ca integration test và CI kiểm tra migration/database.

### Vì sao

Tạo nền lưu trữ đã kiểm chứng trước khi làm BE-06 CSV import và các service/API.

### Đã kiểm tra thế nào

- Local: 49 backend test đạt khi bật PostgreSQL test.
- Upgrade → downgrade → upgrade và Alembic check đạt trên PostgreSQL 17.11.
- Còn cảnh báo Starlette/TestClient; kết quả GitHub Actions chờ PR chạy.

### Ảnh hưởng tới mảng khác

Tạo schema PostgreSQL theo ERD; Backend và ML cần rà soát ánh xạ dữ liệu.
Các quyết định hợp đồng BE-04 được giữ làm căn cứ triển khai. Chưa có endpoint
nghiệp vụ hoặc mô hình ML mới trong PR này.
