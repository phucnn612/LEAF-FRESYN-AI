# Kiểm tra chất lượng dữ liệu — FreshRetailNet-50K

Khảo sát ngày 11/11/2026 trên snapshot chính thức `08c1fab7f9257bc73679d415d65d644165d351d4` của [Dingdong-Inc](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K). Script [`explore_freshretailnet.py`](../../FRESYN-ml/scripts/explore_freshretailnet.py) tải `train.parquet` và `eval.parquet`, đối chiếu SHA-256 do trang file công bố, chọn cửa hàng có nhiều sản phẩm nhất rồi xếp mã sản phẩm theo SHA-256 của `fresyn-v1:<store_id>:<product_id>`, lấy 50 mã đầu. Train/eval giữ nguyên, không chọn theo nhãn tương lai. Mẫu là **một cửa hàng (ID 18)**, không đại diện cho mọi cửa hàng, SKU hay POS Việt Nam.

| Kiểm tra | Train | Eval |
|---|---:|---:|
| Dòng / chuỗi | 4.500 / 50 | 350 / 50 |
| Ngày | 28/03–25/06/2024 (90 ngày) | 26/06–02/07/2024 (7 ngày) |
| Thiếu bất kỳ trường nào / ngày sai | 0 / 0 | 0 / 0 |
| Trùng `(store_id, product_id, dt)` | 0 | 0 |
| Chuỗi có ngày đứt trong khoảng min–max | 0 | 0 |
| `hours_sale` và `hours_stock_status` dài đúng 24 | 4.500 | 350 |
| `sum(hours_stock_status[6:22]) = stock_hour6_22_cnt` | 4.500 | 350 |
| Nếu diễn giải `0` là hết hàng, số dòng khớp | 151 | 7 |
| Nếu cộng cả giờ 22, số dòng khớp | 2.436 | 218 |
| Lượng bán ngày/giờ âm; `discount` ngoài 0–1 | 0 | 0 |
| Sai lệch tuyệt đối lớn nhất tổng bán giờ − bán ngày | 1,78e-15 | 1,78e-15 |
| `sale_amount` min / p50 / p95 / max | 0 / 0,8 / 3,2 / 9,7 | 0 / 0,91 / 4,7 / 13,5 |

Kết quả 4.850/4.850 củng cố cách hiểu **`1` = hết hàng, khung giờ 06–21** cho snapshot và mẫu này. Không chứng minh dữ liệu POS khác dùng cùng quy ước. `sale_amount` đã chuẩn hóa nên mức cao/thấp không thể diễn giải thành kg hay doanh thu; giá trị lớn được giữ để phân tích, không tự xóa là outlier. Chưa đánh giá toàn bộ 50.000 chuỗi, mức độ sai lệch theo thành phố, SKU, hoặc chất lượng nhãn gốc.

Tái lập: từ thư mục gốc chạy `FRESYN-ml/.venv/bin/python FRESYN-ml/scripts/explore_freshretailnet.py --series 50`. Tệp nguồn, tập con và `audit.json` nằm dưới `FRESYN-ml/data/` và bị Git bỏ qua. Tệp CSV nhỏ trong `tests/fixtures` gồm hai chuỗi train, 180 dòng; ghi công nguồn và CC BY 4.0 trong [`FRESYN-ml/README.md`](../../FRESYN-ml/README.md). Hash nguồn được ghim trong script; nếu nguồn thay đổi, script dừng khi hash không khớp. Bản audit không phải số đo hiệu quả mô hình.

## Cờ hết hàng và lượng bán theo giờ

Đo ngày 12/11/2026 bằng [`hourly_stockout_profile.py`](../../FRESYN-ml/scripts/hourly_stockout_profile.py) trên cùng snapshot. Kết quả đầy đủ theo giờ và theo cửa hàng nằm trong `FRESYN-ml/data/processed/hourly_profile.json` (Git bỏ qua, chạy lại script để có). Hai mẫu:

- **Mẫu 50 chuỗi:** cửa hàng 18, 50 chuỗi như bảng trên.
- **Mẫu 10 cửa hàng:** xếp mọi cửa hàng theo SHA-256 của `fresyn-v1-stores:<store_id>`, lấy 10 cửa hàng đầu (9, 50, 78, 163, 218, 223, 270, 621, 767, 779). Trong mỗi cửa hàng lấy 5 sản phẩm theo quy tắc băm của mẫu 50 chuỗi. Mỗi cửa hàng có 450 dòng train, tổng 4.500 dòng train và 350 dòng eval.

Mọi dòng của cả hai mẫu đều có đủ 24 cờ, và cờ chỉ nhận giá trị `0` hoặc `1`.

