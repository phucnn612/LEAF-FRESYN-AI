# Đặc tả fixture P1 (dữ liệu mô phỏng)

> **Trạng thái:** đặc tả cho MVP+ P1, theo [QM-02](Quyet-dinh-MVP-plus.md#đã-chốt). Mọi file là **dữ liệu mô phỏng** do script sinh, không phải xuất từ POS thật. Tên cột, hạt dữ liệu và ID chỉ là giả định của nhóm. Không dùng FreshRetailNet-50K cho các file này; ca hồi quy CSV 0.1 vẫn dùng `FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv`.

## Vị trí và cách sinh

- Script: `FRESYN-backend/scripts/make_mvp_plus_fixtures.py`, chỉ dùng thư viện chuẩn Python (`csv`, `zipfile`, `random` có seed cố định, `json`, `hashlib`). Chạy lại phải ra **đúng từng byte** (XLSX ghi timestamp ZIP cố định).
- Đầu ra: `FRESYN-backend/tests/fixtures/mvp_plus/`, gồm các file F01–F09, `expected.json` và thư mục `expected/`.
- Kiểm thử: `FRESYN-backend/tests/test_mvp_plus_fixtures.py`, không cần database. Test sinh lại vào thư mục tạm và so byte, kiểm SHA-256 trong `expected.json`, và kiểm các con số chốt ở mục cuối bằng **hằng số viết tay**, không lấy lại từ script.

## Cửa hàng và sản phẩm

Cửa hàng mô phỏng, timezone `Asia/Ho_Chi_Minh`. Mã sản phẩm là chuỗi, giữ số 0 đầu.

| Mã | Tên | Đơn vị | Ghi chú |
|---|---|---|---|
| `00123` | Rau muống | bó | |
| `00456` | Rau muống | bó | Cùng tên, khác mã (ca 9) |
| `01001` | Cải ngọt | kg | |
| `02002` | Cà chua | kg | |
| `03003` | Thịt heo ba chỉ | kg | |
| `04004` | Trứng gà | hộp | |
| `05005` | Hành lá | bó | Chỉ có trong danh mục F06 |

Lượng bán: số nguyên với `bó`/`hộp`, một chữ số thập phân với `kg`, không âm, sinh từ seed cố định.

## Danh sách file

| File | Loại / hạt | Nội dung | Ca phủ |
|---|---|---|---|
| `f01_ban_hang_ngay.csv` | `sales_daily` | UTF-8 có BOM. Header `Mã hàng,Tên hàng,Ngày,SL bán,ĐVT`. Ngày `dd/mm/yyyy`. 6 SKU (`00123`–`04004`) × 60 ngày, 01/08/2026–29/09/2026 = **360 dòng**. | 2, 5, 9 |
| `f02_ban_hang_bo_sung.csv` | `sales_daily` | Cùng header và định dạng F01. **10 dòng**: ngày 30/09/2026 chỉ cho `00123`, `01001`; ngày 29/09/2026 cho `02002` với giá trị **khác** F01; ngày 28/09/2026 cho `03003` với giá trị **bằng** F01; ngày 31/07/2026 cho cả 6 SKU. | 11, DR-02 |
| `f03_giao_dich_pos.csv` | `sales_transaction` | Header `Số HĐ,Dòng,Thời gian,Mã hàng,Tên hàng,SL,ĐVT,Đơn giá,Trạng thái`. `Thời gian` là `yyyy-mm-dd HH:MM:SS` giờ địa phương, không có offset. Phủ 30/09–06/10/2026 cho cả 6 SKU, cộng thêm ngày 29/09/2026 cho riêng `01001`. Trạng thái `Hoàn thành`, `Đã hủy`, `Trả hàng`. Có ít nhất một giao dịch lúc `23:59:59` và một lúc `00:00:01` để kiểm ranh giới ngày. Mỗi `(Số HĐ, Dòng)` là duy nhất. | 3, DR-01, QT-01/02 |
| `f04_kiem_ke.csv` | `inventory_snapshot` | Header `Mã hàng,Thời điểm kiểm kê,Tồn cuối,ĐVT`. 6 SKU × 3 lần kiểm (27, 28, 29/09/2026 lúc 20:00) = **18 dòng**. | 6, 12 |
| `f05_nhap_hang.csv` | `purchase_line` | Header `Số phiếu,Dòng,Ngày nhập,Mã hàng,Số lượng,Đơn giá,ĐVT,Nhà cung cấp`. 20 dòng trong tháng 9/2026, mỗi `(Số phiếu, Dòng)` duy nhất. | 3 |
| `f06_so_cua_hang.xlsx` | nhiều sheet | Date system 1900. Sheet theo thứ tự: `BanHang` (header tiếng Anh `SKU,Date,Qty sold,UoM`, ngày là số serial, 6 SKU × 7 ngày 07–13/10/2026 = 42 dòng, sạch); `TonKho` (`SKU,Counted at,On hand,UoM`, 6 dòng lúc 13/10/2026 21:00, sạch); `DanhMuc` (`Mã,Tên,ĐVT,Nhóm`, 7 sản phẩm gồm `05005`); `Loi` (cùng header `BanHang`, 6 dòng, mỗi dòng có đúng một lỗi critical ở mục dưới); `Nhap_cu` (**ẩn**, header như F05, 3 dòng). | 2, 4, 10, DR-08 |
| `f07_cot_mo_ho.csv` | mơ hồ | Header `Mã,Ngày,SL xuất,Đơn giá,ĐVT`, ngày ISO, 6 SKU × 3 ngày = 18 dòng. Không có cột chứng từ, nên `SL xuất` có thể là lượng bán hoặc lượng xuất kho/nhập. | 7 |
| `f08_hong.xlsx` | hỏng | 200 byte đầu của một XLSX hợp lệ (ZIP bị cắt). | 14 |
| `f09_ngay_mo_ho.csv` | `sales_daily` | Header như F01, 6 SKU × 12 ngày 01–12/04/2026 = 72 dòng, ngày `dd/mm/yyyy`. Vì mọi ngày ≤ 12 nên không suy được định dạng ngày; lịch sử 12 ngày cũng ngắn hơn ngưỡng 14 ngày có nhãn của B. | 13, QT-07 |

Các ca không cần file riêng: ca 1 dùng fixture CSV 0.1 sẵn có; ca 8 tải F01 hai lần; ca 14 (quá giới hạn) do test tạo file lớn tạm thời, không commit; ca 15 là thao tác retry trên các file trên.

### Sheet `Loi` của F06 (dòng tính theo dòng dữ liệu, header là dòng 1)

| Dòng Excel | Lỗi | Mã lỗi kỳ vọng |
|---|---|---|
| 2 | `Qty sold` là công thức không có giá trị cache | `formula_without_value` |
| 3 | `Qty sold` âm | `negative_quantity` |
| 4 | `SKU` = `09999` không có trong danh mục hay dữ liệu đã nhập | `unknown_product` |
| 5 | `Date` là chuỗi `31/02/2026` | `invalid_date` |
| 6 | `UoM` = `thùng` cho `01001` (đơn vị `kg`) | `unit_conflict` |
| 7 | `Qty sold` là chuỗi `mười` | `invalid_number` |

## Ground truth `expected.json`

Một đối tượng JSON có `fixture_version`, `store_timezone`, `files` và `scenarios`.

- Mỗi phần tử `files`: `file`, `sha256`, `format` (`csv`/`xlsx`), `encoding`, `split` (`tune` hoặc `eval`, dùng để đo rule/LLM ở P4), `expected_status` (`inspectable` hoặc `file_rejected` kèm `reject_reason`), và `sheets`.
- Mỗi sheet: `name`, `index`, `hidden`, `data_rows`, `source_type`, `grain`, `needs_confirmation`, `date_format` (`dd/mm/yyyy`, `iso`, `excel_serial`, `ambiguous`), `columns` dạng `{source, target, candidates}` (`target: null` là bỏ qua; `candidates` liệt kê trường khả dĩ khi mơ hồ), `critical` dạng `{row, column, code}`, `warnings`, `cases`.
- `split`: F01, F03, F04 là `tune`; F02, F05, F06, F07, F09 là `eval`. Không chỉnh từ điển alias dựa trên file `eval`.

Trường đích theo loại nguồn:

| Loại | Trường |
|---|---|
| `sales_daily` | `product_code`, `product_name`, `business_date`, `quantity_sold`, `unit` |
| `sales_transaction` | `transaction_id`, `line_id`, `occurred_at`, `product_code`, `product_name`, `quantity`, `unit`, `unit_price`, `status` |
| `inventory_snapshot` | `product_code`, `observed_at`, `on_hand_qty`, `unit` |
| `purchase_line` | `document_id`, `line_id`, `received_date`, `product_code`, `quantity`, `unit_cost`, `unit`, `supplier_name` |
| `product_master` | `product_code`, `product_name`, `unit`, `category` |

`expected/f03_tong_ngay.csv` có cột `product_code,business_date,quantity_sold,unit,completed_lines,cancelled_lines,return_lines`, tính theo [QT-01/QT-02](Quyet-dinh-MVP-plus.md#mặc-định-tạm-cần-nhóm-xác-nhận-trước-khi-khóa-p2): chỉ cộng `Hoàn thành`, bỏ `Đã hủy`, không trừ `Trả hàng`.

## Kịch bản và con số chốt

Test kiểm các giá trị sau bằng hằng số viết tay. Mọi kịch bản bắt đầu từ cửa hàng rỗng. Quy ước dùng trong bảng:

- Dòng `overlap_conflict` chưa được người dùng quyết định không đổi fact active; bản đang có vẫn được tính.
- **Cutoff phủ đủ** là ngày cuối mà mọi SKU thuộc phạm vi đều có tổng ngày active, liên tục từ đầu lịch sử.
- Nút chạy ML ([QM-06](Quyet-dinh-MVP-plus.md#đã-chốt)) bị khóa khi ngày sau cutoff thiếu SKU (`incomplete_cutoff`, chỉ là thông tin) **hoặc** còn conflict chưa quyết trong phạm vi (`unresolved_conflict`, chặn).

| Kịch bản | Bước | Kết quả kỳ vọng |
|---|---|---|
| S1 | Nhập F01 | 360 tổng ngày active; cutoff 29/09/2026, ngày đích 30/09/2026; nút chạy ML mở. |
| S2 | S1 rồi F02 | 8 dòng chèn (2 dòng ngày 30/09, 6 dòng ngày 31/07); 2 dòng `overlap_conflict` (`02002`@29/09 và `03003`@28/09, dòng sau vẫn conflict dù cùng giá trị). Tổng active 368. Ngày 30/09 chỉ có 2/6 SKU nên cutoff giữ 29/09 (`incomplete_cutoff`). Nút khóa vì `unresolved_conflict`; sau khi người dùng chọn "giữ bản đang có" cho cả hai, nút mở với cutoff 29/09. |
| S3 | S1 rồi F03 | 43 khóa tổng ngày dựng từ giao dịch (30/09–06/10 × 6 SKU, cộng `01001`@29/09); 42 khóa được chèn, `01001`@29/09 là `overlap_conflict` giữa tổng ngày và giao dịch. Tổng active 402. Cutoff mới 06/10/2026, ngày đích 07/10/2026; nút khóa vì `unresolved_conflict` cho tới khi người dùng quyết. Có cảnh báo `return_lines_excluded` nếu có dòng `Trả hàng`. |
| S4 | S2 rồi F03 | Ngoài conflict của S2 và S3, `00123`@30/09 và `01001`@30/09 là `overlap_conflict` với tổng ngày từ F02, nên chỉ 40 khóa từ giao dịch được chèn và tổng active là 408. Vì bản F02 vẫn active, ngày 30/09 đủ 6 SKU; cutoff 06/10/2026. Nút khóa vì còn 5 conflict chưa quyết. |
| S5 | Nhập F01 hai lần | Lần hai là `duplicate_source`; tổng active vẫn 360. |
| S6 | Nhập F01 rồi F04 | 18 quan sát tồn; truy vấn tồn tại 29/09/2026 23:00 trả lần kiểm 20:00 cùng ngày, không cộng ba lần. `purchase_quantity` là `unavailable`. |
| S7 | F06 | 5 sheet, `Nhap_cu` được đánh dấu ẩn và không tự xử lý. `Loi` có đúng 6 lỗi critical đúng vị trí ở bảng trên và không sheet nào khác bị ảnh hưởng. `DanhMuc` cần được chấp nhận trước `BanHang`/`TonKho` nếu chúng dùng `05005`. |
| S8 | F07 | `needs_confirmation`; không có fact nào được ghi trước khi người dùng chọn loại và nghĩa của `SL xuất`. |
| S9 | F08 | `file_rejected`, lý do `corrupt_workbook`; file khác trong cùng lô không bị ảnh hưởng. |
| S10 | F09 | `date_format = ambiguous`, cần người dùng chọn; sau khi chọn `dd/mm/yyyy`, `demand_forecast` là `limited` hoặc `unavailable` với lý do lịch sử ngắn. |
