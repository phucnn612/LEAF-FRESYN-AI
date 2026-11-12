# Lộ trình phát triển Backend FRESYN

> Ngày 11/11/2026, nhóm Fresyn duyệt thiết kế MVP một cửa hàng. BE-04 áp dụng các quyết định đó để duyệt lược đồ vật lý trước migration.

## Quy ước trạng thái

- **Chưa bắt đầu:** chưa bắt đầu. **Đang làm:** đang thực hiện.
- **Bị chặn:** không thể tiếp tục một phần việc vì thiếu điều kiện cụ thể. **Chờ rà soát:** đã có đầu ra nhưng còn thiếu xác minh hoặc phê duyệt.
- **Xong:** mọi tiêu chí đã có bằng chứng và đã được nhóm phê duyệt nếu yêu cầu. Trạng thái bên dưới không thay thế quyết định của nhóm.

## Tổng quan phase

| Phase | Công việc chính | Phụ thuộc | Tiêu chí chấp nhận | Trạng thái |
|---|---|---|---|---|
| 01 Foundation | FastAPI, môi trường, PostgreSQL, SQLAlchemy/Alembic, health, test, Docker. | Môi trường phát triển và Docker. | Backend, Swagger, DB, health, tests hoạt động. | Xong — phần kỹ thuật nền tảng đã qua rà soát độc lập ngày 12/11/2026; Docker/PG/migration/HTTP đã có bằng chứng local. Xem [biên bản](../03-Ky-thuat/Ra-soat-doc-lap-Backend-ML.md). Nghiệm thu máy thứ hai ghi riêng. |
| 02 Requirements & ERD | Phân tích MVP, ERD, khóa, ràng buộc, câu hỏi nghiệp vụ. | Tài liệu hiện có. | Có ERD để nhóm thảo luận; đánh dấu điều chưa chốt. | Xong — ERD/contract đã đối chiếu với 11 models, migration và test BE-05; rà soát độc lập ngày 12/11/2026. Xem biên bản rà soát. |
| 03 Data exploration | Khảo sát FreshRetailNet-50K, chất lượng, ánh xạ và hợp đồng dữ liệu. | Dữ liệu mẫu có nguồn và điều kiện sử dụng rõ ràng. | Từ điển, CSV, fixture và báo cáo chất lượng có thể đối chiếu. | Xong — chạy lại đo theo giờ ngày 12/11/2026 trên mẫu 50 chuỗi và 10 cửa hàng; khớp báo cáo chất lượng. [Artifact](../02-Du-lieu/BE03-hourly-verification.json). Không mở rộng sang POS thật. |
| 04 Finalize schema | Đối chiếu ERD với dữ liệu; thống nhất CSV, sản phẩm, dữ liệu thiếu, vòng đời, phân vị, đơn vị và contract. | Phase 03 và quyết định của nhóm/backend/ML. | Schema được nhóm phê duyệt; không còn vấn đề mở ảnh hưởng migration; backend–ML đồng thuận contract. | Xong — đối chiếu contract/ERD và ca sử dụng đã có migration/tests BE-05; dựa trên xác nhận review/CI PR #6 của người phụ trách và rà soát độc lập hiện tại. Không tạo migration mới. |
| 05 Database implementation | SQLAlchemy models, khóa, constraints, index, Alembic, schemas cần thiết, tests. | **Phase 04 được nhóm phê duyệt.** | Migration upgrade/downgrade, schema khớp ERD, kiểm thử ràng buộc trên PostgreSQL. | Xong — PR #6 đã gộp vào main ở `b15b6fe`; 49 test đạt local. Người phụ trách xác nhận ngày 12/11/2026 cả hai check CI xanh và PR có người duyệt. Xem [bàn giao BE-05](../../FRESYN-backend/BE-05-handoff.md). |
| 06 CSV import | Parser, validation, mapping, transaction, lỗi, fixtures và tests. | Phase 04–05 và CSV contract đã duyệt. | Import đúng, từ chối dữ liệu sai, rollback, không ghi dở dang hoặc trùng trái quy tắc. | Xong — PR #7 đã merge main ở `0757c0f`; người phụ trách xác nhận có review và yêu cầu đóng ngày 12/11/2026. Local 111 Backend + 28 ML test đạt, đã đo 73.000 dòng và kiểm tra Docker. Xem [bàn giao BE-06](../../FRESYN-backend/BE-06-handoff.md). |
| 07 Core services & API | Router/service/schemas cho API không cần gọi ML theo phạm vi chốt 12/11/2026; hoãn gợi ý/kịch bản. | Schema BE-05, import BE-06 và contract API. | Request/response, status, OpenAPI và lỗi thống nhất; tests PostgreSQL; STORE_ID và ngân sách import 120 giây. | Chờ rà soát — hoàn thành triển khai local trên `feat/be07-core-api`: 161 Backend + 28 ML test đạt với `-W error`, có upload/status/active, sản phẩm/demand/stockouts/costs và health DB. Đã merge PR #8 ở `41dc500`; xác nhận merge bằng Git, chưa xác minh độc lập review PR. Retry/worker/công bố thuộc BE-08. Xem [bàn giao BE-07](../../FRESYN-backend/BE-07-handoff.md). |
| 08 ML integration | Tích hợp A/B/C, chạy nền, lưu kết quả, tiến độ, retry và cảnh báo; scenarios/POS thật hoãn theo phạm vi chốt. | PR ML #9 (`4ea9ce4`), schema/import/API BE-05–07. | CSV mẫu → ML thật → công bố → recommendation; rollback, retry/restart an toàn, đổi chi phí không huấn luyện lại, leakage tests. | Chờ rà soát — triển khai local trên `feat/be08-ml-integration`, 232 Backend + 183 ML tests đạt; sửa ba phát hiện P2 của ML, bổ sung giới hạn mã CSV đã được người phụ trách đồng ý; chờ CI/review của PR gộp BE-08 và phần Backend BE-09. Xem [bàn giao BE-08](../../FRESYN-backend/BE-08-handoff.md). |
| 09 Frontend integration | CORS và luồng upload, dashboard, kết quả, chi phí; scenarios tiếp tục hoãn. | Frontend và API/ML tương ứng. | Luồng frontend–backend hoạt động; kết quả và trạng thái chính xác, không hardcode trong demo chính. | Đang làm — người phụ trách chọn hoàn thành phần Backend rồi chờ Frontend ngày 12/11/2026. Đã có CORS, kiểm thử contract cross-origin, tài liệu bàn giao; 259 Backend + 183 ML tests đạt. Chưa có ứng dụng Frontend, chưa nghiệm thu UI E2E hoặc đóng BE-09. Xem [bàn giao BE-09](../../FRESYN-backend/BE-09-handoff.md). |
| 10 Testing & security | Unit, integration, end-to-end, upload, đồng thời, hiệu năng, logs và secrets. | Các luồng cần kiểm thử. | Có bằng chứng cho các kiểm tra tương ứng; nhóm xác định ngưỡng hiệu năng. | Chờ rà soát phần Backend — nhánh local `test/be10-backend-security` dựa trên PR #10; sửa multipart bị cắt/file tạm, quét secret/dependency và đo hiệu năng. Rà soát trước BE-11 sửa thêm sáu vấn đề Backend–ML; **278 Backend + 196 ML tests đạt local**. Người phụ trách chọn đo trước, chưa đặt SLA mới. Chưa commit/push, chưa có CI BE-10; UI E2E chờ Frontend, chưa đóng toàn bộ BE-10. Xem [bàn giao BE-10](../../FRESYN-backend/BE-10-handoff.md) và [báo cáo rà soát](../03-Ky-thuat/Ra-soat-Backend-ML-truoc-BE11.md). |
| 11 Deployment & delivery | Docker, CI/CD, môi trường, migration, tài liệu và demo. | Phase liên quan sẵn sàng; nhóm chọn nền tảng. | Triển khai và tái lập được, demo CSV → gợi ý, có tài liệu; không tuyên bố vượt bằng chứng. | Chờ rà soát phần Backend local — có [bàn giao BE-11](../../FRESYN-backend/BE-11-handoff.md), script smoke image trong CI và checklist kết nối Frontend; rà soát bổ sung có **480 tests đạt local**, xem [báo cáo](../03-Ky-thuat/Ra-soat-tong-the-sau-BE11.md); overlay một worker, 2 CPU/2 GiB, image mới và HTTP/ML/DB/stop/up đã kiểm chứng trên DB test riêng; có [hướng dẫn vận hành](../../FRESYN-infra/README.md). Chưa nghiệm thu toàn hệ thống; chờ PR/CI/review và Frontend, chưa đóng BE-11. |