| Chỉ số | 50 chuỗi, train | 50 chuỗi, eval | 10 cửa hàng, train | 10 cửa hàng, eval |
|---|---:|---:|---:|---:|
| `sum(cờ[6:22]) = stock_hour6_22_cnt` | 4.500/4.500 | 350/350 | 4.500/4.500 | 350/350 |
| Tỷ lệ ô giờ có cờ `1`, trong khung 06–21 | 22,0% | 16,9% | 22,6% | 16,8% |
| Tỷ lệ ô giờ có cờ `1`, ngoài khung | 38,0% | 35,6% | 36,1% | 31,7% |
| Phần lượng bán nằm ngoài khung | 7,5% | 6,9% | 4,5% | 5,4% |
| Phần lượng bán rơi vào giờ có cờ `1`, trong khung | 2,8% | 3,1% | 2,2% | 1,2% |
| Phần lượng bán rơi vào giờ có cờ `1`, ngoài khung | 20,4% | 15,3% | 20,8% | 19,7% |

Theo từng cửa hàng của mẫu 10 cửa hàng (train), tỷ lệ khớp `stock_hour6_22_cnt` là 100% ở cả 10 cửa hàng. Tỷ lệ cờ `1` ngoài khung từ 25% đến 48%, phần lượng bán ngoài khung từ 2,5% đến 6,2%.

**Theo giờ (train, mẫu 50 chuỗi).** Tỷ lệ cờ `1` tăng đều trong ngày: 3,5% lúc 06 giờ, 18% lúc 12 giờ, 44% lúc 21 giờ. Tỷ lệ này giữ khoảng 46–47% từ 22 giờ đến 02 giờ, rồi giảm còn 22% lúc 04 giờ và 9% lúc 05 giờ. Mẫu 10 cửa hàng có cùng dạng: 8,5% lúc 06 giờ, 45% lúc 21 giờ, 18% lúc 05 giờ. Lượng bán giờ 05 không nhỏ (115 trên tổng 4.968 ở mẫu 50 chuỗi), và giờ 00 đến 04 vẫn có bán.

**Cách hiểu.** Đây là suy luận từ số đo, chưa được nguồn dữ liệu xác nhận.

- Quy ước **`1` = hết hàng, khung 06–21** của `stock_hour6_22_cnt` đúng trên 11 cửa hàng đã đo (cửa hàng 18 và 10 cửa hàng chọn theo băm).
- Phép đo hai chuỗi ngày 11/11/2026 gợi ý cờ ngoài khung là "đóng cửa". **Số đo mới không ủng hộ cách hiểu này.** Ngoài khung vẫn có 4,5–7,5% lượng bán, và khoảng 20% lượng bán ngoài khung rơi đúng vào giờ mang cờ `1`. Dạng tăng dần đến đêm rồi giảm lúc 04–05 giờ khớp với cách hiểu "hết hàng kéo dài qua đêm cho tới lần nhập sáng sớm" hơn là "đóng cửa". Cũng có thể tín hiệu ngoài khung được ghi theo cách khác; bộ dữ liệu không mô tả.
- Trong khung, cờ `1` vẫn đi kèm 1–3% lượng bán, phù hợp với việc hết hàng giữa giờ.

**Hệ quả cho MVP.** Mô-đun A vẫn chỉ dùng cờ 06–21, vì đó là khung duy nhất được `stock_hour6_22_cnt` đối chiếu, và 92–96% lượng bán nằm trong khung. Lý do đổi từ "ngoài khung là đóng cửa" sang "ngoài khung chưa có căn cứ đối chiếu". Hệ quả là A không phục hồi nhu cầu ngoài khung, nên nhu cầu phục hồi có thể thấp hơn thực tế ở phần 4–8% lượng bán đó. Với POS thật, giờ bán và quy ước ghi cờ vẫn cần xác minh trong [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).

**Giới hạn.** Hai mẫu cộng lại có 11 cửa hàng và 100 chuỗi trong khoảng 50.000 chuỗi. Mẫu 10 cửa hàng chỉ có 5 sản phẩm mỗi cửa hàng. Chưa tách theo thành phố hay nhóm sản phẩm.

Tái lập: trong `FRESYN-ml`, chạy `python scripts/explore_freshretailnet.py --series 50` để tải nguồn, rồi chạy `python scripts/hourly_stockout_profile.py`.

## Đối chiếu lại để đóng BE-03

Ngày 12/11/2026 chạy lại script theo giờ trên đúng hai tệp nguồn đã ghim hash.
Các số khớp bảng trên, train/eval tách riêng; cả hai mẫu khớp 4.850/4.850 dòng,
tổng 9.700 dòng của 100 chuỗi/11 cửa hàng. Artifact tổng hợp có 24 giờ và từng
cửa hàng, kèm revision/hash/lệnh ở [BE03-hourly-verification.json](BE03-hourly-verification.json).
Không đưa dữ liệu hàng gốc vào Git, không chứng minh quy ước ngoài khung/POS thật.
