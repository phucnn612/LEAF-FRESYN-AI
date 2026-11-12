# Bàn giao BE-08 — tích hợp ML và recommendation

Ngày 12/11/2026. Nhánh `feat/be08-ml-integration` bắt đầu từ main `4ea9ce4`
(PR ML #9), đã bao gồm BE-07 (PR #8, `41dc500`). Hoàn thành triển khai local,
**chờ rà soát**; bằng chứng local bên dưới, CI/review cần xác nhận trên PR gộp
BE-08 và phần Backend BE-09. Xem [PR description cuối](PR-BE08-BE09.md).

## Phạm vi đã thống nhất

- Dùng pipeline ML thật từ PR #9; nghiệm thu bằng FreshRetailNet mẫu, đơn vị
  `normalized`, giờ bán 06–21 theo cấu hình ML. Chưa áp dụng cho POS thật khi
  chưa xác minh giờ bán và ý nghĩa cờ hết hàng.
- Hoàn thành pipeline nền, trạng thái, retry, công bố và recommendation.
- Hoãn `/scenarios` theo lựa chọn người phụ trách; không tạo route/số liệu giả.
- Giữ kiến trúc MVP: thư viện ML gọi trong tiến trình API; không thêm Redis/Celery.

## Luồng đã triển khai

1. Upload kiểm tra và commit snapshot/run queued theo BE-06–07. Sau khi gửi
   response 202, tác vụ HTTP chỉ nộp run vào executor, không đợi ML hoàn tất.
2. Executor một thread nhận run `queued → running` một lần. Đọc đúng snapshot
   từ PostgreSQL, giữ mã và đơn vị, đổi sang bảng ML; số lượng gốc vẫn được
   giữ dạng Decimal để kiểm tra ranh giới lưu trữ.
3. Gọi `fresyn_ml.pipeline.run_pipeline` ngoài giao dịch/khóa store. Callback
   ghi tiến độ `recovery`, `backtest`, `forecast`, `validate` như ML thực tế.
4. Kiểm tra trạng thái mọi sản phẩm, bảng phục hồi, phân vị và metadata. Làm
   tròn half-up sáu chữ số; kiểm tra lại giới hạn, lưới và thứ tự sau làm tròn.
   Không điền mức thiếu, không gán nhu cầu thiếu bằng 0.
5. Giao dịch công bố khóa store rồi run: chỉ nhận run vẫn running, ghi đủ
   `run_product`/`recovered_demand`/`forecast_quantile`/metadata, đánh dấu thành
   công, tắt active cũ trước khi bật mới. Các thay đổi commit cùng nhau.
6. Lỗi: rollback công bố rồi ghi failed bằng giao dịch riêng; giữ nguyên cặp
   dataset/run cũ và chi phí. Nếu DB chưa ghi lỗi được, để run dở dang cho lần
   phục hồi tiếp theo. Không công bố kết quả trả về muộn của run đã kết thúc.

ML trả hợp lệ toàn bộ sản phẩm unavailable vẫn là run succeeded, không mượn
phân vị từ run cũ. Metadata lưu cấu hình/lưới/seed/phiên bản ML; `config_hash`
bao gồm cấu hình pipeline và cấu hình model/features thực tế. `code_version`
hiện nhận diện phiên bản gói `fresyn-ml/0.1.0`, không phải Git revision.
Không lưu/reuse model artifact trong BE-08; recommendation dùng phân vị đã lưu.

## API bổ sung

| Endpoint | Hành vi |
|---|---|
| `POST /api/v1/datasets/{dataset_id}/runs` | Tạo ID run mới sau commit; 202. Khóa store và từ chối 409 nếu còn queued/running. Kiểm tra lại đơn vị với snapshot đã công bố trước khi retry bản cũ. |
| `GET /api/v1/datasets/{dataset_id}/runs/{run_id}` | Tiến độ/trạng thái đúng run, kiểm tra cửa hàng và dataset. |
| `GET /api/v1/products/{product_id}/recommendation` | Đọc đúng cặp active, lấy phân vị tomorrow và gọi C; không huấn luyện lại A/B. |

Recommendation: truyền đồng thời `c_d` và `c_t` dương/hữu hạn để xem thử mà
không lưu; bỏ cả hai để dùng chi phí đã lưu. Thiếu chi phí giữ phân vị nhưng
alpha/lượng gợi ý null. Unavailable trả 200 với phân vị rỗng, method/alpha/lượng
null và cảnh báo. Trả rõ target date, đơn vị, phương pháp, trạng thái và giả
định giao trước giờ mở cửa, chưa trừ tồn/chưa làm tròn quy cách. Chi phí query
không được làm tròn theo kiểu lưu PUT; đây là phép xem thử trên số đã nhập.

Các lỗi run an toàn: `pipeline_failed`, `ml_output_invalid`,
`scheduling_failed`, `process_interrupted`. Không đưa SQL, input hoặc thông báo
exception gốc vào response/log của service. Chưa có runtime trả
`503/pipeline_unavailable` trước khi nhận upload/retry.

## Chạy và khởi động lại

Từ `FRESYN-backend`, cài lại gói ML sau khi pull:

```bash
python -m pip install -c constraints.txt ../FRESYN-ml -e '.[dev]'
# macOS: LightGBM cần OpenMP; chỉ cài nếu máy chưa có.
brew install libomp
OMP_NUM_THREADS=2 uvicorn app.main:app --reload
```

Windows không dùng lệnh Homebrew. Dockerfile cài `libgomp1` và đóng gói các
file cấu hình ML qua wheel; không cần cài Homebrew khi chạy Docker.
Giữ các bước PostgreSQL/migration/STORE_ID trong [README](README.md).
Không sửa `.env` hoặc seed database phát triển trong quá trình triển khai này.

**Một tiến trình API cho một STORE_ID** (`--workers 1`, mặc định). Startup giữ
session advisory lock PostgreSQL theo store; tiến trình thứ hai bị từ chối
trước khi phục hồi. Sau khi có quyền sở hữu, đánh dấu queued/running của đúng
store thành failed/process_interrupted rồi mới nhận HTTP. Không sửa run kết
thúc/cửa hàng khác hay con trỏ active. Shutdown bình thường đợi executor xong
rồi nhả lock; tiến trình chết thì PostgreSQL tự nhả session lock. Nếu ghi phục
hồi thất bại, startup thất bại, không bỏ qua để nhận thêm lượt.

Runtime kiểm tra session còn giữ đúng khóa trước nhận HTTP upload/retry,
trong giao dịch nhận lượt trước commit, trước claim/ML, tại callback tiến độ
và trước công bố dưới khóa store. Mất session/khóa hoặc không kiểm tra được
thì khóa runtime ở trạng thái mất quyền sở hữu: trả `503/pipeline_unavailable`,
rollback yêu cầu chưa commit, không tự reconnect/reacquire hoặc ghi failed từ
runtime cũ. Lượt chưa kết thúc do owner mới phục hồi khi startup. Cần restart
backend cũ để khởi tạo runtime mới. Kết nối owner được bảo vệ khi nhiều thread
cùng kiểm tra; shutdown chịu được session owner đã mất.

Không ngắt CPU ML tức thì: phép tính hiện tại dừng ở checkpoint tiếp theo;
trước khi công bố luôn kiểm tra lại quyền sở hữu. Owner mới có thể phục hồi
lượt đã mất owner dù phần tính toán cũ chưa tới checkpoint; phần cũ không được
công bố hoặc sửa trạng thái của owner mới.

Ngân sách 120 giây của BE-07 chỉ dành cho tiếp nhận/import, **không áp dụng cho
ML nền**. Chưa có ngắt cứng một phép tính ML đang treo hoặc SLA thời gian ML.
Số liệu lớn vẫn dùng CPU/RAM chung với API; cần đo tải trên nền tảng thật trước
khi mở rộng nhiều cửa hàng. Không suy ra hiệu năng production từ fixture.

## Ba phát hiện P2 từ ML

1. **Log lỗi 500:** đã tái hiện bằng HTTP/Uvicorn thật: hai ca RuntimeError và
   SQLAlchemy DataError ghi marker đầu vào dù response đã che nội dung.
   Starlette vẫn ném lại lỗi sau handler 500
   ([cơ chế xử lý lỗi](https://www.starlette.io/exceptions/)). Middleware HTTP
   thay lỗi bằng ngoại lệ cố định với `raise ... from None` trước lớp xử lý lỗi
   của Starlette. Log giữ loại lỗi và traceback an toàn; kiểm thử cả lỗi trước
   response và tác vụ nền sau response. Không thay cancellation/lifespan.
2. **Mã sản phẩm dài:** đã tái hiện trên PostgreSQL 17.11 test bằng mã khó nén
   10.240 byte; INSERT trực tiếp bị từ chối với SQLSTATE `54000`, giao dịch
   rollback. Giới hạn khóa B-tree phụ thuộc kích thước trang và dữ liệu sau nén
   ([PostgreSQL 17](https://www.postgresql.org/docs/17/btree.html)); không phải
   mọi chuỗi dài đều gây lỗi. Theo xác nhận của người phụ trách, CSV Contract
   bổ sung tối đa **1.024 byte UTF-8 sau trim**. Validator ML dùng chung trả
   `product_code_too_long`; Backend trả `422/csv_invalid` trước mọi INSERT/
   UPDATE/DELETE, không cắt/băm mã. Đã kiểm tra ranh giới ASCII, tiếng Việt,
   emoji, trim, giới hạn 100 chi tiết và khả năng upload tiếp sau lỗi.
   Giữ nguyên kiểu cột/ERD/migration; cần ML review thay đổi contract/validator.
3. **Docker thiếu configs:** Dockerfile đã copy `FRESYN-ml/configs` trước cài
   wheel; wheel đóng gói các YAML mặc định. Docker còn cài `libgomp1` để import
   LightGBM. Kiểm chứng bằng luồng HTTP gọi ML thật trong image, không mock.

## Ba lỗi P2 phát hiện khi rà soát Backend

- **Mất owner session:** kiểm thử disconnect, invalidate và nhả khóa; runtime
  cũ từ chối yêu cầu mới, không tự giành lại khóa. Kiểm thử takeover khi ML cũ
  đang chạy, mất khóa ngay trước công bố, giữa validation/import và retry;
  giao dịch rollback, kết quả cũ giữ nguyên và owner mới tiếp tục được.
- **Chi phí preview lớn:** sửa `fresyn_ml.decision.alpha_for` bằng cách chia cả
  hai chi phí cho giá trị lớn nhất trước khi cộng. `1e308/1e308` cho α=0,5,
  cùng lượng gợi ý với `1/1`, không tràn thành α=0. Không đổi giới hạn preview
  hoặc quy tắc lưu chi phí; có kiểm thử API và sáu ca số lớn/số rất nhỏ ở ML.
- **Số giờ hết hàng:** Demand tính tổng cờ true trong `selling_hours` của
  metadata **run đang phục vụ**. Chỉ có tổng khi tất cả giờ trong khung có cờ;
  thiếu hàng/cờ/window trả null, đủ cờ false trả 0. Không dùng config hiện tại
  hoặc run retry mới nhất, không đếm giờ ngoài khung. Đối chiếu đủ 180 ngày của
  mẫu. Snapshot không đổi: `sales_daily.stockout_hours` vẫn là null từ import;
  trường API được suy ra theo run để không ghi đè dữ liệu chung giữa các run.

## Kiểm chứng local

- Python 3.14.7, PostgreSQL 17.11, LightGBM 4.6.0, SciPy 1.18.1; dependency
  khóa trong constraints. Cài `libomp` đã giải quyết lỗi import LightGBM trên Mac.
- **415 passed: 232 Backend + 183 ML**, PostgreSQL test riêng, `CI=true`,
  `OMP_NUM_THREADS=2`, `-W error`; gồm các bài leakage của ML.
- 43 ca BE-08: ML thật/fallback/unavailable, LightGBM primary, phân vị sai,
  rollback tại bốn mốc công bố, cạnh tranh retry/retry và retry/upload, claim
  một lần, tiến độ từng run, startup/ownership, kết quả muộn, đơn vị retry,
  recommendation khi thiếu/sai/đổi chi phí và khi active đổi giữa lúc đọc.
- Thêm 17 ca hồi quy Backend và 6 ca ML cho ba lỗi P2 từ lượt rà soát Backend.
- `pip check`, `alembic check`, `git diff --check` đạt. Không đổi schema/migration.
- Docker build và HTTP smoke **đạt** với PostgreSQL test và mẫu công khai: upload → ML thật →
  active → recommendation; retry tạo lượt mới; restart phục hồi run dở dang và
  giữ kết quả đã công bố. Script tự dọn dữ liệu của cửa hàng test.
  Image cuối cũng đạt preview `1e308/1e308` (α=0,5, cùng lượng với `1/1`) và
  Demand trả tổng giờ hết hàng khi đủ cờ của mẫu.

Chạy lại từ `FRESYN-backend` sau khi bật Compose test:

```bash
OMP_NUM_THREADS=2 CI=true \
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

Không có kết quả CI GitHub cho thay đổi BE-08 trước khi push. Chỉ đánh dấu Xong
sau rà soát và điều kiện CI/review của nhóm; scenarios/POS thật vẫn hoãn rõ ràng.

## PR description

Tiêu đề: `feat(backend): integrate BE-08 ML pipeline and recommendations`

### Thay đổi gì

- Nối upload với pipeline ML chạy nền, tiến độ theo run và retry tạo ID mới.
- Kiểm tra đầu ra, lưu kết quả và công bố snapshot/run trong một giao dịch.
- Phục hồi run dở dang khi restart; giữ kết quả cũ khi lượt mới lỗi.
- Thêm recommendation từ phân vị đã lưu, đổi chi phí không huấn luyện lại.
- Bổ sung dependency OpenMP/config ML cho Docker, kiểm thử và tài liệu.
- Sửa lỗi log 500 có thể lộ CSV/SQL; bổ sung giới hạn mã sản phẩm dùng chung
  Backend–ML: 1.024 byte UTF-8 sau trim, trả 422 trước ghi database.
- Chặn runtime mất khóa nhận/ghi công việc; rollback upload/retry mất owner.
- Sửa α khi preview chi phí rất lớn; trả số giờ hết hàng theo đúng run/window.

### Vì sao

Hoàn thiện luồng CSV → A/B → PostgreSQL → C sau PR ML #9. Nghiệm thu bằng dữ
liệu mẫu; hoãn scenarios và POS thật theo phạm vi đã thống nhất.

### Đã kiểm tra thế nào

415 tests Backend/ML đạt trên PostgreSQL test với `-W error`; gồm ML thật,
leakage, rollback công bố, retry cạnh tranh, restart, kết quả muộn và chi phí.
Đã tái hiện lỗi khóa B-tree trên PostgreSQL và kiểm tra mã UTF-8 ở ranh giới;
4 ca HTTP/Uvicorn thật xác nhận log an toàn cả trước/sau response.
Thêm kiểm tra takeover/mất owner giữa giao dịch, α cực trị và số giờ hết hàng
theo run (đối chiếu đủ 180 ngày mẫu).
`pip check`/`alembic check` đạt. Xem bằng chứng Docker trong mục kiểm chứng trên.
CI GitHub cần xác nhận sau push.

### Ảnh hưởng

Thêm API retry/trạng thái từng run/recommendation; upload tự chạy nền sau 202.
Cần cài lại gói ML, giữ STORE_ID và chạy một API worker mỗi cửa hàng.
CSV Contract bổ sung giới hạn mã và mã lỗi `product_code_too_long` đã được
người phụ trách đồng ý; cần Backend và ML review. Không đổi schema PostgreSQL.
Scenarios chưa có route.
