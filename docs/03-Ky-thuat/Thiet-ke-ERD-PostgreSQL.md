# Đề xuất ERD PostgreSQL cho FRESYN

> **Trạng thái: bản thảo để nhóm thảo luận, chưa được phê duyệt và chưa triển khai.** Không dùng tài liệu này làm bằng chứng schema đã tồn tại. Không tạo migration hay CRUD cho tới khi nhóm thống nhất, đặc biệt về CSV, khóa sản phẩm và vòng đời lượt xử lý.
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

**Cập nhật nguồn:** [Đặc tả CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md), [Từ điển dữ liệu](../02-Du-lieu/Tu-dien-du-lieu.md), [Kiểm tra chất lượng](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md) và [Data Contract](Data-Contract-Backend-ML.md) đã có bản đề xuất/khảo sát ở nhánh làm việc. Xem mục tác động ERD trong Data Contract trước khi duyệt; dữ liệu POS thật và cách đưa dự báo điểm về phân vị vẫn chưa xác minh. Tên và kiểu cột bên dưới là **đề xuất nội bộ**, không phải hợp đồng CSV đã duyệt. Một số mô tả hiện trạng trong docs cũ (backend rỗng) đã lỗi thời; repo hiện có backend tối thiểu, nhưng chưa có schema nghiệp vụ.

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

**Quy ước:** `bigint` định danh sinh tự động; `timestamptz` cho thời điểm, lưu/truyền có múi giờ; `date` cho ngày bán theo lịch cửa hàng. `NOT NULL` là bắt buộc; `NULL` là chưa biết/không áp dụng. Kiểu và độ chính xác số là đề xuất cần chốt theo CSV và nhóm ML. Số lượng dùng `numeric(20,6)`, chi phí `numeric(20,4)`, mức phân vị `numeric(7,6)`; nếu ML cần độ chính xác khác phải sửa trước migration. Chuyển đổi từ float ML cần chính sách làm tròn xác định và kiểm tra giá trị hữu hạn, tránh NaN/infinity. Các mức phân vị lưu đúng tối đa 6 chữ số thập phân.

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

Ràng buộc `row_count > 0`, `date_min <= date_max`; `UNIQUE(id, store_id)` cho khóa ngoại ghép. **Partial unique index** trên `store_id WHERE is_active` bảo đảm tối đa một bộ active trên mỗi cửa hàng, không bắt buộc lúc nào cũng có.

### `product` và `dataset_product` — danh tính và ảnh chụp mặt hàng

| Bảng.cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `product.id` | bigint PK | ID ổn định qua các lần tải. |
| `product.store_id` | bigint NOT NULL FK → `store.id` | Cửa hàng. |
| `product.external_code` | text NOT NULL | Mã mặt hàng do nguồn cung cấp. `UNIQUE(store_id, external_code)` và `UNIQUE(id, store_id)`. Quy tắc chuẩn hóa mã cần nhóm chốt. |
| `dataset_product.dataset_id` | bigint NOT NULL | Phần PK và FK ghép tới dataset. |
| `dataset_product.product_id` | bigint NOT NULL | Phần PK và FK ghép tới product. |
| `dataset_product.store_id` | bigint NOT NULL | Cho phép ép dataset và product thuộc cùng cửa hàng. |
| `dataset_product.name` | text NOT NULL | Tên tại thời điểm tải; tên trong CSV cần xác nhận. |
| `dataset_product.unit` | text NULL | Đơn vị tại thời điểm tải, thiếu nếu không biết. |
| `dataset_product.category` | text NULL | Nhóm hàng nếu có và được đặc tả. |

PK `(dataset_id, product_id)`. FK `(dataset_id, store_id) → dataset(id, store_id)` và `(product_id, store_id) → product(id, store_id)`. Không tự xem cùng tên là cùng sản phẩm. Nếu mã bị tái sử dụng, đổi đơn vị hay thay đổi ý nghĩa, cần quy tắc đối soát trước khi giữ lại chi phí; không ngầm chuyển chi phí sang sản phẩm khác.

### `sales_daily` và `sales_hourly` — quan sát bất biến theo bộ

