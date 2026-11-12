# Bàn giao BE-06 — CSV import

Ngày 12/11/2026: **BE-06 hoàn thành**, PR #7 đã merge vào main tại `0757c0f`.
Git remote đã được đối chiếu; người phụ trách xác nhận PR đã có review và yêu
cầu đóng BE-06. Trạng thái từng check CI chưa được truy vấn độc lập trong phiên
này; không dùng kết quả local bên dưới để thay thế bằng chứng GitHub.

## Phạm vi đã hoàn thành

| Task | Kết quả |
|---|---|
| 1. Đọc tệp | [Reader](app/services/csv_reader.py): 20 MiB, 100.000 dòng dữ liệu, 53 cột; UTF-8/BOM, bảo toàn chuỗi, SHA-256; từ chối lỗi cấu trúc và vượt giới hạn. |
| 2. Kiểm tra và chuyển kiểu | [Adapter](app/services/csv_validation.py) gọi validator ML chung trước khi chuyển ngày/Decimal half-up/boolean nullable. Kiểm tra khả năng lưu `numeric(20,6)`; lỗi đếm đủ, tối đa 100 chi tiết. |
| 3. Ghi snapshot | [Service](app/services/csv_import.py) kiểm tra trước giao dịch, khóa cửa hàng, đọc lại run dở dang, đối chiếu đơn vị đã công bố; ghi product/snapshot/ngày/giờ/run queued và commit một lần. Lỗi rollback toàn bộ. |
| 4. Kiểm thử và đo | 22 ca import, gồm hai upload cạnh tranh, đọc lại sau chờ khóa, lỗi CHECK ở bước ghi run, batch 1.001 sản phẩm và cách ly cửa hàng. Đã đo CSV 73.000 dòng đủ 53 cột. |
| 5. CI và bàn giao | Backend CI cài ML từ cùng repo và chạy cả Backend/ML với `-W error`; giữ tên check bảo vệ nhánh. Docker build từ gốc repo; có README, script benchmark và báo cáo này. |

Validator ML được sửa precision Decimal cục bộ cho đối soát sát ngưỡng với
nguồn dài hơn 28 chữ số, có hai ca hồi quy. Backend cài cùng source này để tránh
hai nơi dùng kết quả kiểm tra khác nhau. Cảnh báo TestClient cũ đã hết sau khi
thêm `httpx2` vào dependency dev và constraints.

## Quy tắc dữ liệu

- Mã được trim nhưng giữ số 0 đầu và phân biệt hoa/thường. Cùng mã/cửa hàng giữ
  `product.id`; đổi tên không tạo danh tính mới, không sửa chi phí cũ.
- Theo lựa chọn người phụ trách, tên snapshot là tên không trống ở ngày mới
  nhất; mọi tên trống thì `NULL`, không phụ thuộc thứ tự dòng CSV.
- Cùng mã đổi đơn vị so với snapshot active bị từ chối. Nếu vắng ở active,
  đối chiếu snapshot từng công bố chứa mã; snapshot chưa công bố không xác lập
  đơn vị. Xung đột đếm theo mã, giữ tối đa 100 chi tiết sắp xếp theo mã.
- Chưa đủ ngữ cảnh giờ bán thì `stockout_hours=NULL`. Cờ giờ giữ ba trạng thái
  `true/false/NULL`; có cờ nhưng không có bán giờ thì lượng giờ `NULL`.
- Dataset mới chưa active, chưa có `active_run_id`. Tạo run `queued` không thay
  kết quả đang phục vụ. Tải lại cùng hash được phép khi không có run dở dang.
- `file_name` chỉ dùng hiển thị. Chưa lưu tệp CSV gốc, nên `file_storage_key=NULL`.
  PostgreSQL giữ snapshot quan sát để xử lý; không dùng tên tệp làm đường dẫn.

