# Kiến trúc dữ liệu MVP+ và đề xuất ERD

> [Đề xuất — chưa migration]. Kế thừa 11 bảng và ràng buộc trong [ERD PostgreSQL MVP](../03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md), đối chiếu với [SQLAlchemy models](../../FRESYN-backend/app/models/entities.py) và migration `0001`. Không sửa ý nghĩa `dataset`: đây vẫn là snapshot bất biến dùng cho một lần chạy ML, không phải một file import bổ sung.

## Ba lớp dữ liệu và ranh giới

1. **Source/staging:** file gốc bất biến, sheet, hash, metadata, preview có giới hạn, mapping version, báo cáo validation. Chưa có bản ghi nghiệp vụ.
2. **Canonical facts:** sales, inventory, purchases và danh tính sản phẩm đã xác nhận, mỗi fact có nguồn và phiên bản; các sự kiện khác loại không cộng chung. Chỉ lớp này được dùng để tổng hợp/đánh giá capability.
3. **Analysis snapshot:** một ảnh sales tại `as_of` và phiên bản fact xác định, chuyển thành `dataset`/`sales_daily`/`sales_hourly` hiện có. `pipeline_run`, A/B/C và cặp active tiếp tục theo giao thức công bố MVP. Snapshot đã tạo không đổi khi fact mới đến; chỉ tạo snapshot/run khác.

```mermaid
flowchart LR
    F["import_batch / file / sheet"] --> M["mapping_config + validation"]
    M --> S["sales facts"]
    M --> I["inventory observations"]
    M --> P["purchase lines"]
    S --> D["dataset + sales_daily/hourly (MVP)"]
    D --> R["pipeline_run + A/B"]
    R --> C["C theo chi phí"]
    I --> CAP["capability assessment"]
    P --> CAP
    S --> CAP
    D --> L["snapshot_source lineage"]
    F --> L
```

## ERD logic đề xuất

Các tên bảng là phương án để duyệt ở MVP+ P2; **không** phải yêu cầu tạo ngay mỗi domain một bảng. Khóa ngoại có `store_id` hoặc được kiểm tra qua khóa ghép để không liên kết chéo cửa hàng.

```mermaid
erDiagram
    store ||--o{ product : owns
    store ||--o{ import_batch : owns
    import_batch ||--o{ import_file : contains
    import_file ||--o{ import_sheet : contains
    import_sheet ||--o{ validation_result : validates
    mapping_config ||--o{ validation_result : used_by
    product ||--o{ product_alias : has
    product ||--o{ sales_day_fact : has
    product ||--o{ sales_event : has
    product ||--o{ inventory_observation : has
    product ||--o{ purchase_line : has
    import_sheet ||--o{ source_row : contains
    source_row ||--o| sales_day_fact : originates
    source_row ||--o| sales_event : originates
    source_row ||--o| inventory_observation : originates
    source_row ||--o| purchase_line : originates
    sales_event ||--o{ sales_day_event : contributes
    sales_day_fact ||--o{ sales_day_event : derived_from
    dataset ||--o{ snapshot_source : built_from
    import_batch ||--o{ snapshot_source : contributes
    dataset ||--o{ pipeline_run : processed_by
    dataset ||--o{ sales_daily : contains
    pipeline_run ||--o{ forecast_quantile : produces
```

Sơ đồ là quan hệ logic để review, chưa phải migration. `source_row` và các FK **cụ thể theo loại fact** thay `fact_type/fact_id` đa hình để DB có thể kiểm tra nguồn gốc. `sales_day_event` chỉ dùng khi tổng ngày được dựng từ event. Khóa vật lý cuối cùng phụ thuộc hạt dữ liệu được nhóm xác nhận ở MP-02.

