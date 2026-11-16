# Đặc tả chức năng và hợp đồng API MVP+ (đề xuất)

> Chưa được nhóm duyệt; mọi đường dẫn dưới đây **chưa tồn tại**. Giữ nguyên `/api/v1/datasets` và hợp đồng [CSV 0.1](../02-Du-lieu/Dac-ta-CSV-dau-vao.md). Phạm vi demo đề xuất: một cửa hàng, CSV/XLSX, không OCR/PDF/POS thời gian thực. Các quyết định MP-01…09 ở [Gap analysis](Gap-analysis.md) là điều kiện áp dụng.

## Luồng và user stories

| ID | Người dùng muốn | Đầu vào → đầu ra | Quy tắc và tiêu chí nghiệm thu |
|---|---|---|---|
| U1 | Tải nhiều file và chọn sheet | File CSV/XLSX → danh sách file/sheet, metadata, preview, trạng thái riêng | CSV cũ vẫn upload được qua API cũ. File sai không làm hỏng file khác; không đọc công thức như lệnh. Một workbook nhiều sheet hiển thị từng sheet. |
| U2 | Biết file chứa sales/inventory/purchases/products | Header + mẫu + metadata → loại đề xuất, bằng chứng, độ tin cậy | Cột mơ hồ hiện `needs_confirmation`; không tự lưu fact. Người dùng có thể sửa loại dữ liệu. |
| U3 | Xác nhận mapping | Loại + cột nguồn → trường chuẩn, cột bỏ qua, cấu hình lưu lại | Một cột nguồn không ánh xạ sang hai trường trái nghĩa; trường bắt buộc đủ theo loại; bản mapping có version và người/thời điểm xác nhận. |
| U4 | Thấy lỗi trước import | Mapping + dữ liệu nguồn → lỗi/cảnh báo theo file, sheet, dòng, cột | Sửa mapping rồi validate lại; critical không được commit. Báo tổng số, tối đa số chi tiết được công bố, không che tổng lỗi. |
| U5 | Nhập bổ sung an toàn | Validation hợp lệ → kết quả inserted/duplicate/conflict/rejected | Cùng file hoặc cùng giao dịch không tăng fact; chồng lấn không rõ bị chặn. Commit đúng phạm vi file/sheet đã xác nhận; có nguồn gốc từng fact. |
| U6 | Xem dữ liệu và mức sẵn sàng | Fact đã chấp nhận → nguồn, khoảng ngày, `available/limited/unavailable` và lý do | Mỗi chức năng có đánh giá riêng theo mặt hàng và mốc thời gian; không dùng dữ liệu giả. |
| U7 | Xem dự báo/gợi ý có căn cứ | Snapshot sales đủ điều kiện → run và kết quả A/B/C | Chỉ công bố snapshot/run hợp lệ. Kết quả cũ còn khi run mới lỗi; phân biệt mức hàng mục tiêu với lượng phải đặt. |
| U8 | Truy lịch sử import | Batch/file/sheet → trạng thái, số dòng, lỗi, mapping, nguồn | Retry không nhân đôi dữ liệu; xem được ai xác nhận và phiên bản mapping. |

## Canonical input và validation

| Loại | Hạt dữ liệu đề xuất | Tối thiểu để chấp nhận | Tùy chọn | Điều kiện cần xác nhận |
|---|---|---|---|---|
| `sales_daily` | Một sản phẩm/ngày/cửa hàng/đơn vị; **tổng đã quan sát**, không phải giao dịch | ngày ISO sau mapping, product code hoặc alias đã xác nhận, lượng bán không âm, đơn vị | tên, giá, doanh thu, cột giờ và cờ hết hàng | Có phải tổng ngày đầy đủ? Vắng ngày là không biết hay bán 0? |
| `sales_transaction` | Một dòng giao dịch/định danh nguồn | transaction ID ổn định, ngày giờ có timezone, sản phẩm, lượng, đơn vị | giá, doanh thu, trạng thái hoàn trả | ID có duy nhất theo cửa hàng/nguồn không? Huỷ và hoàn trả xử lý thế nào? |
| `inventory_snapshot` | Sản phẩm/thời điểm kiểm kê/địa điểm/đơn vị | thời điểm có timezone, sản phẩm, tồn không âm, đơn vị | hạn dùng, lô | Nhiều lần kiểm kê là các **quan sát**, không cộng. |
| `purchase_line` | Một dòng chứng từ nhập/nguồn | ngày nhập, sản phẩm, lượng, đơn vị, định danh chứng từ+dòng hoặc chính sách đối soát được duyệt | giá nhập, nhà cung cấp, ngày đặt/nhận | Không lấy purchase làm sales; thiếu ID đáng tin thì không tự kết luận trùng. |
| `product_master` | Một mã sản phẩm của cửa hàng | mã ổn định và đơn vị | tên, danh mục, thuộc tính | Tên gần giống không tạo alias tự động; đổi mã/đơn vị phải được duyệt. |

