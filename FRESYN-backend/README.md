# FRESYN backend

Mã Backend hiện tại đã có trên `main` từ PR #11 (`ffe2a42`). Các mục BE-05–10 bên dưới ghi lại từng mốc triển khai.

Bàn giao mới nhất: [BE-11](BE-11-handoff.md) — Docker, smoke image/CI, cấu hình
và checklist kết nối Frontend; nghiệm thu UI/toàn hệ thống còn chờ.

## Yêu cầu

- Python 3.14, Docker Desktop và Docker Compose.
- macOS cần OpenMP cho LightGBM: `brew install libomp` nếu chưa có. Dockerfile cài `libgomp1` cho Linux.
- Cổng `55432` (PostgreSQL) và `8000` (API) còn trống.

## Chạy local

Từ thư mục gốc của repo:

```bash
docker compose -f FRESYN-infra/docker-compose.yml up -d
cd FRESYN-backend
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints.txt ../FRESYN-ml -e '.[dev]'
cp -n .env.example .env
alembic upgrade head
python -m app.init_store --name "Fresyn demo" --timezone "Asia/Ho_Chi_Minh"
# Điền STORE_ID được lệnh trên trả về vào .env trước khi chạy API.
OMP_NUM_THREADS=2 uvicorn app.main:app --reload
```

Trên Windows, kích hoạt môi trường bằng `.venv\Scripts\activate` thay cho `source`.
API: http://127.0.0.1:8000/health; tài liệu: http://127.0.0.1:8000/docs.
Endpoint health chỉ xác nhận API chạy, không kiểm tra kết nối database.
`GET /api/v1/health` kiểm tra thêm PostgreSQL. Chỉ chạy `app.init_store` khi cần
tạo cửa hàng mới; để dùng lại cửa hàng có sẵn, giữ `STORE_ID` của nó trong `.env`.
Ứng dụng không tự tạo cửa hàng hoặc seed dữ liệu khi khởi động.

Chạy kiểm tra từ `FRESYN-backend`: `python -m pytest`. Dừng database bằng
`docker compose -f FRESYN-infra/docker-compose.yml down` từ thư mục gốc;
dữ liệu vẫn được giữ trong Docker volume. Thông tin đăng nhập trong Compose và
`.env.example` chỉ dành cho local. Khi thay đổi cấu hình database, cập nhật
`DATABASE_URL` tương ứng. Migration `0001` tạo 11 bảng nghiệp vụ theo ERD;
chạy `alembic upgrade head` mới áp dụng schema vào database được cấu hình.

`constraints.txt` ghi lại các phiên bản đã kiểm tra; cập nhật tệp này khi chủ động nâng cấp dependency.

Backend dùng `fresyn_ml` từ thư mục cùng repo; cần cài cả hai gói bằng lệnh trên.
Gói ML được build/cài từ source repo; sau khi kéo thay đổi ML mới, chạy lại lệnh
cài để backend dùng đúng phiên bản source. Backend vẫn cài editable.
Nhóm `dev` có `httpx2` cho Starlette TestClient, khóa phiên bản trong constraints.
BE-06 đã kiểm tra 139 test Backend/ML đạt với `-W error`; không còn cảnh báo
Starlette/TestClient cũ. Xem [bàn giao BE-06](BE-06-handoff.md).

Build image backend từ thư mục gốc repo để Docker lấy được cả gói ML:

```bash
docker build -f FRESYN-backend/Dockerfile -t fresyn-backend .
```

Dockerfile chỉ copy mã/metadata gói cần thiết; `.dockerignore` gốc loại `.env`,
môi trường ảo và dữ liệu/mô hình ML khỏi build context.

Để chạy cả Backend trong Docker với một worker, giới hạn 2 CPU/2 GiB và quy
trình stop/restart, xem [hướng dẫn Compose Backend](../FRESYN-infra/README.md).
Các lệnh migration/khởi tạo trong hướng dẫn đó dùng DB phát triển; bộ test
tiếp tục dùng project/DB riêng bên dưới.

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
hoặc `DATABASE_URL` làm URL dự phòng. Các test schema ghi trong giao dịch được
rollback khi kết thúc; lỗi SQL dự kiến được cô lập bằng savepoint. Test service
BE-06 cần xác minh commit thật nên tạo cửa hàng fixture, commit rồi dọn đúng dữ
liệu đó; không xóa dữ liệu của cửa hàng khác.