| Nhóm / bảng | Khóa và trường chính | Quan hệ, bất biến |
|---|---|---|
| `store` (có) | `id`, timezone | Một cửa hàng trong demo; `STORE_ID` chỉ là cấu hình, chưa phải xác thực người dùng. |
| `product` (có) | `id`, `store_id`, `external_code`; unique `(store_id, external_code)` | Danh tính theo mã ổn định. Không dùng tên làm unique. Giữ `dataset_product` cho metadata tại snapshot MVP. |
| `product_alias` (mới, nếu cần) | `store_id`, `source_system`, `source_code`, `product_id`, `approved_by/at` | Alias có nguồn và người duyệt; tên giống nhau chỉ là gợi ý, không tự tạo alias. |
| `import_batch` | `id`, `store_id`, `status`, `idempotency_key`, `payload_hash`, timestamps, actor | Một lần gửi nhiều file; unique `(store_id, operation, idempotency_key)` ở bảng request/attempt tương ứng. Trạng thái batch tổng hợp từ sheet, có `partial_success`. |
| `idempotency_record` | `store_id`, operation, key, payload hash, result resource/status | Unique `(store_id, operation, key)`; cùng hash trả cùng resource/kết quả, khác hash trả conflict. Không dùng SHA-256 của file thay khóa thao tác. |
| `import_file` | `id`, `batch_id`, tên, mime/format, size, SHA-256, storage key, status | Hash + store giúp tìm file giống hệt, nhưng không đủ làm khóa fact. File gốc lưu bất biến ngoài DB; metadata chỉ sang object đã hoàn tất, đường dẫn không do client chọn. |
| `import_sheet` | `id`, `file_id`, sheet index/name, header, row count, guessed/confirmed type, status | CSV có một sheet logic. Index cùng file là duy nhất; sheet ẩn chỉ được xử lý theo quy tắc đã chốt. |
| `source_row` | `id`, `store_id`, `sheet_id`, `row_number`, `row_hash`, outcome, `duplicate_of_source_row_id?` | Unique `(sheet_id,row_number)`; FK ghép sheet/store; mỗi fact trực tiếp trỏ tới nguồn. Dòng duplicate chỉ tham chiếu nguồn gốc, không tạo fact mới. |
| `mapping_config` | `id`, `store_id`, source signature, type/grain, version, map, actor, confirmed_at | Bản đã xác nhận bất biến; `source signature` gồm header/loại nguồn, không tái dùng máy móc cho file khác. Version dùng optimistic concurrency. |
| `validation_result` và `import_approval` | `id`, `store_id`, `sheet_id`, `source_hash`, `mapping_id`, `fact_version`, status, counts, actor/time | Chỉ valid cho đúng file/sheet/mapping/fact version; approval ghi warning/conflict đã duyệt; đổi bất kỳ thành phần nào làm bản cũ stale. |
| `sales_day_fact` | `id`, `store_id`, `product_id`, business_date, unit, qty, source row hoặc event set, `valid_from/to` | Hạt tổng ngày có version. Partial unique trên `(store, product, business_date, unit)` khi đang có hiệu lực; một bản authoritative, không cộng hai nguồn chồng lấn. |
| `sales_event` (khi có ID thật) | `id`, `store_id`, `source_system`, transaction/line ID, product, timestamp, qty, unit, source row | Unique theo ID nguồn **sau khi xác minh**; aggregate tạo `sales_day_fact` qua `sales_day_event`, không cộng thêm daily import cho cùng phạm vi. |
| `inventory_observation` | `id`, `store_id`, product, observed_at, qty, unit, expiry/lot nếu có | Mỗi lần kiểm kê là một quan sát tại thời điểm. Không `SUM` các mốc kiểm kê; cùng khóa mốc nhưng khác giá trị là conflict/version, không âm thầm overwrite. |
| `purchase_line` | `id`, `store_id`, source system, document/line ID nếu có, received_at, product, qty, unit, price | Giao dịch nhập riêng. Thiếu định danh ổn định thì không tự suy ra trùng từ tên/ngày/số lượng. |
| `snapshot_source` | `dataset_id`, `store_id`, `analysis_cutoff_date`, fact-set hash, tập import/version đầu vào | FK về dataset cùng store; danh sách/version fact là bất biến, không chỉ lưu một timestamp có thể đọc lệch. Snapshot cũ giữ nguyên. |
| `dataset`, `pipeline_run`, `run_product`, `recovered_demand`, `forecast_quantile`, `cost_setting` (có) | Giữ khóa/ràng buộc hiện có | Kết quả chỉ phục vụ từ cặp `dataset.is_active` và `active_run_id`; không nối output mới vào run cũ. |

`product_master` là dữ liệu nguồn để cập nhật danh tính/thuộc tính sản phẩm có version; chưa cần một bảng tên `product_master` nếu `product` và bảng thuộc tính/alias đáp ứng hợp đồng sau P2. Fact nhập trực tiếp có FK `(source_row_id, store_id)` tới `source_row`, và `(product_id, store_id)` tới product; `source_row` trỏ tới sheet/file/batch cùng store. Daily fact dựng từ event dùng `sales_day_event` có FK typed tới cả daily fact và event, rồi event trỏ `source_row`; không gán bừa một dòng nguồn làm nguồn của cả tổng. Nếu một dòng nguồn sinh nhiều fact khác loại, thêm bảng nối có FK cụ thể theo loại, không dùng `fact_type/fact_id` không thể ép FK. Cần kiểm thử DB từ chối liên kết chéo cửa hàng.

`product.external_code` của MVP là duy nhất trong cửa hàng. Mã từ hai hệ nguồn khác nhau **không mặc định cùng danh tính** dù chuỗi bằng nhau; `product_alias` phải có namespace nguồn, trỏ tới `product.id` sau xác nhận. Nếu mã nguồn va chạm với `external_code` đã có mà nghĩa khác, chặn và đối soát trước khi tạo product/alias; không tự viết lại mã MVP hoặc chuyển chi phí sang SKU khác. Quy tắc đặt canonical code và quyền duyệt thuộc MP-04.

