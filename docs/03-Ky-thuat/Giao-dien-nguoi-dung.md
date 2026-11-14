# Giao diện người dùng

> **Trạng thái:** thiết kế Frontend. Frontend đã có mã trong `FRESYN-frontend/` (React, TypeScript, Vite) và đã chạy với Backend thật; xem [bàn giao Frontend](../../FRESYN-frontend/FE-handoff.md) và [Lộ trình Frontend](../06-Lo-trinh/Lo-trinh-frontend.md). Bốn màn hình đầu đã dựng, kèm màn phân tích hết hàng. Màn hình so sánh kịch bản được giữ làm thiết kế cho giai đoạn sau. Đường dẫn trang và cách tổ chức giao diện vẫn là đề xuất.

## 1. Phạm vi màn hình

| Màn hình | Người dùng làm gì | Nhận được gì |
|---|---|---|
| 1. Nhập CSV | Tải tệp lịch sử bán và thông tin hết hàng | Biết tệp dùng được hay cần sửa chỗ nào |
| 2. Quản lý sản phẩm | Chọn một mặt hàng | Lịch sử và kết quả của mặt hàng đó |
| 3. Phân tích hết hàng | Xem mặt hàng hết khi nào, thường xuyên ra sao | Phần bán quan sát và phần nhu cầu ước lượng thêm |
| 4. Gợi ý nhập | Xem dự báo cho ngày đích, chỉnh chi phí dư/thiếu | Mức hàng nên có cho ngày được hiển thị, kèm đơn vị |
| 6. Đơn nhập | Xem mức hàng nên có của **cả cửa hàng**, đặt chi phí chung, in hoặc tải CSV | Một bảng để đi nhập hàng, không phải mở từng mặt hàng |
| 5. So sánh kịch bản (hoãn) | So gợi ý với các cách tính đơn giản, đổi giả định chi phí | Sai số, mức dư/thiếu và tổng chi phí mô phỏng |

Luồng triển khai ưu tiên là 1 → 2 → (3, 4). Màn hình 2–4 đọc snapshot đã công bố. Khi người dùng tải tệp mới, snapshot thành công trước đó tiếp tục phục vụ cho tới khi lượt mới thành công.

## 2. Vị trí mã và cách tổ chức

| Thư mục | Chứa gì |
|---|---|
| `FRESYN-frontend/src/pages/` | Mỗi màn hình một trang. |
| `FRESYN-frontend/src/components/` | Thành phần dùng lại: bảng, biểu đồ, ô nhập chi phí, khối báo trạng thái. |
| `FRESYN-frontend/src/api/` | Hàm gọi backend và kiểu dữ liệu của phản hồi. Trang không gọi `fetch` trực tiếp. |

Đường dẫn trang **[Đề xuất]**:

| Đường dẫn | Màn hình |
|---|---|
| `/tai-du-lieu` | 1. Nhập CSV |
| `/san-pham` | 2. Quản lý sản phẩm |
| `/san-pham/:id/het-hang` | 3. Phân tích hết hàng |
| `/san-pham/:id/goi-y` | 4. Gợi ý nhập |
| `/don-nhap` | 6. Đơn nhập |
| `/san-pham/:id/kich-ban` | 5. So sánh kịch bản (hoãn) |

## 3. Nguyên tắc chung

### Frontend không tính số nghiệp vụ

Lượng nhập, mức phân vị, nhu cầu phục hồi và chi phí mô phỏng đều lấy từ API. Frontend chỉ định dạng và vẽ. Lý do: công thức chỉ được có một nơi (thư viện `fresyn_ml`), để ứng dụng và phần nghiên cứu luôn khớp nhau.

### Dữ liệu máy chủ và trạng thái giao diện

| Loại | Ví dụ | Giữ ở đâu |
|---|---|---|
| **Dữ liệu máy chủ** | Danh sách mặt hàng, lịch sử bán, nhu cầu phục hồi, gợi ý nhập, trạng thái lượt xử lý, chi phí đã lưu | Bộ nhớ đệm của TanStack Query. Không chép sang biến trạng thái riêng. |
| **Trạng thái giao diện** | Mặt hàng đang chọn, giá trị đang gõ trong ô chi phí, khoảng ngày đang xem, tab đang mở | Mặt hàng đang chọn nằm trên đường dẫn (`:id`). Còn lại là trạng thái cục bộ của trang. |