`tests/test_database.py` kiểm tra dữ liệu hợp lệ, FK ghép, PK/unique, dataset
active, giới hạn giá trị, nullable và cờ ba trạng thái, đọc/ghi JSON, Decimal,
ví dụ làm tròn 24 giờ, numeric overflow và việc không xóa dây chuyền lịch sử.
Các test này không thay thế kiểm thử service về trạng thái thành công, lưới phân
vị đầy đủ, đối soát đơn vị giữa các bản chụp hoặc hai yêu cầu xử lý đồng thời.

Đã chạy trên PostgreSQL 17.11 ngày 12/11/2026: **49 passed**, gồm 47 ca PostgreSQL
và 2 test health/DDL, còn cảnh báo Starlette/TestClient liên quan httpx.
Tại BE-05, thiếu URL test chỉ chạy 2 ca không cần DB và skip 47 ca PostgreSQL.
Sau BE-06, số ca đã tăng; kết quả có skip PostgreSQL vẫn không chứng minh
integration tests đạt.

## CI và bàn giao BE-05

Workflow `Backend pytest` giữ nguyên tên check dùng trong branch protection,
khởi động PostgreSQL 17 riêng trên GitHub runner với database/user `fresyn_test`
ở cổng `5432`, thiết lập cả `DATABASE_URL` và `FRESYN_TEST_DATABASE_URL`.
CI kiểm tra upgrade → check → downgrade → upgrade → check trước khi chạy toàn bộ
pytest. Nếu `CI=true` nhưng thiếu URL test, fixture báo lỗi thay vì skip ca DB.
Các thông tin đăng nhập test trong workflow chỉ dành cho service tạm thời của CI.

BE-05 đã gộp qua PR #6 ở `b15b6fe`; người phụ trách xác nhận ngày 12/11/2026
cả hai check CI xanh và PR có thành viên khác duyệt. Phạm vi, nguồn bằng chứng
và nội dung PR gợi ý nằm trong [Bàn giao BE-05](BE-05-handoff.md).

## BE-06 — CSV import

Năm task đã hoàn thành triển khai và kiểm chứng local; chờ commit/push và PR.

| Task | Phạm vi |
|---|---|
| 1 | Bộ đọc CSV có giới hạn, bảo toàn chuỗi và kiểm thử cấu trúc tệp. |
| 2 | Tích hợp validator dùng chung của ML và adapter ngày/Decimal/boolean nullable. |
| 3 | Ghi bản chụp và run queued trong giao dịch, đối chiếu đơn vị, khóa cửa hàng. |
| 4 | Kiểm thử import, rollback, yêu cầu đồng thời và đo dữ liệu đại diện. |
| 5 | CI, tài liệu và bàn giao để nhóm rà soát. |

Task 1 có `app.services.csv_reader.read_csv(stream)` nhận binary stream, trả
header, các hàng dạng chuỗi và SHA-256 nội dung gốc. Stream không bị đóng.
Giới hạn được người phụ trách chọn ngày 12/11/2026: 20 MiB, 100.000 hàng dữ liệu,
53 cột. Chấp nhận UTF-8/BOM; từ chối lỗi mã hóa, header trùng, hàng sai số cột,
dòng trống và CSV lỗi cấu trúc. Không tự trim, đổi số, bỏ cột hoặc bù ô thiếu.

Đọc cấu trúc không có nghĩa nội dung hợp lệ: tên cột, kiểu dữ liệu và khóa trùng
sẽ do validator ML kiểm tra ở task 2. Import DB tại service thuộc task 3;
chưa có endpoint upload.
Lỗi `CsvFileRejected.reason` là lý do nội bộ để router tương lai ánh xạ sang
`file_rejected`, chưa phải một endpoint đã triển khai.

Chạy riêng 15 ca của task 1 từ `FRESYN-backend`:

```bash
.venv/bin/python -m pytest tests/test_csv_reader.py -q
```