Quy tắc chung: giữ mã có số 0 đầu; không đoán ngày `01/02/2026` nếu thiếu locale; không biến ô trống thành 0; không đổi kg/thùng/bó theo suy đoán; không dùng giá hoặc doanh thu để suy ra lượng thiếu. Sai kiểu, ngày, số âm không hợp lệ, sản phẩm không xác định, đơn vị xung đột và khóa trùng trái quy tắc là **critical**. Thiếu thông tin tùy chọn, kỳ lịch sử ngắn hoặc không có cờ hết hàng là **warning/limited** kèm ảnh hưởng; warning cần xác nhận khi nó thay đổi ý nghĩa số liệu. Nếu dựa trên `sales_daily`, ngày thiếu không tự bổ sung lượng 0.

## Trạng thái và giao dịch

- Sheet là đơn vị trạng thái và commit: `uploaded → inspecting → needs_confirmation → validating → review_required/ready → importing → imported`; `validation_failed`, `failed`, `cancelled` là trạng thái cuối hoặc có đường retry rõ ràng. `ready` chỉ khi validation hoàn tất, không còn critical/conflict và mọi warning cần duyệt đã được chấp nhận. Batch tổng hợp từ sheet: `imported` khi mọi sheet được chọn thành công; `partial_success` khi có sheet thành công và sheet khác lỗi/bỏ qua; `failed/cancelled` khi không có sheet thành công. Không suy trạng thái file/sheet từ batch.
- Mapping do máy gợi ý không cấp quyền ghi fact. `confirm` ghi version mapping và actor; `validate` không ghi fact; `commit` chỉ nhận validation của **cùng source hash, sheet, mapping version và dữ liệu hiện hành**. Khi một thành phần đổi, validation cũ hết hiệu lực.
- Mặc định một sheet được xác nhận là đơn vị atomic: có critical/conflict chưa giải quyết thì không nhập phần còn lại của sheet đó. Các sheet khác trong batch có thể thành công độc lập sau khi kiểm tra phụ thuộc; UI phải nói rõ kết quả từng sheet. Product master/alias cần được chấp nhận trước sheet phụ thuộc; nếu hai sheet cùng batch mâu thuẫn, chặn các sheet liên quan để người dùng quyết định, không phụ thuộc thứ tự request. Nhập một phần **trong** sheet là phương án chưa duyệt (MP-05).
- Import mới không tự thay `dataset` đang phục vụ. Backend đánh giá khả năng, tạo snapshot sales bất biến từ fact đã chấp nhận tại một mốc chốt rồi dùng quy trình run/công bố hiện có. Khi thất bại, giữ cặp dataset/run trước. Phải ghi snapshot lấy từ những import version nào.

### Quy tắc an toàn cho import bổ sung

