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

## Cần bổ sung

- **Phép đo trên 50 chuỗi.** Báo theo từng giờ và tách train/eval. Ghi số dòng có cờ đã biết, tỷ lệ cờ `1`, tổng lượng bán và lượng bán ở giờ mang cờ `1`. Đối chiếu trong và ngoài khung `[6,22)`. Phép đo ban đầu trên hai chuỗi gợi ý lượng bán thấp ngoài khung, còn ý nghĩa đóng cửa cần kiểm chứng. [Rà soát hợp đồng dữ liệu](Ra-soat-hop-dong-du-lieu.md).
- **Mẫu nhiều cửa hàng.** Lặp phép đo trên khoảng 10 cửa hàng của cùng snapshot. Ghi tiêu chí chọn, số dòng từng cửa hàng và tỷ lệ khớp `stock_hour6_22_cnt` theo cửa hàng. Mô-đun A dùng giờ 06 đến hết 21 cho mẫu cửa hàng 18 đã kiểm tra. Xác minh riêng quy ước POS trong [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).
