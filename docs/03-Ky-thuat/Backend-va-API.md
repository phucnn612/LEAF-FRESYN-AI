# Backend và API

> **Trạng thái:** phần lớn là thiết kế đề xuất. **[Đã triển khai]** chỉ có nền: `FRESYN-backend/app/main.py` có một endpoint `GET /health`, cùng `app/config.py` và `app/database.py`. `routers/`, `schemas/`, `services/` chỉ có `__init__.py` rỗng, nên **chưa có endpoint nghiệp vụ nào tồn tại.** FastAPI là **[Kế hoạch]** của nhóm. Mọi đường dẫn, tên trường và mã lỗi dưới đây là **[Đề xuất]** để frontend và backend có cùng một điểm bắt đầu, và sẽ đổi khi viết mã.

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

Kho mã chưa có thư mục cho mô hình cơ sở dữ liệu và migration. **[Đề xuất]** thêm `app/db/` (kết nối, mô hình bảng) và thư mục migration khi làm tới phần lưu trữ. Xem [Lưu trữ dữ liệu](Luu-tru-du-lieu.md).

Phân chia router **[Đề xuất]**:

| Tệp router | Nhóm endpoint |
|---|---|
| `datasets.py` | Tải tệp, trạng thái lượt xử lý |
| `products.py` | Danh sách mặt hàng, nhu cầu, hết hàng |
| `recommendations.py` | Gợi ý nhập, chi phí, so sánh kịch bản |
| `health.py` | Kiểm tra hệ thống sống |

## 3. Gọi phần học máy

