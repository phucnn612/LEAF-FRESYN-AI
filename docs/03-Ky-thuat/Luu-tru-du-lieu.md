# Lưu trữ dữ liệu

> **Trạng thái:** thiết kế đề xuất. Backend đã cấu hình SQLAlchemy và Alembic (`FRESYN-backend/app/database.py`, `FRESYN-backend/alembic/`) và Compose có PostgreSQL, nhưng chưa có mô hình bảng hay migration nào. Sơ đồ quan hệ dưới đây là **dự kiến**, chưa được triển khai. Nền backend hiện dùng PostgreSQL; lựa chọn này vẫn cần nhóm xác nhận ([QĐ-02](Quyet-dinh-ky-thuat.md)).

## 1. Bốn loại dữ liệu, bốn nơi lưu

Dự án có bốn loại dữ liệu với vòng đời khác nhau. Trộn chúng vào một nơi là nguồn gây rối phổ biến nhất.

| Loại | Là gì | Ai tạo | Nơi lưu [Đề xuất] | Có đưa lên git không |
|---|---|---|---|---|
| **Dữ liệu nghiên cứu** | Bộ FreshRetailNet-50K và các bảng trung gian sinh từ nó. | Tải từ Hugging Face, script xử lý. | Tệp Parquet trong `FRESYN-ml/data/raw/`, `interim/`, `processed/`. | **Không.** Tải lại được, dung lượng lớn. |
| **Tệp CSV gốc** | Tệp chủ cửa hàng tải lên, giữ nguyên. | Người dùng. | Kho tệp của backend, kèm mã băm để nhận diện. | Không. |
| **Dữ liệu vận hành** | Mặt hàng, lịch sử bán đã nhập, kết quả phục hồi, phân vị dự báo, chi phí, trạng thái lượt xử lý. | Backend. | Cơ sở dữ liệu quan hệ. | Không. Chỉ đưa migration. |
| **Tệp mô hình** | Mô hình đã huấn luyện và thông tin kèm theo. | `fresyn_ml`. | Nghiên cứu: `FRESYN-ml/models/`. Ứng dụng: kho tệp của backend, mỗi lượt xử lý một thư mục. | Không. |

Ba điều cần nhớ:

