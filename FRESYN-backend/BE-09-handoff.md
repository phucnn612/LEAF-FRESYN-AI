# Bàn giao BE-09 — chuẩn bị tích hợp Frontend

**Bổ sung BE-11:** dùng [hướng dẫn bàn giao/kết nối](BE-11-handoff.md) khi
Frontend sẵn sàng. Có Compose Backend và smoke image tái lập trong CI; số
442 tests bên dưới là bằng chứng tại mốc BE-09.

Ngày 12/11/2026. Người phụ trách chọn hoàn thành phần Backend, chờ Frontend.
`FRESYN-frontend/package.json`, README và Dockerfile hiện rỗng; chưa có ứng dụng
React để nghiệm thu. **Không đánh dấu toàn bộ BE-09 Xong.** Scenarios/POS thật
tiếp tục hoãn theo phạm vi BE-08; MVP cục bộ chưa có đăng nhập theo QĐ-05.

## Đã triển khai ở Backend

- `CORS_ORIGINS` là JSON array các origin chính xác. Mặc định cho phép
  `http://localhost:5173` và `http://127.0.0.1:5173`; `[]` tắt quyền cross-origin.
- Origin gồm scheme, host và port nếu có; không có đường dẫn, dấu `/` cuối,
  query, fragment, user/password hoặc wildcard. Sai cấu hình làm ứng dụng
  không khởi động; không âm thầm mở quyền cho mọi origin.
- Cho phép GET/POST/PUT và Content-Type. OPTIONS preflight được middleware xử
  lý; không bật credentials/cookie, không thêm JWT hoặc route scenarios.
