# Kế hoạch MVP

Kế hoạch chi tiết cho **Phase 0 đến 9**, từ kho mã trống tới bản dự thi chạy được. Bản đồ chung, thứ tự cắt khi gần hạn và các phase sau MVP nằm ở [Lộ trình tổng thể](Lo-trinh-tong-the.md). Đọc file đó trước nếu chưa biết phase là gì.

**Mục tiêu MVP:** chạy được luồng từ CSV đến gợi ý nhập cho nhiều mặt hàng tại một cửa hàng, kèm so sánh với phương pháp cơ sở và chi phí mô phỏng.

> Nhóm Fresyn chốt 10 phương án thiết kế cho MVP một cửa hàng ngày 11/11/2026. Các ô bên dưới theo dõi việc triển khai và kiểm chứng. Lịch bốn tuần trong hồ sơ dự thi là dự kiến, chờ ngày thi cụ thể.

## Luồng làm việc của một phase

Mọi phase đi theo cùng một nhịp. Người nhận việc cứ theo nhịp này, không cần hỏi lại.

```mermaid
flowchart LR
    A["1. Đọc tài liệu<br/>liên quan"] --> B["2. Viết kiểm thử<br/>hoặc tiêu chí xong"]
    B --> C["3. Làm"]
    C --> D{"Đạt tiêu chí<br/>xong khi?"}
    D -- "chưa" --> C
    D -- "đạt" --> E["4. Ghi bằng chứng<br/>vào bảng theo dõi"]
    E --> F["5. Nhóm xác nhận<br/>rồi đóng phase"]
```

## Bản chạy xuyên suốt cần đạt

Đây là điều Phase 0 đến 8 cùng nhau tạo ra. Mỗi mũi tên là một phase.

```mermaid
flowchart LR
    CSV["Tệp CSV<br/>Phase 1"] --> CHK["Kiểm tra tệp<br/>Phase 1, 7"]
    CHK --> A["A. Phục hồi<br/>Phase 4"]
    A --> B["B. Dự báo<br/>Phase 5, 6"]
    B --> DB[("Lưu phân vị<br/>Phase 7")]
    DB --> C["C. Chọn lượng nhập<br/>Phase 3"]
    COST["Chi phí dư, thiếu<br/>do người dùng nhập"] --> C
    C --> UI["Màn hình<br/>gợi ý nhập<br/>Phase 8"]
    UI -. "đổi chi phí:<br/>chỉ tính lại C" .-> COST

    classDef heavy fill:#ffe0b2,stroke:#ef6c00,color:#1a1a1a
    classDef light fill:#bfe3c0,stroke:#2e7d32,color:#1a1a1a
    class A,B heavy
    class C light
```

