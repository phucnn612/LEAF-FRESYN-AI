# Bàn giao BE-07 — Core API không cần gọi ML

Ngày 12/11/2026: hoàn thành triển khai và kiểm chứng local theo phạm vi người
phụ trách đã chọn. Nhánh `feat/be07-core-api` bắt đầu từ main `0757c0f` (PR #7,
BE-06 đã merge và có review theo xác nhận người phụ trách). BE-07 đã merge PR #8
ở `41dc500`, xác minh bằng Git khi chuẩn bị BE-08. Chưa xác minh độc lập review
PR #8; giữ trạng thái **Chờ rà soát** tới khi đủ bằng chứng đóng phase.

## Phạm vi đã thống nhất

- Chỉ triển khai API chưa cần gọi ML; hoãn recommendation/scenarios, không mock
  số liệu trong runtime. Retry, worker, khôi phục và công bố giữ ở BE-08.
- Cửa hàng được tạo bằng lệnh riêng, cấu hình `STORE_ID`; không tự tạo khi khởi động.
- Ngân sách import 120 giây, kiểm tra tại các bước và rollback khi quá hạn
  trước commit; không ngắt CPU tức thì hoặc hủy thread rồi để DB ghi tiếp.

## API đã triển khai

| Method/path | Hành vi |
|---|---|
| `GET /health` | Giữ tương thích: chỉ ứng dụng sống. |
| `GET /api/v1/health` | `SELECT 1`, trả 200 hoặc `503/database_unavailable`. |
| `POST /api/v1/datasets` | Một file `.csv` trong multipart `file`; gọi import BE-06, trả 202 sau commit cùng ID và summary. |
| `GET /api/v1/datasets/{dataset_id}` | Lượt thử mới nhất của dataset thuộc cửa hàng, kể cả queued/failed. |
| `GET /api/v1/datasets/active` | Snapshot đang phục vụ và đúng run đã công bố; không dùng run thử mới hơn. |
| `GET /api/v1/products` | Sản phẩm của snapshot active, tên/đơn vị, số ngày/khoảng ngày, trạng thái/cảnh báo đã lưu. |
| `GET /api/v1/products/{product_id}/demand` | Quan sát ngày và đầu ra phục hồi đã lưu của đúng run; thiếu giữ `null`, không tự tính A. |
| `GET /api/v1/products/{product_id}/stockouts` | Cờ giờ theo giờ/thứ, tách biết/hết/chưa biết; kèm múi giờ cửa hàng. |
| `GET /api/v1/products/{product_id}/costs` | Chi phí hiện có, hoặc `costs: null`/`updated_at: null` khi chưa lưu. |
| `PUT /api/v1/products/{product_id}/costs` | Upsert chi phí theo product, khóa store trước khi đối chiếu đơn vị snapshot active; không tạo run. |

Nguồn trường request/response: các [schemas](app/schemas/) và `/openapi.json`.
[Routers](app/routers/) không truy vấn DB; [services](app/services/) không biết
HTTP. Lỗi dùng chung `{error: {code, message, details, ...}}`, không trả SQL,
đường dẫn nội bộ, input lỗi hay secret. Log lỗi không lường trước chỉ ghi loại
exception vì exception SQLAlchemy có thể chứa tham số truy vấn.

Không có active: trả 404 nếu chưa có bộ dữ liệu, 409 `run_not_ready` khi chưa
công bố, hoặc 409 `run_failed` nếu lượt mới nhất thất bại và chưa có bộ phục vụ.
Nếu đã có active thì tiếp tục đọc nó dù upload/run mới chưa xong hoặc bị lỗi.
Sản phẩm/dataset của cửa hàng khác hoặc sản phẩm vắng ở active trả 404.

Mỗi phản hồi đọc cố định cặp dataset/run từ một truy vấn, dùng ID đó cho mọi
truy vấn tiếp theo. Kiểm thử có thay công bố giữa lúc đọc để xác nhận không trộn.

