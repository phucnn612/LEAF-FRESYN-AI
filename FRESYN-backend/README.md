# FRESYN backend

## Yêu cầu

- Python 3.14, Docker Desktop và Docker Compose.
- Cổng `55432` (PostgreSQL) và `8000` (API) còn trống.

## Chạy local

Từ thư mục gốc của repo:

```bash
docker compose -f FRESYN-infra/docker-compose.yml up -d
cd FRESYN-backend
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints.txt -e '.[dev]'
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Trên Windows, kích hoạt môi trường bằng `.venv\Scripts\activate` thay cho `source`.
API: http://127.0.0.1:8000/health; tài liệu: http://127.0.0.1:8000/docs.
Endpoint health chỉ xác nhận API chạy, không kiểm tra kết nối database.

Chạy kiểm tra từ `FRESYN-backend`: `python -m pytest`. Dừng database bằng
`docker compose -f FRESYN-infra/docker-compose.yml down` từ thư mục gốc;
dữ liệu vẫn được giữ trong Docker volume. Thông tin đăng nhập trong Compose và
`.env.example` chỉ dành cho local. Khi thay đổi cấu hình database, cập nhật
`DATABASE_URL` tương ứng. Migration `0001` tạo 11 bảng nghiệp vụ theo ERD;
chạy `alembic upgrade head` mới áp dụng schema vào database được cấu hình.

`constraints.txt` ghi lại các phiên bản đã kiểm tra; cập nhật tệp này khi chủ động nâng cấp dependency.

## PostgreSQL riêng cho kiểm thử database (BE-05)

Từ thư mục gốc repo, khởi động project Compose riêng:

```bash
docker compose -p fresyn-test -f FRESYN-infra/docker-compose.test.yml up -d --wait
docker compose -p fresyn-test -f FRESYN-infra/docker-compose.test.yml ps
```

Database test là `fresyn_test`, user `fresyn_test`, cổng `127.0.0.1:55433`.
Thông tin đăng nhập trong Compose chỉ dùng cho kiểm thử local. Container riêng
không gắn volume `postgres_data` của database phát triển ở cổng `55432`.
Dữ liệu test nằm trên tmpfs và mất khi container dừng; phù hợp tạo lại schema
và thử migration upgrade/downgrade.

URL SQLAlchemy dành riêng cho database này:

```text
postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test
```

Khi chạy migration, truyền URL test qua biến môi trường `DATABASE_URL` của lệnh
đó; bộ pytest database dùng biến riêng `FRESYN_TEST_DATABASE_URL` ở mục cuối.
Không thay `.env` phát triển.
Ví dụ cú pháp cho macOS/Linux, chạy từ `FRESYN-backend` khi đã có migration:

```bash
DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' .venv/bin/python -m alembic upgrade head
```

Trước mọi thao tác downgrade/xóa schema, xác nhận kết nối đang trỏ đúng database
test. File Compose chỉ chuẩn bị database; tình trạng models được ghi ở mục dưới.

Dừng riêng database test từ thư mục gốc repo:

```bash
docker compose -p fresyn-test -f FRESYN-infra/docker-compose.test.yml down
```

## Models BE-05

`app/models/entities.py` ánh xạ 11 bảng theo ERD. Import `app.models` để đăng ký
đầy đủ bảng vào `Base.metadata`; việc import không tạo bảng hoặc mở kết nối DB.
Cột PostgreSQL `pipeline_run.metadata` dùng thuộc tính Python `run_metadata`
để tránh tên dành riêng của SQLAlchemy. Models giữ FK và chưa thêm ORM relationships.

Các constraints có tên ổn định để Alembic tạo/gỡ được, gồm FK ghép, CHECK,
unique và partial unique index cho dataset active. FK `fk_dataset_active_run`
dùng `use_alter=True` để xử lý vòng tham chiếu dataset–run. Chưa thêm index
phân vị ngoài PK; đo truy vấn trên dữ liệu đại diện trước khi thêm index dự kiến.

`tests/test_models.py` kiểm tra biên dịch PostgreSQL DDL và thứ tự tạo/gỡ FK vòng
bằng mock engine, không ghi database. Migration và phép kiểm tra trên PostgreSQL
được mô tả ở mục tiếp theo; test này không thay thế kiểm thử đầu vào hợp lệ/sai.

## Migration đầu tiên (BE-05)

`alembic/env.py` import models để nạp metadata. Revision
`alembic/versions/0001_create_initial_business_schema.py` tạo 11 bảng nghiệp vụ,
các khóa, constraints và indexes. FK `fk_dataset_active_run` được thêm sau khi
hai bảng tồn tại, và gỡ trước khi xóa bảng lúc downgrade. Chưa có dữ liệu seed.

Kiểm tra trên database test riêng, chạy từ `FRESYN-backend` sau khi khởi động
Compose test ở mục trên:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test'
DATABASE_URL="$FRESYN_TEST_DATABASE_URL" .venv/bin/python -m alembic upgrade head
DATABASE_URL="$FRESYN_TEST_DATABASE_URL" .venv/bin/python -m alembic current
DATABASE_URL="$FRESYN_TEST_DATABASE_URL" .venv/bin/python -m alembic check
```

