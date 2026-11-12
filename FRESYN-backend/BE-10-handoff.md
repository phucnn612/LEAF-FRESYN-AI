# Bàn giao BE-10 — kiểm thử và an toàn Backend

Ngày 12/11/2026. Nhánh local `test/be10-backend-security`, nền `b73ec68`
của BE-08 và phần Backend BE-09 (PR #10). Khi bắt đầu, `origin/main` vẫn
ở `4ea9ce4`; BE-10 phụ thuộc mã trong PR #10. Chưa commit/push hoặc tạo PR
BE-10 theo yêu cầu người phụ trách.

Phần Backend đã có bằng chứng local, chờ review/CI. **Chưa đóng toàn bộ BE-10**:
E2E trên trình duyệt chờ Frontend. Người phụ trách chọn đo số liệu trước,
chưa chốt SLA mới; giữ ngân sách import 120 giây đã duyệt. MVP vẫn chạy cục
bộ bằng dữ liệu mẫu theo QĐ-05, scenarios/POS thật tiếp tục hoãn.

## 1. Rà soát và phạm vi

| Nhóm kiểm tra | Bằng chứng |
|---|---|
| CSV, giới hạn, đơn vị, làm tròn | Bộ reader/validator/import/API có sẵn; bổ sung upload nhị phân/tệp nén/cột lạ và lỗi hàng loạt qua HTTP. |
| Timeout và rollback | Test chậm body, chờ khóa, hết ngân sách sau ghi và lỗi DB ở BE-06–08; chạy lại toàn bộ. |
| Đồng thời và phục hồi | Test upload/retry/claim, giao dịch công bố, session owner mất, restart có sẵn; thêm hai PUT chi phí cạnh tranh qua HTTP thật. |
| Kết quả và phân vị | ML thật, LightGBM/fallback/unavailable, null/0, sai output và giữ active cũ đã có ở BE-08; chạy hồi quy. |
| Log/lỗi | Test Uvicorn thật trước/sau response kiểm tra SQL/input không xuất hiện trong log đã có; tiếp tục đạt. |
| Luồng Backend đầu cuối | Thêm tiến trình Uvicorn riêng: upload → ML thật → PostgreSQL → kết quả/chi phí/recommendation → restart. |
| Secret và dependency | Gitleaks mặc định cho lịch sử và working tree; pip-audit cho toàn bộ 46 gói công khai khóa trong constraints. |
| Hiệu năng | Công cụ đo bằng dữ liệu tổng hợp, HTTP thật và import tới commit, thời gian và RSS đỉnh. |

Không đổi schema, migration, ERD vật lý, endpoint, giới hạn CSV hoặc mã lỗi
công khai. Sau lần kiểm tra BE-10 ban đầu, người phụ trách yêu cầu rà soát cả
Backend–ML trước BE-11: đã sửa thêm sáu vấn đề và bổ sung 16 ca. Chi tiết ở
[báo cáo rà soát](../docs/03-Ky-thuat/Ra-soat-Backend-ML-truoc-BE11.md), gồm tác động
metadata model (`selling_hours`) và các lỗi về dữ liệu thiếu/đánh giá.

## 2. Lỗi đã tái hiện và sửa

Multipart có một file hoàn chỉnh, sau đó mở part kế tiếp nhưng thiếu dấu kết
thúc toàn bộ message, trước đây vẫn trả **202 và ghi dataset/run**. Nếu bị cắt
ngay trong file đầu, còn có `ResourceWarning` do file tạm chưa đóng.

Nguyên nhân: `python-multipart` hiện không kiểm tra trạng thái kết thúc trong
`finalize()`. Starlette có thể trả về những part đã hoàn thành trước đó.

Backend theo dõi callback `on_end`. Nếu hết stream mà chưa có callback này,
ném `MultiPartException` ngay trong bước parse để Starlette đóng cả file đang
dở; API trả **400/file_rejected**, `details.reason=invalid_multipart`, trước
validate/import/schedule. Ba ca hồi quy kiểm tra không có dataset và file tạm
đều đóng. Multipart đầy đủ vẫn trả 202.

Những ca mới khác: không tin Content-Length khi body chia chunk; disconnect
trước đủ body không gọi import; mã giống SQL được lưu như dữ liệu tham số;
tên file có `../` chỉ là metadata; chi tiết lỗi giới hạn 100 và không lặp lại
giá trị CSV. Các điều kiện này được kiểm tra bằng dữ liệu tổng hợp.

## 3. Bằng chứng kiểm thử

**474 tests đạt: 278 Backend + 196 ML**, không skip trên macOS, PostgreSQL
test 17.11, Python 3.14.7, `OMP_NUM_THREADS=2`, `CI=true`, `-W error`.
BE-10 ban đầu thêm 16 ca: 12 upload, 1 HTTP đầu cuối và 3 bảo vệ công cụ benchmark
(mốc 458 tests). Rà soát trước BE-11 thêm 16 ca Backend–ML; bộ đầy đủ đạt trong 22,12 giây.

Từ `FRESYN-backend`, khởi động PostgreSQL test nếu chưa có:

```bash
docker compose -p fresyn-test -f ../FRESYN-infra/docker-compose.test.yml up -d --wait

OMP_NUM_THREADS=2 CI=true \
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

Fixture kiểm tra đúng database **và** role `fresyn_test`, áp dụng migration
thật và chỉ dọn dữ liệu do test tạo. Không dùng DB cửa hàng. Test HTTP mới
dùng socket kế thừa và một tiến trình Uvicorn riêng, cwd tạm không có `.env`;
không mock ML. Watchdog của test không phải SLA sản phẩm. Test HTTP/socket và
benchmark dùng POSIX (macOS/Linux); trên Windows, 4 ca phụ thuộc POSIX được
skip, các bài ASGI/PostgreSQL còn lại vẫn chạy.

`pip check`, `alembic check`, `git diff --check` đạt. Workflow security mới
đã kiểm tra cú pháp YAML và chạy các lệnh tương ứng local; **chưa có kết quả
GitHub CI cho BE-10**. Đã build lại image ứng dụng và kiểm tra thêm trong
Docker giới hạn 2 CPU/2 GiB; xem mục 5.2.

## 4. Quét secret và dependency

- `.gitleaks.toml` bật `useDefault=true`; không thêm allowlist để bỏ qua phát hiện.
- Gitleaks **8.30.1**, image chính thức khóa digest: quét 32 commit local
  (`git --log-opts=--all`) và bản sao file working tree theo Git ignore, gồm
  mã BE-10 chưa commit. Không phát hiện secret theo bộ rule đã chạy. Bản sao
  loại `.env`, môi trường ảo và dữ liệu/model bị ignore; không gửi file lên mạng.
- pip-audit **2.10.1**, `--disable-pip --no-deps --strict`: **46 gói công khai,
  0 advisory tìm thấy, 0 gói bị skip** tại thời điểm kiểm tra. Gói `fresyn-ml`
  là mã local, được loại rõ khỏi truy vấn PyPI và kiểm tra bằng source/tests.
- Audit chỉ gửi tên/phiên bản dependency lên PyPI. Công cụ cài trong venv tạm
  riêng, không thay dependency runtime hoặc constraints của Backend.
- `.github/workflows/security-checks.yml` thêm job `Secrets and dependencies`
  cho PR và push main: quét lịch sử với rule mặc định, output che secret,
  sau đó audit dependency. Job thất bại nếu phát hiện hoặc audit không đầy đủ.

Chạy Gitleaks cho lịch sử, từ gốc repo, sau khi có commit cần kiểm tra:

```bash
docker run --rm --network none -v "$PWD:/repo:ro" \
  ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f \
  git /repo --config /repo/.gitleaks.toml --redact --no-banner --log-opts=--all
```

Chế độ `git` kiểm tra commit; **không bao gồm thay đổi chưa commit**. Lần quét
working tree local đã dùng bản xuất riêng của file tracked/unignored, không
quét trực tiếp `.env`. Các lệnh pip-audit tái lập nằm trong workflow security.

Nguồn công cụ: [Gitleaks](https://github.com/gitleaks/gitleaks),
[pip-audit](https://github.com/pypa/pip-audit).
Quét tự động không chứng minh không có lỗ hổng; không bao gồm đánh giá binary
OS/OpenMP, pentest production hoặc dữ liệu chưa đưa vào Git.

## 5. Đo hiệu năng local

Python 3.14.7, macOS 26.4.1 ARM64, PostgreSQL 17.11 trong Docker test,
LightGBM 4.6.0, OMP 2 threads. Mỗi case chạy một tiến trình riêng, một lần
đo trên cửa hàng mới, tự xóa đúng dữ liệu vừa tạo. Không dùng POS thật.

| Case | Hình dạng dữ liệu tổng hợp | Thời gian | RSS đỉnh Python |
|---|---|---|---|
| `smoke` | 4 SKU × 100 ngày = 400 dòng, 32.450 byte, đủ 24 cờ giờ false | Nhận upload 202: **0,206 s**; upload đến công bố: **1,364 s**, dùng `lightgbm_quantile` | **208,8 MiB**, tiến trình API |
| `import73k` | 200 SKU × 365 ngày = 73.000 dòng, 2.336.042 byte, chỉ dữ liệu ngày | **1,493 s**, đọc → validate → commit | **235,7 MiB**, tiến trình import |
| `import73k-hourly` | 73.000 dòng, 5.840.450 byte, 24 cờ giờ → 1.752.000 hàng giờ | **27,416 s**, đọc → validate → commit | **589,6 MiB**, tiến trình import |

Latency HTTP loopback sau công bố, 20 request tuần tự/endpoint, gồm serialization:

| API | Trung vị (ms) | p95 mẫu (ms) |
|---|---|---|
| health DB | 1,55 | 1,85 |
| products | 3,25 | 3,65 |
| demand | 5,24 | 6,37 |
| stockouts | 4,98 | 5,82 |
| recommendation (preview) | 3,88 | 4,58 |

RSS là mức đỉnh của cả tiến trình Python, không phải bộ nhớ tăng thêm của một
request và **không gồm PostgreSQL/Docker**. Hai case 73.000 dòng chỉ đo import
service, không gồm HTTP hoặc chạy ML. Case HTTP/ML trong bảng chỉ có 400 dòng.
Phép đo ML lớn và smoke container sau đợt sửa nằm ở mục 5.1–5.2. Chưa đo tải
nhiều client, POS thật hoặc giới hạn 100.000 dòng/20 MiB; không suy ra
throughput, chi phí production hoặc chất lượng mô hình.

Chạy lại sau khi pytest đã áp dụng migration test; dùng venv Backend có dev
dependencies. Công cụ yêu cầu `FRESYN_TEST_DATABASE_URL` rõ ràng, từ chối
database/role sai, không fallback sang `DATABASE_URL` hoặc `.env`:

```bash
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python scripts/benchmark_backend.py --case smoke

FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python scripts/benchmark_backend.py --case import73k

FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python scripts/benchmark_backend.py --case import73k-hourly
```

Không đưa benchmark lớn vào CI thường xuyên. Các số trên là baseline local
trước đợt sửa ML của rà soát trước BE-11 (không phải số đo lại sau sửa),
không phải ngưỡng pass/fail. Người phụ trách chọn chưa đặt SLA mới.

### 5.1. ML riêng sau rà soát

Chạy script có sẵn `FRESYN-ml/scripts/measure_pipeline.py`, OMP 2, một lần/mỗi
case trong tiến trình mới. Dữ liệu từ 50 chuỗi mẫu train + eval có sẵn local,
nhân bản mã sản phẩm 15 lần thành 750 SKU; không tải thêm hoặc đổi bản chia
nghiên cứu. Mỗi bảng được xem như lịch sử upload để đo pipeline ứng dụng;
mẫu nhân bản **không dùng để kết luận chất lượng mô hình**.

| Môi trường | Dòng / SKU | Chuẩn bị bảng | ML `run_pipeline` | RSS đỉnh Python |
|---|---|---|---|---|
| macOS ARM64, Python 3.14.7 | 4.850 / 50 | 0,06 s | 2,96 s | 191,9 MiB |
| macOS ARM64, Python 3.14.7 | 72.750 / 750 | 0,58 s | **14,43 s** | **825,9 MiB** |
| Docker Linux ARM64, 2 CPU/2 GiB, không swap | 72.750 / 750 | 1,66 s | **16,07 s** | **592,3 MiB** |

Cả 750 SKU có kết quả `available`; backtest fit 63.555 dòng nhãn, dự báo ngày
mai fit 68.655 dòng nhãn. Thời gian ML gồm phục hồi/backtest/forecast/validate,
không gồm chuẩn bị bảng, HTTP, import hoặc DB. RSS không gồm PostgreSQL hay
toàn cgroup, không so trực tiếp số bộ nhớ giữa macOS/Linux. Một lần đo chưa
cho biết p95 hoặc SLA.

Tái lập từ `FRESYN-ml` có dev dependencies và hai parquet mẫu đã chuẩn bị:

```bash
OMP_NUM_THREADS=2 .venv/bin/python scripts/measure_pipeline.py --copies 15 --repeat 1
```

Ngày 12/11/2026 người phụ trách Backend–ML xác nhận **QĐ-04: huấn luyện trên
dữ liệu cửa hàng sau mỗi upload cho MVP**. Đã cập nhật sổ quyết định; xác nhận
này không thay thế review PR của nhóm.

### 5.2. Image và giới hạn Docker

Đã build mới `fresyn-backend:be10` từ working tree sau sửa Backend–ML, cài
source ML/config thật và dependency khóa trong constraints. Image ID local:
`sha256:1a3f6f3d378cc0ca0ffba424d17b289a004ab96f39684ada8fe485d609ee35f8`.
Docker Engine 29.7.2, Linux ARM64; image không chứa `.env`, dữ liệu/model.
`pip check` và `alembic check` trong image trên DB test đều đạt.

Thêm overlay [Compose Backend](../FRESYN-infra/docker-compose.backend.yml):
một worker, OMP 2, 2 CPU/2 GiB, không swap, Uvicorn shutdown 25 giây và Docker
grace 30 giây. `config --quiet` đạt; cgroup thực tế xác nhận `cpu.max` là
`200000 100000`, `memory.max` là `2147483648`.

Kiểm chứng chỉ trên DB/role **`fresyn_test`**, network test riêng; không khởi
động/sửa DB phát triển:

- Image chạy HTTP/CORS/preflight/lỗi/mã UTF-8 quá dài, upload CSV → ML thật →
  khuyến nghị/preview chi phí → retry → restart, giữ active cũ: đạt.
- Chạy đúng command của overlay bằng `compose up --wait`, gọi HTTP, sau đó
  `compose stop` và `up --wait`: đạt; shutdown exit 0, không OOM. Run giả lập
  còn dở được đổi thành `failed/process_interrupted`, kết quả cũ vẫn đọc được.
- Tệp tổng hợp **73.000 dòng × 24 cờ giờ** (200 SKU, 365 ngày) cũng qua toàn
  luồng HTTP/ML/DB, `lightgbm_quantile`, retry và restart. Đỉnh cgroup là
  **2.061.103.104 byte ≈ 1,92 GiB** (API + tiến trình kiểm tra + cache, không
  gồm DB), khá sát 2 GiB. Đây là smoke kiểm tra khả năng chạy trong giới hạn,
  không phải phép đo latency/SLA, không phải cùng bảng với mục 5.1.

Không thử gây OOM hoặc buộc kill ML đang tính. Người phụ trách chọn giới hạn
container và quy trình dừng/restart cho MVP; chưa thêm ngắt cứng riêng từng
run. Các cửa hàng test do smoke tạo đã được dọn. Hướng dẫn chạy/dừng/cập nhật
ở [README hạ tầng](../FRESYN-infra/README.md).

## 6. Điều kiện còn lại

- [ ] PR #10 được gộp; cập nhật nền BE-10 và đối chiếu diff để PR BE-10 không
  lặp lại các thay đổi BE-08/09 nếu PR trước được squash.
- [ ] Người phụ trách commit/push BE-10, tạo PR bằng [description](PR-BE10.md).
- [ ] Backend/ML pytest và job security mới xanh trên PR; có review theo nhóm.
- [ ] Frontend sẵn sàng để nghiệm thu UI E2E và các trạng thái BE-09 còn lại.
- [ ] Nếu cần cam kết hiệu năng hoặc triển khai production: chốt tải, máy đích
  và ngưỡng với nhóm rồi đo lại trên cấu hình đó.

Các giới hạn đã biết tiếp tục giữ rõ: mỗi STORE_ID một API worker, ML chưa có
hard timeout/cancel riêng. Container Backend đã giới hạn RAM/CPU, nhưng nhiều
request có thể cùng đọc/validate trước khóa DB và làm đầy giới hạn đó; chạy
venv không có giới hạn Docker. CORS không phải authentication; phạm vi hiện
tại chỉ trình diễn cục bộ với dữ liệu mẫu như QĐ-05.
