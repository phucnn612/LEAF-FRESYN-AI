# MVP+ — Resolution Tracking sau Design Review Phase 02

> **Trạng thái:** đề xuất thiết kế, chưa phê duyệt implementation. Cơ sở: [12 findings gốc](Design-review-Phase-02.md), repo tại `d8f90ec`. `Resolved` ở đây chỉ nghĩa là **lỗ hổng thiết kế đã được mô tả nhất quán và có tiêu chí kiểm chứng**, không có nghĩa mã đã viết hoặc nhóm đã duyệt. `Pending Approval` nghĩa là có phương án an toàn và hợp đồng đề xuất nhưng cần quyết định nghiệp vụ/phạm vi. `Unresolved` nghĩa là thiếu bằng chứng để chọn giải pháp. Không sửa MVP CSV 0.1, schema `0001`, API hay ML runtime.

## 1. Danh sách đầy đủ và Resolution Tracking

| ID | Severity | Root cause → impact | Proposed fix | Status | Documents affected / evidence | Remaining risk |
|---|---|---|---|---|---|---|
| **DR-01** | High | Chưa biết nguồn là tổng ngày hay dòng giao dịch, chưa có quy tắc nguồn có hiệu lực → cộng trùng hoặc bỏ doanh số. | Tách grain; fail closed khi overlap; một daily value có hiệu lực; ID giao dịch chỉ khi nguồn chứng minh. | **Pending Approval** | [FRS](Yeu-cau-chuc-nang.md#quy-tắc-an-toàn-cho-import-bổ-sung), [ERD](Kien-truc-du-lieu.md#quy-tắc-hợp-nhất-và-chống-trùng), [review](Design-review-Phase-02.md#b-architecture-findings). | Chưa có fixture POS/nguồn ưu tiên, hoàn trả/huỷ. |
| **DR-02** | High | ML lấy max date chung, import mới có thể chỉ cập nhật vài SKU → mất dự báo SKU khác. | Chặn snapshot ML mới khi cutoff chưa đóng và đủ SKU; giữ active run cũ; không điền 0. | **Pending Approval** | [FRS](Yeu-cau-chuc-nang.md#quy-tắc-an-toàn-cho-import-bổ-sung), [adapter](Kien-truc-du-lieu.md#cutoff-và-tính-đầy-đủ-của-snapshot-ml), [mã ML](../../FRESYN-ml/src/fresyn_ml/pipeline.py). | Chưa chốt ai xác nhận ngày đóng, tập SKU, trigger và target date. |
| **DR-03** | High | `fact_type/fact_id` đa hình và khóa dedupe chưa ép được bằng FK/unique → fact trùng, lineage sai. | `source_row` có FK theo store, fact trỏ nguồn bằng FK cụ thể; unique active daily/ID nguồn, transaction lock. | **Pending Approval** | [ERD](Kien-truc-du-lieu.md#erd-logic-đề-xuất), [quy tắc](Kien-truc-du-lieu.md#quy-tắc-hợp-nhất-và-chống-trùng). | Khóa tự nhiên cuối cùng phụ thuộc grain/ID nguồn được duyệt. |
| **DR-04** | High | `STORE_ID` cấu hình không xác thực người dùng → rủi ro đọc/ghi dữ liệu thật. | Demo local fixture ẩn thông tin; trước dữ liệu thật/công khai phải có auth, store-scope query/FK, deny cross-store. | **Pending Approval** | [Gap MP-01](Gap-analysis.md#quyết-định-cần-nhóm-phê-duyệt), [API](Yeu-cau-chuc-nang.md#api-contract-đề-xuất-chưa-triển-khai), [bảo mật MVP](../03-Ky-thuat/Bao-mat.md). | Nhóm chưa chọn phạm vi triển khai và cơ chế auth. |
| **DR-05** | High | API có `202 validate` không có GET; không duyệt warning sau validation; mapping version thiếu precondition → commit stale. | State machine sheet/batch, GET validation, mapping ETag, approval sau validation, commit gắn version/idempotency. | **Resolved** | [FRS states/API](Yeu-cau-chuc-nang.md#trạng-thái-và-giao-dịch), [AI flow](Thiet-ke-AI.md#workflow-human-in-the-loop), [roadmap](Lo-trinh-phat-trien.md). | Endpoint/tên mã lỗi cuối cùng phải được duyệt P2; chưa triển khai/test runtime. |
| **DR-06** | High | File ngoài DB chưa có giao thức durable/reconcile → file mồ côi hoặc metadata trỏ file mất. | Temp → kiểm tra/hash → finalize immutable object → metadata commit; reconcile, `source_missing`, chặn fact, backup/retention. | **Pending Approval** | [vòng đời nguồn](Kien-truc-du-lieu.md#vòng-đời-file-nguồn-và-phục-hồi), [FRS API](Yeu-cau-chuc-nang.md#api-contract-đề-xuất-chưa-triển-khai). | Storage/retention/backup và ngưỡng tải chưa duyệt; chưa thử crash. |
| **DR-07** | High | MVP C trả mức hàng mục tiêu, UI/export “Đơn nhập” dễ hiểu thành lượng phải mua → quyết định sai. | `target_stock_level` và `purchase_quantity` tách capability; UI/export ghi rõ đơn vị/ngày/giới hạn; không bật quantity khi thiếu quy tắc. | **Pending Approval** | [capability](Yeu-cau-chuc-nang.md#capability-contract), [roadmap P7](Lo-trinh-phat-trien.md), [Mô-đun C](../03-Ky-thuat/Mo-dun-C-Quyet-dinh-nhap-hang.md). | Chưa có tồn còn dùng được, lead time, quy cách và phép đánh giá. |
| **DR-08** | Medium | CSV có ngưỡng cụ thể, XLSX/batch chưa có budget/sheet/formula policy → treo hoặc đọc sai. | Parser không thực thi; mapped formula không có giá trị tin cậy bị chặn; resource budget P2. | **Pending Approval** | [FRS API](Yeu-cau-chuc-nang.md#api-contract-đề-xuất-chưa-triển-khai), [AI parsing](Thiet-ke-AI.md#phân-công-cách-xử-lý), [roadmap P2/P3](Lo-trinh-phat-trien.md). | Chưa đo máy demo/fixture XLSX; chưa có ngưỡng số. |
| **DR-09** | Medium | Alias/version có trường actor nhưng không có quyền duyệt, lý do sửa → đổi nghĩa SKU/lịch sử. | Không gộp theo tên; alias/replacement version + actor/lý do; snapshot cũ bất biến. | **Pending Approval** | [ERD identity](Kien-truc-du-lieu.md#erd-logic-đề-xuất), [Gap MP-04](Gap-analysis.md#quyết-định-cần-nhóm-phê-duyệt). | Chưa có actor/quyền duyệt và chính sách đổi mã/đơn vị. |
| **DR-10** | Medium | Sheet atomic nhưng phụ thuộc product master và conflict trong batch chưa có thứ tự → kết quả tùy thứ tự request. | Dependency preflight, product identity trước fact, chặn sheet liên quan khi conflict, batch `partial_success`. | **Pending Approval** | [FRS states](Yeu-cau-chuc-nang.md#trạng-thái-và-giao-dịch), [Gap MP-05](Gap-analysis.md#quyết-định-cần-nhóm-phê-duyệt), [roadmap P5](Lo-trinh-phat-trien.md). | Nhóm chưa duyệt phạm vi atomic toàn batch hay từng sheet. |
| **DR-11** | Medium | Roadmap để migration staging ở P5 dù P3/P4 cần state bền; FE chạm API muộn. | Migration additive theo P3/P4/P5; FE–BE vertical slice từng phase, P7 regression. | **Resolved** | [roadmap P3–P7](Lo-trinh-phat-trien.md), [migration](Kien-truc-du-lieu.md#migration-an-toàn-sau-phê-duyệt). | Cần đo effort khi có fixture; chưa triển khai. |
| **DR-12** | Medium | Chưa có fixture POS/XLSX và ground truth → chưa đo được mapping Việt/Anh/confidence. | Thu fixture đã ẩn thông tin, chia train/eval, đo false suggestion và ambiguous detection trước LLM. | **Unresolved** | [AI evidence gate](Thiet-ke-AI.md#quy-tắc-confidence-và-đánh-giá), [roadmap P1](Lo-trinh-phat-trien.md). | Không thể kết luận chất lượng cho dữ liệu thật khi chưa có mẫu. |

**Phân loại:** kỹ thuật có thể chốt trong tài liệu để review: state machine/idempotency, FK lineage, file reconcile, migration theo phase (DR-03/05/06/11). Cần nhóm xác nhận nghiệp vụ: grain, nguồn authoritative, ngày đóng và SKU, data correction/alias, phạm vi auth, tồn/lead time, batch atomicity (DR-01/02/04/07/09/10). Chưa thể xác minh bằng repo: chất lượng rule mapping trên POS thật, ngưỡng XLSX và hiệu năng/crash thực tế (DR-08/12, phần DR-06). Một finding có thể thuộc nhiều nhóm; `Resolved` không xóa nhu cầu kiểm thử sau này.

## 2. Quy tắc, hợp đồng và phép kiểm theo từng finding

### DR-01 — Chống tính trùng doanh số

- **Nguyên nhân/ảnh hưởng:** nguồn daily aggregate và transaction không có grain rõ; nhập bổ sung có thể phủ cùng ngày. Dự báo sẽ dùng tổng sai nếu cộng cả hai.
- **Business rule:** sheet phải được xác nhận grain. Trong cùng `(store, SKU, business_date, unit)`, daily total và tổng event không được cộng; hai nguồn khác nhau là `overlap_conflict` kể cả khi cùng giá trị. Duplicate chỉ khi cùng định danh nguồn/bản ghi hoặc retry đã chứng minh, vẫn giữ lineage. Không có ID transaction đáng tin thì không tự coi một dòng là giao dịch duy nhất. Nguồn ưu tiên, huỷ/hoàn trả và sửa quá khứ **chờ MP-02/03**.
- **ERD/API/flow:** `sales_day_fact` có version và một bản active theo khóa; `sales_event` có khóa nguồn sau xác minh; `source_row` và `sales_day_event` truy vết. Validation phải báo overlap trước approval; commit chặn conflict chưa quyết. Dựng snapshot ML chỉ từ bản active.
- **Acceptance/test:** tải cùng daily hai lần không tăng tổng; hai file cùng ngày khác giá trị trả conflict và không đổi fact active; event + daily cùng kỳ không bị cộng; retry/cạnh tranh trả một kết quả. API CSV 0.1 và `sales_daily` cũ **không đổi**.

### DR-02 — Ngày dự báo với dữ liệu không đều

- **Nguyên nhân/ảnh hưởng:** `run_pipeline` lấy max date chung; SKU không có dòng ở origin thành unavailable dù dữ liệu trước đó hợp lệ.
- **Business rule:** một snapshot ML dùng một `analysis_cutoff_date` đã đóng cho tập SKU được nhóm xác nhận. Ngày thiếu là unknown, không phải 0. Nếu file mới chỉ cập nhật vài SKU, fact được lưu nhưng **không công bố ML snapshot mới**; active result cũ vẫn phục vụ. Ai đóng ngày/tập SKU/trigger còn chờ MP-02/09.
- **ERD/API/flow:** `snapshot_source` ghi cutoff, target date, fact-set hash và coverage provenance; capability trả `incomplete_cutoff` theo SKU. Adapter chỉ đọc fact ≤ cutoff và không loại SKU để ép ML chạy.
- **Acceptance/test:** chỉ SKU A có ngày T+1 → active dataset/run, target date và gợi ý SKU B không đổi; sau khi đủ bằng chứng đóng ngày cho cả tập → run mới có origin T+1, không dùng fact tương lai; ngày thiếu không thành 0. Không đổi QĐ-10 của CSV 0.1.

### DR-03 — Toàn vẹn và truy vết nguồn

- **Nguyên nhân/ảnh hưởng:** một cặp `fact_type/fact_id` không có FK tới nhiều bảng; dedupe bằng Python không bảo vệ concurrency.
- **Business rule:** mỗi fact có nguồn bất biến; fact sai không được xóa lịch sử đã công bố. Khóa nghiệp vụ phụ thuộc grain MP-02, nhưng không chấp nhận fact không có nguồn hoặc khác store.
- **ERD/API/flow:** `source_row` unique `(sheet,row_number)` và có store; fact có FK `(source_row_id,store_id)` tới nguồn, `(product_id,store_id)` tới sản phẩm. Event-derived daily dùng bảng nối có FK typed. Partial unique cho daily active; DB lock + unique cho commit. API import detail truy ngược file/sheet/dòng/version.
- **Acceptance/test:** DB từ chối FK chéo store, source row không có, hai daily active cùng khóa; concurrent commit/retry không nhân đôi; một gợi ý truy ra fact-set và file. Các bảng MVP không bị đổi khóa.

### DR-04 — Phạm vi truy cập

- **Nguyên nhân/ảnh hưởng:** `STORE_ID` cố định là cấu hình vận hành, không phải tài khoản; dữ liệu thật trên bản công khai không được bảo vệ.
- **Business rule:** demo local chỉ dùng fixture công khai/đã ẩn thông tin. Nếu nhận dữ liệu cửa hàng thật hoặc mở dịch vụ công khai, phải có người dùng được xác thực, quyền trên store và audit hành động; nhóm chọn cơ chế ở MP-01.
- **ERD/API/flow:** mọi bảng mới mang hoặc truy được `store_id`, FK ghép; mọi GET/PUT/POST kiểm quyền theo ID resource. `store_id` từ client không cấp quyền. API trả 404/403 theo chính sách được duyệt, không tiết lộ file/sheet store khác.
- **Acceptance/test:** ID của store B dùng ở store A không đọc/ghi được; không có auth mà đường dữ liệu thật được bật thì cấu hình từ chối; local fixture vẫn chạy CSV cũ. Chưa có auth nên finding chờ phê duyệt phạm vi.

### DR-05 — Mapping → validation → approval → commit

- **Nguyên nhân/ảnh hưởng:** validation `202` thiếu GET, mapping update không khóa version, không có xác nhận cảnh báo sau kiểm tra.
- **Business rule:** mọi mapping đều được xác nhận trước validate; warning ảnh hưởng số liệu được chấp nhận **sau** validate; critical/conflict chưa xử lý không commit. Approval gắn actor/time/validation version; retry không tạo fact mới.
- **ERD/API/flow:** mapping version/ETag; `GET /validations/{id}`; approval resource; commit nhận validation + approval ID (nếu cần) và idempotency key; state sheet/batch ở [FRS](Yeu-cau-chuc-nang.md#trạng-thái-và-giao-dịch). Kết quả `202` có ID/Location. Auth actor cho dữ liệu thật vẫn chờ DR-04.
- **Acceptance/test:** validation async poll tới cuối; sửa mapping/source/fact version làm validation cũ `409/stale_validation`; không commit critical; warning chưa duyệt không commit; cùng key/payload commit hai lần chỉ một kết quả; khác payload cùng key `409`. Endpoint cũ không đổi.

### DR-06 — File nguồn và crash recovery

- **Nguyên nhân/ảnh hưởng:** DB và storage file không cùng giao dịch; mất file sau khi metadata có thể làm validation/import không tái lập.
- **Business rule:** không commit fact khi source missing/hash lệch; không xóa nguồn còn cần để truy vết fact/snapshot nếu chưa có bản lưu thay thế. Retention/backup thực tế chờ MP-08.
- **ERD/API/flow:** temp bounded upload → hash/check → immutable object finalize → metadata commit; `import_file` có key/hash/status; reconciler dọn orphan và phát hiện missing. API trả `source_missing`, hướng dẫn tải lại; không tái tạo từ preview.
- **Acceptance/test:** crash trước/sau finalize và trước/sau DB commit không làm DB trỏ sai byte hay tạo fact dở; orphan được dọn; mất object chặn validate/commit; hash thay đổi chặn. CSV MVP path không bị thay thế.

### DR-07 — Mức hàng mục tiêu và lượng phải mua

- **Nguyên nhân/ảnh hưởng:** C là newsvendor một kỳ, chưa trừ tồn; UI “Đơn nhập” và `recommended_qty` có thể bị hiểu là đơn đặt hàng.
- **Business rule:** capability `target_stock_level` có thể phục vụ khi B/C đủ điều kiện; `purchase_quantity` phải unavailable cho tới khi có tồn còn dùng được tại mốc đặt, lead time, quy cách và rule được đánh giá (MP-06). Không suy tồn chính xác từ vài lần kiểm kê.
- **ERD/API/flow:** capability response/CSV export nêu `quantity_kind`, target date, unit, snapshot/run, cảnh báo chưa trừ tồn/quy cách. FE MVP+ hiển thị nhãn “Mức hàng nên có” ngay tại bảng/in/CSV; không đổi API MVP 0.1 trong bước thiết kế.
- **Acceptance/test:** sales-only vẫn có mức mục tiêu nếu dự báo/chi phí hợp lệ nhưng purchase quantity unavailable; xuất/in không gọi mức mục tiêu là số phải đặt; thiếu tồn/lead time không có purchase quantity; màn MVP cũ vẫn tải được.

### DR-08 — Giới hạn parser CSV/XLSX

- **Nguyên nhân/ảnh hưởng:** API mới chưa có budget số, XLSX có ZIP/công thức/date system khác CSV; có thể hết RAM hoặc đọc sai.
- **Business rule:** không dùng công thức trong cột được mapping làm fact khi không có giá trị đã xác minh; sheet ẩn và ngày đa nghĩa cần người dùng xác nhận hoặc từ chối. Không thực thi macro/external link.
- **ERD/API/flow:** metadata lưu parser version, sheet visibility/date system, cell error; `file_rejected` có reason ổn định, preview giới hạn N và không làm thay nguồn. MP-09 phải chốt byte/file, byte/batch, sheet, row, column, cell, timeout sau đo máy demo.
- **Acceptance/test:** workbook nén bất thường, sheet ẩn, formula thiếu cache, ngày serial hai hệ, file sai định dạng, nhiều file vượt tổng budget đều bị chặn có lý do; CSV 0.1 vẫn theo giới hạn cũ.

### DR-09 — Định danh và sửa dữ liệu

- **Nguyên nhân/ảnh hưởng:** cùng tên khác mã có thể là hai SKU; alias/đổi đơn vị không có chủ thể duyệt và version.
- **Business rule:** không auto-merge theo tên; alias/replacement cần actor, thời điểm, lý do và quyền phù hợp. Cách xử lý không có mã, tái sử dụng mã, đổi đơn vị và ai duyệt còn chờ MP-04.
- **ERD/API/flow:** `product_alias` có `store/source/code/product/version/validity`, FK cùng store và unique alias active; API mapping cho user chọn SKU đã biết hoặc đánh dấu chưa xác định; correction tạo version mới, không viết lại snapshot đã công bố.
- **Acceptance/test:** hai mã cùng tên vẫn là hai product; alias chéo store bị DB chặn; đổi đơn vị không tự kế thừa chi phí; correction không làm biến đổi lịch sử run cũ. MVP `product`/`dataset_product` giữ nguyên.

### DR-10 — Phụ thuộc trong batch

- **Nguyên nhân/ảnh hưởng:** nhiều sheet có thể cùng tạo product hoặc cùng phủ ngày, kết quả lệ thuộc thứ tự commit.
- **Business rule:** preflight toàn batch cho product identity và overlap; sheet phụ thuộc product master/alias chưa duyệt thì `needs_confirmation`, không commit. Mặc định sheet atomic, batch có `partial_success`; nhóm còn quyết định có cần all-or-nothing toàn batch/nhập một phần trong sheet (MP-05).
- **ERD/API/flow:** `import_sheet` có dependencies/status, batch aggregate status; commit từng sheet trong giao dịch, conflict giữa sheet phát hiện trước hoặc dưới khóa DB, không quyết định bằng thứ tự request. API batch GET liệt kê sheet imported/blocked/failed và reason.
- **Acceptance/test:** đảo thứ tự upload/commit cho cùng batch cho cùng kết quả; product master lỗi chặn sheet phụ thuộc mà không xóa sheet khác đã thành công; hai sheet sales trùng ngày không cộng; UI báo partial success. CSV cũ không dùng batch mới.

### DR-11 — Thứ tự roadmap và kiểm thử dọc

- **Nguyên nhân/ảnh hưởng:** staging/mapping cần persistence trước P5; tích hợp FE muộn khiến contract mismatch phát hiện trễ.
- **Business rule:** mỗi phase có demo nhỏ và cổng kiểm chứng, không lấy P7 làm lần đầu UI dùng API thật.
- **ERD/API/flow:** migration additive staging P3, mapping/validation/approval P4, facts P5; FE/API đi dọc ở mỗi phase, P7 regression. Chi tiết ở [roadmap đã chỉnh](Lo-trinh-phat-trien.md).
- **Acceptance/test:** P3 restart vẫn xem được preview/status; P4 mapping/validation sống qua restart; P5 import history và lineage; P7 đủ 15 ca. Không migration trong lượt tài liệu này, MVP giữ nguyên.

### DR-12 — Bằng chứng mapping AI

- **Nguyên nhân/ảnh hưởng:** thiết kế rule/LLM chưa có fixture POS/XLSX và ground truth; không thể biết confidence/alias Việt–Anh có đúng.
- **Business rule:** AI chỉ gợi ý, mọi mapping cần người xác nhận; không tự tạo số/đơn vị. LLM chỉ xét khi rule đo được lỗi còn lại và nhóm duyệt MP-07.
- **ERD/API/flow:** mapping lưu rule/model version, evidence và lựa chọn cuối; API hiển thị mơ hồ, fallback khi LLM lỗi. Không thêm nhà cung cấp LLM ở phase này.
- **Acceptance/test:** fixture Việt/Anh có cột gần nghĩa, ngày đa nghĩa và 4 loại nguồn; chia tập chỉnh rule/đánh giá riêng; đo precision/top-1, false suggestion, ca mơ hồ phát hiện và thời gian sửa. Chưa có fixture nên vẫn **Unresolved**; MVP ML không bị đổi.

## 3. Quyết định còn chờ, rủi ro và readiness

| Loại | Có thể làm ngay ở mức tài liệu | Cần bằng chứng/phê duyệt trước code |
|---|---|---|
| Kỹ thuật | API lifecycle/version/idempotency, FK typed lineage, file reconcile, migration theo phase, nguyên tắc fail closed. | Duyệt hợp đồng P2; đo giới hạn tài nguyên và crash/retry trên fixture. |
| Nghiệp vụ | Ghi rõ lựa chọn cần chốt, giữ MVP và nguồn đã công bố khi thiếu căn cứ. | MP-01…06, MP-08/09: grain, authoritative source, correction, ngày đóng/SKU, actor/quyền, tồn/lead time, batch atomicity, storage/retention. |
| Chưa xác minh | Không đưa ra khẳng định hiệu quả trên dữ liệu thật. | File POS/XLSX có quyền dùng, ground truth mapping, khung giờ bán, số đo backtest/hiệu năng trên máy demo. MP-07 chỉ chặn LLM tùy chọn. |

**Readiness: NOT READY cho implementation MVP+.** DR-01/02/03/04/06/07 vẫn High và `Pending Approval`; DR-12 `Unresolved`. DR-05/11 được giải quyết ở **tài liệu** và có tiêu chí kiểm chứng, chưa phải đã triển khai. Sau khi nhóm chốt quyết định nghiệp vụ, xác minh fixture và cập nhật hợp đồng vật lý/API cuối, review lại tất cả High; không tự nâng verdict trong lượt này. Có thể tiếp tục P1/P2 ở mức khảo sát và phê duyệt thiết kế.
