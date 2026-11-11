# Giai đoạn mở rộng

Kế hoạch cho **Phase 10 đến 15**, sau khi có bản dự thi (Phase 9). Bản đồ chung ở [Lộ trình tổng thể](Lo-trinh-tong-the.md).

> **Trạng thái:** định hướng, chưa phải kế hoạch chi tiết. Hướng đi của giai đoạn V (Phase 12 đến 15) đã được người phụ trách tài liệu đồng ý ở mức định hướng. Chưa có ngày, ngân sách hay người phụ trách. Phần lớn nội dung phụ thuộc kết quả khảo sát và thí điểm, nên **mỗi phase có "điều kiện bắt đầu"**: không làm khi điều kiện đó chưa có.

## Hai nguyên tắc chung

1. **Để chỗ nối sớm, xây tính năng muộn.** MVP đã đặt sẵn các chỗ nối (xem [Lộ trình tổng thể, mục 5](Lo-trinh-tong-the.md#5-mỗi-phase-đặt-nền-cho-điều-gì)). Giai đoạn này cắm tính năng vào các chỗ đó, không sửa lõi.
2. **Dữ liệu thật quyết định thứ tự.** Phase 12 đến 15 đều chỉ có nghĩa khi đã biết cửa hàng thật làm việc thế nào. Nếu khảo sát cho thấy ưu tiên khác, đổi thứ tự.

## Sơ đồ phụ thuộc

```mermaid
flowchart TB
    subgraph MVP["Đã đặt sẵn trong MVP"]
        N1["Hợp đồng dữ liệu<br/>Phase 1"]
        N2["Khung đánh giá<br/>Phase 2"]
        N3["Mô-đun C dạng chuỗi bước<br/>Phase 3"]
        N5["Hàm điều phối<br/>Phase 5"]
        N6["Phiên bản mô hình<br/>Phase 6"]
        N7["Khóa cửa hàng, API có phiên bản<br/>Phase 7"]
    end

    P10["Phase 10<br/>Khảo sát cửa hàng"] --> P11["Phase 11<br/>Thí điểm"]

    P11 --> P12["Phase 12<br/>Quyết định nhiều kỳ"]
    P11 --> P13["Phase 13<br/>Nhiều cửa hàng và tài khoản"]
    P11 --> P14["Phase 14<br/>Tự động hóa"]
    P13 --> P15["Phase 15<br/>Thương mại hóa"]
    P14 --> P15

    N3 --> P12
    N2 --> P12
    N7 --> P13
    N6 --> P13
    N1 --> P14
    N5 --> P14
    N7 --> P15

    classDef base fill:#cfe8ff,stroke:#1565c0,color:#1a1a1a
    classDef later fill:#e0e0e0,stroke:#757575,color:#1a1a1a
    class N1,N2,N3,N5,N6,N7 base
    class P10,P11,P12,P13,P14,P15 later
```

---

## Phase 10. Khảo sát cửa hàng

**Chi tiết:** [Khảo sát cửa hàng](Khao-sat-cua-hang.md).

**Điều kiện bắt đầu:** có bản dự thi để cho cửa hàng xem (Phase 9).

**Mục đích:** biến các câu hỏi còn bỏ ngỏ thành yêu cầu cụ thể.

| Câu hỏi cần trả lời | Ảnh hưởng tới |
|---|---|
| Cửa hàng chốt đơn lúc nào, hàng về lúc nào | Ngày được dự báo (QĐ-10), có cần dự báo xa hơn một ngày không (Phase 12) |
| Tệp xuất từ POS hoặc Excel trông thế nào | Đặc tả CSV phiên bản 2, bộ ánh xạ mới (Phase 1) |
| Cửa hàng ghi nhận hết hàng ra sao, có ghi theo giờ không | Có chạy được mô-đun A không, hay cần cách suy ra hết hàng khác |
| Hàng tồn hôm trước còn bán được bao lâu | Bước tồn kho của mô-đun C (Phase 12) |
| Đặt hàng theo thùng, bó, kg | Bước quy cách của mô-đun C (Phase 12) |
| Chủ cửa hàng nghĩ về chi phí dư và thiếu thế nào | Cách gợi ý hoặc tính sẵn `c_d`, `c_t` |
| Hằng ngày họ có sẵn lòng xuất lại cả lịch sử không | Tải thay toàn bộ hay nối thêm (QĐ-07) |

**Xong khi:** có tệp xuất từ POS thật (đã được phép dùng), và mỗi câu hỏi trong bảng có câu trả lời ghi lại hoặc ghi rõ "chưa biết, vì sao".

## Phase 11. Thí điểm

**Chi tiết:** [Thí điểm](Thi-diem.md).

**Điều kiện bắt đầu:** Phase 10 xong; có ít nhất một cửa hàng đồng ý; có kiểm soát truy cập (xem [Bảo mật, mục 2](../03-Ky-thuat/Bao-mat.md#2-có-cần-đăng-nhập-trong-mvp-không)).

**Việc chính:**

- Triển khai có đĩa bền hoặc kho tệp ngoài, có sao lưu cơ sở dữ liệu, có cơ chế truy cập.
- Ghi lại **lượng nhập thực tế** và **lượng bán thực tế** cạnh gợi ý của hệ thống.
- So sánh kết quả vận hành trên 1 đến 3 điểm bán.

**Vì sao quan trọng:** dữ liệu "gợi ý so với thực nhập và thực bán" là thứ duy nhất cho phép nói về kết quả vận hành. Đến lúc đó mới có bằng chứng loại thứ ba (xem [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md)). Nó cũng là nguồn dữ liệu cải tiến mô hình mà bộ dữ liệu công khai không có.

**Xong khi:** có số đo vận hành đầu tiên ở cửa hàng thật, kèm giới hạn (số cửa hàng, số ngày, điều kiện).

---

## Phase 12. Quyết định nhiều kỳ

**Mảng:** ML. **Dựa trên:** chuỗi bước của mô-đun C (Phase 3), khung đánh giá (Phase 2).

**Điều kiện bắt đầu:** Phase 10 đã trả lời về tồn kho, giao hàng, quy cách.

**Mục tiêu:** từ "mức hàng nên có" tới "lượng phải đặt thật", đi qua đúng quy tắc của cửa hàng.

| Việc | Cách cắm vào lõi |
|---|---|
| Tồn kho chuyển ngày, hạn dùng | Thêm một bước sau tra phân vị: trừ hàng còn dùng được. Cần thêm một đầu vào (tồn dùng được). |
| Thời gian giao hàng | Mô-đun B dự báo cho ngày hàng về thay vì ngày mai, và cho xa hơn một ngày. |
| Quy cách đặt hàng | Thêm một bước làm tròn theo thùng hoặc bó. |
| Dự báo nhiều ngày | Mở rộng lưới dự báo của B theo số ngày đích. |

**Rủi ro:** mô hình một kỳ (newsvendor) chỉ đúng khi mỗi kỳ độc lập. Khi có tồn chuyển ngày, bài toán trở thành nhiều kỳ có trạng thái, và công thức α đơn giản không còn tối ưu. Cần xác định có chấp nhận xấp xỉ hay phải đổi phương pháp. **Chưa quyết định.**

**Xong khi:** khung đánh giá cho thấy lượng nhập mới tốt hơn lượng nhập một kỳ trên dữ liệu có tồn kho thật, hoặc ghi rõ nó không tốt hơn.

## Phase 13. Nhiều cửa hàng và tài khoản

**Mảng:** Backend, Frontend, ML. **Dựa trên:** khóa cửa hàng và API có phiên bản (Phase 7), phiên bản mô hình (Phase 6).

**Điều kiện bắt đầu:** thí điểm cho thấy có nhu cầu (chuỗi nhỏ, hoặc một chủ nhiều điểm bán).

**Việc chính:**

- Tài khoản, đăng nhập, phân quyền theo cửa hàng. Chọn cơ chế (danh sách dự kiến có JWT) thành một quyết định kỹ thuật mới, đánh giá lại theo thực tế lúc đó.
- Màn hình chọn điểm bán, bảng tổng hợp nhiều cửa hàng.
- Mô hình học chung giữa các cửa hàng cùng chuỗi, hoặc mô hình riêng cho từng cửa hàng.

**Rủi ro:** cách ly dữ liệu giữa các khách hàng khác nhau là yêu cầu bảo mật nghiêm túc. Chưa thiết kế gì trước; làm đúng khi có nhu cầu thật.

**Xong khi:** hai cửa hàng không cùng chủ dùng chung hệ thống mà không nhìn thấy dữ liệu của nhau, có bài kiểm thử chứng minh.

## Phase 14. Tự động hóa

**Mảng:** Hạ tầng, Backend, ML. **Dựa trên:** hợp đồng dữ liệu (Phase 1), hàm điều phối (Phase 5).

**Điều kiện bắt đầu:** có cửa hàng dùng hằng ngày và thấy việc xuất tệp thủ công là điểm nghẽn.

**Việc chính:**

| Việc | Ghi chú |
|---|---|
| Kết nối POS | Viết thêm bộ ánh xạ cho từng loại POS (Phase 1 đã chừa chỗ). Phụ thuộc đối tác POS. |
| Nhận dữ liệu hằng ngày thay vì cả lịch sử | Đổi QĐ-07 từ "thay toàn bộ" sang "nối thêm", xử lý ngày trùng và khoảng trống. |
| Huấn luyện lại theo lịch | Hàm điều phối chạy theo lịch, phiên bản mô hình đã lưu từ Phase 6. |
| Theo dõi mô hình xuống cấp | So dự báo với thực tế mỗi ngày, cảnh báo khi sai số vượt ngưỡng. Dùng chung hàm chỉ số của Phase 2. |
| Worker riêng và hàng đợi | Chuyển khỏi cách chạy nền trong cùng tiến trình khi lượt xử lý kéo dài hoặc có nhiều cửa hàng. Lúc này mới cần thêm Redis hoặc tương đương. |

**Xong khi:** hệ thống chạy một tuần liên tục cho một cửa hàng mà không cần ai tải tệp, và tự báo khi chất lượng giảm.

## Phase 15. Thương mại hóa

**Mảng:** cả nhóm. **Dựa trên:** API có phiên bản (Phase 7), kết quả thí điểm (Phase 11), nhiều cửa hàng và tự động hóa (Phase 13, 14).

**Điều kiện bắt đầu:** có bằng chứng giá trị ở cửa hàng thật (Phase 11) và biết mức sẵn sàng trả phí.

**Việc chính:**

- Thuê bao hằng tháng theo điểm bán, phí thiết lập ban đầu (theo mô hình kinh doanh giả thuyết trong [Mô hình kinh doanh](../01-Tong-quan/Mo-hinh-kinh-doanh.md)).
- API tính phí theo lượt dự báo cho bên thứ ba.
- Kết nối nhà cung cấp.
- Mở sang tiệm bánh và cửa hàng tiện lợi, mỗi ngành cần kiểm tra lại giả định hàng hỏng nhanh và chu kỳ nhập.

**Chưa biết:** giá bán, ngân sách, đối tác. Không ghi con số nào cho tới khi có dữ liệu.

**Xong khi:** có khách hàng trả tiền, hoặc ghi rõ kết luận vì sao chưa.
