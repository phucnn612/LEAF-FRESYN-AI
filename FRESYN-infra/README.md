# Chạy Fresyn MVP bằng Docker Compose

## Demo một lệnh

Từ gốc repo, khi Docker Desktop đang chạy: `sh FRESYN-infra/scripts/demo.sh`.
Script làm lần lượt các bước ở mục dưới (tạo `.env` nếu thiếu, build, migration,
tạo cửa hàng demo và ghi `STORE_ID` nếu `.env` chưa có, khởi động DB + Backend +
Frontend) rồi in địa chỉ giao diện. `sh FRESYN-infra/scripts/demo.sh stop` dừng
mà giữ dữ liệu. Để thử mà không đụng DB đang dùng, đặt project và tệp env
riêng, ví dụ `COMPOSE_PROJECT_NAME=fresyn-thu FRESYN_ENV_FILE=/tmp/thu.env sh FRESYN-infra/scripts/demo.sh`;
dọn bằng `docker compose -p fresyn-thu down -v`. Các mục sau giải thích từng bước khi cần chạy tay.

## Từng bước

Phạm vi: một cửa hàng, dữ liệu mẫu, chạy cục bộ. Overlay [docker-compose.backend.yml](docker-compose.backend.yml) ghép
Backend vào [Compose PostgreSQL](docker-compose.yml) đã có. Không tự tạo
schema hoặc cửa hàng khi API khởi động.

## Khởi động lần đầu

Cần Docker Desktop đang chạy, cổng `55432` và `8000` trống. Chạy các lệnh sau
từ **gốc repo**, trong cùng terminal macOS/Linux:

```bash
# Chỉ sao chép nếu chưa có .env; giữ cấu hình hiện tại nếu đã có.
test -f FRESYN-backend/.env || cp FRESYN-backend/.env.example FRESYN-backend/.env

fresyn_compose() {
  docker compose --env-file FRESYN-backend/.env \
    -f FRESYN-infra/docker-compose.yml \
    -f FRESYN-infra/docker-compose.backend.yml "$@"
}

fresyn_compose config --quiet
fresyn_compose build backend
fresyn_compose up -d --wait db
fresyn_compose run --rm --no-deps backend python -m alembic upgrade head
```

Migration trên áp dụng vào **DB local `fresyn`**, có thể chứa dữ liệu đã nhập;
đây không phải lệnh chạy test. Chỉ khởi tạo nếu cần **cửa hàng mới**:

```bash
fresyn_compose run --rm --no-deps backend \
  python -m app.init_store --name "Fresyn demo" --timezone "Asia/Ho_Chi_Minh"
```

Điền `STORE_ID` vừa nhận vào `FRESYN-backend/.env`, hoặc giữ ID cửa hàng cũ để
dùng lại dữ liệu. Sau đó:

```bash
fresyn_compose up -d --wait backend
fresyn_compose ps
curl --fail http://127.0.0.1:8000/api/v1/health
```

Swagger: <http://127.0.0.1:8000/docs>. `/api/v1/health` xác nhận API và DB,
chưa xác nhận có `STORE_ID` hợp lệ; thiếu cửa hàng thì API nghiệp vụ trả 503.
Không chạy song song API venv và container với cùng `STORE_ID`.

## Cấu hình và giới hạn đã chốt

- Backend: **một Uvicorn worker, 2 CPU, 2 GiB RAM, không swap**;
  `OMP_NUM_THREADS=2`. Giới hạn áp dụng cho container Backend, không gồm DB
  hoặc toàn bộ Docker Desktop. Docker Desktop cần đủ tài nguyên cho cả DB.
- `STORE_ID`, `CORS_ORIGINS`, `IMPORT_TIMEOUT_SECONDS` lấy từ môi trường/
  `--env-file`; nếu không đặt thì dùng mặc định ứng dụng. Không copy `.env`
  vào image. Khi đổi các biến này, chạy lại `up -d --wait backend`.
- `DATABASE_URL` trong container dùng `db:5432`, với thông tin đăng nhập local
  của Compose, thay URL `localhost:55432` dùng cho venv. Nếu đổi tài khoản DB,
  phải sửa nhất quán cả hai service; không dùng cấu hình local này cho public.
- API chỉ bind `127.0.0.1:8000`; có thể đặt `BACKEND_PORT` trong `.env` để đổi
  cổng host. CORS cho origin Vite cụ thể, không thay thế đăng nhập.
