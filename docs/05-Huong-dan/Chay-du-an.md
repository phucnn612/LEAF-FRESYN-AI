# Chạy dự án

**BE-09, phần Backend:** sau khi cài Backend, khai báo `CORS_ORIGINS` theo
[bàn giao BE-09](../../FRESYN-backend/BE-09-handoff.md). Mặc định cho phép hai
origin Vite `http://localhost:5173`, `http://127.0.0.1:5173`; đổi port cần cập
nhật JSON array và restart.

## Demo trên trình duyệt

Cần Docker Desktop đang chạy, cổng `55432`, `8000`, `5173` trống. Từ gốc repo:

```bash
sh FRESYN-infra/scripts/demo.sh
```

Script tạo `FRESYN-backend/.env` từ `.env.example` nếu chưa có, build image Backend và Frontend, chạy migration, tạo cửa hàng "Fresyn demo" rồi ghi `STORE_ID` vào `.env` nếu chưa có, sau đó khởi động cả hệ thống. Mở <http://localhost:5173>, tải `FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv` và làm theo [Hướng dẫn sử dụng](Huong-dan-su-dung.md). Dừng bằng `sh FRESYN-infra/scripts/demo.sh stop`; dữ liệu được giữ. Chạy Frontend ở chế độ phát triển xem [FRESYN-frontend/README.md](../../FRESYN-frontend/README.md).

## Chạy từng phần khi phát triển

Các lệnh để chạy kiểm thử, chạy backend và chạy script khảo sát dữ liệu. Cần làm xong [Cài đặt môi trường](Cai-dat-moi-truong.md) trước.

> **Hiện chạy được gì:** CSV mẫu → ML chạy nền → công bố snapshot → đọc sản phẩm và gợi ý nhập. API hỗ trợ theo dõi từng run, retry và phục hồi sau restart. Giờ bán 06–21 chỉ áp dụng cho dữ liệu mẫu đã xác minh. Xem [bàn giao BE-11](../../FRESYN-backend/BE-11-handoff.md).

**Docker:** image và Compose Backend một worker, 2 CPU/2 GiB đã kiểm chứng trên DB
test riêng, gồm HTTP/ML/retry/restart và `stop`/`up`. Để chạy Backend trong
Docker, làm theo [hướng dẫn hạ tầng](../../FRESYN-infra/README.md). Phần bên
dưới hướng dẫn chạy bằng venv; không chạy hai cách với cùng `STORE_ID`.

Bàn giao cho Frontend, demo bằng Swagger và smoke image tái lập ở
[BE-11](../../FRESYN-backend/BE-11-handoff.md).

## 1. Bảng lệnh

Mọi lệnh chạy trong thư mục của gói tương ứng, với môi trường ảo của gói đó đã kích hoạt. Cột cuối cho biết lệnh đã được chạy thử thành công ở đâu.

| Việc | Thư mục | Lệnh | Đã kiểm chứng |
|---|---|---|---|
| Kiểm thử backend | `FRESYN-backend` | `python -m pytest` | Xem [bằng chứng sau BE-11](../03-Ky-thuat/Ra-soat-tong-the-sau-BE11.md); đặt URL DB test để chạy đủ ca tích hợp |
| Chạy backend | `FRESYN-backend` | `uvicorn app.main:app --reload` | Windows ngày 11/11/2026: `/health` và `/docs` trả 200 |
| Kiểm thử học máy | `FRESYN-ml` | `python -m pytest` | Có bộ test riêng và chạy kèm Backend trong CI |
| Khảo sát dữ liệu | `FRESYN-ml` | `python scripts/explore_freshretailnet.py --series 50` | Chưa chạy trong lần kiểm tra này. Tác giả script ghi đã chạy trên máy phát triển |
| Bật cơ sở dữ liệu | Gốc kho | `docker compose -f FRESYN-infra/docker-compose.yml up -d` | Chưa chạy trong lần kiểm tra này |
| Tắt cơ sở dữ liệu | Gốc kho | `docker compose -f FRESYN-infra/docker-compose.yml down` | Chưa chạy trong lần kiểm tra này |
| Áp migration | `FRESYN-backend` | `alembic upgrade head` | Chưa chạy trong lần kiểm tra này |

Bảng trên ghi các mốc kiểm chứng; cấu hình CI và cách chạy đủ ca DB ở mục 3.

## 2. Chạy backend

```bash
cd FRESYN-backend
```

```bash
uvicorn app.main:app --reload
```

`--reload` tự khởi động lại khi bạn sửa mã. Dừng bằng `Ctrl+C`.

Trước API nghiệp vụ: bật PostgreSQL, chạy `alembic upgrade head`, rồi tạo cửa
hàng rõ tên/múi giờ (chỉ làm một lần cho cửa hàng mới):

```bash
python -m app.init_store --name "Fresyn demo" --timezone "Asia/Ho_Chi_Minh"
```

Điền `STORE_ID` thực tế được trả về vào `FRESYN-backend/.env`, giữ
`IMPORT_TIMEOUT_SECONDS=120`, rồi chạy lại API. Không tự tạo seed khi startup.
Không cần lệnh tạo cửa hàng nếu đã có ID và đang dùng lại dữ liệu cũ.

Kiểm tra backend đang sống:

| Địa chỉ | Thấy gì |
|---|---|
| <http://127.0.0.1:8000/health> | `{"status":"ok"}` |
| <http://127.0.0.1:8000/api/v1/health> | `{"status":"ok","database":"ok"}` khi PostgreSQL kết nối được; nếu không, trả 503 |
| <http://127.0.0.1:8000/docs> | Trang tài liệu API tự sinh (Swagger UI) |

