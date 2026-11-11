# Bộ công nghệ

> **Trạng thái:** đánh giá và đề xuất. Backend đã khai báo và khóa phiên bản thư viện (`FRESYN-backend/pyproject.toml`, `constraints.txt`): FastAPI, Pydantic Settings, SQLAlchemy, Alembic, psycopg, pytest. `FRESYN-frontend/package.json` và `FRESYN-ml/pyproject.toml` còn rỗng. Tài liệu này không chốt phiên bản thư viện hay nhà cung cấp cho các phần chưa có.

Tài liệu này đánh giá danh sách công nghệ nhóm đề xuất, trả lời câu hỏi "cái nào cần ngay, cái nào để sau, cái nào thừa".

**Nguồn của danh sách:** danh sách công nghệ được gửi dưới dạng văn bản kèm yêu cầu viết tài liệu này. Các ảnh minh họa được nhắc tới trong yêu cầu không đến được người viết, nên đánh giá dưới đây chỉ dựa trên danh sách văn bản và nội dung kho mã.

## 1. Kết luận nhanh

- Bộ khung chính (React + FastAPI + Python/LightGBM) hợp với bài toán và với kế hoạch nhóm đã ghi.
- Danh sách có **nhiều thứ hơn mức MVP cần**. Đăng nhập JWT, XGBoost, Axios và triển khai lên nền tảng thuê ngoài đều có thể lùi lại mà không ảnh hưởng luồng CSV → gợi ý nhập.
- Thứ tự làm việc trong [Kế hoạch MVP](../06-Lo-trinh/Ke-hoach-MVP.md) đặt mô hình trước, API và giao diện sau. Vì vậy trong hai tuần đầu chỉ cần nhóm thư viện học máy và pytest.

## 2. Bảng đánh giá

Cột "Hiện trạng" ghi những gì có trong kho ở commit `ef54c6b`. Cột "Mức cần" dùng ba mức: **Cần ngay** (thiếu thì không làm được luồng chính), **Cần khi tới bước đó**, **Để sau** (ngoài phạm vi MVP hoặc có cách đơn giản hơn).

### Frontend

| Thành phần | Hiện trạng | Đề xuất | Vai trò | Lý do phù hợp | Đánh đổi | Mức cần |
|---|---|---|---|---|---|---|
| React | Thư mục `FRESYN-frontend/src/` có khung, chưa có mã. | Dùng. [Kế hoạch] | Dựng năm màn hình. | Nhóm đã chọn trong hồ sơ dự thi. | Không có. | Cần khi làm giao diện (tuần 3) |
| TypeScript | Chưa có. | Dùng. [Đề xuất] | Kiểm tra kiểu cho dữ liệu từ API. | Hợp đồng API có nhiều trường số và mảng phân vị, sai kiểu dễ gây lỗi hiển thị. | Tốn chút thời gian khai báo kiểu. | Cần khi làm giao diện |
| Vite | Chưa có. | Dùng. [Đề xuất] | Chạy và đóng gói frontend. | Cấu hình ít, ra tệp tĩnh dễ triển khai. | Không có. | Cần khi làm giao diện |
| Tailwind CSS | Chưa có. | Dùng. [Đề xuất] | Tạo kiểu giao diện. | Nhanh với nhóm nhỏ, không cần hệ thống CSS riêng. | HTML dài hơn. | Cần khi làm giao diện |
| shadcn/ui | Chưa có. | Dùng có chọn lọc. [Đề xuất] | Thành phần dựng sẵn: bảng, biểu mẫu, hộp thoại. | Năm màn hình chủ yếu là bảng và biểu mẫu. | Mã thành phần được chép vào kho, nhóm tự bảo trì. Chỉ thêm thành phần nào thật sự dùng. | Cần khi làm giao diện |
| TanStack Query | Chưa có. | Dùng. [Đề xuất] | Quản lý dữ liệu lấy từ máy chủ: tải, lưu đệm, tải lại, hỏi trạng thái định kỳ. | Màn hình gợi ý gọi lại API mỗi lần đổi chi phí, màn hình tải tệp cần hỏi trạng thái lượt xử lý. Thư viện lo sẵn hai việc này. | Thêm một khái niệm phải học (khóa truy vấn). | Cần khi làm giao diện |
| Axios | Chưa có. | **Chưa cần.** Dùng `fetch` có sẵn của trình duyệt. [Đề xuất] | Gửi yêu cầu HTTP. | Xem mục 3.1. | | Để sau |
| Recharts | Chưa có. | Dùng. [Đề xuất] | Vẽ biểu đồ lịch sử bán, nhu cầu phục hồi, phân vị, so sánh chi phí. | Biểu đồ đường và cột thông thường là đủ. | Tùy biến sâu khó hơn thư viện cấp thấp. | Cần khi làm màn hình 3, 4, 5 |