Ngày 12/11/2026: 15 test reader đạt; toàn bộ backend đạt 64 test khi đặt URL
PostgreSQL test tại thời điểm task 1. Cảnh báo Starlette/TestClient được sửa bằng
httpx2 trong task 2.

Task 2 có `app.services.csv_validation.validate_and_adapt(parsed)`: gọi validator
ML trên chuỗi nguồn, giữ nguyên payload lỗi, rồi chuyển sang DataFrame ngày/giờ
chứa `date`, `Decimal` half-up và `bool`/`None`. Không đủ giờ thì validator báo
lỗi; không có nhóm giờ thì bảng giờ rỗng. Chưa biết khung bán thì không suy ra
tổng giờ hết hàng. Adapter báo `quantity_out_of_range` nếu lượng sau làm tròn
không vừa `numeric(20,6)`; không trả dữ liệu một phần khi tệp lỗi.

Chạy 25 ca adapter và các test ML chung trong môi trường backend:

```bash
.venv/bin/python -m pytest tests/test_csv_validation.py -q -W error
.venv/bin/python -m pytest ../FRESYN-ml/tests -q -W error
```

Các hàm đọc/kiểm tra/chuyển đổi không tự ghi PostgreSQL; task 3 điều phối qua
service import bên dưới.

Validator ML chung đã được sửa để tự chọn precision Decimal cục bộ khi đối soát
sát ngưỡng; 2 test hồi quy bảo đảm nghiên cứu và backend cùng nhận/từ chối đúng
với số nguồn dài hơn 28 chữ số, kể cả khi caller đặt precision thấp.

Kiểm tra cuối task 2 ngày 12/11/2026: **117 test đạt** trong môi trường backend
(89 backend + 28 ML), bật PostgreSQL test và `-W error`, không còn cảnh báo
Starlette/TestClient. `pip check` đạt; image `fresyn-backend:be06-task2` build được
và đã kiểm tra import/chạy adapter trong container. Chưa có kết quả CI GitHub
cho các thay đổi BE-06 chưa push.

### Task 3 — transaction import

`app.services.csv_import.import_csv(engine, stream, store_id=..., file_name=...)`
đọc và kiểm tra toàn bộ CSV trước khi mở giao dịch. Cửa hàng phải tồn tại sẵn;
service tự mở connection và transaction `READ COMMITTED`, không dùng transaction
đang mở của caller. Sau khi khóa hàng `store` bằng `FOR UPDATE`, service truy vấn
lại run đang xử lý; gặp `queued/running` thì báo `RunInProgress` và không ghi.

Đơn vị được đối chiếu với snapshot active, hoặc các snapshot từng công bố khi
mã vắng ở active. `ProductUnitConflict` đếm đủ mã xung đột và giữ tối đa 100 chi
tiết theo mã tăng dần. Snapshot chưa từng công bố không xác lập đơn vị kế thừa.
Mã cũ giữ danh tính, chi phí và lịch sử; mã mới được tạo riêng. Theo lựa chọn
người phụ trách ngày 12/11/2026, tên trên snapshot là **tên không trống ở ngày
mới nhất**, không phụ thuộc thứ tự dòng. Nếu mọi tên đều trống thì lưu `NULL`.

Service ghi `dataset`, `dataset_product`, `sales_daily`, `sales_hourly` và run
`queued` trong một giao dịch; lỗi trước commit rollback toàn bộ. Ghi hàng theo
lô 1.000 để giới hạn số tham số. Giá trị Decimal/boolean/NULL từ adapter được
giữ nguyên; `stockout_hours` vẫn `NULL` khi chưa biết khung bán.

`ImportResult` chỉ được trả sau commit, chứa ID dataset/run và thống kê.
Dataset mới giữ `is_active=false`, `active_run_id=NULL`; cặp đang phục vụ không
đổi. Cùng hash vẫn được tải lại nếu không có run dở dang. `file_name` chỉ dùng
hiển thị, không dùng làm đường dẫn; task này chưa lưu CSV gốc, nên
`file_storage_key=NULL`. Chưa có endpoint, retry hay chạy/xuất bản kết quả ML.