| Bảng.cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `sales_daily.dataset_id`, `product_id`, `sales_date` | bigint, bigint, date NOT NULL | PK `(dataset_id, product_id, sales_date)`; `(dataset_id, product_id)` FK → `dataset_product`. |
| `sales_daily.sale_qty` | numeric(20,6) NOT NULL | Lượng bán quan sát cả ngày, ≥ 0. |
| `sales_daily.stockout_hours` | smallint NULL | Số giờ hết hàng **đã biết**; khoảng tính cụ thể chưa chốt. Không điền 0 khi thiếu tín hiệu. |
| `sales_hourly.dataset_id`, `product_id`, `sales_date`, `hour` | bigint, bigint, date, smallint NOT NULL | PK `(dataset_id, product_id, sales_date, hour)`; ba cột đầu FK → `sales_daily`. `hour` 0–23 theo múi giờ cửa hàng. |
| `sales_hourly.sale_qty` | numeric(20,6) NOT NULL | Lượng bán giờ, ≥ 0; vẫn có thể dương khi giờ đó hết hàng giữa chừng. |
| `sales_hourly.is_stockout` | boolean NULL | `true` = có hết hàng theo quy ước nội bộ, `false` = biết còn hàng, `NULL` = không biết. Ánh xạ giá trị gốc cần xác minh. |

`stockout_hours` nếu có nằm trong 0–24, nhưng chưa thể ràng buộc bằng tổng cờ giờ cho tới khi biết khung giờ và độ đầy đủ. Bảng giờ có thể rỗng cho dữ liệu chỉ theo ngày; không giả định đủ 24 dòng. Quy tắc tổng giờ bằng ngày, xử lý ngày đổi giờ/múi giờ, giờ đóng cửa, dữ liệu thiếu và khuyến mãi/ngày lễ phải theo đặc tả CSV sau khi chốt. Các biến bối cảnh chưa có cột cụ thể, không lưu tùy tiện mọi cột lạ.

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
| `run_product.result_status` | text NOT NULL | Đề xuất `available`, `fallback`, `unavailable`; ý nghĩa và thời điểm ghi cần ML thống nhất. |
| `run_product.warnings` | jsonb NOT NULL | Mảng mã cảnh báo bền vững theo lượt/mặt hàng, mặc định `[]`; ví dụ `short_history`. Cảnh báo theo yêu cầu như `alpha_clamped` tính lúc trả lời. |

Một lần thử mới khi retry giữ lịch sử rõ ràng, khác sơ đồ trạng thái `failed → queued` trong tài liệu cũ; **đây là lựa chọn cần nhóm duyệt**. `started_at`/`finished_at` và chuyển trạng thái phải được kiểm tra theo vòng đời; không cho đổi `succeeded` tùy tiện. Thông tin thời gian, mã lỗi và trạng thái sản phẩm phải nhất quán. Ràng buộc số lượt chạy đồng thời và phục hồi sau restart ở mục 4.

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
| `kind` | text NOT NULL | Đề xuất `tomorrow` hoặc `backtest`. |
| `method` | text NOT NULL | Mã phương pháp thực tế, kể cả fallback. |
| `quantile_level` | numeric(7,6) NOT NULL | Mức phân vị trong khoảng **(0, 1)**; lưới cụ thể chưa quyết. |
| `value` | numeric(20,6) NOT NULL | Nhu cầu dự báo không âm, cùng đơn vị sản phẩm. |
| `forecast_origin_date` | date NOT NULL | Ngày cuối mà đầu vào được phép biết khi tạo dự báo; phải trước `target_date`. Mốc chính xác trong ngày vẫn cần ML/cửa hàng chốt. |

PK `(run_id, product_id, target_date, kind, method, quantile_level)`. Theo thiết kế tạm, mỗi lượt/phương pháp/ngày đích chỉ có một origin; nếu cần nhiều origin hoặc nhiều lần huấn luyện cho cùng ngày phải mở rộng khóa. `tomorrow` dự kiến `target_date = dataset.date_max + 1`, nhưng phải xác nhận dữ liệu các mặt hàng kết thúc cùng ngày hay không; quy tắc này không thể ép bằng `CHECK` một hàng. Với `backtest`, ngày đích cần khớp dữ liệu lịch sử dùng đánh giá. Lưới đủ mức, thứ tự không giảm và không rò rỉ tương lai là kiểm tra theo nhóm/ML, không được tuyên bố là đã bảo đảm bởi PK. Kiểm tra hữu hạn và không âm cả trước khi chuyển số.