- Người dùng xác nhận `source_type` và hạt dữ liệu của từng sheet. Dữ liệu tổng ngày và dòng giao dịch là hai cách biểu diễn **cùng doanh số**; không cộng hai cách cho cùng sản phẩm/ngày/đơn vị. Nếu không biết sheet là giao dịch hay tổng ngày, giữ `needs_confirmation` và không commit.
- File giống byte trong cùng cửa hàng là tín hiệu trùng nguồn, **không** đủ để khẳng định mapping giống hoặc fact giống. Retry cùng thao tác/payload trả cùng kết quả; xử lý lại file với mapping khác tạo lần đánh giá mới, nhưng không tự tạo fact trùng. Transaction cần ID dòng ổn định đã kiểm chứng; không có ID thì không tự suy trùng theo tên/ngày/số lượng.
- Hai tổng ngày cùng khóa từ **hai nguồn khác nhau** là `overlap_conflict`, kể cả khi giá trị bằng nhau: có thể là hai kênh bán độc lập. Chỉ coi là duplicate khi cùng định danh nguồn/bản ghi đã chứng minh hoặc retry cùng thao tác; vẫn lưu outcome và nguồn. Không tự chọn file mới/cũ, cộng, ghi đè hoặc thay thế. Quyền và cách phê duyệt bản sửa quá khứ là MP-03/04 chưa chốt.
- Tồn kiểm kê là quan sát tại thời điểm; nhiều lần kiểm kê không cộng. Purchase là giao dịch riêng, không tự tăng sales hoặc suy tồn nếu thiếu lịch sử nhập/xuất đầy đủ.
- Khi chưa chứng minh mọi mặt hàng trong phạm vi snapshot đã có ngày kinh doanh **đóng** tại cùng `analysis_cutoff_date`, import mới chỉ cập nhật canonical facts/summary; không đẩy active ML snapshot sang ngày mới. Ngày thiếu giữ là `unknown`, chỉ ghi 0 khi nguồn xác nhận rõ bán 0. Mốc đóng ngày và tập mặt hàng phải được nhóm chốt ở MP-02/09. Xem [quy tắc adapter](Kien-truc-du-lieu.md#cutoff-và-tính-đầy-đủ-của-snapshot-ml).

## Capability contract

Trả trạng thái `available | limited | unavailable` theo **chức năng**, với `reason_codes`, `missing_fields`, `as_of`, `analysis_cutoff_date`, `target_date`, phiên bản fact/snapshot, `store_id` và phạm vi sản phẩm. `limited` nghĩa là có kết quả nhưng độ phủ/chất lượng thấp, không phải “AI tự điền phần thiếu”. Không đồng nhất trạng thái này với `available/fallback/unavailable` của ML; ngưỡng freshness, coverage và backtest là quyết định còn chờ P2/P6. Đề xuất các chức năng:

Khi trả hoặc xuất số lượng trong luồng MVP+, kèm `quantity_kind` (`target_stock_level` hoặc `purchase_quantity`), đơn vị, ngày đích, cặp dataset/run và cảnh báo; không đổi response của API MVP 0.1 trước khi có hợp đồng tương thích được duyệt.

| Chức năng | Điều kiện tối thiểu / hành vi khi thiếu |
|---|---|
| `sales_summary` | Sales hợp lệ → available; thiếu sales → unavailable. |
| `stockout_recovery` | Có dữ liệu giờ/cờ hết hàng và khung bán đã xác minh → available; chỉ sales ngày → limited hoặc unavailable cho A, không chặn thống kê sales. |
| `demand_forecast` | Sales đủ lịch sử và mới theo cấu hình ML → available; phương pháp fallback → limited; thiếu lịch sử → unavailable. Đánh giá từng sản phẩm. |
| `target_stock_level` | Có phân vị dự báo và chi phí hợp lệ → available/limited theo chất lượng dự báo. Đây là kết quả C hiện có, chưa trừ tồn. |
| `purchase_quantity` | Chỉ available khi có tồn **còn dùng được tại mốc đặt**, thời gian giao, quy cách và quy tắc quyết định đã duyệt/kiểm chứng; nếu thiếu → unavailable. Không đổi nhãn của `target_stock_level`. |
| `inventory_risk` | Có tồn gần mốc đánh giá + sales/forecast liên quan → available/limited theo độ mới; thiếu tồn → unavailable. |

Sales + inventory chưa tự suy ra thời gian giao hoặc nhu cầu bị mất. Sales + purchases cũng chưa tự đủ điều kiện cho `purchase_quantity`. Giá vốn/hạn dùng chỉ mở thêm phân tích chi phí/hư hỏng khi đơn vị và thời điểm nhất quán.

## API contract đề xuất (chưa triển khai)

Giữ `/api/v1` và envelope lỗi hiện tại `{error: {code, message, details}}` theo [Backend/API](../03-Ky-thuat/Backend-va-API.md). Tất cả ID được xét trong phạm vi `store_id` từ quyền truy cập, **không** tin `store_id` do client tự gửi. MVP+ chưa chọn cơ chế auth (MP-01).

| Endpoint | Request | Response và bất biến |
|---|---|---|
| `POST /api/v1/import-batches` | multipart `files[]`, `Idempotency-Key` | `202 {batch_id, files:[{file_id,name,status}]}` và `Location` đến batch; kiểm tra số file/tổng byte và từng file. Khóa cùng nội dung trả cùng batch, cùng khóa khác nội dung trả `409/idempotency_conflict`. |
| `GET /api/v1/import-batches/{id}` | — | Batch và trạng thái từng file/sheet, counts và tác vụ cần xác nhận. |
| `GET /api/v1/import-files/{id}/sheets` | — | Tên/index sheet, số dòng/cột ước tính, loại gợi ý; CSV coi như một sheet. |
| `GET /api/v1/import-files/{id}/preview?sheet_id=…` | — | Header, tối đa N dòng mẫu, số dòng nguồn, cell type/nguồn; không trả cả file. |
| `PUT /api/v1/import-files/{id}/mapping` | `{sheet_id, source_type, grain, fields:[{source,target|null}]}` + `If-Match` mapping version | Mapping version mới + `ETag`, các trường mơ hồ/còn thiếu; `409/stale_mapping` nếu version lệch. Chưa ghi fact. `target:null` là bỏ qua. |
| `POST /api/v1/import-files/{id}/confirm` | `{sheet_id,mapping_version}` | Dấu xác nhận/actor/thời điểm và source hash. |
| `POST /api/v1/import-files/{id}/validate` | `{sheet_id,mapping_version}` | `202 {validation_id,status}` + `Location` hoặc `200` khi xong; validation khóa source hash, mapping version và fact version đã đối chiếu. |
| `GET /api/v1/validations/{id}` | — | Trạng thái và tổng valid/warning/error/duplicate/conflict; chi tiết phân trang `{file_id,sheet_id,row,column,code,severity}`. |
| `POST /api/v1/validations/{id}/approve` | `{accepted_warning_codes, conflict_actions, validation_version}` | Xác nhận kết quả **sau** validation, actor/thời điểm/lý do. Không cho approve critical; conflict action chỉ theo chính sách đã được nhóm duyệt. Không có warning/conflict thì có thể chuyển `ready` sau mapping confirmation. |
| `POST /api/v1/import-files/{id}/commit` | `{sheet_id,validation_id,approval_id?}`, `Idempotency-Key` | `202/200 {import_id,status,counts}` + `Location` nếu xử lý nền; atomic theo sheet, từ chối validation/approval cũ, critical hoặc conflict chưa giải quyết. |
| `GET /api/v1/imports` và `GET /api/v1/imports/{id}` | bộ lọc/trang | Lịch sử, nguồn, mapping version, kết quả, lineage, actor; không trả dữ liệu nhạy cảm quá mức. |
| `GET /api/v1/capabilities` | `as_of` tùy chọn | Trạng thái theo chức năng/sản phẩm, reason/missing, fact/snapshot version, `analysis_cutoff_date` và `target_date`; client biết dữ liệu nào đang phục vụ. |

Ngưỡng `N`, tổng file/byte/dòng, thời gian chờ, retention và pagination cần đo rồi duyệt ở MP-08/09. Không giả định API cũ nhận nhiều file; endpoint cũ tiếp tục trả `202`, `422/csv_invalid`, `409/run_in_progress` như trước. Ví dụ mã lỗi MVP+: `file_rejected`, `sheet_unreadable`, `mapping_ambiguous`, `mapping_invalid`, `validation_failed`, `duplicate_source`, `overlap_conflict`, `unit_conflict`, `stale_validation`, `idempotency_conflict`, `capability_unavailable`. `409` cho xung đột/phiên bản cũ; `422` cho nội dung/mapping sai; `413` cho giới hạn; `401/403` cho quyền truy cập khi có xác thực; `503` khi bộ xử lý chưa sẵn sàng. Mã và HTTP cuối cùng cần chốt ở P2.

Mọi `202` phải có ID và URL đọc trạng thái. Định danh idempotency được scope theo `(store, operation, key)` và lưu hash payload; cùng key/hash trả cùng kết quả, key cũ/payload khác trả `409`. Commit đồng thời phải có unique/lock trong DB. `GET /imports/{id}` là URL theo dõi commit. Nếu upload hoặc lưu file bị ngắt, trạng thái file là `failed/source_missing` và không được validate/commit. API mới không được trả dữ liệu thuộc cửa hàng khác dù client biết ID; demo local dùng một `STORE_ID` cấu hình, dữ liệu thật/công khai phải có auth trước khi dùng đường mới.

### Ranh giới parser và UX cần có

- Parser CSV và XLSX cùng tạo **bảng chuỗi/ô có vị trí nguồn** để inspect/mapping, nhưng mỗi format có kiểm tra riêng; XLSX không phải CSV đổi phần mở rộng. Giới hạn từng file và cả batch, số sheet/dòng/cột/ô, decompressed size và thời gian xử lý phải được đo rồi chốt ở MP-09 trước P3. Sheet ẩn và ngày Excel đa nghĩa phải được đánh dấu; ô công thức trong trường được mapping không được thành fact nếu giá trị nguồn không được xác minh. Không chạy macro, công thức hay external link.
- Nếu multipart **đứt trước khi nhận đủ batch**, không xác nhận bất kỳ file nào là đã nhận; phần tạm được dọn hoặc reconcile, client retry với cùng idempotency key. Sau khi batch và từng file đã được finalize, lỗi parser/validation của một sheet được ghi riêng và không rollback các sheet đã commit khác. UI phân biệt “tải chưa hoàn tất” với “file đã nhận nhưng nội dung lỗi”.
- Workspace hiển thị trạng thái **từng file và sheet**, preview nguồn, loại dữ liệu/độ tin cậy/điểm mơ hồ do máy gợi ý, mapping đã được người dùng xác nhận, tổng lỗi/cảnh báo và hành động cần làm. User confirmation có hai thời điểm: xác nhận mapping trước validation và duyệt kết quả validation trước commit khi có warning/conflict hợp lệ.
- Overview và Import History phải phân biệt dữ liệu canonical **đã nhập** với cặp dataset/run **đang phục vụ phân tích**. Dashboard nêu lý do chức năng `limited/unavailable`, ngày cutoff và ngày đích. Trong MVP+, bản in/CSV của màn “Đơn nhập” phải ghi rõ `quantity_kind=target_stock_level`, “Mức hàng nên có”, đơn vị, ngày đích và ghi chú chưa trừ tồn/chưa làm tròn; không thể hiện như lượng phải mua. Đây là yêu cầu UI tương lai, **chưa sửa giao diện MVP** trong lượt thiết kế.

## Ma trận nghiệm thu bắt buộc

| # | Tình huống | Kết quả kiểm chứng được |
|---|---|---|
| 1 | CSV 0.1 chuẩn | API cũ vẫn tạo snapshot/run và trả kết quả như trước; UI cũ vẫn dùng được. |
| 2 | Excel cột khác chuẩn | Đọc sheet, đề xuất mapping, người dùng xác nhận, validate và import đúng loại. |
| 3 | Nhiều file sales/inventory/purchases | Mỗi file/sheet có loại và trạng thái riêng; fact vào đúng domain, không nhập lẫn. |
| 4 | Excel nhiều sheet | Chọn sheet; số dòng và lỗi gắn đúng sheet/dòng; không tự gộp sheet. |
| 5 | Chỉ sales | Có sales summary; forecast theo điều kiện; `purchase_quantity=unavailable`. |
| 6 | Sales + inventory, thiếu purchases | Có inventory risk nếu đủ mốc; không mặc định thiếu purchases là lỗi; quantity theo điều kiện riêng. |
| 7 | Cột `SL xuất`/`Đơn giá` mơ hồ | `needs_confirmation`; không ghi fact trước khi xác nhận. |
| 8 | Cùng file/giao dịch tải lại | Trả duplicate/no-op hoặc kết quả cũ; tổng fact không tăng. |
| 9 | Khác mã, cùng tên | Hai sản phẩm tách biệt; alias chỉ sau duyệt. |
| 10 | Nhiều lỗi validation | Đúng tổng lỗi và vị trí file/sheet/dòng; không có fact từ đơn vị atomic lỗi. |
| 11 | Bổ sung ngày cũ | Chèn ngày mới chưa trùng; phần chồng lấn không rõ bị chặn/đòi quyết định; không âm thầm ghi đè. |
| 12 | Nhiều lần kiểm kê | Lưu từng thời điểm; truy vấn chọn snapshot phù hợp, không cộng các lần kiểm kê. |
| 13 | Không đủ lịch sử dự báo | `demand_forecast=unavailable/limited` có lý do; không tạo số giả. |
| 14 | File hỏng/quá giới hạn | Từ chối riêng file đó; fact/kết quả trước không đổi. |
| 15 | Retry sau lỗi | Không tạo fact trùng; giữ lịch sử lỗi và kết quả đã công bố. |
