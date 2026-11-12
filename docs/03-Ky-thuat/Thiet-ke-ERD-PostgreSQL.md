# Đề xuất ERD PostgreSQL cho FRESYN

> **Trạng thái ngày 11/11/2026.** Nhóm đã chốt quy tắc dữ liệu và vòng đời cho MVP một cửa hàng. ERD 11 bảng dưới đây là bản thiết kế để Backend và ML duyệt theo ca sử dụng ở mục 5 trước khi viết migration.
>
> Phạm vi: dữ liệu vận hành cho MVP một cửa hàng. Đây là bản chi tiết hóa và điều chỉnh [ERD sơ bộ](Luu-tru-du-lieu.md#2-sơ-đồ-quan-hệ-dự-kiến), không tự thay đổi trạng thái các [quyết định kỹ thuật](Quyet-dinh-ky-thuat.md).

## 1. Nguồn và yêu cầu

| ID | Yêu cầu | Nguồn |
|---|---|---|
| R1 | Một cửa hàng, nhiều mặt hàng; nhập lịch sử từ CSV. | [Tổng quan](../01-Tong-quan/Tong-quan-du-an.md), [Giao diện](Giao-dien-nguoi-dung.md) |
| R2 | Lưu lượng bán theo ngày, theo giờ và trạng thái hàng khi có; tách không biết khỏi còn hàng. | [Mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md), [Pipeline](Pipeline-hoc-may.md) |
| R3 | Theo dõi tệp, lượt xử lý, tiến độ, lỗi; chỉ công bố kết quả khi chạy thành công. | [Backend](Backend-va-API.md), [Lưu trữ](Luu-tru-du-lieu.md) |
| R4 | Truy xuất nhu cầu phục hồi và phân vị theo mặt hàng, ngày và lượt chạy. Ngày không phục hồi được có giá trị thiếu. | [Mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md), [Mô-đun B](Mo-dun-B-Du-bao-nhu-cau.md) |
| R5 | Lưu phân vị cho dự báo và backtest; đổi chi phí không cần chạy lại mô hình. Chỉ số sai số và mô phỏng phải phân biệt ngày bị che khuất. | [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md), [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md) |
| R6 | Giữ chi phí dư/thiếu theo sản phẩm giữa các bộ dữ liệu; hai chi phí dương. | [Backend](Backend-va-API.md#45-lưu-chi-phí), [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md) |
| R7 | Lưu đủ nguồn gốc để truy vết: tệp, phiên bản mã, cấu hình và metadata ML. Dữ liệu nghiên cứu và tệp mô hình không cần đưa toàn bộ vào DB. | [Pipeline](Pipeline-hoc-may.md#6-lưu-nạp-mô-hình-và-phiên-bản), [Lưu trữ](Luu-tru-du-lieu.md) |
| R8 | Không tự thiết kế đăng nhập, tồn kho, nhà cung cấp, đơn đặt hàng hoặc quản lý nhiều cửa hàng trong MVP. | [Bảo mật](Bao-mat.md), [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md#5-từ-mức-hàng-nên-có-tới-lượng-phải-đặt) |

Hợp đồng đầu vào ở [CSV 0.1](../02-Du-lieu/Dac-ta-CSV-dau-vao.md). Hình dạng dữ liệu trao đổi và các quy tắc cần đối chiếu trước khi ghi nằm ở [Data Contract](Data-Contract-Backend-ML.md).

## 2. Sơ đồ quan hệ đề xuất

Sơ đồ thể hiện quan hệ chính; khóa ghép và ràng buộc đầy đủ nằm ở mục 3–4. Dấu `o` là có thể không có bản ghi, `|` là đúng một, `{` là nhiều.

```mermaid
erDiagram
    STORE ||--o{ DATASET : uploads
    STORE ||--o{ PRODUCT : owns
    DATASET ||--o{ DATASET_PRODUCT : contains
    PRODUCT ||--o{ DATASET_PRODUCT : appears_in
    DATASET_PRODUCT ||--o{ SALES_DAILY : records
    SALES_DAILY ||--o{ SALES_HOURLY : breaks_down
    DATASET ||--o{ PIPELINE_RUN : processed_by
    PIPELINE_RUN ||--o{ RUN_PRODUCT : evaluates
    DATASET_PRODUCT ||--o{ RUN_PRODUCT : included_in
    RUN_PRODUCT ||--o{ RECOVERED_DEMAND : produces
    SALES_DAILY ||--o{ RECOVERED_DEMAND : observed_on
    RUN_PRODUCT ||--o{ FORECAST_QUANTILE : produces
    PRODUCT ||--o| COST_SETTING : has

    STORE {
        bigint id PK
        text name
    }
    DATASET {
        bigint id PK
        bigint store_id FK
        text file_name
        text file_sha256
        boolean is_active
        bigint active_run_id FK
        timestamptz uploaded_at
    }
    PRODUCT {
        bigint id PK
        bigint store_id FK
        text external_code
    }
    DATASET_PRODUCT {
        bigint dataset_id PK,FK
        bigint product_id PK,FK
        bigint store_id FK
        text name
        text unit
    }
    SALES_DAILY {
        bigint dataset_id PK,FK
        bigint product_id PK,FK
        date sales_date PK
        numeric sale_qty
    }
    SALES_HOURLY {
        bigint dataset_id PK,FK
        bigint product_id PK,FK
        date sales_date PK,FK
        smallint hour PK
        numeric sale_qty
        boolean is_stockout
    }
    PIPELINE_RUN {
        bigint id PK
        bigint dataset_id FK
        text status
        text step
        timestamptz started_at
        timestamptz finished_at
    }
    RUN_PRODUCT {
        bigint run_id PK,FK
        bigint product_id PK,FK
        bigint dataset_id FK
        text result_status
        jsonb warnings
    }
    RECOVERED_DEMAND {
        bigint run_id PK,FK
        bigint product_id PK,FK
        date sales_date PK,FK
        bigint dataset_id FK
        numeric recovered_qty
        boolean is_censored
    }
    FORECAST_QUANTILE {
        bigint run_id PK,FK
        bigint product_id PK,FK
        date target_date PK
        text kind PK
        text method PK
        numeric quantile_level PK
        numeric value
        date forecast_origin_date
        bigint dataset_id FK
    }
    COST_SETTING {
        bigint product_id PK,FK
        numeric cost_over
        numeric cost_under
        timestamptz updated_at
    }
```

`DATASET_PRODUCT` giữ tên/đơn vị theo từng bản chụp, còn `PRODUCT` giữ danh tính ổn định để không mất chi phí. `RUN_PRODUCT` đảm bảo lượt chạy chỉ tạo kết quả cho sản phẩm thuộc bộ dữ liệu của chính lượt đó, và lưu cảnh báo ngay cả khi không có dự báo. Đây là hai bổ sung so với sơ đồ sơ bộ, cần nhóm duyệt.

## 3. Từ điển bảng dự kiến

Dùng `bigint` cho định danh, `timestamptz` cho thời điểm và `date` cho ngày theo lịch cửa hàng. Lượng bán đọc dưới dạng số thập phân, lưu `numeric(20,6)` với quy tắc làm tròn half-up. Đối soát các giá trị gốc trước khi làm tròn, sau đó kiểm tra lại sau khi lưu theo [Data Contract](Data-Contract-Backend-ML.md). Kiểu dự kiến của chi phí là `numeric(20,4)`, mức phân vị là `numeric(7,6)`. Kiểm tra miền giá trị và tính hữu hạn trước khi chuyển đổi.

### `store` — cửa hàng

| Cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `id` | bigint PK | Định danh cửa hàng. |
| `name` | text NOT NULL | Tên. |
| `timezone` | text NOT NULL | Múi giờ IANA của ngày kinh doanh; giá trị cụ thể cần nhóm xác nhận, không mặc định theo máy chủ. |
| `created_at` | timestamptz NOT NULL | Thời điểm tạo. |

MVP dự kiến một cửa hàng; có bảng này không có nghĩa đã hỗ trợ phân quyền hay nhiều cửa hàng.

### `dataset` — một bản chụp CSV đã qua kiểm tra

| Cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `id` | bigint PK | Định danh bộ dữ liệu. |
| `store_id` | bigint NOT NULL FK → `store.id` | Cửa hàng sở hữu. |
| `file_name` | text NOT NULL | Tên gốc để hiển thị, không dùng làm đường dẫn lưu. |
| `file_sha256` | char(64) NOT NULL | SHA-256 của nội dung gốc; nhận diện trùng, không mặc định cấm tải lại. |
| `file_storage_key` | text NULL | Khóa kho tệp do hệ thống sinh, không phải đường dẫn người dùng nhập; có thể thiếu nếu tệp hết hạn/mất. |
| `row_count` | bigint NOT NULL | Số dòng dữ liệu CSV sau khi đọc; chưa khẳng định là số dòng bảng ngày hay giờ. |
| `date_min`, `date_max` | date NOT NULL | Ngày đầu/cuối trong dữ liệu được chấp nhận. |
| `uploaded_at` | timestamptz NOT NULL | Thời điểm tiếp nhận. |
| `is_active` | boolean NOT NULL | Bộ đang phục vụ; ban đầu `false`. |
| `active_run_id` | bigint NULL | Lượt thành công đã xuất bản của bộ. FK ghép `(active_run_id, id)` trỏ tới `pipeline_run(id, dataset_id)`. Bộ mới chưa có kết quả giữ `NULL`. |

Ràng buộc `row_count > 0`, `date_min <= date_max`; `UNIQUE(id, store_id)` cho khóa ngoại ghép. **Partial unique index** trên `store_id WHERE is_active` bảo đảm tối đa một bộ active trên mỗi cửa hàng, không bắt buộc lúc nào cũng có.

Thêm `CHECK (NOT is_active OR active_run_id IS NOT NULL)`: bộ active phải có lượt phục vụ, còn bộ chưa từng công bố được giữ `active_run_id = NULL`. Bộ không còn active vẫn giữ con trỏ tới lượt đã công bố gần nhất của chính bộ đó. FK ghép chỉ bảo đảm lượt thuộc đúng bộ, không bảo đảm `status = 'succeeded'`; service kiểm tra trạng thái và kết quả trong giao dịch công bố ở mục 4.1.

Quan hệ `dataset.active_run_id` và `pipeline_run.dataset_id` tạo vòng FK. Khi triển khai migration, tạo hai bảng rồi bổ sung FK từ dataset tới run. Khi nhập, tạo dataset với `is_active = false`, `active_run_id = NULL`, sau đó tạo run; không cần trì hoãn kiểm tra FK để ghi dữ liệu theo trình tự này.

### `product` và `dataset_product` — danh tính và ảnh chụp mặt hàng

| Bảng.cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `product.id` | bigint PK | ID ổn định qua các lần tải. |
| `product.store_id` | bigint NOT NULL FK → `store.id` | Cửa hàng. |
| `product.external_code` | text NOT NULL | Mã mặt hàng do nguồn cung cấp. `UNIQUE(store_id, external_code)` và `UNIQUE(id, store_id)`. Giữ mã dạng chuỗi theo CSV 0.1, kể cả số 0 ở đầu. |
| `dataset_product.dataset_id` | bigint NOT NULL | Phần PK và FK ghép tới dataset. |
| `dataset_product.product_id` | bigint NOT NULL | Phần PK và FK ghép tới product. |
| `dataset_product.store_id` | bigint NOT NULL | Cho phép ép dataset và product thuộc cùng cửa hàng. |
| `dataset_product.name` | text NULL | Tên tại thời điểm tải. Nếu thiếu, giao diện hiển thị mã. |
| `dataset_product.unit` | text NOT NULL | Đơn vị tại thời điểm tải. Giá trị `normalized` dành cho dữ liệu nghiên cứu. |
| `dataset_product.category` | text NULL | Nhóm hàng nếu có và được đặc tả. |

PK `(dataset_id, product_id)`. FK `(dataset_id, store_id) → dataset(id, store_id)` và `(product_id, store_id) → product(id, store_id)`. Không tự xem cùng tên là cùng sản phẩm. Theo [quy tắc đơn vị qua nhiều lần tải](Data-Contract-Backend-ML.md#đơn-vị-sản-phẩm-qua-nhiều-lần-tải--quy-tắc-cho-be-04), Backend từ chối toàn bộ bản chụp bằng `409/product_unit_conflict` khi mã đổi đơn vị so với bộ đang phục vụ; nếu mã vắng trong bộ đó, đối chiếu các bản chụp từng được công bố có chứa mã. Đây là kiểm tra giữa các bản chụp tại service, không được bảo đảm chỉ bằng FK/unique hiện có. Giữ danh tính và chi phí cũ; đổi đơn vị thực sự hoặc tái sử dụng mã cho mặt hàng khác cần đối soát và cấp mã nguồn mới trong MVP.

### `sales_daily` và `sales_hourly` — quan sát bất biến theo bộ

| Bảng.cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `sales_daily.dataset_id`, `product_id`, `sales_date` | bigint, bigint, date NOT NULL | PK `(dataset_id, product_id, sales_date)`; `(dataset_id, product_id)` FK → `dataset_product`. |
| `sales_daily.sale_qty` | numeric(20,6) NOT NULL | Lượng bán quan sát cả ngày, ≥ 0. |
| `sales_daily.stockout_hours` | smallint NULL | Tổng trong khung bán đã xác định khi các cờ trong khung đều biết. Với mẫu FreshRetailNet đã kiểm tra dùng 06–21. Nếu thiếu bằng chứng, giữ `NULL`. |
| `sales_hourly.dataset_id`, `product_id`, `sales_date`, `hour` | bigint, bigint, date, smallint NOT NULL | PK `(dataset_id, product_id, sales_date, hour)`; ba cột đầu FK → `sales_daily`. `hour` 0–23 theo múi giờ cửa hàng. |
| `sales_hourly.sale_qty` | numeric(20,6) NULL | Giá trị đã biết ≥ 0. Khi CSV chỉ có cờ giờ, giữ `NULL`. |
| `sales_hourly.is_stockout` | boolean NULL | Cờ CSV `1` → hết, `0` → còn, ô trống → chưa biết. |

Nếu chỉ có dữ liệu ngày, bảng giờ có thể rỗng. CSV có thể chứa riêng 24 lượng bán, riêng 24 cờ, hoặc cả hai. Khi đủ 24 lượng bán, đối soát tổng giờ với ngày trước làm tròn theo chênh lệch tuyệt đối tối đa `0.000001`; sau khi lưu `numeric(20,6)` theo half-up, dùng biên đối soát `0.0000135` theo [Data Contract](Data-Contract-Backend-ML.md). Biên sau lưu không thay thế kiểm tra trên số thập phân gốc của tệp. Với POS, xác minh cách ghi giờ bán và cờ hết hàng khi khảo sát.

**Triển khai BE-08:** import vẫn để `sales_daily.stockout_hours=NULL` để giữ
snapshot bất biến. API Demand suy ra trường cùng tên từ `sales_hourly` và
khung bán trong metadata của đúng run đang phục vụ; đủ cờ mới có tổng, thiếu
cờ/khung bán giữ null. Không ghi tổng phụ thuộc cấu hình run ngược vào snapshot
chung. Không thay kiểu cột, khóa hoặc migration.

### `pipeline_run` và `run_product` — lượt xử lý và kết quả theo mặt hàng

| Bảng.cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `pipeline_run.id` | bigint PK | Định danh **một lần thử**; chạy lại tạo ID mới. |
| `pipeline_run.dataset_id` | bigint NOT NULL FK → `dataset.id` | Đầu vào của lần thử. Thêm `UNIQUE(id, dataset_id)` để tạo FK ghép. |
| `pipeline_run.status` | text NOT NULL | `queued`, `running`, `succeeded`, `failed`. |
| `pipeline_run.step` | text NULL | `recovery`, `features`, `forecast`, `backtest` khi chạy; danh sách là đề xuất. |
| `pipeline_run.created_at`, `started_at`, `finished_at` | timestamptz NOT NULL, NULL, NULL | Thời điểm tạo, bắt đầu và kết thúc. |
| `pipeline_run.error_code` | text NULL | Mã lỗi an toàn cho người dùng; chi tiết kỹ thuật ở log được kiểm soát. |
| `pipeline_run.code_version`, `config_hash` | text NULL | Commit và mã băm cấu hình khi có; không dùng để khôi phục cấu hình nếu không lưu nội dung. |
| `pipeline_run.metadata` | jsonb NULL | Cấu hình, seed, phiên bản thư viện, đặc trưng và lưới phân vị; schema/phiên bản metadata cần ML duyệt, không chứa secret. |
| `pipeline_run.model_storage_key` | text NULL | Tham chiếu artifact; không bắt buộc để đọc phân vị đã lưu. |
| `run_product.run_id`, `product_id` | bigint NOT NULL | PK `(run_id, product_id)`. |
| `run_product.dataset_id` | bigint NOT NULL | FK ghép `(run_id, dataset_id)` → `pipeline_run(id, dataset_id)` và `(dataset_id, product_id)` → `dataset_product`. Có `UNIQUE(run_id, dataset_id, product_id)` để kết quả tham chiếu. |
| `run_product.result_status` | text NOT NULL | CHECK thuộc `available`, `fallback`, `unavailable`; trạng thái dự báo phục vụ ngày kế tiếp theo [hợp đồng đầu ra BE-04](Data-Contract-Backend-ML.md#đầu-ra-ml-để-duyệt-schema-be-04), không phải trạng thái phục hồi A. |
| `run_product.warnings` | jsonb NOT NULL | Mảng mã cảnh báo bền vững theo lượt/mặt hàng, mặc định `[]`; ví dụ `short_history`. Cảnh báo theo yêu cầu như `alpha_clamped` tính lúc trả lời. |

Mỗi lần chạy lại tạo `pipeline_run.id` mới, giữ lịch sử lượt trước. Lượt thành công hoặc thất bại đã kết thúc. Quy tắc đồng thời và chọn kết quả phục vụ ở mục 4.

Ghi một `run_product` cho mọi sản phẩm trong bản chụp khi công bố, kể cả sản phẩm không có phân vị. `available` dùng phương pháp chính, `fallback` dùng `fallback_baseline`; cả hai phải có đủ lưới `tomorrow`. `unavailable` phải có cảnh báo và không có phân vị `tomorrow`, nhưng có thể còn kết quả backtest. Kiểm tra đủ sản phẩm, lưới, mối quan hệ trạng thái/kết quả và cấu trúc mảng cảnh báo thuộc service; CHECK trạng thái đơn lẻ không bảo đảm các điều kiện giữa nhiều hàng/bảng. Lượt hoàn tất hợp lệ vẫn `succeeded` nếu một phần hoặc mọi sản phẩm `unavailable`.

### `recovered_demand` — đầu ra A

| Cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `run_id`, `product_id`, `sales_date` | bigint, bigint, date NOT NULL | PK `(run_id, product_id, sales_date)`. |
| `dataset_id` | bigint NOT NULL | Cùng với `run_id`, `product_id` FK → `run_product`; cùng `product_id`, `sales_date` FK → `sales_daily`. |
| `recovered_qty` | numeric(20,6) NULL | Nhu cầu ước lượng; NULL nghĩa là không phục hồi được. |
| `is_censored` | boolean NULL | Có bị che khuất hay không; NULL nghĩa là không đủ tín hiệu để biết. |
| `method` | text NOT NULL | Phương pháp thực tế hoặc lý do không phục hồi theo quy ước ML. |

Lượng quan sát lấy từ `sales_daily.sale_qty`, tránh hai bản sao không nhất quán. Khi có giá trị, `recovered_qty ≥ sales_daily.sale_qty`; khi xác nhận không bị che khuất, kết quả bằng lượng quan sát. Hai điều kiện so sánh giữa bảng phải kiểm tra khi ghi trong giao dịch hoặc bằng cơ chế DB đã được nhóm chọn; `CHECK` thông thường trên một hàng không đủ. Không biến `NULL` thành 0. Nếu thiếu tín hiệu, UI và backtest phải thể hiện chưa biết, không âm thầm xếp vào nhóm không che khuất.

### `forecast_quantile` — đầu ra B

| Cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `run_id`, `product_id`, `target_date` | bigint, bigint, date NOT NULL | Lượt, mặt hàng và ngày đích. |
| `dataset_id` | bigint NOT NULL | Cùng `run_id`, `product_id` FK → `run_product`. |
| `kind` | text NOT NULL | `tomorrow` hoặc `backtest`, giới hạn bằng CHECK theo đặc tả BE-04. |
| `method` | text NOT NULL | Mã phương pháp thực tế, kể cả fallback. |
| `quantile_level` | numeric(7,6) NOT NULL | Mức phân vị trong khoảng **(0, 1)**; lưới cụ thể chưa quyết. |
| `value` | numeric(20,6) NOT NULL | Nhu cầu dự báo không âm, cùng đơn vị sản phẩm. |
| `forecast_origin_date` | date NOT NULL | Ngày cuối mà đầu vào được phép biết khi tạo dự báo; phải trước `target_date`. MVP dùng mốc kết thúc ngày theo lịch cửa hàng; cần xác minh lại giờ chốt đơn với POS thật. |

PK `(run_id, product_id, target_date, kind, method, quantile_level)`. Giữ một origin cho mỗi tổ hợp lượt/sản phẩm/ngày đích/loại/phương pháp trong MVP; service kiểm tra các hàng phân vị cùng nhóm có cùng origin. Nếu cần nhiều origin hoặc nhiều lần huấn luyện cho cùng ngày phải duyệt mở rộng khóa. CHECK `kind IN ('tomorrow', 'backtest')`, `0 < quantile_level AND quantile_level < 1`, `value >= 0` và `forecast_origin_date < target_date`. Với `tomorrow`, `target_date = dataset.date_max + 1`, origin là `dataset.date_max` cho cả bộ và chỉ có một phương pháp phục vụ mỗi sản phẩm/lượt. Với `backtest` ngày T, origin là T−1 và ngày đích khớp dữ liệu lịch sử dùng đánh giá. Lưới đầy đủ theo metadata, origin thống nhất, thứ tự không giảm và không rò rỉ tương lai là kiểm tra theo nhóm/ML, không được tuyên bố là đã bảo đảm bởi PK. Kiểm tra hữu hạn và không âm cả trước khi chuyển số và sau khi làm tròn.

### `cost_setting` — chi phí hiện tại

| Cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `product_id` | bigint PK, FK → `product.id` | Tối đa một cặp chi phí hiện tại cho mặt hàng. |
| `cost_over`, `cost_under` | numeric(20,4) NOT NULL | Tương ứng `c_d`, `c_t`; hữu hạn và > 0, cùng tiền tệ và cùng đơn vị bán. |
| `updated_at` | timestamptz NOT NULL | Lần cập nhật cuối. |

Chỉ lưu cặp chi phí dương do người dùng đặt. Xem thử chi phí và so sánh kịch bản dùng phân vị đã lưu. Không chuyển chi phí cũ sang danh tính mới khi đổi đơn vị hoặc tái sử dụng mã; áp dụng quy tắc đối soát tại `product`/`dataset_product` ở trên. Trên dữ liệu `normalized`, kết quả chỉ có ý nghĩa trong kịch bản mô phỏng.

## 4. Bất biến, giao dịch và vận hành

1. **Toàn vẹn cùng cửa hàng/bộ:** dùng các FK ghép nêu ở trên, không chỉ kiểm tra từng ID riêng lẻ. Mỗi bản ghi giờ phải có ngày tương ứng; kết quả A phải trỏ đúng ngày bán của cùng bộ và đúng sản phẩm có trong lượt chạy. Forecast ngày mai không bắt buộc có hàng bán ngày đích.
2. **Nhập và xuất bản.** CSV là một bản chụp đầy đủ. Khi nhập hợp lệ, tạo bộ chưa active và lượt `queued`. Chỉ công bố sau khi ghi đủ kết quả hợp lệ; giao dịch và cách rollback theo mục 4.1. Nếu chạy lại trên bộ đang active, chỉ đổi lượt phục vụ sau khi ghi đủ kết quả. Thất bại giữ nguyên bộ và lượt đã xuất bản.
3. **Lượt đang xử lý.** Mỗi cửa hàng có tối đa một lượt `queued` hoặc `running`. Mọi đường tạo lượt, kể cả upload và retry, dùng cùng giao thức khóa ở mục 4.1. Đây là bất biến do service thực thi; partial unique index của dataset không ngăn hai run cùng chạy. Nếu backend khởi động lại, đánh dấu thất bại các lượt dở dang của tiến trình đã dừng.
4. **Đọc kết quả.** Đọc bộ có `is_active` rồi theo `active_run_id` đến lượt thành công của đúng bộ đó; không lấy lượt có thời điểm tạo mới nhất để thay thế. Trong một phản hồi, lấy cặp dataset/run bằng cùng truy vấn rồi dùng cố định hai ID cho mọi truy vấn kết quả tiếp theo, tránh trộn kết quả khi có công bố đồng thời. Theo dõi tiến độ của lượt đang chạy bằng ID riêng. Nếu chưa từng công bố thành công, không có bộ phục vụ; không tự chọn bộ chưa hoàn tất.
5. **Phân vị và backtest.** So sánh phương pháp theo cùng ngày, nguồn nhu cầu và lưới phân vị. Tách ngày có nhu cầu quan sát được, ngày có phục hồi và ngày thiếu tín hiệu. Hai baseline điểm dùng sai số lịch sử theo [Phương pháp cơ sở](../04-Thuc-nghiem/Phuong-phap-co-so.md).
6. **Chỉ mục dự kiến:** ngoài PK/unique: `pipeline_run(dataset_id, created_at DESC)` cho lịch sử; `forecast_quantile(run_id, product_id, kind, target_date, method, quantile_level)` cho tra cứu; PK theo ngày/giờ phục vụ lịch sử một sản phẩm. Đo `EXPLAIN` trên dữ liệu đại diện trước khi thêm hoặc giữ chỉ mục trùng lặp.
7. **Xóa và lưu giữ:** mặc định đề xuất `RESTRICT/NO ACTION` cho quan hệ cha/con để tránh xóa nhầm lịch sử, không xóa dây chuyền tự động. Thời hạn giữ, quy trình xóa có chủ đích cả DB, kho tệp và backup cần được chốt trước dữ liệu thật. Lưu tệp ngoài DB không cùng giao dịch ACID: cần cơ chế dọn tệp mồ côi khi ghi DB lỗi và xử lý tệp thiếu.
8. **Quyền và dữ liệu thật:** schema với `store_id` không tạo cách ly truy cập. Chưa có đăng nhập; không đưa dữ liệu thật lên bản công khai chưa có kiểm soát truy cập. Không lưu CSV không liên quan, thông tin khách mua, đường dẫn do người dùng chọn hay secret vào metadata/log.

### 4.1. Giao thức nhận lượt và công bố — đặc tả BE-04

Các bước dưới đây là đặc tả cần triển khai và kiểm thử trên PostgreSQL, chưa phải bằng chứng cơ chế đã hoạt động.

**Cập nhật triển khai 12/11/2026:** BE-06 đã triển khai đường nhận upload
(khóa store, đọc lại run dở dang, đối chiếu đơn vị, ghi snapshot/run queued cùng
giao dịch). Kiểm thử PostgreSQL đã bao phủ upload/upload cạnh tranh và rollback
khi ghi lỗi. Retry, nhận tác vụ, công bố và phục hồi vẫn thuộc BE-08, chưa được
chứng minh bởi các test import. Xem [bàn giao BE-06](../../FRESYN-backend/BE-06-handoff.md).

**Nhận upload hoặc retry:**

1. Đọc tệp và kiểm tra nội dung trước giao dịch nhận lượt. Mở giao dịch ở mức `READ COMMITTED`, khóa hàng `store` tương ứng bằng `SELECT ... FOR UPDATE`.
2. Sau khi lấy được khóa, dùng truy vấn mới tìm mọi run `queued/running` qua dataset thuộc cửa hàng. Nếu có, kết thúc giao dịch và trả `409/run_in_progress`; không tạo dataset/run mới. Yêu cầu tới sau phải kiểm tra lại sau khi lấy khóa, không dùng kết quả đọc trước khi chờ khóa.
3. Với upload, đối chiếu đơn vị với dữ liệu đã công bố trong chính giao dịch này, rồi ghi toàn bộ bản chụp, dataset chưa active và run `queued`. Với retry, xác nhận dataset thuộc cửa hàng và tạo run có ID mới. Commit trước khi khởi chạy tác vụ nền; mọi lỗi trước commit rollback toàn bộ phần ghi DB của yêu cầu.
4. Tác vụ chỉ chuyển `queued → running` một lần bằng cập nhật có điều kiện; chỉ tác vụ chuyển trạng thái thành công mới được chạy ML. Thực hiện ML ngoài giao dịch và không giữ khóa cửa hàng trong thời gian tính toán.

**Công bố kết quả:**

1. Kiểm tra đầu ra ML theo Data Contract. Mở giao dịch, khóa hàng `store` rồi hàng run theo cùng thứ tự ở mọi đường ghi trạng thái; xác nhận run vẫn `running` và thuộc đúng dataset/cửa hàng. Run đã kết thúc không được công bố lại.
2. Ghi đủ `run_product`, kết quả A/B và metadata hợp lệ, rồi đánh dấu run `succeeded`, đặt `finished_at`. Tiêu chí đủ kết quả theo sản phẩm phải khớp hợp đồng đầu ra ML; không suy ra thành công chỉ từ việc hàm ML đã trả về.
3. Cập nhật `dataset.active_run_id` sang run vừa thành công. Nếu đổi dataset, tắt `is_active` của bộ cũ trước khi bật bộ mới để không vi phạm partial unique index. Nếu chạy lại trên bộ active, chỉ đổi con trỏ lượt phục vụ. Giữ con trỏ đã công bố trên bộ cũ để truy vết.
4. Commit tất cả thay đổi một lần. Độc giả thấy cặp cũ hoặc cặp mới đã hoàn chỉnh, không thấy trạng thái trung gian của giao dịch. Nếu bất kỳ bước nào lỗi, rollback toàn bộ giao dịch công bố; sau rollback, dùng giao dịch riêng theo cùng thứ tự khóa để đánh dấu run chưa kết thúc là `failed`, ghi mã lỗi an toàn và `finished_at`. Không sửa con trỏ phục vụ hoặc xóa kết quả cũ trong đường xử lý lỗi.

Nếu tiến trình chết sau khi nhận lượt hoặc giữa lúc công bố, cơ chế phục hồi của MVP phải đánh dấu `queued/running` thuộc tiến trình đã dừng là `failed` trước khi nhận lượt mới. Không đổi run `succeeded/failed` đã kết thúc; kết quả trả về muộn của tác vụ đã bị đánh dấu lỗi không được công bố. Khi ghi DB chưa thực hiện được, giữ run chưa kết thúc để phục hồi sau, không mở lượt mới bằng cách bỏ qua kiểm tra.

## 5. Duyệt ERD trước migration

Backend và ML đối chiếu 11 bảng theo một luồng trên giấy trước khi duyệt schema. Khi có migration, dùng lại luồng này làm ca kiểm thử tích hợp.

1. Tải một CSV hợp lệ. Kiểm tra cửa hàng, bộ dữ liệu, danh tính sản phẩm và tên/đơn vị trên bản chụp (`store`, `dataset`, `product`, `dataset_product`). Thử mã có số 0 ở đầu, thiếu tên, cùng mã/cùng đơn vị và mã mới. Cùng mã đổi đơn vị phải từ chối toàn bộ bản chụp, không tạo dataset/lượt chạy hay sửa chi phí; thử cả mã vắng ở bộ active nhưng có trong bộ từng công bố. Kiểm tra khác biệt chữ hoa/thường của đơn vị và mã nguồn mới có chi phí riêng. Chỉ đổi tên không tự tạo danh tính mới.
2. Đọc lại dữ liệu ngày và giờ (`sales_daily`, `sales_hourly`). Đối chiếu một ngày có 24 số lẻ sau làm tròn. Trong một tệp khác, thử chỉ có doanh số ngày hoặc có cờ giờ mà thiếu bán giờ.
3. Chạy và xem dự báo (`pipeline_run`, `run_product`, `recovered_demand`, `forecast_quantile`). Kiểm tra cảnh báo cho ngày thiếu tín hiệu và truy ngược được phân vị dự báo/backtest tới lượt sinh ra nó. Đối chiếu các ca phương pháp chính, fallback, unavailable, backtest và đầu ra sai hợp đồng trong [Data Contract](Data-Contract-Backend-ML.md#đầu-ra-ml-để-duyệt-schema-be-04); xác nhận có trạng thái cho mọi sản phẩm và không dùng lại phân vị lượt cũ để lấp kết quả thiếu của lượt mới.
4. Thay chi phí (`cost_setting`), đọc lại phân vị của cùng lượt để tính mức hàng nên có cho ngày đích.
5. Tải bộ mới rồi để lượt xử lý lỗi. Kiểm tra vẫn đọc đúng kết quả cũ. Chạy lại tạo ID mới. Khi triển khai BE-05 và các service tương ứng, kiểm thử các ca sau trên PostgreSQL:
   - DB từ chối dataset active có con trỏ NULL, con trỏ sang run của dataset khác và hai dataset active của cùng cửa hàng. Tạo dataset chưa active rồi tạo run phải hợp lệ dù có vòng FK.
   - Upload/upload, upload/retry và retry/retry đồng thời chỉ nhận một run khi hai yêu cầu cạnh tranh trong cùng thời gian xử lý; yêu cầu còn lại nhận `409/run_in_progress`, không ghi dataset/run dở dang.
   - Tác vụ chỉ được nhận một lần; run `failed/succeeded` không được công bố lại. Run chưa hoàn tất không được service chọn làm lượt phục vụ.
   - Chèn lỗi sau khi ghi kết quả, sau khi đổi con trỏ và sau khi tắt bộ cũ nhưng trước commit: toàn bộ công bố rollback, cặp cũ cùng chi phí giữ nguyên; trạng thái lỗi được ghi bằng giao dịch riêng.
   - Công bố lần đầu, đổi bộ và chạy lại bộ active đều thành công theo đúng trình tự. Đọc đồng thời không trộn dataset/run trong cùng phản hồi; trường hợp chưa có kết quả thành công không trả bộ dở dang.
   - Khởi động lại khi có run dở dang: phục hồi trạng thái lỗi rồi mới nhận lượt mới; kết quả đến muộn không thay thế bộ/lượt đang phục vụ.

Ghi kết quả rà soát tập bảng, khóa, kiểu dữ liệu và ràng buộc giao dịch vào BE-04. Khi schema đã được nhóm duyệt, chuyển sang models, migration và kiểm thử trên PostgreSQL. Metadata tái lập, cách lưu giữ/xóa tệp và chính sách dữ liệu thật cần hoàn thiện theo giai đoạn tương ứng.
