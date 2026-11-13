# Data Contract Backend–ML 0.1

Nhóm FRESYN duyệt hợp đồng cho MVP ngày 11/11/2026. Hiện đã có validator dùng chung, import/upload và tích hợp `run_pipeline`/`recommend`; trạng thái nghiệm thu từng bước ở [Lộ trình backend](../06-Lo-trinh/Lo-trinh-backend.md). [Đặc tả CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md) · [ERD PostgreSQL](Thiet-ke-ERD-PostgreSQL.md).

## Biên giới xử lý

1. Backend giới hạn kích thước, số dòng và số cột, kiểm tra UTF-8 rồi đọc tệp theo CSV 0.1. Giữ các trường dưới dạng chuỗi, bảo toàn ô trống và số 0 đầu mã.
2. Nhóm dữ liệu/ML sở hữu `validate_csv(frame)` và các mã lỗi nội dung. Backend trả `422/csv_invalid`, tổng số lỗi và tối đa 100 chi tiết `{row, column, code}`. Chỉ ghi bản chụp khi cả tệp hợp lệ. Lịch sử ngắn hoặc thiếu tín hiệu phục hồi là cảnh báo trong lượt chạy.
   Bổ sung đã được người phụ trách Backend–ML đồng ý ngày 12/11/2026:
   `product_code` tối đa 1.024 byte UTF-8 sau trim; vượt giới hạn báo
   `product_code_too_long` tại validator dùng chung, trước khi ghi PostgreSQL.
   Không cắt/băm mã. Đây là giới hạn đầu vào, không đổi kiểu cột/khóa trong ERD.
3. Adapter chuyển ngày sang ngày lịch cửa hàng, lượng bán sang số thập phân và cờ hết hàng sang boolean có thể thiếu. Mô-đun A dùng cờ trong giờ bán. Đối với mẫu FreshRetailNet của cửa hàng 18, lấy giờ 06 đến hết 21. Với POS thật, xác minh khung giờ và cách ghi cờ trước khi dùng để phục hồi. Khi khung giờ hay tín hiệu chưa xác định, giữ trạng thái chưa biết.
4. Một lần xử lý nhận đúng một cửa hàng, một bản chụp và một mã lượt. ML giữ tách biệt train/eval theo thời gian và dùng dữ liệu sẵn có ở mốc dự báo.

## Bảng làm việc và trạng thái thiếu

| Bảng | Cột tối thiểu | Kiểu/giới hạn | Thiếu |
|---|---|---|---|
| `daily` | `product_code`, `date`, `sale_qty`, `quantity_unit` | chuỗi, ngày, số ≥ 0, chuỗi | Không chấp nhận ở lớp CSV. |
| `hourly` | `product_code`, `date`, `hour`, `sale_qty`, `is_stockout` | giờ 0–23; `is_stockout: bool?` | Có thể không có cả bảng giờ hoặc thiếu lượng bán khi chỉ có cờ giờ; `is_stockout=None` nghĩa là chưa biết. |
| Kết quả A (đề xuất) | `product_code`, `date`, `observed_qty`, `recovered_qty`, `is_censored`, `method`, `warnings` | `recovered_qty ≥ observed_qty` khi có; `is_censored: bool?` | `recovered_qty=None` nếu không phục hồi được; không đổi thành 0. |
| Kết quả B (đề xuất) | `product_code`, `forecast_origin_date`, `target_date`, `quantile_level`, `value`, `method`, `warnings` | ngày đích sau ngày gốc; `0 < quantile_level < 1`; `value ≥ 0` | Không có phân vị khi sản phẩm không đủ điều kiện; cảnh báo. |
| Kết quả C (đề xuất) | `product_code`, `target_date`, `cost_over`, `cost_under`, `alpha`, `recommended_qty`, `warnings` | hai chi phí dương, `alpha=cost_under/(cost_under+cost_over)`, lượng ≥ 0 | Không có gợi ý nếu thiếu phân vị/chi phí hợp lệ. |