Màu cam là bước nặng, chỉ chạy khi tải tệp mới. Màu xanh là bước nhẹ, chạy lại mỗi lần đổi chi phí mà không chạy lại mô hình. Chi tiết ở [Kiến trúc hệ thống](../03-Ky-thuat/Kien-truc-he-thong.md#4-luồng-xuyên-suốt).

---

## Phase 0. Kho mã và quy trình

**Mảng:** Hạ tầng, Backend. **Ưu tiên:** Bắt buộc.

**Mục đích:** có chỗ đứng vững để mọi người cùng viết mã mà không giẫm lên nhau.

- [x] Gộp nhánh `feat/backend-setup` vào `main` (xong ngày 11/11/2026, commit `ef54c6b`).
- [x] Điền `pyproject.toml` của `FRESYN-ml`, cài được gói `fresyn_ml`, chạy được pytest trên máy phát triển.
- [x] Quy trình GitHub Actions chạy pytest. `backend-tests.yml` và `ml-tests.yml` đều chạy xanh trên `main` (lần gần nhất 12/11/2026). Hai job đặt tên `Backend pytest` và `ML pytest` để bảo vệ nhánh `main` bắt buộc đúng từng check.
- [x] Thống nhất quy ước nhánh và commit, ghi vào [Quy ước đóng góp](../05-Huong-dan/Quy-uoc-dong-gop.md). Các điểm kỹ thuật (bảo vệ `main`, kiểu gộp, xóa nhánh, công cụ lint) do người phụ trách kho chốt ngày 12/11/2026; hai thành viên còn lại chưa xác nhận.
- [x] Rà `CLAUDE.md` và `AGENTS.md` cho đúng Fresyn (đã sửa các chỗ nhắc dự án khác trong `CLAUDE.md` ngày 11/11/2026).

**Xong khi:** một người mới clone kho, làm theo hướng dẫn, chạy pytest xanh ở máy; CI xanh trên GitHub.

**Đọc trước:** [Kiểm thử và triển khai](../03-Ky-thuat/Kiem-thu-va-trien-khai.md), [Bảo mật, mục 4](../03-Ky-thuat/Bao-mat.md#4-secret-và-cấu-hình).

## Phase 1. Hợp đồng dữ liệu

**Mảng:** Dữ liệu, ML. **Ưu tiên:** Bắt buộc.

**Mục đích:** mọi người cùng hiểu một tệp dữ liệu hợp lệ trông thế nào.

- [x] Tải tập con 50 đến 200 chuỗi của FreshRetailNet-50K bằng một script tái lập được (cố định quy tắc chọn, ghi phiên bản và mã băm đầu ra).
- [x] **Kiểm tra ý nghĩa giá trị 1 của `hours_stock_status`** bằng cách so với `stock_hour6_22_cnt`. Ghi kết quả. Đây là việc phải làm trước khi viết mô-đun A.
- [x] Viết [Từ điển dữ liệu](../02-Du-lieu/Tu-dien-du-lieu.md), [Đặc tả CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md), [Kiểm tra chất lượng](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md). Phân biệt rõ cái đã xác minh với cái chưa biết.
- [x] Viết lớp ánh xạ từ tên trường gốc sang tên cột chung.
- [x] Chốt CSV 0.1 và trách nhiệm kiểm tra. Backend đọc tệp, nhóm dữ liệu và ML quản lý quy tắc nội dung trong `fresyn_ml.data`. Xem [Đặc tả CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md).
- [x] Sửa `validate_csv` để từ chối `1_000`, `1e3`, `+2`, trả tổng số lỗi và tối đa 100 lỗi chi tiết. Chạy lại hai ca 73.000 dòng (hợp lệ và sai hàng loạt), so với giới hạn chờ của API trước khi tích hợp kiểm tra đồng bộ. Xong ngày 12/11/2026: 0,42 và 0,33 giây; giới hạn chờ API chưa chốt, để Backend đặt ở Phase 7. Xem [Rà soát hợp đồng dữ liệu, mục 4](../02-Du-lieu/Ra-soat-hop-dong-du-lieu.md#4-phép-đo-bổ-sung-của-người-rà-soát).
- [x] Đo cờ hết hàng và lượng bán theo từng giờ trên cả mẫu 50 chuỗi và một mẫu nhiều cửa hàng, vì cờ ngoài khung 6 đến 21 giờ có thể là giờ đóng cửa. Xong ngày 12/11/2026: khung 06–21 khớp ở 11 cửa hàng; số đo không ủng hộ cách hiểu "đóng cửa". Xem [Kiểm tra chất lượng dữ liệu](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md#cờ-hết-hàng-và-lượng-bán-theo-giờ).
- [x] Tạo một tệp CSV mẫu của một cửa hàng, kèm ghi công Dingdong-Inc và giấy phép CC BY 4.0.

**Xong khi:** tệp mẫu qua bộ kiểm tra; mỗi loại tệp sai (thiếu cột, sai ngày, trùng khóa) bị từ chối đúng lý do; ba tài liệu dữ liệu không còn rỗng.

**Phối hợp:** đây cũng là Phase 03 trong lộ trình backend. Làm một lần, chia sẻ kết quả (xem [Lộ trình tổng thể, mục 6](Lo-trinh-tong-the.md#6-đối-chiếu-với-lộ-trình-backend)).

**Đọc trước:** [Bộ dữ liệu FreshRetailNet-50K](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md), [Mô-đun A, mục 2](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md#2-đầu-vào-và-đầu-ra).

> **Đối chiếu mã ngày 13/11/2026:** các ô Phase 2 đến 7 được đánh dấu sau khi Claude và Codex đối chiếu từng mục với mã và test (ML: `evaluation/`, `recovery/`, `decision/`, `forecast/`, `pipeline.py`, 205 test đạt; Backend: `csv_import.py`, `pipeline_runtime.py`, `api_errors.py` và CI Backend trên `main`). Đánh dấu nghĩa là **đã có mã và test**, không thay việc nhóm xác nhận chuyển phase sang "Xong" ở [Lộ trình tổng thể](Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái). Ô duyệt ERD ở Phase 7 vẫn để trống vì cần nhóm xác nhận.

## Phase 2. Khung đánh giá

**Mảng:** ML. **Ưu tiên:** Bắt buộc (2a, tối thiểu), nên có (2b, đầy đủ).

**Mục đích:** có thước đo trước khi có mô hình, để mọi phương pháp sau này so công bằng.

**2a. Tối thiểu (làm trước Phase 4):**

- [x] Các hàm MAE, WAPE, bias.
- [x] Cách chia dữ liệu theo thứ tự thời gian (90 ngày huấn luyện, 7 ngày đánh giá, giữ như bộ gốc).
- [x] Backtest cuốn chiếu cho trung bình 7 ngày. Tạo phân vị từ sai số lịch sử quan sát được của chính phương pháp, ghi số ngày hiệu chỉnh và tỷ lệ ngày có kết quả. Xem [Phương pháp cơ sở](../04-Thuc-nghiem/Phuong-phap-co-so.md).
- [x] Bài kiểm thử "cắt tương lai": xóa dữ liệu từ ngày D trở đi không làm đổi đặc trưng và nhu cầu phục hồi của các ngày trước D.
- [x] Hàm giả lập hết hàng trên ngày còn hàng cả ngày (để kiểm chứng mô-đun A).

**2b. Đầy đủ (làm dày sau Phase 9 nếu gần hạn):**

- [x] Hai phương pháp cơ sở còn lại: cùng ngày tuần trước, LightGBM học thẳng trên lượng bán.
- [x] Kiểm tra hiệu chỉnh phân vị.
- [x] Tách kết quả theo nhóm sản phẩm và mức độ hết hàng.
- [x] Nhật ký chạy ghi phiên bản dữ liệu, mã, cấu hình, hạt giống.

**Xong khi (2a):** một lệnh chạy backtest cho phương pháp cơ sở, hai lần chạy cho cùng một con số, bài "cắt tương lai" qua.

**Đọc trước:** [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md), [Pipeline học máy, mục 4](../03-Ky-thuat/Pipeline-hoc-may.md#4-quy-tắc-thời-gian).

## Phase 3. Mô-đun C

**Mảng:** ML. **Ưu tiên:** Bắt buộc.

**Mục đích:** biến dãy phân vị và chi phí thành lượng nhập. Làm trước vì nhỏ nhất và mọi gợi ý đều phụ thuộc vào nó.

- [x] Công thức `α = c_t / (c_t + c_d)` và nội suy giữa hai mức phân vị.
- [x] Từ chối chi phí bằng 0, âm hoặc không phải số.
- [x] Trả mức hàng nên có cho ngày sau ngày cuối trong tệp, kèm giả định hàng về trước giờ mở cửa, chưa trừ tồn và chưa làm tròn theo thùng/bó.
- [x] Hàm chi phí mô phỏng cho backtest.
- [x] Toàn bộ bài kiểm thử liệt kê ở [Mô-đun C, mục 4](../03-Ky-thuat/Mo-dun-C-Quyet-dinh-nhap-hang.md#4-điều-kiện-phải-kiểm-tra).

**Xong khi:** các bài kiểm thử qua, gồm hai ví dụ nội suy ra 40 và khoảng 37,3.

## Phase 4. Mô-đun A

**Mảng:** ML. **Ưu tiên:** Bắt buộc.

**Mục đích:** phục hồi nhu cầu của ngày bị hết hàng.

- [x] Giao diện chung cho mọi cách phục hồi.
- [x] Phương pháp tỷ lệ tích lũy theo giờ, chỉ dùng các ngày trước ngày đang phục hồi.
- [x] Ràng buộc kết quả không nhỏ hơn lượng đã bán.
- [x] Các cách dự phòng khi thiếu dữ liệu (xem [Mô-đun A, mục 7](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md#7-khi-không-đủ-dữ-liệu)).
- [x] Kiểm chứng bằng giả lập hết hàng của Phase 2a: ghi sai số phục hồi.

**Xong khi:** hai ví dụ 40 túi tính tay ra đúng; có số đo sai số phục hồi đầu tiên (kèm lưu ý kết quả có thể lạc quan).

**Cắt được:** LightGBM theo giờ và phương pháp đối chứng của tác giả (làm sau nếu còn thời gian).

## Phase 5. Lát mỏng xuyên suốt

**Mảng:** ML. **Ưu tiên:** Bắt buộc.

**Mục đích:** có bản chạy đầu tiên từ đầu đến cuối, dù còn thô. Đây là **Mốc trình diễn 1**.

- [x] Một hàm điều phối nhận bảng bán hàng, trả nhu cầu phục hồi và dãy phân vị (xem [Pipeline học máy, mục 8](../03-Ky-thuat/Pipeline-hoc-may.md#8-giao-diện-gọi-từ-backend)).
- [x] Dự báo tạm bằng **phân vị thực nghiệm** của nhu cầu phục hồi các ngày trước, ghi phương pháp là `fallback_baseline`.
- [x] Một lệnh chạy cả luồng trên tệp CSV mẫu, in lượng nhập từng mặt hàng.
- [x] Bài kiểm thử đầu cuối trên bộ dữ liệu nhỏ tự tạo.

**Xong khi:** một lệnh duy nhất ra lượng nhập cho tệp mẫu; hàm điều phối đã đặt tên và kiểu dữ liệu để backend gọi.

**Vì sao đặt trước Phase 6:** nếu mô hình B gặp khó hoặc hết thời gian, nhóm vẫn có sản phẩm trình diễn được.

## Phase 6. Mô-đun B

**Mảng:** ML. **Ưu tiên:** Nên có.

**Mục đích:** thay phân vị thực nghiệm bằng mô hình học máy, và chứng minh nó tốt hơn.

- [x] Đặc trưng: biến trễ, trung bình trượt, lịch, khuyến mãi, mặt hàng, lịch sử hết hàng (xem [Mô-đun B, mục 4](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md#4-đặc-trưng)).
- [x] LightGBM hồi quy phân vị, một mô hình cho mỗi mức trong lưới.
- [x] Sắp xếp lại phân vị bị chéo, đưa giá trị âm về 0.
- [x] Lưu mô hình kèm `metadata.json` (phiên bản dữ liệu, mã, cấu hình, hạt giống).
- [x] **Đo thời gian và bộ nhớ của một lượt xử lý.** Con số này quyết định cách chạy nền và nền tảng triển khai.
- [x] So với ba phương pháp cơ sở bằng khung của Phase 2.

**Xong khi:** có bảng so sánh với phương pháp cơ sở; có số đo thời gian và bộ nhớ; đủ thông tin để chốt [QĐ-04 và QĐ-09](../03-Ky-thuat/Quyet-dinh-ky-thuat.md) bằng số đo.

**Nâng cấp không đổi hợp đồng:** mô hình mới thay phân vị thực nghiệm, cùng kiểu đầu ra, nên backend và frontend không phải sửa.

## Phase 7. Backend

**Mảng:** Backend. **Ưu tiên:** Bắt buộc (phần tối thiểu), nên có (phần còn lại).

**Mục đích:** biến hàm điều phối của Phase 5 thành dịch vụ mà giao diện gọi được.

- [ ] Đối chiếu 11 bảng trong [ERD PostgreSQL](../03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md) với từng bước tải CSV → xử lý → xem dự báo → đổi chi phí → tải bộ mới lỗi → xem lại kết quả cũ và nhu cầu backtest. Duyệt tập bảng, trường và ràng buộc phục vụ các bước đó trước migration.
- [x] Migration cho các bảng đó.
- [x] Backend đọc CSV, gọi `validate_csv` và trả lỗi theo hợp đồng. Mỗi cửa hàng có tối đa một lượt đang xử lý. Retry tạo lượt mới. Khi thành công, công bố đồng thời bộ dữ liệu và lượt chạy trong một giao dịch.
- [x] Các endpoint của Mốc 2: tải tệp, trạng thái lượt xử lý, danh sách mặt hàng, gợi ý nhập, chi phí. Màn hình 3 và 5 cần thêm hai endpoint còn lại.
- [x] Định dạng lỗi thống nhất. Khi backend khởi động lại, đánh dấu các lượt `queued` và `running` còn dang dở là `failed`.
- [x] Test API: một trường hợp đúng và mỗi mã lỗi một trường hợp.

**Xong khi:** gọi API bằng tệp CSV mẫu ra được gợi ý nhập; tải tệp sai nhận đúng mã lỗi; test API qua.

**Đọc trước:** [Backend và API](../03-Ky-thuat/Backend-va-API.md), [Lưu trữ dữ liệu](../03-Ky-thuat/Luu-tru-du-lieu.md). Chi tiết backend theo từng bước nằm trong lộ trình backend (xem [Lộ trình tổng thể, mục 6](Lo-trinh-tong-the.md#6-đối-chiếu-với-lộ-trình-backend)).

## Phase 8. Frontend

**Mảng:** Frontend. **Ưu tiên:** Bắt buộc (màn 1, 2, 4), nên có (màn 3, 5).

**Mục đích:** để chủ cửa hàng dùng được. Đây là **Mốc trình diễn 2**.

**8a. Dựng với dữ liệu giả** (làm được ngay khi hợp đồng API được duyệt):

- [x] Khởi tạo dự án, lớp gọi API tách riêng, kiểu dữ liệu sinh từ OpenAPI.
- [x] Màn hình 1 (nhập CSV), 2 (chọn mặt hàng), 4 (gợi ý nhập và đổi chi phí), theo thứ tự đó.
- [x] Đủ ba trạng thái tải, rỗng, lỗi cho mọi khối dữ liệu.

**8b. Nối API thật:**

- [x] Thay dữ liệu giả bằng API, hỏi trạng thái lượt xử lý định kỳ.
- [x] Màn hình 3 (phân tích hết hàng). Màn hình 5 (so sánh kịch bản) được hoãn cùng API scenarios.

**Xong khi:** trên trình duyệt, người dùng tải tệp, chọn mặt hàng và đổi chi phí để xem “Mức hàng nên có cho ngày …” qua API thật. Sau khi một lượt xử lý mới thất bại, người dùng vẫn xem được kết quả thành công trước đó.

**Bằng chứng (12/11/2026):** bằng chứng ở [bàn giao Frontend](../../FRESYN-frontend/FE-handoff.md), gồm luồng từ CSV tới lưu chi phí trên Backend thật và ca lượt mới bị gián đoạn. Phase chưa chuyển sang "Xong" vì còn chờ nhóm xác nhận.

**Đọc trước:** [Giao diện người dùng](../03-Ky-thuat/Giao-dien-nguoi-dung.md).

## Phase 9. Đóng gói và dự thi

**Mảng:** Hạ tầng, cả nhóm. **Ưu tiên:** Bắt buộc. Đây là **Mốc trình diễn 3**.

- [ ] Docker Compose chạy cả hệ thống (cơ sở dữ liệu, backend, frontend) ở máy cá nhân.
- [ ] Điền [Cài đặt môi trường](../05-Huong-dan/Cai-dat-moi-truong.md) và [Chạy dự án](../05-Huong-dan/Chay-du-an.md) bằng những lệnh **đã chạy thử thành công**.
- [ ] Chạy thực nghiệm trên tập lớn hơn, ghi bảng số vào `04-Thuc-nghiem`. Phân biệt rõ sai số dự báo, chi phí mô phỏng và kết quả vận hành (chưa có).
- [ ] Viết [Thuyết minh](../07-Cuoc-thi/Thuyet-minh.md), [Nội dung slide](../07-Cuoc-thi/Noi-dung-slide.md), [Kịch bản video](../07-Cuoc-thi/Kich-ban-video.md). Dùng thì dự kiến cho phần chưa có kết quả; ghi rõ ví dụ giả định.
- [ ] Ghi công Dingdong-Inc và giấy phép CC BY 4.0 trong báo cáo, kho mã, demo và đồ thị.

**Xong khi:** một thành viên khác làm theo hướng dẫn trên máy sạch và chạy được luồng chính; có bảng số cho báo cáo.

**Không tuyên bố:** tỷ lệ giảm lãng phí, mức tăng lợi nhuận hay số tiền tiết kiệm. Chưa có số đo nào ở cửa hàng thật.

---