- Bọc toàn bộ ứng dụng bằng CORS để cả phản hồi lỗi 500 đã che thông tin có
  header cho origin được phép. Theo [hướng dẫn Starlette](https://www.starlette.io/middleware/#corsmiddleware-global-enforcement).
- Lệnh chạy giữ nguyên `uvicorn app.main:app`. `app.main.api` là FastAPI bên
  trong để khai báo route/override dependency trong kiểm thử; `app.main.app`
  là ASGI entrypoint đã bọc CORS. OpenAPI vẫn tại `/openapi.json`.

CORS kiểm soát việc trình duyệt đọc phản hồi giữa các origin, không thay cho
xác thực. Request từ origin không được phép vẫn có thể tới server; preflight
không đạt hoặc thiếu header cho phép khiến trình duyệt không cấp quyền truy cập.
Bản hiện tại chỉ nghiệm thu với dữ liệu mẫu cục bộ như quyết định MVP.

## Cấu hình để Frontend nối vào

Backend `.env` (người chạy tự thêm nếu dùng port khác):

```dotenv
CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]
```

Restart Backend sau khi đổi cấu hình. Hai địa chỉ localhost và 127.0.0.1 là
hai origin khác nhau. Nếu Vite tự chuyển sang 5174, giữ port 5173 hoặc khai
báo đúng origin mới; không dùng wildcard để tránh lỗi cấu hình.

Ví dụ biến phía Frontend khi nhóm dựng ứng dụng (hiện chưa có mã sử dụng):

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Khi upload dùng `FormData` có duy nhất trường `file`; **không tự đặt
Content-Type multipart**, để trình duyệt sinh boundary. PUT chi phí dùng JSON
numbers và `Content-Type: application/json`. Chưa gửi credentials hoặc token.

## Luồng API cần nối

OpenAPI là nguồn schema thực tế; xem [Backend và API](../docs/03-Ky-thuat/Backend-va-API.md).

| Bước | API | Cách xử lý ở Frontend |
|---|---|---|
| Khởi động | `GET /datasets/active` | 404: chưa có dữ liệu; 409: chưa có kết quả; có active: hiển thị kết quả đó. |
| Upload | `POST /datasets` | 202 nhận `dataset_id`, `run_id`; chưa coi queued là kết quả mới đã công bố. |
| Theo dõi | `GET /datasets/{dataset_id}/runs/{run_id}` | Poll đúng run nhận từ upload/retry; dừng khi succeeded/failed. Không chỉ hỏi dataset mới nhất vì retry tạo run mới. |
| Thành công | `GET /datasets/active`, `GET /products` | Đọc lại active; làm mới các truy vấn kết quả theo cặp dataset/run mới. |
| Danh sách/phân tích | `GET /products/{id}/demand`, `/stockouts` | Giữ null khác 0; Demand dùng khung bán của đúng run đang phục vụ. |
| Xem gợi ý | `GET /products/{id}/recommendation` | Dùng chi phí đã lưu; thiếu chi phí giữ lượng/α null, vẫn có thể có phân vị. |
| Xem thử chi phí | `GET /products/{id}/recommendation?c_d=1&c_t=3` | Hai số dương/hữu hạn cùng lúc; không lưu, không chạy lại A/B. |
| Lưu chi phí | `PUT /products/{id}/costs` | JSON `{"c_d":1,"c_t":3}`; sau thành công đọc lại costs/recommendation. |
| Retry | `POST /datasets/{dataset_id}/runs` | 202 trả run ID mới, tiếp tục poll đúng ID. |
| Lượt mới lỗi | Đọc run lỗi và active | Hiển thị lỗi nhưng giữ kết quả active trước đó. Không thay kết quả cũ bằng dữ liệu queued/failed. |

Các phản hồi kết quả có dataset/run ID. Nếu hai truy vấn nhận cặp khác nhau do
vừa công bố, tải lại bộ dữ liệu hiển thị thay vì ghép hai lượt vào một màn hình.
`unavailable` là trạng thái kết quả sản phẩm, không đồng nghĩa run failed:
recommendation trả 200, phân vị rỗng và lượng/α null kèm cảnh báo.

### Lỗi cần hiển thị

Đọc cùng khuôn `{error: {code, message, details, ...}}` cả với HTTP không 2xx.

| HTTP/code | Xử lý |
|---|---|
| 400/413 `file_rejected` | Tệp không đọc được/không đúng hình dạng/vượt giới hạn; xem `details.reason`. |
| 422 `csv_invalid` | Hiện `total_errors`, tối đa 100 chi tiết dòng/cột/code; không coi 100 là tổng số lỗi. |
| 409 `product_unit_conflict` | Cần đối soát đơn vị ở nguồn, không đổi nhãn để vượt kiểm tra. |
| 409 `run_in_progress` | Một lượt đang queued/running; không tự upload liên tục. |
| 408 `import_timeout` | Import chưa commit; có thể thử lại với tệp nhỏ hơn. |
| 422 `cost_invalid` | Sửa hai chi phí; không cập nhật biểu đồ bằng số giả. |
| 503 `pipeline_unavailable` | Runtime chưa sẵn sàng/mất owner; cần kiểm tra và restart Backend. |
| 500 `internal_error` | Thông báo lỗi chung; giữ kết quả đã công bố nếu có. |

## Kiểm chứng Backend

- **442 tests đạt: 259 Backend + 183 ML**, PostgreSQL test riêng, `CI=true`,
  `OMP_NUM_THREADS=2`, `-W error`. Thêm 27 ca cho cấu hình/preflight, origin
  được phép/bị từ chối, credentials tắt, lỗi 500 và luồng API cross-origin.
- Luồng TestClient qua ASGI CORS dùng ML thật: upload → queued → xử lý → active
  → products/demand/stockouts → lưu chi phí → recommendation → retry lỗi nhưng
  giữ active cũ. Đây là kiểm thử contract Backend, **không phải UI E2E**.
- Build image `fresyn-backend:be09` thành công. Chạy Uvicorn và ML thật trong
  container, dùng PostgreSQL test riêng `fresyn_test`: HTTP upload → pipeline
  → recommendation → retry → restart/phục hồi đạt. Origin được phép có header
  trên phản hồi thành công và 422; preflight PUT được phép trả 200, origin lạ
  trả 400 và không có header cho phép. Không dùng cơ sở dữ liệu cửa hàng.

Chạy từ `FRESYN-backend` sau khi bật Compose test:

```bash
OMP_NUM_THREADS=2 CI=true \
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

## Điều kiện còn lại để đóng BE-09

- [x] Frontend có ứng dụng chạy được, xác nhận origin/base URL với Backend ([bằng chứng](../FRESYN-frontend/FE-handoff.md)).
- [x] Trên trình duyệt: upload mẫu, theo dõi đúng run, chọn mặt hàng, xem demand/
  stockouts/recommendation, xem thử và lưu chi phí qua API thật.
- [x] Hiển thị đúng trạng thái loading/rỗng/lỗi, null/0, fallback/unavailable và
  cảnh báo; khi lượt mới lỗi vẫn xem được kết quả thành công trước đó.
- [ ] Chặn hiển thị dữ liệu trộn giữa các dataset/run khi công bố hoặc retry.
- [ ] Backend và Frontend review hợp đồng và bằng chứng; CI xanh, PR có review.

Scenarios không nằm trong nghiệm thu phần này vì đã được người phụ trách hoãn.
