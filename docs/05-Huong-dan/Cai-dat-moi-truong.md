# Cài đặt môi trường

Hướng dẫn chuẩn bị máy để chạy được phần backend và phần học máy. Sau khi cài xong, xem [Chạy dự án](Chay-du-an.md).

> **Bằng chứng hiện có:** cài Backend và ML từng được kiểm tra trên Windows 11 với Python 3.14.7. PostgreSQL, migration và image Backend đã có bằng chứng kiểm thử ở [bàn giao BE-11](../../FRESYN-backend/BE-11-handoff.md). Chỉ xem demo thì chỉ cần Docker Desktop, xem [Chạy dự án, mục demo](Chay-du-an.md#demo-trên-trình-duyệt). Phát triển Frontend cần Node.js 22, xem [FRESYN-frontend/README.md](../../FRESYN-frontend/README.md).

**Cập nhật 12/11/2026:** đã kiểm chứng Backend–ML trên macOS ARM64/Python
3.14.7 với PostgreSQL test Docker, và image Backend Linux ARM64 trong giới
hạn 2 CPU/2 GiB. Nếu chạy hoàn toàn bằng Docker, xem
[hướng dẫn hạ tầng](../../FRESYN-infra/README.md); phần venv dưới đây vẫn dùng
cho phát triển/pytest. Bằng chứng và phạm vi ở [BE-10](../../FRESYN-backend/BE-10-handoff.md).

## 1. Cần có sẵn

| Công cụ | Phiên bản | Dùng cho | Bắt buộc |
|---|---|---|---|
| Git | Bất kỳ bản gần đây | Lấy mã | Có |
| Python | **3.14** (cả hai gói yêu cầu `>=3.14,<3.15`) | Backend, học máy | Có |
| Docker Desktop, có Docker Compose | Bất kỳ bản gần đây | PostgreSQL, demo toàn hệ thống | Khi cần cơ sở dữ liệu hoặc demo |
| Node.js | 22 (cùng bản trong `FRESYN-frontend/Dockerfile` và CI) | Phát triển Frontend | Chỉ khi sửa Frontend |

Kiểm tra nhanh:

```bash
python --version
```

```bash
git --version
```

Nếu `python --version` không ra 3.14, cài Python 3.14 từ [python.org](https://www.python.org/downloads/) trước khi làm tiếp. Trên macOS và Linux lệnh có thể là `python3.14`.

Trên Windows, dùng **Git Bash** để chạy các lệnh trong tài liệu này. Nếu dùng PowerShell, lệnh kích hoạt môi trường ảo khác đi (xem mục 3).

## 2. Lấy mã

```bash
git clone https://github.com/nguyenphuc061207-oss/FRESYN-AI.git
```

```bash
cd FRESYN-AI
```

## 3. Cài backend

Mỗi gói Python dùng một **môi trường ảo** riêng: một thư mục `.venv` chứa thư viện của gói đó, tách khỏi Python của máy. Thư mục `.venv` đã được git bỏ qua.

```bash
cd FRESYN-backend
```

```bash
python -m venv .venv
```

Kích hoạt môi trường ảo:

| Hệ điều hành và shell | Lệnh |
|---|---|
| Windows, Git Bash | `source .venv/Scripts/activate` |
| Windows, PowerShell | `.venv\Scripts\Activate.ps1` |
| macOS, Linux | `source .venv/bin/activate` |

Cài thư viện theo đúng phiên bản đã khóa:

```bash
python -m pip install -c constraints.txt ../FRESYN-ml -e ".[dev]"
```

- `-c constraints.txt` ép dùng đúng các phiên bản nhóm đã kiểm tra.
- `-e` cài ở chế độ chỉnh sửa: sửa mã không cần cài lại.
- `[dev]` cài thêm công cụ kiểm thử.
- BE-06 cài thêm gói `fresyn_ml` cùng repo để dùng validator CSV chung; không cài một gói trùng tên từ nguồn khác.
- Gói ML được cài từ source hiện tại; chạy lại lệnh cài sau khi cập nhật source ML để backend dùng bản mới.

Tạo tệp cấu hình từ mẫu:

```bash
cp .env.example .env
```

Tệp `.env` chứa địa chỉ cơ sở dữ liệu ở máy bạn và **không được đưa lên git**. Giá trị mẫu chỉ dùng cho máy cá nhân.

**Cài xong khi:** smoke test API sau đây chạy qua.

Để kiểm chứng đủ 278 tests Backend cần URL PostgreSQL test theo README Backend. Chạy thiếu DB và bị skip chưa chứng minh cả bộ đạt.

```bash
python -m pytest tests/test_health.py
```

## 4. Cài phần học máy

Mở một cửa sổ dòng lệnh mới ở thư mục gốc của kho (hoặc chạy `deactivate` rồi `cd ..`).

```bash
cd FRESYN-ml
```

```bash
python -m venv .venv
```

Kích hoạt môi trường ảo như bảng ở mục 3, rồi:

```bash
python -m pip install -c ../FRESYN-backend/constraints.txt ".[dev]"
```

Dùng chung constraints đã kiểm chứng với Backend để tránh hai môi trường lấy phiên bản khác nhau.

**Cài xong khi:** bộ pytest ML chạy hết không lỗi; mốc hiện tại có 202 tests ML.

```bash
python -m pytest
```

## 5. Cơ sở dữ liệu (khi cần)

Cần PostgreSQL cho API nghiệp vụ và kiểm thử tích hợp. Smoke test `/health` không cần kết nối DB.

Từ thư mục gốc của kho, với Docker Desktop đang chạy:

```bash
docker compose -f FRESYN-infra/docker-compose.yml up -d
```

Lệnh này chạy PostgreSQL 17, chỉ mở ở máy bạn, cổng `55432`. Cổng này phải còn trống.

Sau đó, trong `FRESYN-backend` với môi trường ảo đã kích hoạt:

```bash
alembic upgrade head
```

Migration `0001` tạo 11 bảng nghiệp vụ. Lệnh này thay đổi schema của DB trong DATABASE_URL; bộ nghiệm thu cô lập dùng DB test riêng. Tiếp theo tạo cửa hàng và cấu hình `STORE_ID` theo [Chạy dự án](Chay-du-an.md#2-chạy-backend). Dùng [Compose test riêng](../../FRESYN-backend/README.md#postgresql-riêng-cho-kiểm-thử-database-be-05) cho pytest tích hợp.

## 6. Lỗi thường gặp

| Hiện tượng | Nguyên nhân có thể | Cách xử lý |
|---|---|---|
| `pip` báo không tìm được phiên bản phù hợp | Python không phải 3.14 | Kiểm tra `python --version` **sau khi** kích hoạt môi trường ảo. |
| `ModuleNotFoundError: No module named 'app'` hoặc `'fresyn_ml'` | Chưa kích hoạt môi trường ảo, hoặc đang đứng sai thư mục | Kích hoạt lại và chạy lệnh trong đúng thư mục của gói. |
| PowerShell không cho chạy `Activate.ps1` | Chính sách chạy script của Windows | Dùng Git Bash thay thế. |
| `docker compose` báo cổng `55432` đã dùng | Có dịch vụ khác chiếm cổng | Tắt dịch vụ đó, hoặc đổi cổng trong Compose và sửa `DATABASE_URL` trong `.env` cho khớp. |
| Xuất hiện thư mục `build/` hoặc `*.egg-info` | `pip` tạo ra khi cài | Bình thường. Git đã bỏ qua các thư mục này. |

Gặp lỗi không có trong bảng thì thêm vào đây sau khi giải quyết xong.

## 7. Còn thiếu

- Nghiệm thu máy thứ hai theo [bộ lệnh cô lập](Nghiem-thu-may-thu-hai.md); macOS và image Linux ARM64 đã có bằng chứng local.
- Kiểm chứng bước Docker và `alembic upgrade head` trên một máy thứ hai.
- Khi nâng dependency, cập nhật constraints chung và kiểm thử cả Backend/ML.