Chạy riêng các kiểm thử task 3 từ `FRESYN-backend`, sau khi bật PostgreSQL test:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests/test_csv_import.py -q -W error
```

Kiểm tra cuối task 3 ngày 12/11/2026: **134 test đạt** (106 backend + 28 ML),
bật PostgreSQL test và `-W error`. Trong đó 17 ca task 3 kiểm tra commit bằng
connection mới, rollback, run đang xử lý, đơn vị lịch sử, giới hạn chi tiết lỗi,
tên theo ngày, tải lại và kiểu dữ liệu. Chưa đo tải lớn hoặc kiểm chứng hai
upload thực sự đồng thời; các kiểm tra này thuộc task 4.

### Task 4–5 — kiểm thử, hiệu năng và bàn giao

Bộ import hiện có **22 ca**: bổ sung hai upload cạnh tranh khóa cửa hàng,
kiểm tra lại run sau chờ khóa, lỗi CHECK ở bước ghi run cuối cùng, ghi qua biên
lô 1.000 và cách ly cửa hàng. Toàn bộ kiểm thử bật PostgreSQL với `CI=true`
và `-W error`: **139 passed**, gồm 111 Backend + 28 ML.

Đo CSV tổng hợp 73.000 dòng, 53 cột, mỗi tệp 10.074.775 byte: trung vị đọc và
validate/adapter tệp hợp lệ **2,592 giây**, tệp sai mọi dòng **0,262 giây**.
Import đủ ngày/giờ/commit một lần mất **28,486 giây**, đọc lại xác nhận 73.000
hàng ngày và 1.752.000 hàng giờ. Đây là số đo local, không phải cam kết độ trễ.
BE-07 cần chọn timeout theo cả bước ghi DB; endpoint đồng bộ chưa được bật.

Script đo được chạy từ `FRESYN-backend`, sau khi chạy test để áp dụng migration:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m scripts.benchmark_csv_import --rows 73000 --repeats 3 --import-db
```

Benchmark tự sinh dữ liệu, chỉ cho ghi vào database/role `fresyn_test`, và tự
dọn cửa hàng do nó tạo. Bỏ `--import-db` nếu chỉ đo phần đọc/kiểm tra/chuyển kiểu.
Benchmark lớn không chạy tự động trong pytest/CI.

Lệnh kiểm thử cuối, cũng là lệnh trong workflow `Backend pytest`:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

`pip check`, Alembic check, Docker build `fresyn-backend:be06` và smoke test
reader/adapter/import service trong container đã đạt. Không thay đổi migration.
CI đã cấu hình cài ML từ cùng repo, chạy cả hai bộ test và coi cảnh báo là lỗi;
chưa có kết quả GitHub cho thay đổi chưa push. Chi tiết, giới hạn đo và checklist
gộp nhánh ở [Bàn giao BE-06](BE-06-handoff.md).

## BE-07 — Core API không cần gọi ML

Ngày 12/11/2026, người phụ trách chọn triển khai các API chưa cần ML; hoãn
gợi ý/kịch bản, giữ retry và chạy pipeline ở BE-08. BE-06 đã merge PR #7 vào
main tại `0757c0f`. BE-07 đã merge PR #8 ở `41dc500`; phần dưới mô tả mốc BE-07,
các thay đổi tiếp theo nằm ở mục BE-08 cuối tài liệu.

Các API đã có: `POST /api/v1/datasets`, `GET /api/v1/datasets/active`,
`GET /api/v1/datasets/{dataset_id}`, `GET /api/v1/products`,
`GET /api/v1/products/{product_id}/demand`, `GET .../stockouts`,
`GET/PUT .../costs`; thêm `/api/v1/health`, giữ `/health` cũ.
OpenAPI tại `/openapi.json` là hợp đồng trường request/response thực tế.

`STORE_ID` bắt buộc cho API nghiệp vụ. Nếu thiếu, trả `503/store_not_configured`;
ID không tồn tại trả `404/not_found`. Không nhận ID cửa hàng từ URL/header để
chuyển cửa hàng. Múi giờ IANA được chọn rõ khi chạy lệnh tạo cửa hàng, không
lấy mặc định từ máy chủ. Mẫu `.env.example` chưa kích hoạt `STORE_ID` giả định.