Ngày có doanh số nhưng thiếu tín hiệu cần để phục hồi được ghi cảnh báo theo mặt hàng (ví dụ `missing_hourly_sales`, `missing_stockout_signal`). Mức hàng nên có ở đầu ra C ứng với ngày liền sau ngày cuối tệp. Hai chi phí và các giá trị phân vị phải cùng đơn vị bán. Dùng `normalized` riêng cho kịch bản nghiên cứu.

## Đầu ra ML để duyệt schema BE-04

Các quy tắc dưới đây được soạn cho cổng duyệt schema BE-04. BE-08 hiện đã áp dụng chúng tại biên Backend–ML; bằng chứng triển khai không thay thế điều kiện review/CI của từng PR.

- ML trả một kết quả trạng thái cho mọi sản phẩm của bản chụp, kể cả khi không có phân vị. Backend ánh xạ sang một `run_product` cho mỗi sản phẩm. `result_status` mô tả dự báo phục vụ cho ngày kế tiếp: `available` là có đủ phân vị từ phương pháp chính (`lightgbm` hoặc `moving_average_7`, do ML chọn mỗi lượt theo backtest và ghi ở `metadata.methods.selection`), `fallback` là có đủ phân vị từ `fallback_baseline`, `unavailable` là không có phân vị ngày kế tiếp và phải có mã cảnh báo giải thích (ví dụ `insufficient_forecast_data`). Trạng thái phục hồi A vẫn thể hiện riêng qua `recovered_qty`, `is_censored` và `method`, không suy ra từ `result_status`.
- Với `tomorrow`, mọi sản phẩm dùng `target_date = dataset.date_max + 1`, `forecast_origin_date = dataset.date_max`. Chỉ có một phương pháp phục vụ cho mỗi sản phẩm/lượt; phương pháp so sánh được lưu với `kind = backtest`. Khi lịch sử riêng của sản phẩm kết thúc sớm hơn ngày gốc chung, ML phải xử lý khoảng thiếu bằng quy tắc đã ghi trong cấu hình hoặc trả `unavailable` kèm cảnh báo, không đổi ngày đích riêng của sản phẩm.
- Với `backtest` cho ngày T, dùng origin T−1 và chỉ thông tin có thể biết đến hết ngày đó, kể cả khi tạo nhãn phục hồi và chọn tham số. Mỗi tổ hợp `(run_id, product_id, target_date, kind, method)` chỉ có một origin. Thiết kế MVP chưa lưu nhiều chân trời dự báo cho cùng ngày đích trong cùng lượt/phương pháp; nhu cầu đó phải được duyệt lại trước khi mở rộng khóa.
- Mỗi nhóm phân vị có đúng lưới đã ghi trong cấu hình lượt, các mức duy nhất trong `(0, 1)`, giá trị hữu hạn, không âm và không giảm theo mức. Backend kiểm tra cả sau khi làm tròn để lưu, không tự điền mức thiếu. `unavailable` không sinh hàng phân vị `tomorrow`; kết quả backtest lịch sử, nếu có, vẫn được giữ. Thiếu phân vị hoặc chi phí hợp lệ thì C không có gợi ý, không thay bằng số 0.
- `warnings` là mảng mã duy nhất theo sản phẩm/lượt, không chứa thông báo dịch hay secret; khi không có cảnh báo dùng `[]`. Dùng thống nhất `short_history`, `missing_hourly_sales`, `missing_stockout_signal`, `shared_profile`, `unrecoverable_day`, `insufficient_forecast_data` khi tình huống tương ứng xảy ra. ML sở hữu danh mục mã; cảnh báo phát sinh khi đổi chi phí như `alpha_clamped` chỉ tính lúc trả lời, không ghi ngược vào lượt đã hoàn tất.
- Metadata tối thiểu của lượt ghi `metadata_version`, lưới `quantile_levels` thực tế, cấu hình đã dùng (gồm quy tắc dữ liệu thiếu và ngưỡng fallback), seed và phiên bản thư viện khi có sử dụng. Không chỉ lưu hash thay cho nội dung cấu hình. Giá trị lưới/ngưỡng do ML chọn qua thực nghiệm; việc chọn các giá trị đó không thay đổi cấu trúc bảng.
- `succeeded` nghĩa là đã xử lý và ghi đầy đủ đầu ra hợp lệ cho mọi sản phẩm, không có nghĩa mọi sản phẩm đều có dự báo. Một phần hoặc toàn bộ sản phẩm có thể `unavailable`; Backend vẫn công bố lượt hoàn tất đó và hiển thị trạng thái thiếu thay vì lén dùng phân vị từ lượt cũ. Ngoại lệ thực thi hoặc đầu ra sai hợp đồng khiến run `failed`, giữ cặp phục vụ cũ theo giao dịch đã mô tả.