### `cost_setting` — chi phí hiện tại

| Cột | Kiểu / null | Ý nghĩa |
|---|---|---|
| `product_id` | bigint PK, FK → `product.id` | Tối đa một cặp chi phí hiện tại cho mặt hàng. |
| `cost_over`, `cost_under` | numeric(20,4) NOT NULL | Tương ứng `c_d`, `c_t`; hữu hạn và > 0, cùng tiền tệ và cùng đơn vị bán. |
| `updated_at` | timestamptz NOT NULL | Lần cập nhật cuối. |

Không tạo hàng mặc định khi người dùng chưa nhập; xem thử chi phí không ghi vào đây. Tiền tệ, đơn vị, thay đổi đơn vị bán và nhu cầu lưu lịch sử thay đổi chi phí chưa chốt. Chưa tạo bảng gợi ý: C tính theo yêu cầu từ phân vị và chi phí hiện tại; nếu cần kiểm toán quyết định từng lần thì phải thêm thiết kế riêng.

## 4. Bất biến, giao dịch và vận hành

1. **Toàn vẹn cùng cửa hàng/bộ:** dùng các FK ghép nêu ở trên, không chỉ kiểm tra từng ID riêng lẻ. Mỗi bản ghi giờ phải có ngày tương ứng; kết quả A phải trỏ đúng ngày bán của cùng bộ và đúng sản phẩm có trong lượt chạy. Forecast ngày mai không bắt buộc có hàng bán ngày đích.
2. **Nhập và xuất bản:** dữ liệu CSV không hợp lệ không được thay bộ active. Với phương án bản chụp đầy đủ [QĐ-07], nhập hợp lệ tạo bộ chưa active và lượt `queued`. Khi thành công, lưu kết quả, đổi lượt sang `succeeded`, hủy active cũ rồi bật active mới **trong cùng giao dịch**. Thất bại/rollback giữ bộ cũ. Khóa hàng cửa hàng hoặc cơ chế tương đương cùng partial unique index tránh hai lượt xuất bản đồng thời. Nếu cần duyệt trước khi active thì phải đổi luồng này.
3. **Lượt đang xử lý:** tài liệu đề xuất chỉ một lượt toàn hệ thống chạy tại một thời điểm; nhóm cần chốt có cấm cả `queued` hay chỉ `running`, và phạm vi toàn hệ thống hay theo cửa hàng. Khóa/advisory lock hoặc partial unique index tương ứng phải giải quyết race condition; kiểm tra bằng `SELECT` rồi `INSERT` riêng lẻ không đủ. Cơ chế đánh dấu thất bại sau restart chỉ an toàn khi biết chắc worker cũ đã dừng; không đánh dấu nhầm khi có nhiều tiến trình.
4. **Đọc kết quả:** chỉ phục vụ kết quả từ lượt `succeeded` và bộ active, trừ màn hình xem trạng thái. Nếu có nhiều lượt `succeeded` cho cùng bộ, nhóm phải chốt lượt nào được phục vụ; đề xuất lưu rõ `active_run_id` hoặc quy tắc chọn trong giao dịch, không mặc định dùng lượt mới nhất bất kể trạng thái. Đây là thay đổi chưa đưa vào ERD cho tới khi chọn phương án.
5. **Phân vị và backtest:** kết hợp `forecast_quantile` backtest với `sales_daily` và `recovered_demand` cùng bộ, sản phẩm, ngày, lượt. Chỉ tính sai số trên các ngày xác nhận không che khuất; nhóm ngày che khuất dùng phục hồi có giá trị; ngày không biết/không phục hồi báo riêng hoặc loại có giải thích. Chưa thể bảo đảm tính đủ chỉ số và so sánh baseline đến khi ML chốt hợp đồng dự báo điểm, lưới và cách tính MAE/WAPE/bias.
6. **Chỉ mục dự kiến:** ngoài PK/unique: `pipeline_run(dataset_id, created_at DESC)` cho lịch sử; `forecast_quantile(run_id, product_id, kind, target_date, method, quantile_level)` cho tra cứu; PK theo ngày/giờ phục vụ lịch sử một sản phẩm. Đo `EXPLAIN` trên dữ liệu đại diện trước khi thêm hoặc giữ chỉ mục trùng lặp.
7. **Xóa và lưu giữ:** mặc định đề xuất `RESTRICT/NO ACTION` cho quan hệ cha/con để tránh xóa nhầm lịch sử, không xóa dây chuyền tự động. Thời hạn giữ, quy trình xóa có chủ đích cả DB, kho tệp và backup cần được chốt trước dữ liệu thật. Lưu tệp ngoài DB không cùng giao dịch ACID: cần cơ chế dọn tệp mồ côi khi ghi DB lỗi và xử lý tệp thiếu.
8. **Quyền và dữ liệu thật:** schema với `store_id` không tạo cách ly truy cập. Chưa có đăng nhập; không đưa dữ liệu thật lên bản công khai chưa có kiểm soát truy cập. Không lưu CSV không liên quan, thông tin khách mua, đường dẫn do người dùng chọn hay secret vào metadata/log.