Endpoint `/health` chỉ cho biết backend đang chạy; `/api/v1/health` kiểm tra DB.
OpenAPI có thêm retry, trạng thái từng run và recommendation; scenarios hoãn.
Sau khi pull ML, cài lại gói bằng lệnh trong backend README. macOS cần
`brew install libomp` nếu thiếu OpenMP. Chạy một worker cho mỗi STORE_ID;
startup phục hồi run dở dang trước khi nhận HTTP. Có thể dùng
`OMP_NUM_THREADS=2 uvicorn app.main:app --reload` để giới hạn luồng OpenMP.

Ví dụ gửi CSV công khai/mẫu (thay đường dẫn tệp), khi cửa hàng chưa có run dở dang:

```bash
curl --max-time 150 -F "file=@sales.csv" http://127.0.0.1:8000/api/v1/datasets
```

`202` trả ID dataset/run đã commit. Dùng `GET /api/v1/datasets/{id}` theo dõi;
hoặc `GET /api/v1/datasets/{id}/runs/{run_id}` để theo dõi đúng lượt. Pipeline
tự chạy sau response 202; ngân sách import không giới hạn thời gian ML.
Timeout curl là giới hạn chờ của
client, khác ngân sách xử lý 120 giây ở backend. Không mở bản chưa đăng nhập ra
công khai với dữ liệu cửa hàng thật; MVP chỉ chạy local với dữ liệu mẫu.

## 3. Chạy kiểm thử

Backend:

```bash
cd FRESYN-backend
```

```bash
python -m pytest
```

Để chạy đủ PostgreSQL integration tests, bật Compose test riêng theo
[backend README](../../FRESYN-backend/README.md), rồi từ `FRESYN-backend`:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

Thiếu URL test thì local skip các ca DB; không coi đó là xác nhận import/API DB đạt.

Học máy:

```bash
cd FRESYN-ml
```

```bash
python -m pytest
```

Hai bộ kiểm thử này cũng tự chạy trên GitHub mỗi lần đẩy mã lên `main` và mỗi lần mở PR. Lưu ý: chúng kiểm tra **mã có chạy đúng không**, không đo mô hình tốt hay kém. Xem [Kiểm thử và triển khai](../03-Ky-thuat/Kiem-thu-va-trien-khai.md#1-kiểm-thử-phần-mềm-khác-đánh-giá-mô-hình).

## 4. Chạy script khảo sát dữ liệu

```bash
cd FRESYN-ml
```

```bash
python scripts/explore_freshretailnet.py --series 50
```

Script này:

1. Tải hai tệp của bộ FreshRetailNet-50K từ Hugging Face về `FRESYN-ml/data/raw/`, ở một phiên bản đã ghim, và kiểm tra mã băm. **Cần mạng ở lần đầu.** Khoảng 110 MB (`train.parquet` 101,5 MB, `eval.parquet` 8 MB, theo Hugging Face ngày 12/11/2026).
2. Chọn 50 chuỗi sản phẩm của một cửa hàng theo quy tắc cố định, nên chạy lại ra cùng tập con.
3. Ghi tập con và báo cáo `audit.json` vào `FRESYN-ml/data/processed/`, và tạo lại tệp mẫu trong `tests/fixtures/`.

Các tệp trong `data/` đã được git bỏ qua. Dữ liệu thuộc Dingdong-Inc, giấy phép CC BY 4.0; xem [Bộ dữ liệu FreshRetailNet-50K](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md).

## 5. Thử hàm kiểm tra CSV

Có thể thử validator riêng trước khi upload qua API. Trong `FRESYN-ml`, với môi trường ảo đã kích hoạt, mở Python:

```python
import pandas as pd
from fresyn_ml.data import validate_csv

frame = pd.read_csv("tests/fixtures/freshretailnet_train_sample.csv", dtype=str, keep_default_na=False)
print(validate_csv(frame))   # {'total_errors': 0, 'details': []} nghĩa là tệp hợp lệ
```

`total_errors` đếm mọi lỗi, `details` giữ tối đa 100 lỗi đầu theo thứ tự dòng. Tệp phải được đọc với `dtype=str, keep_default_na=False` như trên, để hàm thấy đúng nội dung từng ô. Định dạng tệp ở [Đặc tả CSV đầu vào](../02-Du-lieu/Dac-ta-CSV-dau-vao.md).

## 6. Khi có sự cố

| Hiện tượng | Xem gì |
|---|---|
| Backend không khởi động | Dòng lỗi trong cửa sổ đang chạy `uvicorn`. Thường do chưa kích hoạt môi trường ảo hoặc cổng 8000 đã bị chiếm. |
| Cổng 8000 đã bị chiếm | Thêm `--port 8001` vào lệnh `uvicorn`. |
| Kiểm thử qua ở máy nhưng không qua trên GitHub | Mở tab Actions của kho, xem bước bị lỗi. CI chạy Ubuntu với Python 3.14. |
| `alembic` báo không nối được cơ sở dữ liệu | PostgreSQL chưa bật, hoặc `DATABASE_URL` trong `.env` không khớp cổng trong Compose. |

Lỗi cài đặt xem ở [Cài đặt môi trường, mục 6](Cai-dat-moi-truong.md#6-lỗi-thường-gặp).

## 7. Còn thiếu

- Nghiệm thu lệnh demo trên một máy thứ hai.
- Hướng dẫn thực nghiệm/backtest cho người mới; ML có các script và báo cáo ở `FRESYN-ml`.