Giá trị chi phí là trường hợp cần chú ý vì nó thuộc cả hai loại: số **đang gõ** là trạng thái giao diện, số **đã lưu** là dữ liệu máy chủ. Xem mục 4.4.

### Ba trạng thái bắt buộc của mọi khối dữ liệu

Mỗi khối lấy dữ liệu từ API phải có đủ:

- **Đang tải:** khung giữ chỗ, không để trống trắng.
- **Rỗng:** một câu nói rõ vì sao rỗng và bước tiếp theo. Ví dụ: "Chưa có dữ liệu. Hãy tải tệp CSV ở trang Nhập dữ liệu."
- **Lỗi:** thông điệp từ API (xem [định dạng lỗi](Backend-va-API.md#5-định-dạng-lỗi)) và nút thử lại.

### Quy tắc hiển thị con số

- **Phân biệt số đo và số ước lượng.** Lượng bán là số đo. Nhu cầu phục hồi, dự báo và lượng nhập đề xuất là ước lượng. Trên biểu đồ dùng kiểu nét hoặc màu khác nhau và ghi chú rõ.
- **Luôn kèm đơn vị của mã hàng** (kg, túi, bó). Với `normalized`, hiển thị “đơn vị chuẩn hóa” và dùng đơn vị kịch bản cho chi phí. [Giới hạn của bộ dữ liệu](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md).
- Hiển thị mức hàng do API trả về, giữ nguyên đơn vị bán và phần lẻ.
- **Hiện cảnh báo API gửi kèm.** Ví dụ: mặt hàng có quá ít lịch sử nên dùng cách tính đơn giản.

## 4. Chi tiết từng màn hình

### 4.1. Nhập CSV

**Mục đích:** đưa dữ liệu vào hệ thống và cho biết tệp có dùng được không.

| Mục | Nội dung |
|---|---|
| Dữ liệu từ API | `POST /api/v1/datasets` nhận multipart field `file`, trả `202` cùng `dataset_id`, `run_id` và `summary`. Poll `GET /api/v1/datasets/{id}/runs/{run_id}` cho đúng lượt; dùng `GET /api/v1/datasets/active` để đọc snapshot đã công bố. |
| Kiểm tra tại frontend | Có chọn tệp, đuôi `.csv`, kích thước tối đa 20 MiB. Chỉ để phản hồi nhanh. Backend kiểm tra lại toàn bộ. |
| Đang tải | Hai giai đoạn khác nhau: "đang gửi tệp" rồi "đang xử lý", kèm tên bước hiện tại do API trả về (phục hồi, dự báo, backtest). Hỏi lại trạng thái vài giây một lần cho tới khi xong. |
| Rỗng | Cho tải tệp mẫu và xem [đặc tả CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md), gồm cách ghi ngày, số và đơn vị. |
| Lỗi tệp | Hiển thị tổng số lỗi và tối đa 100 lỗi chi tiết với dòng, cột và hướng dẫn sửa. Ví dụ, yêu cầu đổi ngày sang `YYYY-MM-DD` nếu tệp dùng định dạng địa phương. |
| Lỗi xử lý | Khi run `failed`, hiện lỗi và cho chạy lại qua `POST /api/v1/datasets/{id}/runs`. Lấy `run_id` mới để theo dõi. `409/run_in_progress` nghĩa là cửa hàng đang có lượt xử lý. |
| Sau khi xong | Khi run `succeeded`, tải lại active snapshot và danh sách sản phẩm. Hiển thị số mặt hàng và khoảng ngày từ `summary`. |

Mỗi lần tải là một bản chụp đầy đủ. Khi chưa có snapshot được công bố, API đọc kết quả trả `409/run_not_ready` hoặc `409/run_failed` nếu lượt gần nhất đã lỗi. Báo cho người dùng trước khi gửi. Mỗi cửa hàng chỉ xử lý một lượt tại một thời điểm. Lượt mới thành công thì thay kết quả đang hiển thị. Nếu lỗi, người dùng vẫn xem được kết quả thành công trước đó và có thể tạo lượt mới bằng nút chạy lại. [QĐ-07](Quyet-dinh-ky-thuat.md).

### 4.2. Quản lý sản phẩm

**Mục đích:** chọn mặt hàng để xem.

| Mục | Nội dung |
|---|---|
| Dữ liệu từ API | `GET /api/v1/products` trả ID, mã, tên tùy chọn, đơn vị, số ngày và khoảng ngày quan sát, trạng thái kết quả và cảnh báo. Dùng `product_id` để gọi endpoint chi tiết; khi thiếu tên, hiển thị mã. |
| Trạng thái giao diện | Ô tìm kiếm, cột sắp xếp. Lọc và sắp xếp làm ở frontend vì danh sách một cửa hàng ngắn. |
| Rỗng | Chưa tải dữ liệu: dẫn về màn hình 1. |
| Hành động | Bấm một dòng để sang màn hình 3 hoặc 4 của mặt hàng đó. |

Tên màn hình là "quản lý" nhưng hồ sơ chỉ mô tả việc **chọn** mặt hàng. Thêm, sửa, xóa mặt hàng bằng tay không nằm trong phạm vi đã ghi, nên không thiết kế ở đây.

### 4.3. Phân tích hết hàng

**Mục đích:** cho thấy mặt hàng hết khi nào và sổ bán hàng đã bỏ sót bao nhiêu nhu cầu.

| Mục | Nội dung |
|---|---|
| Dữ liệu từ API | `GET /api/v1/products/{id}/demand`: theo từng ngày gồm lượng bán quan sát, nhu cầu phục hồi, số giờ hết hàng, cờ "có bị che khuất". `GET /api/v1/products/{id}/stockouts`: tần suất hết hàng theo giờ trong ngày và theo thứ trong tuần. |
| Biểu đồ chính | Cột chồng theo ngày: phần dưới là lượng bán quan sát, phần trên là phần ước lượng thêm. Hai phần khác màu, có chú thích "ước lượng". |
| Biểu đồ phụ | Giờ nào trong ngày hay hết hàng. |
| Trạng thái hàng | Hiển thị “còn hàng” khi đủ cờ xác nhận cho cả khung bán. Ngày thiếu tín hiệu để kết luận được ghi “chưa biết”, kèm cảnh báo khi thiếu dữ liệu để phục hồi. |
| Cần ghi chú trên màn hình | Phần ước lượng thêm không kiểm đếm được bằng giao dịch. Xem [Mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md). |

Bản thảo luận của nhóm có nêu ý cảnh báo nguy cơ thiếu hàng. Ý này chưa được đặc tả nên chưa thiết kế.

### 4.4. Gợi ý nhập

**Mục đích:** hiển thị “Mức hàng nên có cho ngày …” cùng ngày đích và đơn vị do API trả về.

| Mục | Nội dung |
|---|---|
| Dữ liệu từ API | `GET /api/v1/products/{id}/recommendation?c_d=&c_t=`: lượng nhập đề xuất, mức phân vị α, dãy phân vị dự báo, ngày được dự báo, phương pháp, cảnh báo. `GET` và `PUT /api/v1/products/{id}/costs`: chi phí đã lưu. |
| Biểu mẫu | Nhập hai chi phí dương trên cùng đơn vị bán. Gợi ý chi phí dư bằng giá vốn trừ giá trị thu hồi, chi phí thiếu bằng giá bán trừ giá vốn. Có thể dùng tỷ lệ để thử kịch bản. |
| Kiểm tra biểu mẫu | Cả hai phải là số, **lớn hơn 0**. Sai thì báo ngay dưới ô và không gọi API. Lý do của điều kiện này ở [Mô-đun C, mục 4](Mo-dun-C-Quyet-dinh-nhap-hang.md#4-điều-kiện-phải-kiểm-tra). |
| Rỗng | Chưa đặt chi phí: hiện dãy phân vị dự báo và mời nhập chi phí, chưa hiện lượng nhập. Không tự điền chi phí mặc định như thể người dùng đã chọn. |
| Lỗi | Nếu lượt mới lỗi, giữ gợi ý và ngày đích của lượt thành công đang dùng. Nếu chưa có kết quả thành công, dẫn về màn hình nhập CSV. |

**Luồng đổi chi phí:**

1. Người dùng gõ vào ô. Giá trị đang gõ là trạng thái giao diện.
2. Sau khi ngừng gõ một nhịp ngắn và giá trị hợp lệ, frontend gọi lại `GET .../recommendation` với chi phí mới. Khóa truy vấn chứa cả `c_d` và `c_t`, nên mỗi cặp chi phí có kết quả riêng trong bộ nhớ đệm.
3. Trong lúc chờ, giữ kết quả cũ trên màn hình và làm mờ nhẹ, tránh nhấp nháy.
4. Đây là **xem thử**, chưa lưu. Chỉ khi bấm "Lưu chi phí" mới gọi `PUT .../costs`.

Yêu cầu này nhẹ vì backend chỉ tra trong dãy phân vị đã lưu, không chạy mô hình (xem [Kiến trúc hệ thống, mục 4](Kien-truc-he-thong.md#4-luồng-xuyên-suốt)).

**Lời giải thích** được ghép ở frontend từ các trường API trả về, theo mẫu câu cố định. Ví dụ với số giả định:

> Chi phí thiếu (6.000 đ) gấp ba chi phí dư (2.000 đ), nên hệ thống chọn mức mà nhu cầu ngày mai dự kiến không vượt quá trong khoảng 75% trường hợp: **40 túi**. Mức giữa (50%) là 36 túi.

Ghi ngày đích là ngày liền sau ngày cuối dữ liệu. Bên cạnh kết quả hiển thị “Giả định hàng về trước giờ mở cửa. Mức này chưa trừ hàng tồn và chưa làm tròn theo thùng hoặc bó.”

### 4.6. Đơn nhập

**Mục đích:** trả lời "mai nhập bao nhiêu" cho **cả cửa hàng** trên một màn hình, rồi đưa ra giấy hoặc tệp để gửi nhà cung cấp. Thêm ngày 13/11/2026; quyết định này trả lời câu hỏi mở ở mục 6 về bảng lượng nhập cho cả cửa hàng.

| Mục | Nội dung |
|---|---|
| Dữ liệu từ API | `GET /api/v1/recommendations` ([Backend và API, mục 4.4a](Backend-va-API.md)): mọi mặt hàng của lượt đang phục vụ, theo **chi phí đã lưu**, một lần gọi. Lưu chi phí dùng `PUT /api/v1/products/{id}/costs` có sẵn. |
| Bảng | Mặt hàng, **mức nên có** kèm đơn vị, cách tính, chi phí đã đặt, liên kết Chi tiết. Từ 640px là bảng; dưới 640px là danh sách thẻ. |
| Tóm tắt và lọc | Ba số: có mức nên có, chưa có chi phí, chưa đủ dữ liệu. Lọc Tất cả / Chưa có chi phí / Chưa có gợi ý và tìm không phân biệt dấu. |
| Chưa có chi phí | Hiện "Chưa đặt chi phí", **không** tự điền chi phí mặc định (như mục 4.4). Mặt hàng chưa đủ dữ liệu hiện "Chưa đủ dữ liệu". |
| Đặt chi phí chung | Một cặp chi phí cho nhiều mặt hàng **cùng đơn vị bán**, gọi `PUT .../costs` lần lượt từng mặt hàng (không đổi Backend). Mặc định chỉ mặt hàng đã có dự báo và chưa có chi phí; ghi đè chi phí đã đặt phải tự chọn và được cảnh báo. Lỗi giữa chừng thì dừng, báo đã lưu bao nhiêu và dừng ở mặt hàng nào. Ở màn Gợi ý, sau khi lưu chi phí còn lời mời áp cặp đó cho các mặt hàng cùng đơn vị còn thiếu. |
| Tải CSV | Dựng ở frontend từ đúng dữ liệu API, không tính lại số: `product_code, product_name, recommended_qty, unit, target_date, c_d, c_t, method`. Chỉ các mặt hàng đã có mức nên có; số cắt về tối đa 6 chữ số thập phân như trên màn hình (chỉ bỏ sai số dấu phẩy động, ví dụ `8.484193999999999` thành `8.484194`). BOM UTF-8 cho Excel; ô văn bản bắt đầu bằng `=`, `+`, `-`, `@` được thêm dấu `'` để không chạy như công thức. Tên tệp `don-nhap-YYYY-MM-DD.csv`. |
| In | `window.print()` với kiểu in riêng: ẩn thanh điều hướng, bộ lọc và nút; luôn chữ tối trên nền trắng; giữ ngày đích, giả định (chưa trừ tồn, chưa làm tròn thùng/bó) và ghi công dữ liệu khi dùng dữ liệu chuẩn hóa. |
| Lỗi lệch lượt | Nếu đơn nhập và bộ dữ liệu đang dùng khác lượt, không ghép: tải lại cả hai như các màn khác. |

### 4.5. So sánh kịch bản (hoãn)

**Mục đích:** cho thấy trên lịch sử, gợi ý của mô hình so với các cách tính đơn giản thế nào dưới cùng một giả định chi phí.

| Mục | Nội dung |
|---|---|
| Dữ liệu từ API | `GET /api/v1/products/{id}/scenarios?c_d=&c_t=`: với mỗi phương pháp gồm sai số dự báo (MAE, WAPE, bias), tỷ lệ ngày dư, tỷ lệ ngày thiếu, tổng chi phí mô phỏng. |
| Biểu mẫu | Cùng hai ô chi phí và cùng quy tắc kiểm tra như màn hình 4. |
| Hiển thị | Bảng so sánh trên cùng tập mã hàng–ngày và biểu đồ chi phí. Hiện số ngày có kết quả trên tổng số ngày đánh giá. |
| Đổi chi phí | Gọi lại API. Sai số dự báo không đổi theo chi phí, chỉ các cột dư, thiếu và chi phí đổi. |
| Rỗng | Lịch sử quá ngắn để backtest: nói rõ cần thêm bao nhiêu ngày (số do API trả). |
| Cần ghi chú trên màn hình | Đây là **chi phí mô phỏng trên lịch sử**, không phải tiền tiết kiệm thật. Kết quả trên ngày có hết hàng dựa vào nhu cầu ước lượng nên kém chắc chắn hơn, API trả riêng hai nhóm ngày. |

Giải thích các chỉ số ở [Thuật ngữ](../01-Tong-quan/Thuat-ngu.md). Cách tính ở [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md).

## 5. Điểm tích hợp với backend

- Dùng `/openapi.json` hoặc Swagger UI tại `/docs` của Backend đang chạy để lấy hợp đồng hiện tại. [Bàn giao BE-09](../../FRESYN-backend/BE-09-handoff.md) ghi luồng, CORS và cách xử lý lỗi.
- Mọi thay đổi tên trường hoặc kiểu ở API phải báo cho người làm frontend trước khi gộp mã.
- Backend mặc định chạy tại `http://127.0.0.1:8000` và cho phép hai origin dev ở cổng `5173`. Nếu dùng origin khác, cập nhật `CORS_ORIGINS` ở Backend và khởi động lại. Cách đặt biến URL API phía Frontend sẽ được chốt khi tạo ứng dụng.

## 6. Vấn đề còn bỏ ngỏ

- ~~Bảng lượng nhập cho cả cửa hàng~~: đã có ở màn Đơn nhập, mục 4.6. Chưa làm: sửa chi phí ngay trong bảng, làm tròn theo thùng/bó, trừ tồn kho..
- Ngôn ngữ giao diện: mặc định là tiếng Việt, chưa có yêu cầu đa ngôn ngữ.