## Quy tắc hợp nhất và chống trùng

1. **File và thao tác:** hash giống trong cùng cửa hàng chỉ báo file giống byte. Retry **cùng operation, idempotency key và payload hash** trả cùng kết quả; cùng key khác payload trả `409`. Cùng byte nhưng mapping khác là một lần đánh giá mới, không tự thêm fact. Hash khác không chứng minh dữ liệu mới.
2. **Transaction:** khi nguồn có ID ổn định, dùng `(store, source_system, transaction_id, line_id)` và version trạng thái. Nếu thiếu ID, đánh dấu cần đối soát; không tạo khóa bằng tên gần giống. Giao dịch huỷ/hoàn trả cần quy tắc riêng trước khi chấp nhận.
3. **Daily aggregate:** khóa nghiệp vụ `(store, product, business_date, unit)` cho tập đang có hiệu lực. Cùng khóa từ hai nguồn khác nhau là `overlap_conflict` **dù giá trị bằng nhau**; chỉ xác nhận duplicate khi cùng định danh nguồn/bản ghi hoặc retry đã chứng minh, lưu `source_row` outcome nhưng không thêm fact. Không cộng/ghi đè/chọn nguồn. Thay thế chỉ sau quyết định MP-03, tạo version mới, fact và snapshot cũ vẫn truy vết được. Event và daily total cùng phủ ngày là conflict cho tới khi chốt nguồn authoritative.
4. **Inventory:** khóa quan sát theo `(store, product, observed_at, location/lot nếu có, source identity)` sau khi hiểu cấu trúc nguồn. Chọn “bản gần nhất trước thời điểm tính” chỉ khi độ mới và phạm vi được kiểm chứng; không cộng nhiều snapshot.
5. **Purchase:** dùng ID chứng từ/dòng khi đáng tin; thiếu ID thì so trùng là gợi ý, không tự xóa. Purchase không tăng sales. Chuyển đổi đơn vị chỉ khi có bảng hệ số theo sản phẩm/đơn vị đã duyệt.
6. **Cùng tên, khác mã:** giữ hai danh tính. Alias có người duyệt, thời điểm và nguồn; đổi alias không viết lại file gốc. Mỗi bản ghi gắn `store_id`, ngày/giờ gốc và ngày kinh doanh theo timezone cửa hàng.
7. **Idempotency:** `commit` lặp cùng validation/idempotency key trả cùng kết quả; concurrent commits khóa store/phạm vi khóa nghiệp vụ theo thứ tự cố định rồi kiểm tra lại unique/phiên bản trong giao dịch `READ COMMITTED` hoặc mức mạnh hơn nếu phép kiểm đòi hỏi. Không chỉ kiểm tra trong Python. Một validation không được commit sau khi mapping/source/fact version đổi. Commit fact và import outcome của sheet trong một giao dịch; lỗi rollback cả sheet, giữ các sheet đã commit khác.

### Vòng đời file nguồn và phục hồi

1. Giới hạn request trước/đang nhận; stream vào vùng tạm, tính SHA-256, kiểm tra loại và kích thước. Không mở XLSX trước khi kiểm tra giới hạn ZIP/worksheet; không chạy macro hay external link.
2. Ghi object bất biến theo key do server tạo vào storage bền của demo (volume riêng); chỉ sau khi finalize thành công mới commit metadata `import_file` trỏ tới hash/key đó. Nếu crash trước DB commit, object mồ côi được dọn bằng reconciler dựa trên thời gian/manifest; không dùng file mồ côi làm fact.
3. Trước preview, validate và commit, kiểm tra object còn tồn tại và hash khớp. Nếu mất/hỏng, chuyển `source_missing`, chặn ghi fact, cho tải lại hoặc retry sau phục hồi. Không suy lại từ preview.
4. File source và DB không chung giao dịch ACID: cần test crash ở mốc temp/finalize/metadata/validation/commit và reconcile theo ID. Chính sách retention/backup/mã hóa cần nhóm chốt ở MP-08; không xóa nguồn còn là bằng chứng của fact/snapshot mà chưa có bản lưu thay thế kiểm chứng được.

## Adapter vào ML hiện tại

