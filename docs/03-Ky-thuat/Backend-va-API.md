# Backend và API

> **Trạng thái ngày 12/11/2026:** API đang có trên `main` tại `ffe2a42`, gồm xử lý nền, công bố snapshot, retry, trạng thái từng run và recommendation. Phạm vi kiểm chứng dùng dữ liệu mẫu. OpenAPI tại `/openapi.json` là nguồn tham chiếu request/response; scenarios bên dưới là thiết kế hoãn triển khai. Xem [bàn giao BE-11](../../FRESYN-backend/BE-11-handoff.md).

**BE-09 (phần Backend):** đã có CORS với `CORS_ORIGINS` JSON array, mặc định
`http://localhost:5173` và `http://127.0.0.1:5173`, không bật credentials.
Cho GET/POST/PUT và Content-Type; CORS bọc cả phản hồi lỗi 500. Origin khác
không được trình duyệt cấp quyền đọc phản hồi. Chưa có Frontend để nghiệm thu
UI E2E; xem [bàn giao BE-09](../../FRESYN-backend/BE-09-handoff.md).

## 1. Backend chịu trách nhiệm gì

| Làm | Không làm |
|---|---|
| Nhận tệp CSV, kiểm tra, lưu. | Không chứa công thức phục hồi, dự báo hay chọn lượng nhập. Gọi `fresyn_ml`. |
| Tạo và theo dõi lượt xử lý (A, B chạy nền). | Không huấn luyện mô hình nghiên cứu trên FreshRetailNet-50K. |
| Lưu và trả kết quả: nhu cầu phục hồi, phân vị, gợi ý. | Không định dạng câu chữ cho người dùng. Trả số và mã cảnh báo, frontend ghép câu. |
| Giữ chi phí dư/thiếu theo từng mặt hàng. | |

## 2. Ba lớp trong `FRESYN-backend/app/`

| Lớp | Thư mục | Trách nhiệm | Quy tắc |
|---|---|---|---|
| **Router** | `app/routers/` | Khai báo đường dẫn, đọc tham số, gọi service, chọn mã trạng thái HTTP. | Không truy vấn cơ sở dữ liệu và không gọi `fresyn_ml` trực tiếp. |
| **Schema** | `app/schemas/` | Lớp Pydantic mô tả request và response. | Là hợp đồng với frontend. Đổi schema là đổi hợp đồng. |
| **Service** | `app/services/` | Nghiệp vụ điều phối: kiểm tra tệp, đọc ghi CSDL, gọi `fresyn_ml`, quản lý lượt xử lý. | Không biết gì về HTTP. Nhận và trả đối tượng Python. |

BE-05 đã triển khai `app/models/`, kết nối tại `app/database.py` và migration trong `alembic/versions/`. Giữ cấu trúc hiện có khi triển khai các service tiếp theo. Xem [bàn giao BE-05](../../FRESYN-backend/BE-05-handoff.md).

Phân chia router trong `app/routers/`:

| Tệp router | Nhóm endpoint |
|---|---|
| `datasets.py` | Tải CSV, đọc dataset và active snapshot, tạo lại lượt, đọc trạng thái từng lượt |
| `products.py` | Danh sách mặt hàng, nhu cầu, hết hàng, chi phí và gợi ý nhập |
| `health.py` | Health kiểm tra PostgreSQL; `GET /health` khai báo trong `app/main.py` |

## 3. Gọi phần học máy