Stockouts thống kê toàn bộ cờ 24 giờ trong CSV; `known_count` là cờ không NULL,
`stockout_count` là cờ true, tỷ lệ chỉ lấy mẫu số đã biết. Giờ không có bản ghi
tính là chưa biết. `weekday=0` là thứ Hai, `6` là Chủ nhật theo ngày kinh doanh
đã lưu, không chuyển ngày theo timezone máy chủ. Chưa suy ra giờ mở cửa hay nhãn
còn hàng cả ngày phục vụ backtest.

Chi phí nhận JSON numbers dương/hữu hạn, không nhận bool/chuỗi/null/trường thừa.
Lưu `numeric(20,4)` theo half-up; làm tròn thành 0 hoặc vượt kiểu bị 422
`cost_invalid`. JSON response dùng number; DB vẫn dùng Decimal, nên client cần
lưu ý giới hạn độ chính xác số của JavaScript khi hiển thị hoặc sửa giá trị lớn.

## Khởi tạo cửa hàng và chạy

Từ gốc repo, bật DB dev theo hướng dẫn sẵn có. Sau đó từ `FRESYN-backend`, với
môi trường ảo đã kích hoạt:

```bash
python -m pip install -c constraints.txt ../FRESYN-ml -e '.[dev]'
# Chỉ copy khi chưa có .env; không ghi đè cấu hình của bạn.
cp -n .env.example .env
alembic upgrade head
python -m app.init_store --name "Fresyn demo" --timezone "Asia/Ho_Chi_Minh"
```

Tên và múi giờ trên là ví dụ; nhập giá trị thật cho cửa hàng bạn muốn tạo.
Lệnh trả `STORE_ID=<id>` thực tế. Điền ID đó vào `.env`, giữ
`IMPORT_TIMEOUT_SECONDS=120`, rồi chạy `uvicorn app.main:app --reload`.
Chỉ chạy lệnh tạo khi cần cửa hàng mới; chạy lại sẽ tạo ID mới. Cửa hàng có sẵn
chỉ cần giữ ID cũ. Múi giờ IANA và tên không trống được kiểm tra trước khi ghi.

Thiếu `STORE_ID` trả `503/store_not_configured`; ID không tồn tại trả 404. Không
đọc ID từ request để tự chuyển cửa hàng; đây chưa phải cơ chế authentication.
Agent không sửa `.env` hoặc tạo cửa hàng trong database phát triển của bạn.

## Giới hạn và deadline import

- Nội dung file: 20 MiB, 100.000 dòng dữ liệu, 53 cột theo BE-06.
- Toàn bộ body multipart: tối đa 20 MiB + 64 KiB dành cho envelope, được đếm
  trước khi parse; không tin `Content-Length` hoặc MIME để bỏ qua kiểm tra.
- Chỉ một trường file; field thừa/nhiều file/sai cấu trúc hoặc đuôi không CSV
  bị từ chối. Không dùng tên tệp làm đường dẫn lưu.
- Ngân sách 120 giây bắt đầu khi endpoint đọc body. Body chờ quá lâu bị timeout;
  reader/validation/chuyển kiểu kiểm tra tại mốc, DB kiểm tra sau mỗi lô/truy vấn
  và trước commit. `statement_timeout` cục bộ giao dịch theo ngân sách còn lại
  giới hạn cả chờ khóa. Phát hiện quá hạn trước commit rollback và trả 408
  `import_timeout`; không kiểm tra sau commit rồi trả lỗi gây hiểu nhầm đã rollback.
- Đây là giới hạn hợp tác: CPU không bị ngắt ngay khi đồng hồ hết, thao tác đang
  chạy có thể tới mốc tiếp theo mới phát hiện; không phải SLO 120 giây cho mọi
  phản hồi. Thread import không bị bỏ chạy trong nền sau một timeout ngoài thread.