Các ca nghiệm thu khi triển khai:

| Ca | Đầu ra cần kiểm tra |
|---|---|
| Phương pháp chính đủ điều kiện | `available`, đủ lưới `tomorrow`, truy được run, phương pháp, origin và ngày đích. |
| Dùng dự phòng | `fallback`, phương pháp `fallback_baseline`, đủ lưới và cảnh báo nguyên nhân. |
| Không đủ dữ liệu cho cả hai | `unavailable`, có cảnh báo, không có phân vị `tomorrow`, C không có gợi ý. |
| Backtest ngày T | Origin T−1, nhiều phương pháp dùng cùng lưới/ngày để so sánh; thay dữ liệu từ T trở đi không đổi dự báo cho T. |
| Đầu ra thiếu sản phẩm, thiếu mức hoặc sai thứ tự phân vị | Backend từ chối công bố, run lỗi; không tạo phân vị giả để hoàn tất lượt. |
| Mọi sản phẩm không có dự báo nhưng đầu ra hợp lệ | Run `succeeded`, công bố trạng thái `unavailable` cho mọi sản phẩm, không trộn kết quả cũ. |

## Nhận diện và lưu số lượng

- Nhận diện sản phẩm theo `(store_id, external_code)`. Mỗi bản chụp lưu tên tùy chọn và đơn vị bắt buộc của chính lần tải đó. Khi thiếu tên, hiển thị mã. Kiểm tra đổi đơn vị giữa các lần tải theo quy tắc bên dưới trước khi kế thừa chi phí.
- Giữ đủ ba trạng thái của cờ hết hàng. Nếu nguồn chỉ có cờ giờ, lượng bán giờ tương ứng phải có thể để trống. Chỉ tính tổng giờ hết hàng cho khung giờ đã xác định và phân biệt số 0 với thiếu tín hiệu.
- Đối soát tổng bán của 24 giờ với lượng bán ngày bằng số thập phân từ tệp, chênh lệch tuyệt đối tối đa `0.000001`. Lưu từng lượng vào `numeric(20,6)` bằng cách làm tròn gần nhất đến sáu chữ số thập phân, trường hợp đúng giữa hai mức làm tròn lên. Báo lỗi nếu kết quả vượt phạm vi kiểu lưu.
- Khi đọc lại, mỗi lượng đã làm tròn có thể lệch tối đa `0.0000005`. Với đủ 24 giờ, biên chênh lệch sau lưu là `0.000001 + (24 + 1) × 0.0000005 = 0.0000135`. Ví dụ 24 giờ đều bán `0.1000005`, ngày bán `2.400012`: tệp đối soát đúng trước lưu. Sau lưu, tổng giờ là `2.400024`, chênh ngày `0.000012`, vẫn đạt. Dùng ví dụ này để nghiệm thu trước migration.

ML tính toán bằng float. Khi đầu ra phục hồi bằng chính lượng quan sát theo biểu diễn float (sao chép hoặc chặn dưới), Backend lưu lại `Decimal` nguồn từ `sales_daily`, tránh mất chữ số ở lượng lớn. Các ước lượng khác vẫn được làm tròn và kiểm tra phạm vi/điều kiện `recovered_qty ≥ observed_qty`; không dùng quy tắc này để nhận phân vị tràn số. Không thay kiểu `numeric(20,6)` hoặc quy tắc CSV.