Service yêu cầu cửa hàng đã tồn tại và nhận `Engine`, tự quản lý connection và
transaction `READ COMMITTED`. `ImportResult` chỉ được trả sau commit. Mọi đường
upload/retry/công bố triển khai sau phải tuân thủ cùng giao thức khóa cửa hàng
trong [ERD mục 4.1](../docs/03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md#41-giao-thức-nhận-lượt-và-công-bố--đặc-tả-be-04).

## Bằng chứng local

Môi trường đo: Python 3.14.7, macOS 26.4.1 ARM64, PostgreSQL 17.11 trong
Docker test riêng; SQLAlchemy 2.1.8, pandas 3.1.1, NumPy 2.5.4.

| Kiểm tra | Kết quả |
|---|---|
| Backend + ML, PostgreSQL bật, `-W error` | 139 passed: 111 Backend + 28 ML. |
| Hai upload cùng cửa hàng | Cả hai đến bước khóa khi hàng store đang bị giữ; sau nhả khóa, một yêu cầu commit, một `RunInProgress`; chỉ một snapshot/run/product mới. |
| Run được tạo lúc upload chờ khóa | Upload kiểm tra lại sau lấy khóa, thấy run mới commit và từ chối, không ghi product/sales. |
| Lỗi DB ở bước cuối | CHECK từ chối status run; snapshot và product/sales mới rollback, snapshot đang phục vụ giữ nguyên. |
| Migration và dependency | Alembic check và `pip check` đạt; không thêm migration trong BE-06. |
| Đóng gói | Image `fresyn-backend:be06` build thành công; smoke reader/adapter/import service trong container đạt. |
| Dọn dữ liệu kiểm thử | Đọc lại xác nhận cả 11 bảng nghiệp vụ của database test không còn dữ liệu sau tests và benchmark. |

### Đo 73.000 dòng

Script [benchmark_csv_import.py](scripts/benchmark_csv_import.py) sinh **dữ liệu
tổng hợp**, 200 sản phẩm × 365 ngày, đủ 24 cột lượng giờ và 24 cột cờ giờ. Mỗi
tệp 10.074.775 byte, dưới 20 MiB. Tệp sai đặt `sale_qty=-1` ở mọi dòng, vẫn giữ
các cột giờ. Đây là đo phần mềm, không phải kết quả đánh giá mô hình hay dữ liệu
POS Việt Nam.

| Phép đo | Kết quả |
|---|---|
| Hợp lệ, đọc + validate/adapter, 3 lần | 2,672 / 2,471 / 2,592 giây; trung vị **2,592 giây**. |
| Sai 73.000 dòng, đọc + validate, 3 lần | 0,287 / 0,260 / 0,262 giây; trung vị **0,262 giây**. Đếm 73.000 lỗi, giữ 100 chi tiết. |
| Import đầy đủ, một lần | **28,486 giây**, gồm đọc/validate/adapter/ghi/commit. Đọc lại xác nhận 73.000 hàng ngày và 1.752.000 hàng giờ. |

Script dọn đúng cửa hàng benchmark do nó tạo, không truncate các bảng. Không
đặt ngưỡng CI dựa trên số đo máy này. Chưa đo phân vị độ trễ, nhiều cửa hàng hay
toàn bộ 100.000 dòng với dữ liệu giờ. Lần import đo trên cửa hàng mới, không đại
diện chi phí truy vấn khi đã tích lũy nhiều snapshot lịch sử.

**BE-07 phải chọn thời gian chờ cho cả import**, vì ghi DB chiếm phần lớn thời
gian trong phép đo. Chưa bật endpoint đồng bộ hoặc tự chốt timeout tại BE-06.

## Lệnh kiểm tra

Từ gốc repo, bật riêng PostgreSQL test:

```bash
docker compose -p fresyn-test -f FRESYN-infra/docker-compose.test.yml up -d --wait
cd FRESYN-backend
```

Cài lại backend và source ML sau khi kéo thay đổi:

```bash
python -m pip install -c constraints.txt ../FRESYN-ml -e '.[dev]'
```

Kiểm thử đầy đủ từ `FRESYN-backend`:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

Nếu thiếu URL test, local skip integration tests; kết quả đó không chứng minh
service DB đạt. CI bắt buộc URL test. Các test schema dùng rollback; các test
service tự commit vào cửa hàng fixture rồi dọn đúng dữ liệu đó sau mỗi ca.

Đo lại (không chạy mặc định trong pytest/CI):

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m scripts.benchmark_csv_import --rows 73000 --repeats 3 --import-db
```

Bỏ `--import-db` nếu chỉ đo đọc/kiểm tra/chuyển kiểu. Script chỉ cho phép ghi
vào database và role `fresyn_test`, xác minh danh tính kết nối trước khi ghi.
Chạy kiểm thử trước để migration được áp dụng, rồi mới chạy benchmark.

## Tiếp nối BE-07 và BE-08

BE-07 thêm router/schema và ánh xạ `CsvFileRejected`, `CsvInvalid`,
`ProductUnitConflict`, `RunInProgress`, `StoreNotFound` sang hợp đồng API.
Chốt cấu hình cửa hàng và timeout, kiểm tra request/response/OpenAPI; HTTP chưa
được triển khai ở BE-06. Không trả thành công hoặc khởi chạy nền trước commit.

BE-08 thêm retry, nhận run, chạy ML, xuất bản, khôi phục khi tiến trình chết.
Các test upload/upload không chứng minh upload/retry hay công bố an toàn; cần
kiểm thử riêng khi các đường đó tồn tại. Cũng chưa có cơ chế lưu/xóa CSV gốc,
authentication, triển khai công khai hoặc đo tải production trong phase này.

## Checklist trước khi gộp

- [x] Hoàn thành năm task BE-06 và bằng chứng local tương ứng.
- [x] Giữ nguyên schema; không thêm endpoint hoặc thuật toán pipeline ML.
- [x] Tài liệu ghi rõ lựa chọn tên sản phẩm, giới hạn, sai khác trạng thái và đo hiệu năng.
- [x] Người phụ trách kiểm tra diff, commit/push và mở PR #7.
- [x] PR có review và được nhóm merge theo xác nhận người phụ trách; workflow hai check đã có trong PR. Kết quả từng check chưa xác minh độc lập trong phiên đóng phase.
- [x] PR #7 đã merge ở `0757c0f`, lộ trình chuyển BE-06 sang `Xong` theo yêu cầu người phụ trách.

Tiêu đề commit/PR gợi ý: `feat(backend): implement BE-06 transactional CSV import`.