- Kiểm tra/đọc tệp xảy ra trước khóa store; chưa giới hạn tổng CPU/RAM của nhiều
  request cạnh tranh. Rate limit và đo tải production chưa thuộc bằng chứng này.

## Bằng chứng local

Môi trường: Python 3.14.7, macOS ARM64, PostgreSQL 17.11 trong Compose test
riêng; SQLAlchemy 2.1.8, FastAPI 0.162.4, Starlette 1.10.0,
`python-multipart==0.0.33` mới thêm trong constraints.

| Kiểm tra | Kết quả |
|---|---|
| Toàn bộ Backend + ML, `CI=true`, PostgreSQL bật, `-W error` | **189 passed: 161 Backend + 28 ML**, không cảnh báo. |
| Health và API mới | 4 ca health và 46 ca core API; gồm đúng/sai input, OpenAPI, NULL, ownership, upsert và đọc theo snapshot. |
| Timeout | Body chờ quá lâu; chờ khóa store; hết ngân sách sau khi ghi snapshot/run nhưng trước commit: lỗi đúng và không giữ dataset mới. |
| Đọc khi công bố thay đổi | Products/demand/active giữ cặp cũ cùng kết quả cũ trong chính phản hồi đó. |
| Hồi quy BE-06 | Kiểm thử import/đơn vị/rollback/upload cạnh tranh vẫn đạt khi có deadline. |
| Dependency/schema | `pip check`, Alembic check đạt; không có migration mới. |
| Docker | Image `fresyn-backend:be07` build và HTTP smoke trên PostgreSQL test đạt; kiểm tra CLI tạo cửa hàng, health, OpenAPI, upload 202 và status queued. |

Đo lại một lần bằng script BE-06 với deadline mặc định: CSV tổng hợp 73.000 dòng,
53 cột, 10.074.775 byte; đọc + validate/adapter hợp lệ **2,622 giây**, tệp sai
**0,267 giây**; import đủ 73.000 hàng ngày và 1.752.000 hàng giờ tới commit
**26,291 giây**. Chưa đo toàn bộ round trip HTTP cho tệp lớn. Số đo một lần
không chứng minh cải thiện tốc độ hay độ trễ production; script tự dọn dữ liệu.

Tái lập tests từ `FRESYN-backend`, sau khi bật Compose test riêng:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

Workflow Backend pytest giữ nguyên tên check, bổ sung `pip check`; các API tests
được pytest thu thập tự động. CI GitHub cho BE-07 chỉ chạy sau khi commit/push
và mở PR; kết quả local không được ghi như kết quả CI.

## Phần hoãn và điều kiện gộp

Upload chỉ tạo run queued, chưa có worker để chạy tiếp; queued tiếp tục chặn
upload mới. Chưa có retry/khôi phục khi restart/công bố; không tự sửa trạng thái
để né quy tắc. Product/demand/costs chỉ phục vụ snapshot đã công bố, nên trước
BE-08 chưa có luồng ứng dụng đầy đủ từ upload tới xem sản phẩm/gợi ý. Các ca đọc
được kiểm chứng bằng fixture công bố trong database test, không phải kết quả ML.

- [x] Hoàn thành phạm vi API không gọi ML theo lựa chọn người phụ trách.
- [x] Có router/service/schema, lỗi chung, setup cửa hàng và deadline import.
- [x] Kiểm thử, đo đại diện, kiểm tra đóng gói và tài liệu local.
- [ ] Người phụ trách kiểm tra diff, commit/push và mở PR.
- [ ] `Backend pytest` và `ML pytest` GitHub xanh, PR được người khác duyệt.
- [ ] Sau merge, ghi commit/PR thực tế và đánh dấu BE-07 Xong theo phạm vi đã chốt.

Tiêu đề commit/PR gợi ý: `feat(backend): implement BE-07 core APIs without ML execution`.