Backend cài `fresyn_ml` như một gói Python và gọi hàm trực tiếp (lý do ở [Kiến trúc hệ thống, mục 3](Kien-truc-he-thong.md#3-backend-gọi-phần-học-máy-thế-nào)). Có ba điểm chạm:

| Điểm chạm | Khi nào | Backend đưa vào | Backend nhận về |
|---|---|---|---|
| **Kiểm tra dữ liệu** | Khi nhận tệp, sau khi đạt phép đo thời gian ở mục 4.2 | Bảng CSV 0.1 đọc dưới dạng chuỗi | Tổng số lỗi và tối đa 100 lỗi chi tiết |
| **Lượt xử lý** | Sau khi tải tệp hợp lệ, chạy nền | Bảng bán hàng theo giờ và theo ngày của bộ dữ liệu, cấu hình mô hình | Bảng nhu cầu phục hồi, bảng phân vị dự báo cho ngày mai, bảng phân vị backtest, thông tin phiên bản, danh sách cảnh báo theo mặt hàng |
| **Quyết định** | Mỗi yêu cầu gợi ý nhập | Dãy phân vị của một mặt hàng, `c_d`, `c_t` | Mức hàng nên có, α, cảnh báo |

`fresyn_ml.data.validate_csv` đã có hàm kiểm tra nội dung. Giao diện cho lượt xử lý và quyết định được mô tả ở [Pipeline học máy](Pipeline-hoc-may.md). Backend chuyển dữ liệu giữa CSDL và DataFrame ở lớp service.

### Vòng đời một lượt xử lý

```mermaid
stateDiagram-v2
    [*] --> queued: tạo lượt mới khi tải hoặc chạy lại
    queued --> running: bắt đầu chạy nền
    queued --> failed: backend khởi động lại trước khi chạy
    running --> succeeded: lưu xong kết quả
    running --> failed: lỗi trong A hoặc B
    running --> failed: backend khởi động lại giữa chừng
    failed --> [*]
    succeeded --> [*]
```

Mỗi lần chạy lại tạo một `run_id` mới cho cùng bộ dữ liệu và giữ nguyên lịch sử lượt trước. Mỗi cửa hàng chỉ có một lượt `queued` hoặc `running` tại một thời điểm. Upload và retry dùng cùng giao dịch khóa hàng `store`, kiểm tra lại run đang xử lý sau khi lấy khóa rồi mới tạo lượt. Yêu cầu gặp run chưa kết thúc trả `409/run_in_progress`, không ghi dataset/run mới; chỉ trả `202` và bắt đầu tác vụ nền sau khi giao dịch nhận lượt đã commit.

ML hiện báo `step` theo `recovery`, `backtest`, `forecast`, `validate`; backend cũng chấp nhận `features` trong contract. Giao dịch xuất bản ghi đủ kết quả hợp lệ của run vẫn `running`, đánh dấu lượt thành công và chuyển cả bộ dữ liệu lẫn lượt chạy đang phục vụ. Nếu thất bại, rollback công bố rồi đánh dấu lượt lỗi bằng giao dịch riêng; cặp bộ/lượt đã xuất bản vẫn hiển thị. Run đã kết thúc không được công bố lại. Chi tiết thứ tự khóa, ràng buộc và phục hồi nằm ở [ERD mục 4.1](Thiet-ke-ERD-PostgreSQL.md#41-giao-thức-nhận-lượt-và-công-bố--đặc-tả-be-04).

API đọc kết quả theo dataset active và `active_run_id`, cố định cặp ID trong cùng phản hồi; không tự chọn run mới nhất hoặc dùng run dở dang làm kết quả phục vụ.

Theo [hợp đồng đầu ra BE-04](Data-Contract-Backend-ML.md#đầu-ra-ml-để-duyệt-schema-be-04), `succeeded` có thể gồm sản phẩm `available`, `fallback` hoặc `unavailable`, kể cả khi mọi sản phẩm đều `unavailable`. Lỗi thực thi hoặc đầu ra vi phạm hợp đồng khiến run `failed`. Không trộn phân vị của lượt cũ vào lượt mới để thay kết quả thiếu.

## 4. Hợp đồng API

Quy ước chung:

- Tiền tố `/api/v1`. Dữ liệu trao đổi là JSON, trừ lúc gửi tệp.
- Ngày theo dạng `YYYY-MM-DD`. Thời điểm theo ISO 8601 có múi giờ.
- Mức phân vị là số thực trong khoảng 0 đến 1 (0,75 chứ không phải 75).
- MVP có một điểm bán nên đường dẫn không chứa mã cửa hàng. Bảng dữ liệu vẫn giữ khóa cửa hàng để mở rộng sau (xem [Lưu trữ dữ liệu](Luu-tru-du-lieu.md)).
- Các con số trong ví dụ dưới đây là **giả định để minh họa**.

### 4.1. Danh sách endpoint

| Phương thức và đường dẫn | Việc làm | Màn hình dùng |
|---|---|---|
| `GET /api/v1/health` | Kiểm tra kết nối CSDL, trả 200 hoặc 503. Giữ `GET /health` để kiểm tra riêng ứng dụng sống. | |
| `POST /api/v1/datasets` | Gửi tệp CSV. Kiểm tra, lưu, tạo lượt xử lý. | 1 |
| `GET /api/v1/datasets/active` | Bộ dữ liệu đang dùng và lượt thành công đã xuất bản của bộ đó. | 1 |
| `GET /api/v1/datasets/{id}` | Trạng thái một bộ dữ liệu và lượt xử lý. | 1 |
| `POST /api/v1/datasets/{id}/runs` | Tạo một lượt mới cho bộ dữ liệu, trả ID mới. | 1 |
| `GET /api/v1/datasets/{id}/runs/{run_id}` | Đọc trạng thái và bước hiện tại của đúng lượt xử lý. | 1 |
| `GET /api/v1/products` | Danh sách mặt hàng kèm tóm tắt. | 2 |
| `GET /api/v1/products/{id}/demand` | Lượng bán quan sát và nhu cầu phục hồi theo ngày. | 3 |
| `GET /api/v1/products/{id}/stockouts` | Thống kê hết hàng theo giờ và theo thứ. | 3 |
| `GET /api/v1/products/{id}/costs` | Chi phí đã lưu. | 4, 5 |
| `PUT /api/v1/products/{id}/costs` | Lưu chi phí. | 4, 5 |
| `GET /api/v1/products/{id}/recommendation` | Mức hàng nên có cho ngày đích. | 4 |
| `GET /api/v1/recommendations` | Đơn nhập: mức hàng nên có của **mọi** mặt hàng theo chi phí đã lưu, một lần gọi. | 4 |
| `GET /api/v1/products/{id}/scenarios` | **Hoãn.** Thiết kế so sánh các phương pháp trên lịch sử. | 5 |

**Phạm vi BE-07 đã triển khai:** health DB, upload/status/active, products,
demand, stockouts và GET/PUT costs. Giữ `/health` chỉ kiểm tra ứng dụng sống.
BE-08 bổ sung recommendation/retry và pipeline nền; scenarios tiếp tục hoãn.
Không có mock ML trong runtime. Dataset GET theo ID trả lượt thử mới nhất; GET active trả
đúng lượt đã công bố, kể cả khi có lần chạy lại mới hơn bị lỗi.

`STORE_ID` cấu hình một cửa hàng đã tạo bằng `python -m app.init_store --name
... --timezone ...`. Thiếu cấu hình trả `503/store_not_configured`, ID chưa có
trả `404/not_found`. Không tự seed cửa hàng khi startup.

### 4.2. Gửi tệp CSV

`POST /api/v1/datasets`, thân yêu cầu dạng `multipart/form-data` với một trường `file`.

Backend kiểm tra kích thước, mã hóa, số dòng/cột và khả năng đọc tệp. `fresyn_ml.data.validate_csv` kiểm tra nội dung theo [CSV 0.1](../02-Du-lieu/Dac-ta-CSV-dau-vao.md). Trước khi bật kiểm tra đồng bộ, đo hai bảng 73.000 dòng, một hợp lệ và một sai hàng loạt, rồi so với giới hạn chờ API. Chi tiết phép đo ban đầu ở [rà soát hợp đồng dữ liệu](../02-Du-lieu/Ra-soat-hop-dong-du-lieu.md).

**Giới hạn BE-06 được người phụ trách chọn ngày 12/11/2026:** tối đa 20 MiB
(`20 × 1024 × 1024` byte), 100.000 dòng dữ liệu không tính header, và 53 cột
theo tập cột CSV 0.1. Giới hạn thời gian chờ API vẫn thuộc BE-07. Bộ đọc phải
giữ nguyên chuỗi và ô trống, không tự đổi mã hay số; không tự sửa header trùng,
bỏ qua dòng trống hoặc bù/cắt ô cho hàng sai số cột. Lỗi cấu trúc/UTF-8 và vượt
giới hạn thuộc `file_rejected`; lỗi nội dung thuộc `csv_invalid`.
BE-06 task 2 đã có service gọi validator ML rồi chuyển đổi kiểu; lỗi lưu trữ
`quantity_out_of_range` cũng dùng payload `csv_invalid` khi triển khai router.
BE-06 task 3 đã có service transaction import DB tại `app.services.csv_import`:
khóa cửa hàng, đối chiếu đơn vị và ghi snapshot/run `queued` cùng giao dịch.
BE-07 đã nối endpoint upload và ánh xạ lỗi Python sang HTTP; BE-08 nộp tác vụ
nền sau response. `202` xác nhận snapshot/run queued đã commit, không xác nhận ML đã chạy.

Người phụ trách chọn `IMPORT_TIMEOUT_SECONDS=120`: ngân sách từ đọc body đến
trước commit. Đọc body có timeout async; các bước CPU/ghi theo lô kiểm tra tại
mốc và truy vấn DB dùng `statement_timeout` theo thời gian còn lại. Hết hạn
được phát hiện trước commit thì rollback, trả `408/import_timeout`. Không ngắt
thread rồi trả lỗi trong khi DB tiếp tục commit; đây không phải hard timeout CPU.
Body multipart giới hạn 20 MiB + 64 KiB envelope, nội dung file vẫn 20 MiB.
Chỉ nhận một trường file, không thêm form field; tên phải có đuôi `.csv`, MIME
không được dùng thay validation nội dung.
BE-10 kiểm tra dấu kết thúc toàn bộ multipart. Body bị cắt trả
`400/file_rejected`, `details.reason=invalid_multipart`, kể cả khi một file
trước đó đã hoàn chỉnh; đóng các file tạm và không ghi snapshot/run.

**Đo cuối BE-06 ngày 12/11/2026:** CSV tổng hợp 73.000 dòng, đủ 53 cột,
10.074.775 byte: trung vị ba lần đọc + validate/adapter hợp lệ 2,592 giây,
tệp sai mọi dòng 0,262 giây (đếm 73.000 lỗi, giữ 100 chi tiết). Một lần import
đầy đủ tới commit mất 28,486 giây, gồm 73.000 hàng ngày và 1.752.000 hàng giờ.
Đây là phép đo local trên cửa hàng mới, không phải timeout hay SLO đã duyệt.
BE-07 phải tính cả bước ghi DB khi chốt giới hạn chờ, không chỉ dựa trên tốc độ
validator. Cách tái lập và giới hạn phép đo ở [bàn giao BE-06](../../FRESYN-backend/BE-06-handoff.md).

Tệp hợp lệ, trả `202 Accepted`:

```json
{
  "dataset_id": 3,
  "run_id": 7,
  "status": "queued",
  "summary": {
    "rows": 12960,
    "products": 6,
    "date_min": "2026-08-14",
    "date_max": "2026-11-11"
  }
}
```

Tệp sai trả `422/csv_invalid`. `total_errors` đếm mọi lỗi, `details` chứa tối đa 100 lỗi đầu.

```json
{
  "error": {
    "code": "csv_invalid",
    "message": "Tệp có 2 lỗi cần sửa.",
    "total_errors": 2,
    "details": [
      { "row": 41, "column": "date", "code": "invalid_date" },
      { "row": 52, "column": "sale_qty", "code": "invalid_quantity" }
    ]
  }
}
```

Khi tệp sai, backend từ chối toàn bộ tệp và giữ nguyên kết quả đang hiển thị.

Sau khi nội dung CSV hợp lệ, Backend kiểm tra đơn vị giữa các lần tải theo [Data Contract](Data-Contract-Backend-ML.md#đơn-vị-sản-phẩm-qua-nhiều-lần-tải--quy-tắc-cho-be-04). Nếu cùng mã đổi đơn vị, trả `409/product_unit_conflict`, không tạo dataset/lượt chạy và giữ nguyên chi phí cùng kết quả đang phục vụ. Đây là lỗi xung đột với dữ liệu đã lưu, khác `422/csv_invalid` hoặc lỗi `inconsistent_unit` trong một tệp. Phản hồi có `total_conflicts` đếm mọi mã xung đột và `details` chứa tối đa 100 mã đầu theo thứ tự `product_code`:

```json
{
  "error": {
    "code": "product_unit_conflict",
    "message": "Đơn vị của mã sản phẩm khác dữ liệu đã công bố. Hãy đối soát mã và đơn vị tại nguồn trước khi tải lại.",
    "total_conflicts": 1,
    "details": [
      { "product_code": "001", "existing_unit": "kg", "incoming_unit": "gói" }
    ]
  }
}
```

### 4.3. Trạng thái lượt xử lý

`GET /api/v1/datasets/{id}`:

```json
{
  "dataset_id": 3,
  "file_name": "ban-hang-thang-11.csv",
  "uploaded_at": "2026-11-11T19:02:11+07:00",
  "run": {
    "run_id": 7,
    "status": "running",
    "step": "forecast",
    "started_at": "2026-11-11T19:02:12+07:00",
    "finished_at": null,
    "error": null
  }
}
```

Frontend hỏi lại endpoint này cho tới khi `status` là `succeeded` hoặc `failed`.

### 4.4. Gợi ý nhập

`GET /api/v1/products/{id}/recommendation?c_d=2000&c_t=6000`

- Có `c_d` và `c_t` trên đường dẫn: tính với hai giá trị đó, **không lưu**. Dùng cho việc xem thử khi người dùng đổi chi phí.
- Không có: dùng chi phí đã lưu của mặt hàng. Nếu chưa lưu, trả phản hồi không có lượng nhập (`recommended_qty` là `null`) nhưng vẫn có dãy phân vị.

```json
{
  "product_id": 12,
  "run_id": 7,
  "target_date": "2026-11-12",
  "unit": "túi",
  "costs": { "c_d": 2000, "c_t": 6000 },
  "alpha": 0.75,
  "recommended_qty": 40.0,
  "quantiles": [
    { "level": 0.50, "value": 36.0 },
    { "level": 0.75, "value": 40.0 },
    { "level": 0.90, "value": 46.5 }
  ],
  "method": "lightgbm_quantile",
  "result_status": "available",
  "warnings": [],
  "assumptions": {
    "carryover_stock": "not_applied",
    "pack_rounding": "not_applied",
    "delivery": "before_opening"
  }
}
```

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `target_date` | ngày | Ngày được dự báo. Hiện là ngày liền sau ngày cuối trong dữ liệu. |
| `unit` | chuỗi | Đơn vị bán bắt buộc của mặt hàng trên bản chụp CSV. |
| `alpha` | số, 0 đến 1 hoặc `null` | Mức phân vị suy ra từ chi phí: `c_t / (c_t + c_d)`; `null` khi không có phân vị hoặc thiếu chi phí hợp lệ. |
| `recommended_qty` | số ≥ 0 hoặc `null` | “Mức hàng nên có cho ngày …” theo `target_date`, cùng đơn vị bán. Giả định giao trước giờ mở cửa, chưa trừ tồn và chưa làm tròn theo quy cách. |
| `quantiles` | mảng | Dãy phân vị dự báo đã lưu, tăng dần theo `level`. Ví dụ rút gọn còn ba mức. |
| `method` | chuỗi hoặc `null` | `lightgbm_quantile` hoặc `moving_average_7` (phương pháp chính, ML chọn mỗi lượt theo backtest) hoặc `fallback_baseline` khi có dự báo; `null` khi `unavailable`. |
| `result_status` | chuỗi | `available`, `fallback` hoặc `unavailable` của sản phẩm trong lượt phục vụ. |
| `warnings` | mảng mã | Ví dụ `short_history`, `alpha_clamped`, `missing_stockout_signal`, `insufficient_forecast_data`. Danh sách đầy đủ do `fresyn_ml` định nghĩa. |
| `assumptions` | đối tượng | Nói rõ những quy tắc **chưa** được áp dụng, để giao diện hiển thị trung thực. |

### 4.4a. Đơn nhập cho cả cửa hàng

`GET /api/v1/recommendations` (thêm ngày 13/11/2026)

Trả gợi ý của mọi mặt hàng trong cặp dataset/run đang phục vụ, **chỉ theo chi phí đã lưu** (không có tham số xem thử). Giao diện dùng cho bảng "Đơn nhập" và để in hoặc xuất CSV; xem [Giao diện người dùng, mục 4.6](Giao-dien-nguoi-dung.md).

```json
{
  "dataset_id": 3,
  "run_id": 7,
  "target_date": "2026-11-12",
  "assumptions": { "carryover_stock": "not_applied", "pack_rounding": "not_applied", "delivery": "before_opening" },
  "items": [
    {
      "product_id": 12, "product_code": "CA-CHUA", "name": "Cà chua", "unit": "kg",
      "costs": { "c_d": 2000, "c_t": 6000 }, "alpha": 0.75, "recommended_qty": 40.0,
      "method": "lightgbm_quantile", "result_status": "available", "warnings": []
    },
    {
      "product_id": 13, "product_code": "RAU-MUONG", "name": null, "unit": "bó",
      "costs": null, "alpha": null, "recommended_qty": null,
      "method": "moving_average_7", "result_status": "available", "warnings": []
    }
  ]
}
```

- Mỗi dòng bằng đúng kết quả của `GET /api/v1/products/{id}/recommendation` không có `c_d`, `c_t` (cùng logic C trong `fresyn_ml`). Khác biệt duy nhất là không trả dãy phân vị.
- Chưa lưu chi phí: `costs`, `alpha`, `recommended_qty` là `null`, `method` vẫn cho biết dự báo đã có. `unavailable`: `method` là `null`.
- Sắp theo mã hàng. Lỗi dùng cùng mã như `GET /api/v1/products` (`not_found`, `run_not_ready`, `run_failed`).


Yêu cầu này phải trả nhanh: chỉ đọc dãy phân vị đã lưu và gọi mô-đun C.

Nếu sản phẩm `unavailable` trong lượt đã công bố, trả `200` với `quantiles: []`, `recommended_qty: null`, `alpha: null`, `method: null` và cảnh báo nguyên nhân. Đây là kết quả thiếu đã được xử lý, không phải `run_failed`; không gọi C khi không có phân vị. Nếu chỉ thiếu chi phí, giữ phân vị và phương pháp đã có, `recommended_qty` và `alpha` là `null`.

### 4.5. Lưu chi phí

`PUT /api/v1/products/{id}/costs` với thân `{ "c_d": 2000, "c_t": 6000 }`. Cả hai phải là số hữu hạn lớn hơn 0, nếu không trả `422` với mã `cost_invalid`.

BE-07 nhận JSON numbers (không nhận boolean, chuỗi, `null` hoặc trường thừa).
Lưu theo `numeric(20,4)`, half-up; giá trị tròn thành 0 hoặc vượt 16 chữ số phần
nguyên bị từ chối bằng `cost_invalid`. GET khi chưa lưu trả `costs: null`,
`updated_at: null`; PUT upsert theo product, khóa store trước khi đối chiếu
snapshot active/đơn vị, không tạo run mới. Số thập phân trả qua JSON number;
DB vẫn dùng Decimal, frontend cần lưu ý giới hạn độ chính xác của JSON/JavaScript.

### 4.6. So sánh kịch bản

`GET /api/v1/products/{id}/scenarios?c_d=2000&c_t=6000`

```json
{
  "product_id": 12,
  "run_id": 7,
  "costs": { "c_d": 2000, "c_t": 6000 },
  "alpha": 0.75,
  "backtest_days": 7,
  "methods": [
    {
      "method": "lightgbm_quantile_recovered",
      "forecast_error": { "mae": 3.1, "wape": 0.09, "bias": -0.4 },
      "uncensored_days": { "days": 5, "over_rate": 0.6, "under_rate": 0.4, "total_cost": 38000 },
      "censored_days": { "days": 2, "over_rate": 0.5, "under_rate": 0.5, "total_cost": 21000 }
    },
    {
      "method": "moving_average_7",
      "forecast_error": { "mae": 5.4, "wape": 0.15, "bias": -2.2 },
      "uncensored_days": { "days": 5, "over_rate": 0.2, "under_rate": 0.8, "total_cost": 71000 },
      "censored_days": { "days": 2, "over_rate": 0.0, "under_rate": 1.0, "total_cost": 44000 }
    }
  ]
}
```

Kết quả tách hai nhóm ngày theo đúng [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md): `uncensored_days` là ngày còn hàng cả ngày (lượng bán là nhu cầu thật), `censored_days` là ngày có hết hàng (nhu cầu là ước lượng). Sai số dự báo chỉ tính trên nhóm đầu.

Hai baseline trung bình 7 ngày và cùng ngày tuần trước dùng phân vị sai số lịch sử để tạo dãy phân vị. Khi thiếu lịch sử, trả trạng thái thiếu kết quả và báo tỷ lệ ngày so sánh được. Quy tắc thời gian và lưới chung nằm ở [Phương pháp cơ sở](../04-Thuc-nghiem/Phuong-phap-co-so.md).

### 4.7. Danh sách, nhu cầu và cờ hết hàng trong BE-07

- Products trả `{dataset_id, run_id, products}`; mỗi sản phẩm có mã/tên/đơn vị,
  số ngày quan sát, ngày đầu/cuối, `result_status`, `warnings` của đúng run.
- Demand trả `{dataset_id, run_id, product_id, unit, days}` theo ngày tăng dần;
  có `observed_qty`, `recovered_qty`, `stockout_hours`, `is_censored`, `method`.
  Thiếu đầu ra A giữ `null`, không suy ra 0 hoặc tự phục hồi.
  BE-08 suy ra `stockout_hours` từ cờ giờ trong khung `selling_hours` lưu trong
  metadata của đúng run đang phục vụ. Đủ mọi cờ mới trả tổng (kể cả 0); thiếu
  cờ/hàng giờ hoặc chưa xác minh khung bán thì null. Không đổi snapshot chung.
- Stockouts trả múi giờ cửa hàng, `by_hour` (0–23), `by_weekday` (0=thứ Hai,
  6=Chủ nhật). Mỗi nhóm có `known_count`, `stockout_count`, `unknown_count` và
  `stockout_rate=stockout_count/known_count`, hoặc `null` khi không có cờ biết.
  Bản ghi giờ vắng được tính chưa biết. Thống kê toàn bộ cờ CSV không đồng nghĩa
  với nhãn còn hàng cả ngày trong khung bán; nhãn đó vẫn do ML xác minh.
- Các phản hồi cố định cặp dataset/run từ một truy vấn. Sản phẩm không thuộc
  snapshot active hoặc thuộc cửa hàng khác trả 404; không lấy bản chưa công bố.

## 5. Định dạng lỗi

Mọi lỗi trả cùng một khuôn **[Đề xuất]**:

```json
{ "error": { "code": "run_not_ready", "message": "Dữ liệu đang được xử lý.", "details": null } }
```

- `code`: mã cố định để frontend rẽ nhánh. Không đổi theo ngôn ngữ.
- `message`: câu tiếng Việt hiển thị được cho người dùng.
- `details`: thông tin thêm, có thể là `null`.

| Tình huống | Mã HTTP | `code` |
|---|---|---|
| Tệp không phải CSV, sai mã hóa ký tự hoặc quá lớn | 400 hoặc 413 | `file_rejected` |
| Tệp đọc được nhưng sai cột, sai kiểu, trùng khóa | 422 | `csv_invalid` |
| Mã sản phẩm đổi đơn vị so với bản chụp đã công bố cần đối chiếu | 409 | `product_unit_conflict` |
| Chi phí không hợp lệ | 422 | `cost_invalid` |
| Mặt hàng hoặc bộ dữ liệu không tồn tại | 404 | `not_found` |
| Hỏi kết quả khi lượt xử lý chưa xong | 409 | `run_not_ready` |
| Hỏi kết quả khi lượt xử lý đã thất bại | 409 | `run_failed` |
| Gửi tệp mới khi một lượt đang chạy | 409 | `run_in_progress` |
| Hết ngân sách import trước commit | 408 | `import_timeout` |
| Chưa cấu hình STORE_ID | 503 | `store_not_configured` |
| Health DB chưa kết nối được | 503 | `database_unavailable` |
| Request/path/body sai định dạng ngoài trường hợp chi phí | 422 | `request_invalid` |
| Lỗi không lường trước | 500 | `internal_error` |

Lỗi 500 không trả chi tiết kỹ thuật hoặc giá trị CSV ra ngoài. Middleware HTTP
ghi loại ngoại lệ rồi thay bằng ngoại lệ có thông báo cố định, bỏ chuỗi nguyên
nhân trước khi Starlette ném lại cho Uvicorn. Server vẫn ghi traceback của ngoại
lệ đã thay; không ghi SQL/parameters/thông báo ngoại lệ gốc. Áp dụng cả lỗi tác
vụ nền HTTP sau khi response đã gửi; không gửi response lần hai. Không thay
đổi xử lý cancellation hoặc lỗi startup/lifespan ngoài HTTP.

`product_code` vượt 1.024 byte UTF-8 sau trim trả `422/csv_invalid`, chi tiết
`{row, column: "product_code", code: "product_code_too_long"}` trước khi ghi.
Xem [CSV Contract](../02-Du-lieu/Dac-ta-CSV-dau-vao.md).

## 6. Trường hợp cần chú ý

| Trường hợp | Cách xử lý dự kiến |
|---|---|
| Tải tệp hoặc chạy lại khi cùng cửa hàng đã có lượt chờ/đang chạy | Trả `409/run_in_progress`. |
| Backend khởi động lại giữa chừng | Ghi `failed` cho lượt chờ hoặc đang chạy của tiến trình đã dừng. Chạy lại tạo ID mới. |
| Lượt xử lý thất bại | Bộ dữ liệu trước đó (nếu có) vẫn là bộ đang dùng. Người dùng không mất kết quả cũ. |
| Một mặt hàng không đủ lịch sử | Lượt xử lý vẫn thành công. Mặt hàng đó dùng cách tính dự phòng và mang cảnh báo. Xem [Pipeline học máy, mục 9](Pipeline-hoc-may.md#9-khi-không-đủ-dữ-liệu). |
| Tệp chỉ có doanh số ngày | Nhận dữ liệu ngày hợp lệ, giữ trạng thái hết hàng chưa biết. ML trả cảnh báo nếu thiếu tín hiệu để phục hồi. [Mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md). |
| α nằm ngoài dãy phân vị đã lưu | Mô-đun C lấy mức gần nhất và trả cảnh báo `alpha_clamped`. |

## 7. Điểm tích hợp

- **Với frontend:** tài liệu OpenAPI do FastAPI sinh là nguồn tham chiếu chính khi đã có mã. Tài liệu này chỉ giữ thiết kế và quy ước.
- **Với `fresyn_ml`:** ba điểm chạm ở mục 3. Người làm backend và người làm ML cần thống nhất tên cột của các DataFrame trao đổi trước khi viết.
- **Với cơ sở dữ liệu:** xem [Lưu trữ dữ liệu](Luu-tru-du-lieu.md).

## 8. Cách kiểm chứng

Xem [Kiểm thử và triển khai](Kiem-thu-va-trien-khai.md). Tối thiểu cho backend: mỗi endpoint có một bài kiểm thử cho trường hợp đúng và một cho mỗi mã lỗi ở mục 5.

## 9. Giới hạn đã chốt cho BE-07

- CSV tối đa 20 MiB, 100.000 dòng dữ liệu và 53 cột; body multipart tối đa 20 MiB + 64 KiB.
- Ngân sách import 120 giây với các mốc kiểm tra và rollback trước commit như mục 4; không phải cơ chế ngắt CPU tức thì.
- Giữ `/health` và bổ sung `/api/v1/health` có kiểm tra cơ sở dữ liệu.

### Cập nhật tích hợp BE-08

`GET /api/v1/datasets/{dataset_id}/runs/{run_id}` theo dõi đúng một lượt, tránh
nhầm với retry mới nhất. Upload/retry chỉ nộp tác vụ sau commit và sau response
202. Startup giữ advisory lock theo STORE_ID, phục hồi queued/running của đúng
store rồi mới nhận HTTP; một tiến trình API mỗi store. Thiếu runtime trả
`503/pipeline_unavailable`. Run lỗi lưu mã an toàn, không trả exception gốc.
Recommendation đọc cặp active một lần và gọi C trên phân vị đã lưu; query cần
cả hai chi phí dương/hữu hạn hoặc bỏ cả hai để dùng chi phí đã lưu.
Phép tính α chuẩn hóa hai chi phí trước khi cộng để không tràn số với preview
rất lớn; chi phí bằng nhau luôn cho α=0,5 trong phạm vi số hữu hạn được nhận.
Runtime kiểm tra quyền giữ khóa ở biên nhận việc, trong giao dịch upload/retry,
tại mốc tiến độ và trước công bố dưới khóa store. Mất owner thì từ chối việc
mới bằng 503, rollback yêu cầu chưa commit, không tự nối lại hoặc ghi từ runtime
cũ. Cần restart; owner mới phục hồi run dở dang. ML đang tính chỉ dừng tại mốc
kiểm tra tiếp theo, không có ngắt CPU tức thì.
Scenarios vẫn hoãn; xem [bàn giao BE-08](../../FRESYN-backend/BE-08-handoff.md).