### Backend và lưu trữ

| Thành phần | Hiện trạng | Đề xuất | Vai trò | Lý do phù hợp | Đánh đổi | Mức cần |
|---|---|---|---|---|---|---|
| Python + FastAPI | `FRESYN-backend/app/main.py` có một endpoint `/health`. | Dùng. [Kế hoạch] | Cung cấp API. | Cùng ngôn ngữ với phần học máy nên gọi thẳng được `fresyn_ml`. | Không có. | Cần khi làm API (tuần 3) |
| Pydantic | Pydantic Settings đã dùng cho cấu hình (`app/config.py`). Chưa có schema API. | Dùng. [Đề xuất] | Khai báo và kiểm tra dữ liệu vào ra của API. | Đi kèm FastAPI. | Không có. | Cần khi làm API |
| OpenAPI + Swagger UI | Đã có sẵn tại `/docs` và `/openapi.json`. | Dùng. [Đề xuất] | Tài liệu API tự sinh. | FastAPI sinh sẵn từ schema, không tốn công. Frontend dùng làm nguồn tham chiếu. | Không có. | Có sẵn khi có API |
| PostgreSQL | Có dịch vụ PostgreSQL 17 trong `FRESYN-infra/docker-compose.yml`. | Dùng cho dữ liệu vận hành. [Đề xuất, cần xác nhận] | Lưu mặt hàng, lịch sử bán đã nhập, kết quả, chi phí. | Xem mục 3.6. | Thêm một thứ phải chạy. | Cần khi làm API |
| SQLAlchemy | Đã cấu hình (`app/database.py`), chưa có bảng. | Dùng. [Đề xuất] | Truy cập cơ sở dữ liệu từ Python. | Không phụ thuộc chặt vào một hệ CSDL, dễ đổi nếu nhóm chọn khác. | Thêm một lớp phải học. | Cần khi làm API |
| Alembic | Đã cấu hình, chưa có migration. | Dùng. [Đề xuất] | Quản lý thay đổi cấu trúc bảng (migration). | Lược đồ sẽ đổi nhiều lần trong MVP, cần cách đổi có ghi lại. | Phải viết migration cho mỗi thay đổi. | Cần khi có bảng đầu tiên |
| JWT + băm mật khẩu | Chưa có. | **Chưa làm trong MVP.** [Đề xuất, cần xác nhận] | Đăng nhập. | Xem mục 3.6. | | Để sau |

### Học máy

