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
`DATABASE_URL` tương ứng. Chưa có bảng nghiệp vụ hoặc migration ban đầu.

`constraints.txt` ghi lại các phiên bản đã kiểm tra; cập nhật tệp này khi chủ động nâng cấp dependency.