**Ngưỡng nghiệm thu cập nhật 12/11/2026:** người phụ trách đã chốt local
import ≤120 s, ML riêng ≤60 s, API đọc p95 ≤250 ms và không OOM ở 2 GiB.
Phải đo lại trên đúng máy demo trước khi ghi đạt; không phải SLA tải đồng
thời/POS thật. [Chi tiết](../03-Ky-thuat/Nghiem-thu-hieu-nang-MVP.md).

## 2. Bằng chứng nền tảng ban đầu (lịch sử)

**Cập nhật 12/11/2026:** bảng dưới là mốc khảo sát đầu tiên, không phải hiện
trạng schema/API. Hiện có migration `0001`, 480 tests, Docker/PG smoke và
[biên bản rà soát độc lập](../03-Ky-thuat/Ra-soat-doc-lap-Backend-ML.md).


| Tiêu chí Phase 01 | Bằng chứng | Trạng thái |
|---|---|---|
| FastAPI, health và OpenAPI | `app/main.py` khai báo `GET /health`; kiểm tra bằng FastAPI TestClient ngày 11/11/2026: `/health`, `/docs`, `/openapi.json` đều 200. | Đã kiểm tra trong tiến trình test; chưa thay cho xác nhận server thực tế trong lần rà soát này. |
| Môi trường, dependency | `pyproject.toml`, `constraints.txt`, `.venv`; `python -m pip check` báo không có dependency xung đột. | Đã kiểm tra môi trường local hiện tại. |
| PostgreSQL | SQLAlchemy thực thi `SELECT 1` thành công trong lần rà soát ngày 11/11/2026. Trước đó kết nối PostgreSQL 17.11 và `alembic upgrade head` thành công. | Đã xác nhận kết nối hiện tại; chưa chạy lại migration trong lần rà soát này. |
| SQLAlchemy và Alembic | Có `app/database.py`, `alembic.ini`, `alembic/env.py`; chưa có migration nghiệp vụ. | Có cấu hình ban đầu; schema chưa được triển khai. |
| pytest | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider`: **1 passed**, 1 cảnh báo Starlette/TestClient liên quan httpx. | Đạt test hiện có; phạm vi test chỉ gồm health. |
| Docker backend | Dockerfile, Compose DB và overlay Backend một worker, 2 CPU/2 GiB. | Ngày 12/11/2026: build mới, HTTP/ML/DB, retry/restart và Compose stop/up đạt trên DB test riêng; có smoke 73.000 dòng. Xem [BE-10](../../FRESYN-backend/BE-10-handoff.md). Frontend chưa ghép. |
| Tái lập môi trường | Backend README yêu cầu `cp .env.example .env`. `FRESYN-backend/.env.example` hiện có trên `main`; giữ ví dụ này đồng bộ với cấu hình khi thay đổi. | Đã có tệp mẫu trên `main`; kiểm tra lại khi thay đổi cấu hình. |

`GET /health` hiện chỉ xác nhận ứng dụng phản hồi, **không kiểm tra DB**; tài liệu kỹ thuật đề xuất `/api/v1/health` có kiểm tra DB. Đây là khác biệt đã nhận diện, chưa thay đổi API hay tự quyết định contract. Swagger 200 bằng TestClient không chứng minh triển khai mạng đã sẵn sàng. Các nhận xét cũ trong docs rằng toàn bộ backend rỗng không còn phản ánh trạng thái repo hiện tại.

**Phase 02.** [ERD PostgreSQL](../03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md) mô tả 11 bảng ứng viên. Backend và ML đối chiếu thiết kế với [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md), luồng demo và backtest trước khi duyệt schema vật lý.

## 3. Blocker, phụ thuộc và quyết định

| Mục | Tình trạng / tác động | Bước xử lý đề xuất |
|---|---|---|
| `.env.example` backend | Đã có trên `main`. | Giữ tệp mẫu đồng bộ với cấu hình khi thay đổi. |
| Quyền truy cập và phiên bản FreshRetailNet-50K | Đã tải train/eval từ snapshot cố định, xác minh SHA-256 và giấy phép CC BY 4.0; dữ liệu lớn nằm ngoài Git. | Giữ revision/hash và kiểm tra lại nếu nguồn thay đổi. |
| Tín hiệu hết hàng và cột CSV | Trong 4.850 dòng mẫu, cờ 1 khớp số giờ hết hàng `[6,22)`; CSV POS thật chưa có. | Không áp dụng quy ước của nguồn nghiên cứu cho POS khi chưa kiểm chứng. |
| Data Contract | Đã chốt định dạng CSV, đơn vị theo SKU, ba trạng thái hết hàng và quy tắc làm tròn. | Cập nhật validator và thử đối soát đủ 24 giờ trước và sau khi ghi. |
| ERD, active dataset/run và nhận diện sản phẩm | Mã POS ổn định trong cửa hàng, mỗi lần chạy lại tạo lượt mới. Thành công mới chuyển bộ dữ liệu và lượt phục vụ. | Kiểm tra khóa, ràng buộc chạy đồng thời và giao dịch công bố trong BE-04. |
| Dữ liệu mẫu | Fixture 180 hàng từ nguồn CC BY 4.0, có ghi công; chỉ đại diện hai chuỗi của một cửa hàng. | Không dùng fixture để tuyên bố hiệu quả trên POS Việt Nam. |
| Công cụ và phạm vi liên nhóm | Backend quản lý tệp, nhóm dữ liệu và ML quản lý validator. | Đo ca 73.000 dòng hợp lệ và sai hàng loạt trước khi tích hợp kiểm tra đồng bộ. |

## 4. Kế hoạch Phase 03 — Data Exploration & Data Engineering Foundation

**Mục tiêu:** tạo bằng chứng để backend và ML thống nhất dữ liệu; không huấn luyện mô hình hay triển khai schema. Đã thực hiện phần khảo sát và đề xuất theo yêu cầu ngày 11/11/2026; kết quả chờ nhóm duyệt.

### 4.1 Trình tự thực hiện dự kiến

| Bước | Việc làm | Đầu ra / cách xác minh |
|---|---|---|
| 1. Chuẩn bị | Xem metadata, cấu trúc, giấy phép và revision chính thức của dataset; thống nhất nơi đặt script, thư mục dữ liệu không đưa lên Git, môi trường, dependency và giới hạn tải. | Ghi nguồn/revision, điều kiện sử dụng, lệnh và giới hạn tài nguyên; không ghi dữ liệu hoặc secret nhạy cảm. |
| 2. Lấy tập đại diện | Thiết kế script lấy tập con có seed hoặc quy tắc chọn cố định, giữ nguyên train/test và danh tính chuỗi; ghi revision, tham số, số dòng và hash đầu ra. Trước khi tải xác định quy mô theo khả năng hệ thống. | Chạy lại cùng revision và tham số cho cùng danh sách mẫu/hash nếu nguồn và môi trường cho phép; mô tả các giới hạn đại diện và không chọn dựa vào nhãn tương lai. |
| 3. Khảo sát schema | Ghi kiểu, ý nghĩa nguồn, khoảng giá trị, khóa và đơn vị biết được; phân biệt quantity gốc đã chuẩn hóa với đơn vị kinh doanh thật. | Data dictionary dẫn tới nguồn hoặc phép kiểm đã thực hiện; các mục chưa biết được đánh dấu chưa xác minh. |
| 4. Chất lượng và thời gian | Đếm missing, trùng khóa ứng viên, giá trị bất thường/outlier và tính liên tục theo chuỗi/ngày/giờ. Không mặc định outlier là sai. | Báo cáo mẫu số, phương pháp, số lượng, ví dụ không nhạy cảm và các trường hợp cần xem lại. Kiểm tra khả năng thiếu ngày/giờ, không tự khẳng định mọi chuỗi đủ. |
| 5. Xác minh hết hàng | Đối chiếu tổng theo giờ với `stock_hour6_22_cnt` cho cả hai giả thuyết, thử rõ khoảng biên 6–22 và trường hợp thiếu/khác quy ước. Kiểm tra tổng giờ với lượng ngày khi định nghĩa cho phép. | Báo cáo số dòng khớp/không khớp, ngoại lệ và mức tin cậy; chỉ kết luận khi bằng chứng đủ, không tự gán 0/1 nếu còn mơ hồ. |
| 6. Mapping và validation | Phân biệt nguồn nghiên cứu với CSV cửa hàng; đề xuất mapping theo từng trường, giá trị bắt buộc/tùy chọn, missing, trùng, ngày/giờ, số âm và cột chưa hỗ trợ. | Đặc tả CSV đề xuất, có ví dụ hợp lệ/không hợp lệ; ghi rõ phần chưa thể xác nhận từ POS thực tế. |
| 7. Contract và tác động ERD | Đề xuất DataFrame/kiểu, cột, đơn vị, khóa, nullability, cảnh báo và quy tắc thời gian trao đổi A/B/C; so sánh ERD. | Data Contract đề xuất + danh sách tác động ERD, có chủ sở hữu quyết định; không sửa schema như đã chốt. |
| 8. Mẫu và bàn giao | Tạo fixture nhỏ phù hợp chính sách bản quyền và Git; kiểm tra script và tài liệu, sau đó báo cáo nhóm. | Mẫu dùng được để kiểm thử, cách tái tạo, bằng chứng kiểm tra và danh sách câu hỏi cần duyệt. |

### 4.2 Tệp thực hiện

Các tệp đã tạo trên nhánh làm việc:

- Cập nhật `docs/02-Du-lieu/Tu-dien-du-lieu.md`, `Dac-ta-CSV-dau-vao.md`, `Kiem-tra-chat-luong-du-lieu.md`.
- [Data Contract Backend–ML](../03-Ky-thuat/Data-Contract-Backend-ML.md) liệt kê tác động lên ERD.
- Script `FRESYN-ml/scripts/explore_freshretailnet.py`, mapper/validator trong `fresyn_ml.data`, fixture trong `FRESYN-ml/tests/fixtures/`. Dataset lớn không vào Git.
- Cập nhật roadmap này với lệnh kiểm tra, kết quả và trạng thái khi có bằng chứng.

### 4.3 Acceptance criteria Phase 03

- [x] Data dictionary phân biệt thông tin đã xác minh và chưa biết, có nguồn hoặc bằng chứng kiểm tra.
- [x] CSV spec đề xuất và validation bao phủ kiểu, thiếu, trùng, thời gian và đơn vị; khác biệt dữ liệu nghiên cứu so với POS thật được ghi rõ.
- [x] Báo cáo chất lượng nêu mẫu số, phương pháp, missing, trùng, outliers, liên tục thời gian và kết quả kiểm tra tín hiệu hết hàng.
- [x] Có dataset mẫu/fixture được phép dùng và hướng dẫn tạo lại; dữ liệu không xác định nguồn gốc hoặc đơn vị không bị trình bày như dữ liệu thật.
- [x] Có Data Contract Backend–ML đề xuất và danh sách thay đổi ERD cần nhóm quyết định.
- [x] Không triển khai model DB, migration, CRUD API hay huấn luyện ML trong Phase 03.

## 5. Kiểm thử, quyết định và bước tiếp theo

- **Kiểm thử đã thực hiện:** backend health 1 test trong lần rà soát trước; ML validator 6 test qua, audit 4.850 dòng mẫu đã chạy. Không huấn luyện mô hình.
- **Quyết định MVP ngày 11/11/2026.** Dùng PostgreSQL, gọi `fresyn_ml` như thư viện và trình diễn bằng Docker Compose trên máy với dữ liệu mẫu. [Quyết định kỹ thuật](../03-Ky-thuat/Quyet-dinh-ky-thuat.md).
- **Bước tiếp theo.** Duyệt bảng và ràng buộc qua luồng tải CSV, xử lý, xem dự báo, đổi chi phí, tải bộ mới bị lỗi rồi truy cập lại kết quả cũ. Đối chiếu cả truy vấn backtest trước khi chuyển sang migration. [ERD PostgreSQL](../03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md).