## 5. Nội dung cần nhóm quyết định trước migration

| Ưu tiên | Câu hỏi | Người nên tham gia | Ảnh hưởng |
|---|---|---|---|
| 1 | CSV: cột bắt buộc, mẫu POS thật, định dạng số/ngày, đơn vị, tính đầy đủ theo giờ, giờ hoạt động, quy ước hết hàng? Xem [CSV 0.1](../02-Du-lieu/Dac-ta-CSV-dau-vao.md) và [QĐ-11](Quyet-dinh-ky-thuat.md#qđ-11-quy-tắc-kiểm-tra-dữ-liệu-viết-một-lần-trong-fresyn_ml-backend-áp-dụng). | Dữ liệu, ML, backend | Cấu trúc sales, validation, NULL, chính xác số. |
| 2 | Mỗi tệp là ảnh chụp đầy đủ hay bổ sung ([QĐ-07](Quyet-dinh-ky-thuat.md#qđ-07-mỗi-tệp-tải-lên-là-một-bản-chụp-đầy-đủ))? `external_code` có ổn định, không tái sử dụng và đơn vị có nhất quán qua lần tải? | Sản phẩm, backend, cửa hàng | Danh tính sản phẩm, giữ chi phí, lịch sử. |
| 3 | Tệp thiếu tín hiệu hết hàng/giờ có nhận không ([Data Contract](Data-Contract-Backend-ML.md))? `is_censored = NULL` được mô hình và UI xử lý thế nào? | ML, sản phẩm | Độ tin cậy nhãn và phân nhóm backtest. |
| 4 | Retry tạo lượt mới hay dùng lại lượt cũ? Một hay nhiều lượt `queued`/`running`? Lượt nào được xuất bản/hiển thị? | Backend, ML | Khóa đồng thời, trạng thái, audit, active run. |
| 5 | Lưới phân vị ([QĐ-03](Quyet-dinh-ky-thuat.md#qđ-03-lưu-dãy-phân-vị-tính-c-theo-yêu-cầu)), phương pháp, origin/cutoff, baseline dự báo điểm và định nghĩa chỉ số; ngày cuối theo bộ hay theo sản phẩm? | ML, backend | Khóa forecast, khả năng so sánh và chống rò rỉ. |
| 6 | Metadata tái lập, vị trí và thời gian giữ CSV/model; xóa khi người dùng yêu cầu? | ML, backend, hạ tầng | Schema metadata, kho tệp, chính sách xóa. |
| 7 | Tiền tệ, độ chính xác, chính sách đổi đơn vị và có cần lịch sử chi phí/kiểm toán quyết định? | Sản phẩm, backend | Kiểu numeric và bảng chi phí/khuyến nghị. |
| 8 | Có đăng nhập ([QĐ-05](Quyet-dinh-ky-thuat.md#qđ-05-mvp-chưa-có-đăng-nhập)), nhiều người dùng hoặc dùng dữ liệu thật công khai? | Cả nhóm | Thiết kế bảo mật và quyền truy cập; không suy ra từ `store_id`. |

Sau khi thống nhất: cập nhật đặc tả CSV và quyết định kỹ thuật, rà lại ERD này, sau đó mới tạo SQLAlchemy models, Alembic migration và test ràng buộc/trường hợp cạnh tranh trên PostgreSQL. CRUD API chỉ làm sau khi schema được nhóm duyệt.
