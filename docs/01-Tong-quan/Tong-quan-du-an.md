# Tổng quan dự án Fresyn AI

> **Tình trạng (12/11/2026):** Backend–ML đã chạy luồng CSV mẫu đến gợi ý nhập qua API. Kho có kết quả backtest và kiểm thử trên dữ liệu mẫu. Frontend, triển khai công khai và thí điểm cửa hàng thật chưa có. Các màn hình và mốc bên dưới mô tả thiết kế, xem [hiện trạng kỹ thuật](../03-Ky-thuat/README.md#bảng-tình-trạng-triển-khai).

## 1. Fresyn AI là gì

Fresyn AI là công cụ giúp chủ cửa hàng thực phẩm tươi trả lời một câu hỏi lặp lại mỗi ngày:

**"Ngày mai nên nhập bao nhiêu cho từng mặt hàng?"**

Hệ thống đọc lịch sử bán, ước lượng nhu cầu bị che khuất khi hết hàng và gợi ý mức hàng nên có cho ngày liền sau ngày cuối trong tệp. Chủ cửa hàng xem lý do, thử chi phí dư/thiếu và quyết định lượng đặt sau khi xét tồn còn dùng được, thời gian giao và quy cách đặt.

| | |
|---|---|
| Tên sản phẩm | Fresyn AI – Nền tảng hỗ trợ ra quyết định nhập hàng thông minh cho bán lẻ thực phẩm tươi |
| Nhóm | LEAF, Trường Đại học Công nghệ Kỹ thuật TP.HCM |
| Thành viên | Phạm Quốc Cường, Nguyễn Ngọc Phúc, Võ Chí Thành |
| Cuộc thi | AI in Economics 2026 |

## 2. Bài toán cần giải

Rau, trái cây và hàng tươi hỏng nhanh, nên nhập sai hướng nào cũng mất tiền:

- **Nhập dư:** phải giảm giá, bỏ hàng hoặc chịu chi phí tồn.
- **Nhập thiếu:** hết hàng sớm, mất cơ hội bán.

Khó hơn nữa, sổ bán hàng **không ghi lại đầy đủ nhu cầu**. Khi kệ trống, khách muốn mua nhưng không mua được, và không có giao dịch nào được ghi lại.

### Ví dụ: 30 túi rau

Một cửa hàng bán hết 30 túi rau lúc 16 giờ. Sổ ghi 30 túi, nhưng sau 16 giờ vẫn có thể có người muốn mua.

Giả sử vào những ngày tương tự mà còn hàng cả ngày, khoảng 75% lượng mua diễn ra trước 16 giờ. Khi đó nhu cầu thật của ngày hôm đó ước lượng là:

```
30 ÷ 0,75 ≈ 40 túi
```

- 30 túi là lượng bán **quan sát được**.
- 10 túi là phần nhu cầu **bị bỏ lỡ** (ước lượng).
- 40 túi là **nhu cầu ước lượng** của ngày đã qua.

*(Các con số trên là tình huống giả định để minh họa cách tính.)*

### Vì sao chuyện này quan trọng

Hiện tượng trên gọi là **nhu cầu bị che khuất** (*censored demand*): lượng bán chỉ cho biết mức thấp nhất của nhu cầu.

```
lượng bán = min(nhu cầu, lượng hàng có thể bán)
```

Nếu coi 30 túi là toàn bộ nhu cầu, cửa hàng sẽ tiếp tục nhập ít, hàng lại hết sớm, và dữ liệu kỳ sau tiếp tục đánh giá thấp sức mua. Đây là một vòng lặp tự củng cố mà Fresyn AI muốn phá.

## 3. Người dùng và phạm vi

**Người dùng đầu tiên:** chủ hoặc quản lý một cửa hàng thực phẩm tươi độc lập, có lịch sử bán hàng từ phần mềm bán hàng (POS) hoặc Excel.

**Phạm vi bản đầu tiên (MVP):**

| Trong phạm vi | Ngoài phạm vi (hướng mở rộng) |
|---|---|
| Một điểm bán, nhiều mặt hàng | Quản lý nhiều điểm bán cùng lúc |
| Gợi ý lượng nhập cho ngày mai | Kết nối trực tiếp với POS/ERP |
| Nhập dữ liệu bằng tệp CSV | Kết nối với nhà cung cấp |

## 4. Hệ thống hoạt động thế nào

Từ lịch sử bán đến lượng nhập, dữ liệu đi qua ba mô-đun:

```
Lịch sử bán theo giờ          A. Phục hồi          B. Dự báo            C. Chọn lượng nhập
+ trạng thái còn/hết hàng ──► nhu cầu ngày ──────► nhu cầu ngày ──────► theo chi phí ──────► Gợi ý nhập
                              đã qua               mai (nhiều mức)      dư/thiếu
```

| Mô-đun | Việc nó làm | Chi tiết |
|---|---|---|
| A. Phục hồi nhu cầu | Ước lượng phần nhu cầu bị bỏ lỡ trong những giờ hết hàng, như ví dụ túi rau. | [Mô-đun A](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md) |
| B. Dự báo nhu cầu | Dự báo nhu cầu ngày mai theo nhiều mức, từ thận trọng đến mạnh tay. | [Mô-đun B](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md) |
| C. Chọn lượng nhập | Chọn mức nhập theo chi phí dư và chi phí thiếu do chủ cửa hàng đặt. | [Mô-đun C](../03-Ky-thuat/Mo-dun-C-Quyet-dinh-nhap-hang.md) |

Cách các phần ghép với nhau nằm ở [Kiến trúc hệ thống](../03-Ky-thuat/Kien-truc-he-thong.md), công nghệ dự kiến nằm ở [Bộ công nghệ](../03-Ky-thuat/Bo-cong-nghe.md). Lập trình viên mới nên bắt đầu từ [mục lục kỹ thuật](../03-Ky-thuat/README.md).

## 5. Chủ cửa hàng sẽ dùng thế nào

Thiết kế MVP gồm nhập CSV, danh sách sản phẩm, phân tích hết hàng và gợi ý nhập. Màn hình so sánh kịch bản được hoãn. Xem [Giao diện người dùng](../03-Ky-thuat/Giao-dien-nguoi-dung.md).

## 6. Dữ liệu

Nhóm dự kiến phát triển và kiểm thử ban đầu trên **FreshRetailNet-50K**, bộ dữ liệu bán lẻ thực phẩm tươi tại Trung Quốc do Dingdong-Inc công bố. Bộ dữ liệu có lượng bán và trạng thái còn/hết hàng theo giờ, nhưng lượng bán đã được chuẩn hóa nên chưa quy được ra kg hay tiền. Xem [Bộ dữ liệu FreshRetailNet-50K](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md).

## 7. Làm sao biết hệ thống có ích

Nhóm dự kiến kiểm chứng bốn câu hỏi: có phục hồi đúng phần bị che khuất không, phục hồi có giúp dự báo tốt hơn không, dự báo có dẫn đến lượng nhập hợp lý hơn không, và kết quả có ổn định giữa các nhóm sản phẩm không. Xem [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md).

## 8. Lộ trình

| Giai đoạn | Thời gian | Chi tiết |
|---|---|---|
| MVP | 4 tuần sau vòng ý tưởng | [Kế hoạch MVP](../06-Lo-trinh/Ke-hoach-MVP.md) |
| Khảo sát cửa hàng ở TP.HCM | Dự kiến 1–3 tháng | [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md) |
| Thí điểm ở 1–3 điểm bán | Dự kiến 3–6 tháng | [Thí điểm](../06-Lo-trinh/Thi-diem.md) |

## 9. Đọc tiếp

- [Mô hình kinh doanh](Mo-hinh-kinh-doanh.md)
- [Quyết định kỹ thuật cho MVP](../03-Ky-thuat/Quyet-dinh-ky-thuat.md)
- [Thuật ngữ](Thuat-ngu.md)
- [Tài liệu tham khảo](../99-Ghi-chu/Tai-lieu-tham-khao.md)
- [Mục lục toàn bộ tài liệu](../README.md)