1. **Bộ dữ liệu nghiên cứu không vào cơ sở dữ liệu của ứng dụng.** Ứng dụng phục vụ một cửa hàng, còn bộ nghiên cứu có 50.000 chuỗi. Hai thứ không liên quan lúc chạy.
2. **Ứng dụng không cần tệp mô hình để trả gợi ý.** Các phân vị dự báo đã nằm trong cơ sở dữ liệu. Tệp mô hình chỉ để kiểm tra lại và tái lập. Nhờ vậy mất kho tệp không làm mất gợi ý (điểm này quan trọng với nền tảng không giữ đĩa, xem [Bộ công nghệ, mục 3.7](Bo-cong-nghe.md#37-phương-án-triển-khai-có-hợp-không)).
3. **Dữ liệu và mô hình không đưa lên git.** `.gitignore` đã loại trừ nội dung của `FRESYN-ml/data/` và `FRESYN-ml/models/` (giữ lại `.gitkeep`) cùng tệp `.env`. Xem [Bảo mật, mục 4](Bao-mat.md#4-secret-và-cấu-hình).

## 2. Sơ đồ quan hệ dự kiến

```mermaid
erDiagram
    STORE ||--o{ DATASET : "tải lên"
    STORE ||--o{ PRODUCT : "bán"
    DATASET ||--o{ SALES_DAILY : "chứa"
    DATASET ||--o{ SALES_HOURLY : "chứa"
    DATASET ||--o{ PIPELINE_RUN : "được xử lý bởi"
    PRODUCT ||--o{ SALES_DAILY : ""
    PRODUCT ||--o{ SALES_HOURLY : ""
    PRODUCT ||--o| COST_SETTING : "có"
    PIPELINE_RUN ||--o{ RECOVERED_DEMAND : "sinh ra"
    PIPELINE_RUN ||--o{ FORECAST_QUANTILE : "sinh ra"
    PRODUCT ||--o{ RECOVERED_DEMAND : ""
    PRODUCT ||--o{ FORECAST_QUANTILE : ""

    STORE {
        int id PK
        string name
    }
    DATASET {
        int id PK
        int store_id FK
        string file_name
        string file_sha256
        int row_count
        date date_min
        date date_max
        datetime uploaded_at
        bool is_active
    }
    PRODUCT {
        int id PK
        int store_id FK
        string external_code
        string name
        string unit
    }
    SALES_DAILY {
        int dataset_id FK
        int product_id FK
        date date
        float sale_qty
        int stockout_hours
    }
    SALES_HOURLY {
        int dataset_id FK
        int product_id FK
        date date
        int hour
        float sale_qty
        bool is_stockout
    }
    PIPELINE_RUN {
        int id PK
        int dataset_id FK
        string status
        string step
        string error
        string code_version
        string config_hash
        string model_path
        datetime started_at
        datetime finished_at
    }
    RECOVERED_DEMAND {
        int run_id FK
        int product_id FK
        date date
        float observed_qty
        float recovered_qty
        bool is_censored
        string method
    }
    FORECAST_QUANTILE {
        int run_id FK
        int product_id FK
        date target_date
        string kind
        string method
        float quantile_level
        float value
    }
    COST_SETTING {
        int product_id FK
        float cost_over
        float cost_under
        datetime updated_at
    }
```

## 3. Giải thích các bảng

| Bảng | Một dòng là gì | Ghi chú |
|---|---|---|
| `store` | Một điểm bán. | MVP chỉ có một dòng. Giữ bảng này để các bảng khác có khóa cửa hàng, theo hướng mở rộng nhóm đã ghi. Không vì thế mà xây tính năng nhiều cửa hàng. |
| `dataset` | Một lần tải tệp thành công. | `file_sha256` nhận ra tệp tải trùng. `is_active` đánh dấu bộ đang dùng. |
| `product` | Một mặt hàng của cửa hàng. | `external_code` là mã mặt hàng trong tệp CSV. `unit` là đơn vị bán, có thể trống. |
| `sales_daily` | Lượng bán của một mặt hàng trong một ngày. | Kèm các cột bối cảnh (khuyến mãi, ngày lễ) nếu tệp có. Danh sách cột theo [Từ điển dữ liệu](../02-Du-lieu/Tu-dien-du-lieu.md), sơ đồ chỉ vẽ cột chính. |
| `sales_hourly` | Lượng bán và tình trạng hàng của một mặt hàng trong một giờ. | Đầu vào của mô-đun A. |
| `pipeline_run` | Một lượt xử lý (A + B) trên một bộ dữ liệu. | `status` và `step` theo [vòng đời lượt xử lý](Backend-va-API.md#vòng-đời-một-lượt-xử-lý). `code_version`, `config_hash`, `model_path` phục vụ tái lập. |
| `recovered_demand` | Kết quả mô-đun A cho một mặt hàng, một ngày. | Luôn có `recovered_qty ≥ observed_qty`. `is_censored` cho biết ngày đó có giờ hết hàng không. |
| `forecast_quantile` | Một mức phân vị dự báo. | `kind` là `tomorrow` (cho gợi ý nhập) hoặc `backtest` (cho so sánh kịch bản). `method` phân biệt mô hình chính với các phương pháp cơ sở. |
| `cost_setting` | Chi phí dư và thiếu người dùng đặt cho một mặt hàng. | Gắn với mặt hàng, không gắn với lượt xử lý, để tải tệp mới không mất chi phí đã đặt. |

### Vì sao lưu phân vị thành nhiều dòng

Một mặt hàng, một ngày, một phương pháp có nhiều dòng trong `forecast_quantile`, mỗi dòng một mức (0,10; 0,15; ...). Cách này cho phép đổi số mức phân vị mà không đổi cấu trúc bảng, và mô-đun C chỉ cần đọc các dòng của một mặt hàng để tính.

### Lượng bán theo giờ: bảng dài hay cột mảng

Sơ đồ dùng bảng dài (mỗi giờ một dòng) vì dễ truy vấn và không phụ thuộc hệ cơ sở dữ liệu. Với một cửa hàng, ví dụ 200 mặt hàng trong 90 ngày, bảng có khoảng 430.000 dòng, là mức nhỏ. Phương án thay thế là lưu 24 giá trị trong một cột mảng, gọn hơn nhưng gắn với PostgreSQL. Chọn bảng dài cho tới khi có lý do đổi.

## 4. Quy tắc ghi dữ liệu

- **Kết quả của một lượt xử lý được ghi trọn vẹn.** Các dòng `recovered_demand` và `forecast_quantile` của một lượt nằm trong cùng một giao dịch với việc đổi trạng thái sang `succeeded`.
- **Kết quả luôn mang `run_id`.** Mọi con số hiển thị truy được về lượt xử lý, phiên bản mã và cấu hình đã sinh ra nó.
- **Không sửa dữ liệu bán đã nhập.** Muốn sửa thì tải tệp mới.
- **[Chưa quyết định]** Tải tệp mới thì thay hay nối dữ liệu cũ. Sơ đồ hỗ trợ cả hai vì dữ liệu bán gắn với `dataset_id`. Thiết kế tạm dùng: mỗi tệp là một bản chụp đầy đủ, bộ mới thành công thì thành bộ đang dùng ([QĐ-07](Quyet-dinh-ky-thuat.md)).
- **[Chưa quyết định]** Giữ bao nhiêu bộ dữ liệu cũ và khi nào xóa.

## 5. Migration

Migration là tệp mô tả một thay đổi cấu trúc bảng, chạy theo thứ tự để mọi máy có cùng lược đồ.

Quy tắc **[Đề xuất]** khi dùng Alembic:

1. Mọi thay đổi bảng đi qua một migration. Không sửa bảng bằng tay.
2. Migration được đưa lên git cùng lúc với mã dùng tới thay đổi đó.
3. Migration đã gộp vào nhánh chính thì không sửa lại. Cần đổi thì viết migration mới.
4. Backend chạy migration lúc khởi động hoặc bằng một lệnh riêng trước khi khởi động. Cách nào thì chốt khi viết, và ghi vào [Chạy dự án](../05-Huong-dan/Chay-du-an.md).

## 6. Điểm tích hợp

- **Backend** là thành phần duy nhất đọc ghi cơ sở dữ liệu. `fresyn_ml` nhận và trả DataFrame.
- **Tên cột trong DataFrame** trao đổi giữa backend và `fresyn_ml` nên trùng tên cột trong bảng để khỏi phải đổi tên qua lại. Hai bên thống nhất khi viết bảng đầu tiên.
- **Dữ liệu nghiên cứu** dùng tên trường gốc của bộ FreshRetailNet-50K (`sale_amount`, `hours_sale`, ...). Việc ánh xạ giữa tên gốc và tên cột của ứng dụng làm ở gói `fresyn_ml.data`, để phần còn lại của `fresyn_ml` chỉ làm việc với một bộ tên.

## 7. Vấn đề còn bỏ ngỏ

- PostgreSQL hay SQLite cho MVP ([QĐ-02](Quyet-dinh-ky-thuat.md)).
- Kho tệp cho CSV gốc và mô hình đặt ở đâu khi triển khai lên nền tảng không giữ đĩa.
- Danh sách cột đầy đủ của `sales_daily` (phụ thuộc đặc tả CSV).
- Chính sách giữ và xóa bộ dữ liệu cũ.
- Bảng người dùng: chưa thiết kế vì chưa quyết định có đăng nhập ([Bảo mật](Bao-mat.md)).
