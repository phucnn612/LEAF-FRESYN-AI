# Diễn giải ML-11 cho báo cáo

Diễn giải ngày 12/11/2026 từ [bảng ML-11](ml-11-164-chuoi.md) và
[JSON gốc](../../../FRESYN-ml/reports/tables/ml-11-164-chuoi.json).
Nguồn: Dingdong-Inc, FreshRetailNet-50K, CC BY 4.0.
Số liệu đã được chạy lại trên commit sạch ngày 13/11/2026 và không đổi, xem mục cuối.

## Kết luận dùng trong báo cáo

Trên 164 chuỗi của cửa hàng 18, mô hình LightGBM học từ nhu cầu phục hồi chưa
chứng minh ưu thế toàn diện trước các phương pháp cơ sở. Ở ngày còn hàng,
sai số và pinball loss cao hơn trung bình 7 ngày; ở ngày hết hàng, chi phí mô
phỏng thấp hơn khi đánh giá theo nhu cầu do mô-đun A ước lượng. Nhóm kết quả thứ
hai không phải nhu cầu thật được quan sát độc lập và chưa chứng minh tiết kiệm
chi phí hoặc giảm lãng phí tại cửa hàng.

## Phạm vi và mẫu số

- Snapshot dữ liệu `08c1fab7f9257bc73679d415d65d644165d351d4`, đánh giá
  26/06–02/07/2024, 164 SKU × 7 ngày = **1.148 cặp sản phẩm–ngày**.
- B cung cấp đủ phân vị 1.148/1.148; giao chung giữa năm phương pháp là
  **1.140/1.148 (99,30%)**. Đây là độ phủ kết quả, không phải độ chính xác 99,30%.
- Trên giao chung: **648 ngày còn hàng**, **447 ngày hết hàng có phục hồi**,
  **45 ngày không tính chi phí**. Không trộn ba nhóm thành một chỉ số chất lượng.
- Một cửa hàng và một tuần đánh giá không đại diện 50.000 chuỗi hoặc POS Việt Nam.
  Dữ liệu normalized, chi phí là trọng số kịch bản, không phải VND.

## Ngày còn hàng: so được với lượng bán thật

| Phương pháp | MAE | WAPE | Bias | Pinball |
|---|---:|---:|---:|---:|
| B: LightGBM + phục hồi | 0,4101 | 30,76% | +4,90% | 0,1521 |
| LightGBM học lượng bán | 0,3808 | 28,56% | −7,41% | 0,1425 |
| Trung bình 7 ngày | 0,3942 | 29,57% | −0,92% | 0,1450 |

MAE/WAPE/pinball càng thấp càng tốt. Bias dương biểu thị dự báo cao hơn tổng
quan sát, không phải mức tăng nhu cầu. WAPE của B cao hơn trung bình 7 ngày
**1,19 điểm phần trăm**; không gọi đây là tăng 1,19% tương đối.

Bootstrap theo cụm sản phẩm, khoảng 95% của thay đổi tương đối B so với trung
bình 7 ngày:

| Chỉ số | Thay đổi | Khoảng 95% | Diễn giải |
|---|---:|---:|---|
| Tổng sai số tuyệt đối | +4,04% | −1,17% đến +9,17% | Khoảng cắt 0: chưa phân biệt được |
| Pinball | +4,88% | +0,68% đến +9,35% | B kém hơn trong phép so này |
| Chi phí α=0,7 | +6,11% | +1,23% đến +11,40% | Chi phí mô phỏng cao hơn |
| Chi phí α=0,9 | +9,93% | +0,46% đến +20,70% | Chi phí mô phỏng cao hơn |

Đây là các khoảng riêng lẻ, chưa hiệu chỉnh cho nhiều phép so sánh. Không xem
mỗi nhãn higher/lower là kết luận tổng quát cho mọi cửa hàng.

Calibration: ở phân vị 0,5 của B, **64,51%** lượng bán thực tế nằm dưới dự báo,
thay vì mức đích 50%. Ở mức 0,9 là **95,99%** thay vì 90%. Trên nhóm ngày còn
hàng này, các mức có xu hướng cao; không diễn giải “95,99%” thành độ chính xác.

## Ngày hết hàng: chỉ là đánh giá theo ước lượng A

So với trung bình 7 ngày, chi phí mô phỏng của B thấp hơn **11,55%** tại α=0,5,
**22,09%** tại α=0,7 và **36,34%** tại α=0,9; khoảng bootstrap tương ứng đều
nằm dưới 0. Tại α=0,3, thay đổi −5,10% nhưng khoảng cắt 0 nên chưa phân biệt được.

Cả nhãn huấn luyện B và nhu cầu dùng đánh giá nhóm này đều phụ thuộc A, nên
lợi thế có thể phản ánh việc B bám sát ước lượng A. Cần phép đo độc lập/giả lập
che nhu cầu có đáp án và thí điểm thật trước khi kết luận phục hồi giúp kinh doanh.
Không cộng chi phí hai nhóm rồi gọi là tổng tiền tiết kiệm thực tế.

## Nhóm nào cần xem lại

Pinball so với trung bình 7 ngày tăng khoảng 20,74% ở category_16, 14,09% ở
category_20 và 16,64% ở nhóm hết hàng medium; các khoảng riêng lẻ đều trên 0.
Các nhóm còn lại chưa phân biệt được trong phép so tương ứng. Nhóm ngành là
mã của dataset, không tự dịch thành tên mặt hàng khi chưa có ánh xạ.
Không chọn lại cấu hình dựa trên chính tuần đánh giá cuối để làm đẹp bảng.

## Câu có thể dùng trong thuyết minh

> Thử nghiệm trên 164 chuỗi của một cửa hàng cho thấy mô hình phục hồi–dự báo
> cung cấp kết quả cho toàn bộ 1.148 cặp sản phẩm–ngày. Trên 648 ngày còn hàng
> thuộc giao so sánh, mô hình chưa vượt phương pháp trung bình 7 ngày; WAPE là
> 30,76% so với 29,57%. Chi phí mô phỏng thấp hơn ở một số kịch bản trên ngày
> hết hàng, nhưng nhu cầu nhóm này là ước lượng, chưa phải bằng chứng hiệu quả
> vận hành hoặc số tiền tiết kiệm tại cửa hàng thật.

## Tính tái lập và điều kiện dùng số liệu

Lần chạy đầu ghi commit `4ec0b0b` **kèm thay đổi chưa commit**, nên chưa đủ để
dựng lại chính xác. **Ngày 13/11/2026 đã chạy lại** `python scripts/run_comparison.py --series 164`
trên commit sạch `08fe0ca` (`uncommitted_changes: false`). Mọi số trong bảng
giống lần đầu; JSON chỉ khác ở chữ số thập phân thứ 15 của vài chi phí (sai số
dấu phẩy động). Bảng và JSON hiện tại là bản chạy lại; bản gốc còn trong lịch sử
git. Các số trong tài liệu này vì vậy dùng được cho bản dự thi. Kiểm thử phần
mềm đạt không thay thế thực nghiệm này.

Từ cùng ngày, pipeline của ứng dụng tự chọn giữa LightGBM và trung bình 7 ngày
theo pinball trên các ngày backtest còn hàng. Trên 164 chuỗi này, bước chọn dùng
trung bình 7 ngày (640 cặp, pinball 0,132 so với 0,144). Đây là bước chọn trong
ứng dụng trên dữ liệu huấn luyện, không phải một phép đánh giá mới thay ML-11.