- Import giữ ngân sách **120 giây** mặc định. Theo lựa chọn người phụ trách
  ngày 12/11/2026, chưa đặt SLA mới hoặc thêm ngắt cứng riêng từng lượt ML.
  Nhiều request cùng validate vẫn có thể làm đầy RAM; khi vượt giới hạn,
  container có thể bị hệ điều hành dừng.

`memswap_limit` bằng `mem_limit` tắt swap; `stop_grace_period` cho phép dừng
trong 30 giây trước khi Docker gửi SIGKILL. Tham chiếu
[Docker Compose services](https://docs.docker.com/reference/compose-file/services/).

## Dừng, khởi động lại và cập nhật

```bash
fresyn_compose stop backend
fresyn_compose up -d --wait backend
fresyn_compose logs --tail=50 backend
```

Uvicorn có ngân sách shutdown 25 giây; Docker cho cả container 30 giây.
Ứng dụng thường đợi ML xong; nếu bị treo hoặc bị dừng cứng, lần khởi động sau
đánh dấu lượt `queued`/`running` còn dở thành `failed/process_interrupted`.
Bản kết quả đã công bố vẫn được giữ. Kiểm tra trạng thái qua API, rồi chủ động
retry bằng `POST /api/v1/datasets/{dataset_id}/runs`; không tự retry lúc startup.
Đây là dừng cả Backend, chưa phải chức năng hủy riêng một lượt xử lý.

Sau khi kéo mã mới: dừng Backend, build lại image, áp dụng migration bằng lệnh
ở trên rồi `up -d --wait backend`. Build lại cũng cài đúng source/config ML mới.
`stop backend` giữ DB chạy và không xóa volume. Không dùng `down -v` khi muốn
giữ dữ liệu.

## Bằng chứng local và phần còn lại

Ngày 12/11/2026 đã build image, chạy HTTP/ML/PostgreSQL và stop/up thật với
đúng giới hạn trên, **trên DB/role `fresyn_test` riêng**, không dùng DB cửa hàng.
Luồng tổng hợp 73.000 dòng/24 cờ giờ cũng qua upload → ML LightGBM → khuyến
nghị → retry → phục hồi trạng thái sau restart. Đỉnh bộ nhớ cgroup là
**2.061.103.104 byte ≈ 1,92 GiB**, gồm API, tiến trình kiểm tra và cache, không
gồm PostgreSQL; khá sát mức 2 GiB. Chưa kiểm chứng mọi tệp 100.000 dòng/20 MiB,
tải nhiều client hoặc OOM chủ động. Đây không phải SLA.

Phép đo, test và PR description ở [bàn giao BE-10](../FRESYN-backend/BE-10-handoff.md).
Script kiểm tra image, quy tắc kết nối và checklist Frontend ở
[bàn giao BE-11](../FRESYN-backend/BE-11-handoff.md).
Overlay và smoke image có trên `main` từ PR #11 (`ffe2a42`).

## Frontend

[docker-compose.frontend.yml](docker-compose.frontend.yml) thêm Frontend tĩnh qua nginx ở `http://localhost:5173`, đúng origin mà `CORS_ORIGINS` mặc định của Backend cho phép. Thêm `-f FRESYN-infra/docker-compose.frontend.yml` vào lệnh `fresyn_compose` ở trên rồi chạy `fresyn_compose up -d --wait frontend`. Địa chỉ API nướng vào bản build qua biến `VITE_API_BASE_URL` (mặc định `http://127.0.0.1:8000/api/v1`); đổi cổng host bằng `FRONTEND_PORT` thì phải thêm origin mới vào `CORS_ORIGINS`. Image đã build và chạy thử luồng tải tệp → lưu chi phí ngày 12/11/2026, xem [bàn giao Frontend](../FRESYN-frontend/FE-handoff.md). Nghiệm thu toàn hệ thống (Phase 9) vẫn chờ nhóm.

## Bộ nghiệm thu chuyển sang máy khác

Từ gốc repo: `sh FRESYN-infra/scripts/verify_delivery.sh`. Dùng Compose test
riêng, không publish port, không cần .env/Python host; build/migration/ML smoke
và tự dọn DB tmpfs. Xem [biên bản máy thứ hai](../docs/05-Huong-dan/Nghiem-thu-may-thu-hai.md).
Đã kiểm chứng trên máy hiện tại; chưa có người chạy máy thứ hai xác nhận.