Từ sales fact đã chấp nhận, tạo bảng `daily(product_code,date,sale_qty,quantity_unit)` và nếu đáng tin thì `hourly(product_code,date,hour,sale_qty,is_stockout)`, đúng [Data Contract Backend–ML](../03-Ky-thuat/Data-Contract-Backend-ML.md). Dữ liệu inventory/purchase **không** thêm vào các bảng này. Giữ `null` cho thiếu quan sát, không điền 0. Mốc `as_of` và target date phải dựa vào ngày dữ liệu thực sự đủ/chốt; không lấy ngày upload làm ngày dự báo. Khi lịch sử cũ vượt cửa sổ 730 ngày của CSV 0.1, giữ ở canonical store nhưng chọn cửa sổ hợp lệ cho snapshot ML; không sửa validator CSV cũ để lách giới hạn.

### Cutoff và tính đầy đủ của snapshot ML

Pipeline hiện lấy **ngày lớn nhất toàn bảng daily** làm origin cho mọi sản phẩm và trả `unavailable` nếu một sản phẩm không có dòng ở ngày đó ([mã](../../FRESYN-ml/src/fresyn_ml/pipeline.py), dòng 194–210, 249–274). Do đó không được lấy `MAX(date)` của một file mới làm cutoff toàn cửa hàng. Đề xuất an toàn cho MVP+ với ML chưa đổi: chọn `analysis_cutoff_date` là ngày kinh doanh cuối **được xác nhận đã đóng** cho toàn bộ tập sản phẩm thuộc snapshot; kiểm tra mỗi sản phẩm có quan sát ngày đó hoặc số 0 được nguồn xác nhận rõ. Nếu thiếu/chưa biết ở bất kỳ sản phẩm thuộc phạm vi, **không công bố snapshot ML mới**; giữ active dataset/run cũ, hiển thị capability `limited/unavailable` và lý do `incomplete_cutoff`. Dữ liệu mới vẫn có thể vào canonical store và sales summary. Không tự thêm dòng 0 hoặc loại SKU khỏi snapshot để làm pipeline chạy.

Ai xác nhận ngày đã đóng, tập SKU thuộc phạm vi, ngày upload muộn/sửa quá khứ, và việc có chấp nhận dự báo riêng từng SKU là quyết định nghiệp vụ MP-02/09. Nếu nhóm muốn dự báo từng SKU theo ngày khác nhau, phải đổi contract ML/API và kiểm chứng lại, không giả vờ `run_pipeline` hiện làm được. Snapshot ghi cutoff, target date = cutoff + 1 ngày, fact-set/version/hash và phương thức xác nhận độ phủ. Trigger tạo snapshot (tự động sau đủ nguồn hay người dùng bấm) còn chờ duyệt. Cần test upload ngày mới cho một SKU không đổi active run; khi phần còn lại có ngày đóng thì snapshot mới có đúng ngày đích và không trộn fact sau cutoff.

MVP đã huấn luyện/phục vụ B trên lịch sử cửa hàng sau upload, không dùng trực tiếp model FreshRetailNet huấn luyện sẵn. Với nguồn mới phải đánh giá thiếu ngày, độ mới, cờ hết hàng, đơn vị và backtest trước công bố. `available/fallback/unavailable` của `run_product` là **trạng thái sản phẩm ML**, khác `available/limited/unavailable` của capability nghiệp vụ.

## Migration an toàn (sau phê duyệt)

1. Chụp schema/backup DB, fixture và hợp đồng OpenAPI hiện hành; sau khi thiết kế được duyệt, chia migration **additive**: import/file/sheet/source staging trước P3, mapping/validation/approval trước P4, fact/lineage/index/FK trước P5. Không sửa migration `0001` và không drop/rename bảng cũ.
2. Triển khai đường mới sau feature flag; API `/datasets` cũ và reader cũ không đổi. Chạy kiểm tra với DB trống và DB đã có snapshot; migration phải giữ nguyên `active_run_id`, sản phẩm và chi phí.
3. Nếu cần đưa lịch sử MVP vào canonical store, **không backfill mọi `dataset` như các lần bán mới** vì chúng là các snapshot chồng lấn. Phương án ban đầu: chỉ active dataset làm baseline có `legacy_source` rõ ràng, kiểm tra số hàng/tổng theo ngày, giữ các dataset cũ ở dạng lưu trữ; quyết định backfill cần nhóm duyệt.
4. Khi import mới ổn định, dựng snapshot ML từ canonical facts trong giao dịch/mốc version xác định; chạy A/B và công bố bằng giao thức hiện có. So đối chiếu kết quả trên một CSV chuẩn. Nếu lỗi, tắt đường mới và tiếp tục phục vụ snapshot cũ; không xóa dữ liệu mới khi rollback code.
5. Trước dữ liệu thật: kiểm soát truy cập, sao lưu DB/file source, chính sách retention và phục hồi. Kiểm chứng migration lên/xuống bằng bản sao DB, không thử trên dữ liệu thật đầu tiên.

Quyết định về số bảng cuối, dạng storage, retention và xử lý chồng lấn thuộc MP-02/03/08; ERD này là bản để review, chưa chốt migration.
