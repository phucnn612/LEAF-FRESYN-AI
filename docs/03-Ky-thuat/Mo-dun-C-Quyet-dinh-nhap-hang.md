# Mô-đun C: Chọn lượng nhập theo chi phí

Chủ cửa hàng đặt hai con số cho mỗi mặt hàng:

- `c_d`: chi phí cho một đơn vị **dư**.
- `c_t`: chi phí cho một đơn vị **thiếu**.

Hệ thống chọn mức phân vị của nhu cầu (do [mô-đun B](Mo-dun-B-Du-bao-nhu-cau.md) dự báo) theo công thức của bài toán tồn kho một kỳ (*newsvendor*):

```
α = c_t / (c_t + c_d)
```

| Tình huống | Mức phân vị chọn | Ý nghĩa |
|---|---|---|
| Thiếu đắt gấp ba dư | 75% | Nhập nhiều hơn mức giữa, chấp nhận dư để ít hết hàng |
| Hai chi phí bằng nhau | 50% | Nhập đúng mức giữa |

> **Lưu ý tránh nhầm:** 75% ở đây là mức phân vị để quyết định nhập. Con số 75% trong ví dụ túi rau là tỷ trọng lượng mua trước 16 giờ. Hai con số không liên quan đến nhau.