`alembic check` phải báo `No new upgrade operations detected.` Đây là phép so sánh
autogenerate, không thay thế kiểm thử CHECK và quy tắc nghiệp vụ.

Chỉ trên database test có thể xóa dữ liệu, kiểm tra khả năng gỡ và tạo lại:

```bash
DATABASE_URL="$FRESYN_TEST_DATABASE_URL" .venv/bin/python -m alembic downgrade base
DATABASE_URL="$FRESYN_TEST_DATABASE_URL" .venv/bin/python -m alembic upgrade head
DATABASE_URL="$FRESYN_TEST_DATABASE_URL" .venv/bin/python -m alembic check
```

Downgrade `0001` xóa toàn bộ 11 bảng nghiệp vụ cùng dữ liệu; không chạy chuỗi
này trên database phát triển cần giữ dữ liệu. Bảng `alembic_version` có thể còn
nhưng không chứa revision sau khi downgrade về base.

Đã kiểm tra ngày 12/11/2026 trên PostgreSQL 17.11 tại `fresyn_test:55433`:
upgrade → downgrade → upgrade thành công; schema có đủ 11 bảng nghiệp vụ,
PK/FK/CHECK khớp metadata và `alembic check` không phát hiện sai khác. Database
test đang ở revision `0001`; các ca dữ liệu hợp lệ/sai được kiểm tra ở mục dưới.

## Kiểm thử dữ liệu trên PostgreSQL (BE-05)

Từ `FRESYN-backend`, sau khi khởi động Compose test:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' .venv/bin/python -m pytest -q
```

`tests/conftest.py` yêu cầu URL PostgreSQL riêng và xác minh tên database/user đều
là `fresyn_test` trước khi tự chạy `alembic upgrade head`. Không dùng `.env`
hoặc `DATABASE_URL` làm URL dự phòng. Mỗi test ghi dữ liệu trong một giao dịch
được rollback khi kết thúc; lỗi SQL dự kiến được cô lập bằng savepoint.

`tests/test_database.py` kiểm tra dữ liệu hợp lệ, FK ghép, PK/unique, dataset
active, giới hạn giá trị, nullable và cờ ba trạng thái, đọc/ghi JSON, Decimal,
ví dụ làm tròn 24 giờ, numeric overflow và việc không xóa dây chuyền lịch sử.
Các test này không thay thế kiểm thử service về trạng thái thành công, lưới phân
vị đầy đủ, đối soát đơn vị giữa các bản chụp hoặc hai yêu cầu xử lý đồng thời.

Đã chạy trên PostgreSQL 17.11 ngày 12/11/2026: **49 passed**, gồm 47 ca PostgreSQL
và 2 test health/DDL, còn cảnh báo Starlette/TestClient liên quan httpx.
Nếu không đặt `FRESYN_TEST_DATABASE_URL`, pytest chỉ chạy 2 test không cần DB và
skip 47 ca PostgreSQL; kết quả đó không chứng minh integration tests đạt.

## CI và bàn giao BE-05

Workflow `Backend pytest` giữ nguyên tên check dùng trong branch protection,
khởi động PostgreSQL 17 riêng trên GitHub runner với database/user `fresyn_test`
ở cổng `5432`, thiết lập cả `DATABASE_URL` và `FRESYN_TEST_DATABASE_URL`.
CI kiểm tra upgrade → check → downgrade → upgrade → check trước khi chạy toàn bộ
pytest. Nếu `CI=true` nhưng thiếu URL test, fixture báo lỗi thay vì skip ca DB.
Các thông tin đăng nhập test trong workflow chỉ dành cho service tạm thời của CI.

Cấu hình workflow chưa phải kết quả chạy GitHub Actions. BE-05 chờ CI của PR
đạt và nhóm rà soát trước khi đóng phase. Phạm vi, bằng chứng local và nội dung
PR gợi ý nằm trong [Bàn giao BE-05](BE-05-handoff.md).