Upload chỉ nhận một file `.csv` trong trường `file`. Trước khi parse multipart,
giới hạn body 20 MiB + 64 KiB cho envelope; reader vẫn giới hạn nội dung file
20 MiB, 100.000 hàng, 53 cột. Không tin `Content-Length` hoặc MIME của tệp.
`IMPORT_TIMEOUT_SECONDS=120` là ngân sách từ lúc đọc body đến trước commit:
chờ body có timeout async; đọc/validate/ghi kiểm tra ở các mốc; truy vấn DB có
`statement_timeout` theo phần ngân sách còn lại. Nếu phát hiện hết hạn trước
commit, rollback và trả `408/import_timeout`. Không dùng timeout ngoài thread
để trả lỗi trong khi transaction vẫn tiếp tục ghi. Đây không phải cơ chế ngắt
CPU tức thì hoặc cam kết mọi phản hồi kết thúc đúng giây 120.

Sau upload `202`, run ở `queued` và **chưa tự chạy** ở BE-07. Lượt queued giữ
chặn upload kế tiếp theo hợp đồng. Chưa có worker/retry/phục hồi hoặc công bố;
không sửa DB để vượt chặn trong vận hành. Những phần đó thuộc BE-08. Các API
sản phẩm/chi phí đọc theo snapshot đã công bố; khi chưa có active, trả lỗi
`not_found`, `run_not_ready` hoặc `run_failed` theo trạng thái, không dùng bộ dở dang.

Thống kê hết hàng trả số cờ đã biết/hết/chưa biết theo giờ và thứ; tỷ lệ chỉ
tính trên cờ đã biết. Mất bản ghi giờ được tính là chưa biết, không thành còn
hàng. Đây là thống kê cờ 24 giờ CSV, không tự suy ra khung giờ bán hay trạng
thái còn hàng cả ngày. Chi phí lưu `numeric(20,4)`, làm tròn half-up; giá trị
không dương/hữu hạn hoặc không vừa kiểu sau làm tròn bị từ chối.

## BE-08 — ML nền và recommendation

Nhánh `feat/be08-ml-integration` tích hợp ML từ PR #9. Upload tự chạy pipeline
sau 202; có `POST /api/v1/datasets/{dataset_id}/runs` để retry và
`GET /api/v1/datasets/{dataset_id}/runs/{run_id}` để theo dõi đúng lượt.
`GET /api/v1/products/{product_id}/recommendation` gọi C trên phân vị đang
phục vụ, dùng chi phí đã lưu hoặc cặp query `c_d`/`c_t` để xem thử mà không lưu.
Đổi chi phí không chạy lại A/B. Lỗi lượt mới giữ nguyên kết quả cũ.

Chạy một API process/worker cho mỗi STORE_ID. Startup giữ advisory lock,
đánh dấu run dở dang của store thành failed trước khi nhận HTTP; process thứ
hai bị từ chối. Shutdown bình thường đợi ML xong. Ngân sách import 120 giây
không giới hạn ML nền; chưa có hủy cứng phép tính đang treo.

Nghiệm thu bằng dữ liệu mẫu `normalized` với giờ bán 06–21 đã xác minh.
Scenarios và POS thật hoãn. Bộ test hiện tại: 232 Backend + 183 ML đạt với
PostgreSQL test và `-W error`; có ML thật và kiểm thử leakage.
Xem [bàn giao BE-08 và PR description](BE-08-handoff.md).

CSV Contract bổ sung mã sản phẩm tối đa 1.024 byte UTF-8 sau trim; vượt giới
hạn trả `422/csv_invalid` với `product_code_too_long` trước ghi database.
HTTP middleware thay ngoại lệ ngoài dự kiến trước khi Starlette ném lại cho
Uvicorn, tránh ghi thông báo/SQL/parameters gốc vào log server.

Mất session/khóa owner làm runtime ngừng nhận upload/retry (503), rollback
giao dịch nhận lượt chưa commit và dừng ML tại checkpoint; cần restart backend,
không tự nối lại khóa. Không có ngắt CPU tức thì. Demand tính số giờ hết hàng
theo khung bán trong metadata run đang phục vụ; thiếu cờ/khung giữ null. Công
thức α trong ML tránh tràn số khi preview hai chi phí lớn cùng lúc.