Số giờ hết hàng chính xác chỉ có khi biết đủ mọi cờ trong khung bán. Có ít nhất một cờ True nhưng thiếu cờ khác: vẫn biết ngày có hết hàng, còn `stockout_hours_lag_1` phải là NaN. Không coi giờ thiếu là không hết hàng; cờ thiếu ngoài khung bán không ảnh hưởng tổng trong khung.

**Adapter BE-06 task 2:** `app.services.csv_validation.validate_and_adapt` nhận
kết quả reader, gọi đúng validator của `fresyn_ml.data` trên chuỗi nguồn, rồi mới
chuyển đổi. Validator ML tự đặt ngữ cảnh Decimal cục bộ đủ chính xác để đối soát
24 giá trị có nhiều chữ số thập phân; không đổi precision toàn cục. Adapter dùng
ngữ cảnh riêng để làm tròn lượng lưu trữ. Lỗi từ validator giữ nguyên tổng
lỗi và tối đa 100 chi tiết. Sau khi nội dung đạt, adapter kiểm tra từng lượng có
vừa `numeric(20,6)` sau half-up; lỗi `quantity_out_of_range` do Backend sở hữu,
gồm `row`, `column`, `code`, đếm đủ và giữ tối đa 100 chi tiết. Đây là kiểm tra
khả năng lưu, không thêm quy tắc vào validator ML hoặc đổi ngưỡng tổng giờ gốc.

Đầu ra gồm DataFrame `daily`/`hourly` với ngày Python, `Decimal` đã làm tròn,
`bool`/`None` và SHA-256 của tệp gốc. Tên trống thành `None`; mã và đơn vị được
trim theo quy tắc CSV nhưng không đổi chữ hoa/thường hay số 0 đầu mã. Không có
nhóm giờ thì `hourly` rỗng; chỉ có cờ thì lượng giờ là `None`. Chưa tự tính tổng
giờ hết hàng khi chưa có ngữ cảnh nguồn/khung giờ bán. Adapter là bước chuyển đổi,
không ghi DB; service import và endpoint upload hiện đã gọi bước này.

### Đơn vị sản phẩm qua nhiều lần tải — quy tắc cho BE-04

Sau khi `validate_csv` chấp nhận nội dung tệp, Backend kiểm tra đơn vị theo từng mã trong cùng cửa hàng. Đây là kiểm tra nghiệp vụ dùng dữ liệu đã lưu, không bổ sung trách nhiệm truy vấn DB cho validator của ML.

- Với mã có trong bộ đang phục vụ, so sánh `quantity_unit` với `dataset_product.unit` của bộ đó. Nếu mã vắng trong bộ đang phục vụ, đối chiếu với các bản chụp từng được công bố thành công có chứa mã (`active_run_id` đã được thiết lập), tránh dùng lại chi phí sai khi mã xuất hiện trở lại. Bản chụp chưa từng được công bố không xác lập đơn vị để kế thừa chi phí.
- So sánh chuỗi đơn vị sau khi bỏ khoảng trắng hai đầu; phân biệt chữ hoa/thường, không tự đổi `kg` thành `g`, không coi các tên đơn vị khác nhau là tương đương. Nếu đơn vị mới khác đơn vị đã công bố cần đối chiếu, từ chối toàn bộ bản chụp bằng `409/product_unit_conflict`, kể cả khi chưa có chi phí. Không tạo dataset/lượt chạy cho yêu cầu bị từ chối, không sửa sản phẩm, chi phí hay kết quả đang phục vụ. Nếu chưa có đơn vị đã công bố cho mã, nhận đơn vị từ tệp hợp lệ.
- Nếu chỉ là lỗi xuất tệp, sửa tại nguồn rồi tải lại. Nếu thực sự đổi đơn vị hoặc dùng mã cho mặt hàng khác, đối soát thủ công và cấp mã nguồn mới cho danh tính mới trong MVP; thiết lập chi phí riêng, không tự chuyển chi phí cũ. Không đổi nhãn đơn vị mà giữ nguyên số lượng để vượt kiểm tra.
- Đổi tên không đủ để kết luận mã đã đổi ý nghĩa. Hệ thống chưa tự phát hiện được việc tái sử dụng mã nhưng giữ nguyên đơn vị; người phụ trách dữ liệu phải đối soát và dùng mã mới khi xác nhận là mặt hàng khác.