| Thành phần | Hiện trạng | Đề xuất | Vai trò | Lý do phù hợp | Đánh đổi | Mức cần |
|---|---|---|---|---|---|---|
| NumPy, Pandas | Chưa có. | Dùng. [Kế hoạch] | Đọc CSV, biến đổi bảng, tạo đặc trưng. | Dữ liệu dạng bảng, kích thước vừa. | Bộ 4,85 triệu dòng cần chú ý bộ nhớ, nên bắt đầu với tập con. | **Cần ngay** |
| LightGBM | Chưa có. | Dùng làm mô hình chính. [Kế hoạch] | Mô hình theo giờ trong A, hồi quy phân vị trong B. | Có sẵn mục tiêu hồi quy phân vị (`objective=quantile`, tham số `alpha`), xem [tài liệu tham số LightGBM](https://lightgbm.readthedocs.io/en/latest/Parameters.html). | Mỗi mức phân vị là một mô hình riêng. | **Cần ngay** |
| XGBoost | Chưa có. | **Không dùng song song.** Chỉ là phương án so sánh nếu còn thời gian. [Đề xuất] | Mô hình thay thế. | Xem mục 3.2. | | Để sau |
| scikit-learn | Chưa có. | Dùng phần tiện ích. [Kế hoạch] | Hàm đo sai số, chia dữ liệu, mô hình đơn giản làm mốc. | Tránh tự viết lại các hàm chuẩn. | Không có. | Cần ngay |
| Jupyter Notebook | `FRESYN-ml/notebooks/` trống. | Dùng cho khám phá. [Kế hoạch] | Xem dữ liệu, vẽ thử, trình bày kết quả. | Hợp với tuần 1 (khảo sát dữ liệu). | Dễ thành mã không tái lập được. Xem mục 3.3. | Cần ngay |
| FreshRetailNet-50K | `FRESYN-ml/data/raw/` trống. | Dùng. [Kế hoạch] | Dữ liệu nghiên cứu. | Có nhãn hết hàng theo giờ, đúng bài toán. | Lượng bán đã chuẩn hóa, dữ liệu từ Trung Quốc. Xem [Bộ dữ liệu](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md). | **Cần ngay** |

### Kiểm thử, đóng gói, triển khai

| Thành phần | Hiện trạng | Đề xuất | Vai trò | Lý do phù hợp | Đánh đổi | Mức cần |
|---|---|---|---|---|---|---|
| pytest | Backend có 1 bài (`test_health.py`). `FRESYN-ml/tests/` trống. | Dùng. [Đề xuất] | Kiểm thử logic A, B, C và API. | Công thức sai thì gợi ý sai mà không ai thấy lỗi. | Không có. | **Cần ngay** (cùng lúc viết mô-đun) |
| Vitest | Chưa có. | Dùng cho phần có logic. [Đề xuất] | Kiểm thử frontend. | Đi cùng Vite. | Kiểm thử giao diện tốn công. Chỉ viết cho hàm định dạng số và kiểm tra biểu mẫu. | Cần khi làm giao diện |
| Docker + Docker Compose | `Dockerfile` của backend và `docker-compose.yml` (chỉ cơ sở dữ liệu) đã có. `Dockerfile` của frontend rỗng. | Dùng để chạy cơ sở dữ liệu ở máy cá nhân và chạy cả hệ thống khi trình diễn. [Kế hoạch] | Môi trường chạy giống nhau giữa các thành viên. | Tránh "máy tôi chạy được". | Cần cài Docker. | Cần khi có CSDL |
| GitHub Actions | Có `backend-tests.yml` chạy pytest của backend, lần chạy đầu tiên trên GitHub qua ngày 11/11/2026. | Dùng, bắt đầu với một việc: chạy pytest. [Đề xuất] | Tự kiểm tra mỗi lần đẩy mã. | Ít công, bắt lỗi sớm. | Không có. | Cần khi có bài kiểm thử đầu tiên |
| Vercel + Render hoặc Railway | Chưa có. | **Chưa chốt.** Chạy bằng Docker Compose trước. [Chưa quyết định] | Đưa ứng dụng lên mạng. | Xem mục 3.7. | | Để sau |

## 3. Trả lời các câu hỏi đánh giá

### 3.1. Axios có cần không?

Chưa cần. Hai thứ Axios hay được chọn vì là tự chuyển JSON và có bộ chặn (interceptor) để gắn token. Ở MVP, dự án chưa có đăng nhập nên không có token để gắn, còn việc chuyển JSON và ném lỗi theo mã trạng thái gói được trong một hàm bọc `fetch` vài chục dòng đặt ở `FRESYN-frontend/src/api/`. Trạng thái tải, lỗi và thử lại đã do TanStack Query lo.

Lý do có thể đổi ý: nếu cần thanh tiến độ khi tải tệp lớn, vì `fetch` không báo tiến độ tải lên. Tệp CSV của một cửa hàng dự kiến nhỏ nên chưa cần.

### 3.2. LightGBM và XGBoost: dùng cả hai hay so sánh?

Là hai phương án **so sánh**, không dùng đồng thời. Hai thư viện giải cùng một việc (cây tăng cường gradient). Hồ sơ của nhóm đã chọn LightGBM làm hướng chính. Chạy cả hai trong ứng dụng làm tăng gấp đôi phần phải kiểm thử mà không thêm giá trị cho người dùng.

Nếu muốn có số liệu so sánh, làm trong phần nghiên cứu ngoại tuyến và ghi vào [Nhật ký thực nghiệm](../04-Thuc-nghiem/Nhat-ky-thuc-nghiem.md). Mốc so sánh bắt buộc theo [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md) là các phương pháp cơ sở, không phải XGBoost.

### 3.3. Chuyển notebook thành pipeline tái lập được thế nào?

Quy tắc **[Đề xuất]**:

1. Notebook chỉ dùng để xem dữ liệu và trình bày. Mọi hàm xử lý dùng lại được phải nằm trong gói `fresyn_ml`, notebook gọi lại chứ không định nghĩa.
2. Mỗi kết quả đưa vào báo cáo phải sinh ra được bằng một script trong `FRESYN-ml/scripts/`, đọc tham số từ `FRESYN-ml/configs/*.yaml`.
3. Mỗi lần chạy ghi lại: phiên bản dữ liệu, mã commit, nội dung cấu hình, hạt giống ngẫu nhiên.

Chi tiết ở [Pipeline học máy, mục 7](Pipeline-hoc-may.md#7-tính-tái-lập-và-từ-notebook-sang-pipeline).

### 3.4. Backend gọi phần học máy dưới dạng nào?

Dưới dạng **thư viện** trong cùng tiến trình. Lý do và so sánh ba phương án ở [Kiến trúc hệ thống, mục 3](Kien-truc-he-thong.md#3-backend-gọi-phần-học-máy-thế-nào).

### 3.5. Việc nào chạy lúc nào?

Xem bảng ở [Kiến trúc hệ thống, mục 5](Kien-truc-he-thong.md#5-việc-nào-chạy-lúc-nào). Tóm tắt: A và B chạy nền khi tải CSV, C chạy mỗi lần xem hoặc đổi chi phí, không có việc theo lịch trong MVP.

### 3.6. PostgreSQL và đăng nhập giải quyết nhu cầu gì lúc này?

**PostgreSQL.** Nhu cầu cụ thể của MVP là giữ lại ba thứ giữa các lần mở ứng dụng: dữ liệu bán đã nhập, kết quả xử lý (nhu cầu phục hồi, phân vị), và chi phí người dùng đã đặt cho từng mặt hàng. Không có nơi lưu thì mỗi lần mở lại phải tải tệp và chờ xử lý lại.

Trong hồ sơ, nhóm chỉ ghi PostgreSQL là lựa chọn có điều kiện, "nếu cần lưu người dùng hoặc lịch sử phiên". Lượng dữ liệu của một cửa hàng nhỏ đến mức SQLite (một tệp, không cần máy chủ) cũng chứa được. Tài liệu này đề xuất PostgreSQL vì hai lý do: nền tảng thuê ngoài thường không giữ tệp trên đĩa (xem 3.7), và dùng cùng một hệ CSDL ở máy cá nhân lẫn khi triển khai tránh được lỗi khác biệt. Đây là điểm cần nhóm xác nhận ([QĐ-02](Quyet-dinh-ky-thuat.md)).

Trong hai tuần đầu (dữ liệu, mô hình, backtest) **không cần cơ sở dữ liệu nào**. Phần nghiên cứu đọc và ghi tệp Parquet.

**Đăng nhập.** MVP phục vụ một điểm bán và chưa có khái niệm nhiều người dùng. Đăng nhập chỉ giải quyết một nhu cầu: ngăn người lạ xem hoặc ghi đè dữ liệu khi ứng dụng được đưa lên mạng công khai. Nếu bản trình diễn chạy ở máy cá nhân hoặc dùng dữ liệu công khai (FreshRetailNet-50K) thì nhu cầu đó chưa có. Đánh giá chi tiết ở [Bảo mật](Bao-mat.md).

### 3.7. Phương án triển khai có hợp không?

**Frontend trên Vercel:** hợp. Frontend sau khi đóng gói là tệp tĩnh. Giới hạn của Vercel chưa được tra cứu vì phương án này không dùng tới phần chạy mã phía máy chủ của họ.

**Backend trên Render:** dùng được nhưng có ba điểm vướng, theo [tài liệu gói miễn phí của Render](https://render.com/docs/free) (tra ngày 11/11/2026):

| Giới hạn được ghi trong tài liệu | Ảnh hưởng tới Fresyn |
|---|---|
| Dịch vụ web miễn phí ngủ sau 15 phút không có yêu cầu, khởi động lại mất khoảng một phút. | Lần mở đầu tiên trong buổi trình diễn sẽ chờ lâu. Lượt xử lý nền đang chạy sẽ mất nếu dịch vụ ngủ. |
| Hệ thống tệp của dịch vụ miễn phí không bền: mất khi triển khai lại, khởi động lại hoặc ngủ. Gói miễn phí không có đĩa bền. | Tệp CSV gốc và tệp mô hình lưu trên đĩa sẽ mất. Kết quả cần giữ phải nằm trong cơ sở dữ liệu. |
| CSDL Postgres miễn phí giới hạn 1 GB và **hết hạn sau 30 ngày**. | Phải tính ngày tạo CSDL so với ngày thi. |

Giới hạn bộ nhớ và CPU của gói miễn phí không có trong trang đã tra, nên **chưa biết** huấn luyện LightGBM có chạy vừa không. Railway chưa được tra cứu.

Thiết kế ở [Kiến trúc hệ thống](Kien-truc-he-thong.md) đã giảm phụ thuộc vào đĩa: các phân vị dự báo được lưu vào cơ sở dữ liệu, nên mất tệp mô hình không làm mất gợi ý nhập. Dù vậy, **[Đề xuất]** chưa chốt nền tảng cho tới khi đo được thời gian và bộ nhớ của một lượt xử lý thật. Cho tới lúc đó, chạy bằng Docker Compose ở máy cá nhân là đủ cho phát triển và trình diễn.

## 4. Thành phần trùng vai trò hoặc thừa

| Cặp | Nhận xét |
|---|---|
| Axios và TanStack Query | Không trùng hẳn (một bên gửi yêu cầu, một bên quản lý kết quả), nhưng phần giá trị của Axios phần lớn đã có ở `fetch` + TanStack Query. |
| LightGBM và XGBoost | Trùng vai trò. Chọn một. |
| scikit-learn và LightGBM | Không trùng nếu scikit-learn chỉ dùng cho tiện ích và mô hình mốc. |
| Swagger UI và tài liệu API viết tay | [Backend và API](Backend-va-API.md) chỉ mô tả thiết kế và quy ước. Khi có mã, chi tiết từng trường lấy từ Swagger UI, không chép tay lại. |
| JWT và phạm vi một điểm bán | Thừa ở MVP nếu không triển khai công khai với dữ liệu thật. |

## 5. Thứ tự đưa công nghệ vào

Theo các tuần trong [Kế hoạch MVP](../06-Lo-trinh/Ke-hoach-MVP.md):

| Tuần | Việc | Công nghệ cần có |
|---|---|---|
| 1 | Khảo sát dữ liệu, baseline | Pandas, NumPy, Jupyter, scikit-learn, pytest |
| 2 | Mô hình, backtest | LightGBM, cấu hình YAML, script chạy lại được |
| 3 | API, giao diện | FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, Docker Compose, React, TypeScript, Vite, Tailwind, TanStack Query, Recharts |
| 4 | Đánh giá, trình diễn | GitHub Actions (nếu chưa có), quyết định về triển khai |

Tuần 3 dồn nhiều công nghệ mới nhất. Nếu thiếu thời gian, thứ có thể bỏ trước là shadcn/ui, Vitest và triển khai lên mạng.