Bằng chứng lịch sử của mốc BE-07 ở [Bàn giao BE-07](BE-07-handoff.md).

## BE-09 — chuẩn bị tích hợp Frontend

Đã hoàn thành phần Backend: CORS cho origin được liệt kê, gồm phản hồi lỗi;
không bật credentials/JWT theo QĐ-05. `app.main:app` vẫn là entrypoint Uvicorn;
FastAPI bên trong là `app.main.api` để override dependency khi kiểm thử.

```dotenv
CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]
```

Giá trị là JSON array, không có `/` cuối origin hoặc wildcard. `[]` tắt quyền
cross-origin; restart Backend khi đổi cấu hình. Nếu Vite chạy port khác, thêm
đúng origin đó. CORS không phải cơ chế đăng nhập.

**442 tests đạt: 259 Backend + 183 ML** (số liệu tại thời điểm BE-09; ML nay có
207 test). Ứng dụng Frontend ở nhánh `feat/frontend` (PR #15) đã chạy với Backend
thật, xem [bàn giao Frontend](../FRESYN-frontend/FE-handoff.md); BE-09 chỉ đóng
khi nhóm xác nhận nghiệm thu trên trình duyệt.
Xem [bàn giao BE-09](BE-09-handoff.md) và [PR description gộp](PR-BE08-BE09.md).

## BE-10 — kiểm thử và an toàn Backend

Nhánh `test/be10-backend-security` sau rà soát trước BE-11 có **474 tests đạt: 278 Backend + 196 ML**,
gồm HTTP qua Uvicorn thật, cập nhật chi phí đồng thời và restart. Sửa multipart
bị cắt nhưng có thể được nhận: nay trả 400/file_rejected, đóng file tạm trước
khi import. Rà soát bổ sung sửa độ chính xác lượng phục hồi, đặc trưng cờ thiếu,
lưu/nạp model và đánh giá trên mẫu không xác định. Schema/migration và CSV giữ nguyên;
metadata artifact ML bổ sung `selling_hours`. Xem [báo cáo](../docs/03-Ky-thuat/Ra-soat-Backend-ML-truoc-BE11.md).

Đã quét secret bằng Gitleaks và advisory cho 46 dependency công khai bằng
pip-audit. Workflow security có trong `.github/workflows/security-checks.yml`.
Có công cụ benchmark chỉ cho database/role `fresyn_test`, ví dụ:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python scripts/benchmark_backend.py --case smoke
```

Chạy sau pytest đã áp dụng migration test. Case `smoke` đo HTTP/ML trên 400
dòng; `import73k` và `import73k-hourly` đo import service tới commit, không
chạy ML. Công cụ dùng macOS/Linux và tự dọn cửa hàng test do nó tạo.
Người phụ trách chọn đo trước, chưa đặt SLA mới; UI E2E chờ Frontend.
Sau rà soát đã build/kiểm chứng image và stop/up Compose 2 CPU/2 GiB, gồm
luồng HTTP 73.000 dòng/24 cờ giờ (đỉnh cgroup 1,92 GiB, sát giới hạn). ML riêng
72.750 dòng/750 SKU mẫu nhân bản mất 16,07 giây trong Docker. QĐ-04 đã được
người phụ trách chốt cho MVP; chưa thêm ngắt cứng riêng từng run ML.
Số đo, cách chạy đầy đủ và điều kiện review ở [bàn giao BE-10](BE-10-handoff.md),
description chuẩn bị sẵn ở [PR-BE10.md](PR-BE10.md). Chưa commit/push BE-10.

## Nghiệm thu độc lập bằng Docker

Từ gốc repo: `sh FRESYN-infra/scripts/verify_delivery.sh`. Bộ lệnh không dùng
.env hoặc DB dev, có migration và HTTP/ML smoke; hướng dẫn ghi bằng chứng
máy thứ hai ở [đây](../docs/05-Huong-dan/Nghiem-thu-may-thu-hai.md).