Backend cài `fresyn_ml` như một gói Python và gọi hàm trực tiếp (lý do ở [Kiến trúc hệ thống, mục 3](Kien-truc-he-thong.md#3-backend-gọi-phần-học-máy-thế-nào)). Có ba điểm chạm:

| Điểm chạm | Khi nào | Backend đưa vào | Backend nhận về |
|---|---|---|---|
| **Kiểm tra dữ liệu** | Khi nhận tệp, chạy đồng bộ | Bảng bán hàng đã đọc từ tệp | Danh sách lỗi theo dòng, cột và mã lỗi; rỗng nếu hợp lệ |
| **Lượt xử lý** | Sau khi tải tệp hợp lệ, chạy nền | Bảng bán hàng theo giờ và theo ngày của bộ dữ liệu, cấu hình mô hình | Bảng nhu cầu phục hồi, bảng phân vị dự báo cho ngày mai, bảng phân vị backtest, thông tin phiên bản, danh sách cảnh báo theo mặt hàng |
| **Quyết định** | Mỗi yêu cầu gợi ý hoặc so sánh kịch bản | Dãy phân vị của một mặt hàng, `c_d`, `c_t` | Lượng nhập, α, cảnh báo |

Tên hàm cụ thể chưa có vì chưa có mã. Giao diện gọi dự kiến được mô tả ở [Pipeline học máy, mục 8](Pipeline-hoc-may.md#8-giao-diện-gọi-từ-backend). Backend chuyển dữ liệu giữa bảng CSDL và DataFrame ở lớp service, `fresyn_ml` không đọc ghi CSDL.

### Vòng đời một lượt xử lý

```mermaid
stateDiagram-v2
    [*] --> queued: tệp hợp lệ, đã lưu
    queued --> running: bắt đầu chạy nền
    running --> succeeded: lưu xong kết quả
    running --> failed: lỗi trong A hoặc B
    running --> failed: backend khởi động lại giữa chừng
    failed --> queued: người dùng bấm chạy lại
    succeeded --> [*]
```

Khi `running`, lượt xử lý có thêm trường `step` cho biết đang ở bước nào: `recovery`, `features`, `forecast`, `backtest`. Kết quả chỉ được coi là dùng được khi trạng thái là `succeeded`. Ghi kết quả của một lượt vào CSDL phải trọn vẹn: hoặc đủ hết, hoặc không có gì.

## 4. Hợp đồng API

Quy ước chung **[Đề xuất]**:

- Tiền tố `/api/v1`. Dữ liệu trao đổi là JSON, trừ lúc gửi tệp.
- Ngày theo dạng `YYYY-MM-DD`. Thời điểm theo ISO 8601 có múi giờ.
- Mức phân vị là số thực trong khoảng 0 đến 1 (0,75 chứ không phải 75).
- MVP có một điểm bán nên đường dẫn không chứa mã cửa hàng. Bảng dữ liệu vẫn giữ khóa cửa hàng để mở rộng sau (xem [Lưu trữ dữ liệu](Luu-tru-du-lieu.md)).
- Các con số trong ví dụ dưới đây là **giả định để minh họa**.

### 4.1. Danh sách endpoint

| Phương thức và đường dẫn | Việc làm | Màn hình dùng |
|---|---|---|
| `GET /api/v1/health` | Báo backend sống và nối được CSDL. **Hiện mã có `GET /health`**: chỉ báo backend sống, chưa kiểm tra CSDL và chưa có tiền tố `/api/v1`. | |
| `POST /api/v1/datasets` | Gửi tệp CSV. Kiểm tra, lưu, tạo lượt xử lý. | 1 |
| `GET /api/v1/datasets/active` | Bộ dữ liệu đang dùng và lượt xử lý mới nhất của nó. | 1 |
| `GET /api/v1/datasets/{id}` | Trạng thái một bộ dữ liệu và lượt xử lý. | 1 |
| `POST /api/v1/datasets/{id}/runs` | Chạy lại lượt xử lý sau khi thất bại. | 1 |
| `GET /api/v1/products` | Danh sách mặt hàng kèm tóm tắt. | 2 |
| `GET /api/v1/products/{id}/demand` | Lượng bán quan sát và nhu cầu phục hồi theo ngày. | 3 |
| `GET /api/v1/products/{id}/stockouts` | Thống kê hết hàng theo giờ và theo thứ. | 3 |
| `GET /api/v1/products/{id}/costs` | Chi phí đã lưu. | 4, 5 |
| `PUT /api/v1/products/{id}/costs` | Lưu chi phí. | 4, 5 |
| `GET /api/v1/products/{id}/recommendation` | Gợi ý nhập cho ngày mai. | 4 |
| `GET /api/v1/products/{id}/scenarios` | So sánh các phương pháp trên lịch sử. | 5 |

### 4.2. Gửi tệp CSV

`POST /api/v1/datasets`, thân yêu cầu dạng `multipart/form-data` với một trường `file`.

Kiểm tra tệp chạy **đồng bộ** trong yêu cầu này, để người dùng biết ngay tệp có dùng được không. Backend tự kiểm tra an toàn tệp (kích thước, mã hóa, đọc được). Quy tắc về nội dung do nhóm dữ liệu và ML chốt và viết thành một hàm trong `fresyn_ml`; backend gọi hàm đó rồi chuyển kết quả thành phản hồi lỗi (đề xuất [QĐ-11](Quyet-dinh-ky-thuat.md)). Danh sách cột và quy tắc kiểm tra thuộc [Đặc tả CSV đầu vào](../02-Du-lieu/Dac-ta-CSV-dau-vao.md) và [Kiểm tra chất lượng dữ liệu](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md). Hai tài liệu đó còn rỗng, nên backend chưa thể viết phần kiểm tra cho tới khi chúng được chốt.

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

Tệp sai, trả `422` theo định dạng lỗi ở mục 5, với `details` liệt kê từng lỗi:

```json
{
  "error": {
    "code": "csv_invalid",
    "message": "Tệp có 2 lỗi cần sửa.",
    "details": [
      { "row": 41, "column": "ngay", "problem": "invalid_date", "value": "31/02/2026" },
      { "row": null, "column": "trang_thai_het_hang", "problem": "missing_column" }
    ]
  }
}
```

Tên cột trong ví dụ là giả định. Khi tệp sai, **không lưu gì** và bộ dữ liệu đang dùng không đổi.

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
  "warnings": [],
  "assumptions": {
    "carryover_stock": "not_applied",
    "pack_rounding": "not_applied"
  }
}
```

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `target_date` | ngày | Ngày được dự báo. Hiện là ngày liền sau ngày cuối trong dữ liệu. |
| `unit` | chuỗi | Đơn vị bán của mặt hàng, lấy từ dữ liệu. Có thể là `null`. |
| `alpha` | số, 0 đến 1 | Mức phân vị suy ra từ chi phí: `c_t / (c_t + c_d)`. |
| `recommended_qty` | số ≥ 0 hoặc `null` | Mức hàng nên có cho ngày mai, cùng đơn vị với lượng bán. Chưa trừ tồn, chưa làm tròn. |
| `quantiles` | mảng | Dãy phân vị dự báo đã lưu, tăng dần theo `level`. Ví dụ rút gọn còn ba mức. |
| `method` | chuỗi | `lightgbm_quantile` hoặc `fallback_baseline` khi mặt hàng không đủ dữ liệu. |
| `warnings` | mảng mã | Ví dụ `short_history`, `alpha_clamped`, `no_stockout_signal`. Danh sách đầy đủ do `fresyn_ml` định nghĩa. |
| `assumptions` | đối tượng | Nói rõ những quy tắc **chưa** được áp dụng, để giao diện hiển thị trung thực. |

Yêu cầu này phải trả nhanh: chỉ đọc dãy phân vị đã lưu và gọi mô-đun C.

### 4.5. Lưu chi phí

`PUT /api/v1/products/{id}/costs` với thân `{ "c_d": 2000, "c_t": 6000 }`. Cả hai phải là số hữu hạn lớn hơn 0, nếu không trả `422` với mã `cost_invalid`.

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

**[Chưa quyết định]** Các phương pháp cơ sở chỉ cho một con số dự báo, không cho dãy phân vị. Để áp "cùng quy tắc chọn lượng nhập" cho mọi phương pháp như kế hoạch yêu cầu, cần một cách biến dự báo điểm thành phân vị. Cách này chưa được đặc tả, và thuộc về [Phương pháp cơ sở](../04-Thuc-nghiem/Phuong-phap-co-so.md) (còn rỗng).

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
| Chi phí không hợp lệ | 422 | `cost_invalid` |
| Mặt hàng hoặc bộ dữ liệu không tồn tại | 404 | `not_found` |
| Hỏi kết quả khi lượt xử lý chưa xong | 409 | `run_not_ready` |
| Hỏi kết quả khi lượt xử lý đã thất bại | 409 | `run_failed` |
| Gửi tệp mới khi một lượt đang chạy | 409 | `run_in_progress` |
| Lỗi không lường trước | 500 | `internal_error` |

Lỗi 500 không được trả chi tiết kỹ thuật (đường dẫn tệp, câu truy vấn) ra ngoài. Chi tiết ghi vào nhật ký của backend.

## 6. Trường hợp cần chú ý

| Trường hợp | Cách xử lý dự kiến |
|---|---|
| Hai tệp gửi gần như cùng lúc | Chỉ cho một lượt xử lý chạy tại một thời điểm. Tệp thứ hai nhận `run_in_progress`. |
| Backend khởi động lại khi lượt đang chạy | Lúc khởi động, đánh dấu mọi lượt còn `running` thành `failed`. |
| Lượt xử lý thất bại | Bộ dữ liệu trước đó (nếu có) vẫn là bộ đang dùng. Người dùng không mất kết quả cũ. |
| Một mặt hàng không đủ lịch sử | Lượt xử lý vẫn thành công. Mặt hàng đó dùng cách tính dự phòng và mang cảnh báo. Xem [Pipeline học máy, mục 9](Pipeline-hoc-may.md#9-khi-không-đủ-dữ-liệu). |
| Tệp không có thông tin hết hàng theo giờ | **[Chưa quyết định]** Xem [Mô-đun A, mục 7](Mo-dun-A-Phuc-hoi-nhu-cau.md#7-khi-không-đủ-dữ-liệu). |
| α nằm ngoài dãy phân vị đã lưu | Mô-đun C lấy mức gần nhất và trả cảnh báo `alpha_clamped`. |

## 7. Điểm tích hợp

- **Với frontend:** tài liệu OpenAPI do FastAPI sinh là nguồn tham chiếu chính khi đã có mã. Tài liệu này chỉ giữ thiết kế và quy ước.
- **Với `fresyn_ml`:** ba điểm chạm ở mục 3. Người làm backend và người làm ML cần thống nhất tên cột của các DataFrame trao đổi trước khi viết.
- **Với cơ sở dữ liệu:** xem [Lưu trữ dữ liệu](Luu-tru-du-lieu.md).

## 8. Cách kiểm chứng

Xem [Kiểm thử và triển khai](Kiem-thu-va-trien-khai.md). Tối thiểu cho backend: mỗi endpoint có một bài kiểm thử cho trường hợp đúng và một cho mỗi mã lỗi ở mục 5.

## 9. Vấn đề còn bỏ ngỏ

- Đặc tả cột CSV và quy tắc kiểm tra (thuộc `02-Du-lieu`).
- Tải tệp mới thay hay nối dữ liệu cũ ([QĐ-07](Quyet-dinh-ky-thuat.md)).
- Giới hạn kích thước tệp.
- Endpoint health: giữ `/health` như mã hiện có, hay chuyển sang `/api/v1/health` có kiểm tra cơ sở dữ liệu như đề xuất. Người phụ trách backend quyết định.
- Có cần đăng nhập không ([Bảo mật](Bao-mat.md)).
- Cách biến dự báo điểm của phương pháp cơ sở thành phân vị.