Giữ mô hình `product` và `cost_setting` hiện tại, chưa thêm phiên bản sản phẩm hay API ghi đè xung đột. Phản hồi lỗi nằm trong [Backend và API](Backend-va-API.md#42-gửi-tệp-csv). Kiểm tra nằm trong `app.services.csv_import` và được endpoint upload BE-07 sử dụng.

**Tên trên snapshot — chốt ngày 12/11/2026:** với cùng mã có tên khác nhau
theo ngày, lấy tên không trống ở ngày mới nhất; không phụ thuộc thứ tự dòng
CSV. Nếu mọi tên đều trống, lưu `NULL`. Quy tắc chỉ chọn tên hiển thị trên
`dataset_product`, không đổi danh tính `product` hay suy ra việc tái sử dụng mã.

## Bản chụp và kết quả đang dùng

Mỗi CSV chứa toàn bộ lịch sử. Chạy lại tạo mã lượt mới, giữ lịch sử lượt lỗi. Mỗi cửa hàng chỉ có một lượt đang xử lý tại một thời điểm. Sau khi ghi thành công toàn bộ kết quả, chuyển đồng thời bản chụp và lượt đang phục vụ trong một giao dịch. Khi xử lý thất bại, tiếp tục phục vụ cặp bản chụp/lượt thành công trước đó. Lưu phân vị theo lượt, mã sản phẩm, phương pháp, ngày gốc và ngày đích để đổi chi phí có thể tính lại mức hàng từ chính lượt đang hiển thị.

Backend sở hữu giao dịch và trạng thái run; ML trả kết quả cùng định danh đầu vào, không tự cập nhật dataset active hay lượt phục vụ. Backend chỉ công bố đầu ra hợp lệ của run vẫn `running`, ghi kết quả và chuyển trạng thái/con trỏ trong cùng giao dịch. Khi công bố lỗi, rollback kết quả mới rồi ghi `failed` bằng giao dịch riêng; không thay thế cặp đang phục vụ. Kết quả trả về muộn của run đã kết thúc không được công bố. Chi tiết khóa cửa hàng khi nhận upload/retry và ca nghiệm thu nằm ở [ERD mục 4.1](Thiet-ke-ERD-PostgreSQL.md#41-giao-thức-nhận-lượt-và-công-bố--đặc-tả-be-04).

## Nghiệm thu tích hợp

- Dữ liệu/ML và Backend đo lại hai bảng 73.000 dòng đủ 48 cột giờ (hợp lệ và sai hàng loạt), ghi thời gian đối chiếu giới hạn chờ của API, kiểm tra tổng lỗi và mức trần 100 chi tiết trước khi gọi đồng bộ.
- Backend và ML đối chiếu ERD với các cột rỗng, ví dụ làm tròn và ca tải tệp → xử lý → xem dự báo → đổi chi phí → tải bộ mới lỗi → xem kết quả thành công trước. Dùng kết quả rà soát để duyệt tập bảng cần cho demo và backtest trước khi viết migration.

### Kiểm chứng bổ sung sau BE-11

`validate_output` đối chiếu đúng tập khóa recovered với daily, yêu cầu lượng
quan sát/phục hồi đã biết hữu hạn, từ chối null trong bảng phân vị và mã ngoài
đầu vào trước groupby. Đây là thực thi hợp đồng hiện có, không thêm trường.
Chi tiết và ca tái hiện ở [rà soát tổng thể](Ra-soat-tong-the-sau-BE11.md).
