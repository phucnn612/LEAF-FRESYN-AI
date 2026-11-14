# AGENTS.md

Hướng dẫn giảm các lỗi lập trình thường gặp của mô hình ngôn ngữ. Kết hợp với hướng dẫn riêng của dự án khi cần.

**Đánh đổi:** Ưu tiên thận trọng hơn tốc độ. Với việc đơn giản, hãy tự cân nhắc.

## 1. Suy nghĩ trước khi viết mã

**Nêu rõ giả định, điều chưa hiểu và các đánh đổi.**

Trước khi triển khai:

- Nói rõ các giả định. Nếu chưa chắc, hãy hỏi.
- Nếu có nhiều cách hiểu, hãy trình bày các cách đó trước khi chọn.
- Nếu có cách đơn giản hơn, hãy nói rõ. Phản biện khi có lý do.
- Nếu có điểm chưa rõ, hãy dừng, nêu cụ thể điểm đó và hỏi.

## 2. Ưu tiên sự đơn giản

**Viết lượng mã tối thiểu đủ giải quyết vấn đề. Tránh làm trước theo phỏng đoán.**

- Chỉ làm các tính năng được yêu cầu.
- Tránh tạo lớp trừu tượng cho mã chỉ dùng một lần.
- Chỉ thêm tính linh hoạt hoặc tùy chọn cấu hình khi được yêu cầu.
- Bỏ qua xử lý lỗi cho các tình huống không thể xảy ra.
- Nếu đã viết 200 dòng mà 50 dòng là đủ, hãy viết lại.

Tự hỏi liệu một kỹ sư giàu kinh nghiệm có thấy cách làm quá phức tạp không. Nếu có, hãy đơn giản hóa.

## 3. Giới hạn phạm vi thay đổi

**Chỉ sửa phần cần thiết và dọn những gì thay đổi của bạn khiến dư thừa.**

Khi sửa mã hiện có:

- Tránh chỉnh mã, chú thích hoặc định dạng ở phần lân cận.
- Giữ nguyên những phần đang hoạt động và nằm ngoài yêu cầu.
- Theo phong cách hiện có, kể cả khi bạn thường viết khác.
- Nếu thấy mã không dùng đến nằm ngoài phạm vi, hãy báo lại và giữ nguyên.

Khi thay đổi của bạn làm một phần không còn được dùng:

- Xóa các import, biến hoặc hàm trở nên dư thừa do thay đổi của bạn.
- Giữ mã dư thừa đã có từ trước, trừ khi được yêu cầu xóa.

Mỗi dòng thay đổi phải liên quan trực tiếp đến yêu cầu của người dùng.

## 4. Làm việc theo mục tiêu kiểm chứng được

**Đặt tiêu chí hoàn thành và kiểm tra đến khi đạt.**

- “Thêm kiểm tra dữ liệu” → “Viết kiểm thử cho đầu vào sai và sửa đến khi đạt”.
- “Sửa lỗi” → “Viết kiểm thử tái hiện lỗi và sửa đến khi đạt”.
- “Tái cấu trúc X” → “Đảm bảo kiểm thử đạt trước và sau khi sửa”.

Với việc có nhiều bước, nêu kế hoạch ngắn:

```
1. [Bước] → kiểm chứng bằng [phép kiểm tra]
2. [Bước] → kiểm chứng bằng [phép kiểm tra]
3. [Bước] → kiểm chứng bằng [phép kiểm tra]
```

Tiêu chí cụ thể giúp bạn tự kiểm tra và tiếp tục. Tiêu chí mơ hồ như “làm cho chạy được” khiến bạn phải hỏi lại nhiều lần.

Hướng dẫn này có hiệu quả khi diff ít thay đổi thừa, ít phải viết lại do làm quá phức tạp và các câu hỏi được đặt trước khi triển khai.

## Quy tắc Git

Nguồn quy tắc duy nhất: [Quy ước đóng góp](docs/05-Huong-dan/Quy-uoc-dong-gop.md). Mục 10 ở đó dành riêng cho AI agent. Tóm tắt:

- Trước khi sửa: `git status -sb`, `git fetch --prune origin`. Nhánh nền là `origin/main`. Nhánh đã gộp (upstream `gone`) thì tạo nhánh mới, không làm tiếp.
- Không đụng tới thay đổi không rõ của ai. Cần tách việc thì dùng `git worktree`.
- Nhánh `<loại>/<mô-tả>`, commit `<loại>(<phạm vi>): <mô tả>`. Stage theo tệp, không `git add -A`.
- Chỉ commit, push, mở PR, gộp khi người dùng yêu cầu đúng bước đó. Không push lên `main`, không `--force`, không xóa nhánh remote hay tag, không đổi cài đặt GitHub, không dùng `gh pr merge --admin`.
- Báo cáo nhánh, commit, kiểm tra ở máy, trạng thái push, PR và CI trên GitHub, tách riêng phần ở máy với phần CI.

## Tra cứu tài liệu theo nhiệm vụ

Khi nhận việc trong dự án, tự xác định phần nào của tài liệu có thể ảnh hưởng đến kết quả. Với việc liên quan đến thiết kế, nghiệp vụ, dữ liệu hoặc lộ trình, đọc các mục liên quan trước khi sửa. Nếu yêu cầu đã nêu đúng tệp hoặc mục, bắt đầu từ đó. Với việc đơn giản như sửa chính tả, chỉ mở tệp cần sửa và phần ngữ cảnh xung quanh.

1. **Định vị.** Dùng `docs/README.md` làm mục lục. Tìm trong `docs/` bằng tên phase, thuật ngữ nghiệp vụ, mã quyết định, tên endpoint, hàm hoặc trường dữ liệu. Dùng `rg -n` để tìm tiêu đề và đoạn khớp. Nếu có đồ thị Graphify, dùng nó để tìm tài liệu và mối liên hệ, rồi mở nguồn gốc để xác nhận.
2. **Đọc đúng mục.** Đọc đoạn khớp cùng tiêu đề, trạng thái và các mục cần để hiểu điều kiện áp dụng. Theo liên kết khi tài liệu đích giải thích hợp đồng, quyết định, phụ thuộc hoặc tiêu chí nghiệm thu của việc đang làm. Chỉ mở rộng tìm kiếm nếu còn câu hỏi có thể thay đổi cách làm.
3. **Đối chiếu trước khi sửa.** Với thay đổi kỹ thuật, đọc các mục liên quan trong `docs/03-Ky-thuat/` và áp dụng quyết định đã chốt cho đúng phạm vi. Dùng mã và kiểm thử để xác nhận hiện trạng. Một thiết kế đã duyệt vẫn có thể chưa được triển khai. Giữ đúng trạng thái của các phương án đề xuất hoặc hoãn. Nếu yêu cầu, đặc tả và mã mâu thuẫn, chỉ rõ điểm lệch và phần bị ảnh hưởng. Hỏi khi việc chọn cách hiểu sẽ đổi hợp đồng, phạm vi hoặc tiêu chí nghiệm thu.
4. **Dừng khi đủ căn cứ.** Bắt đầu làm khi đã biết mục tiêu, ràng buộc, phụ thuộc và cách kiểm chứng liên quan. Mở lại tài liệu nếu phát hiện phụ thuộc mới. Khi báo cáo, dẫn mục đã dùng nếu mục đó giải thích một quyết định quan trọng hoặc điểm còn vướng.

### Khi người dùng giao một phase

- **Phase 0–9 của dự án:** đọc đúng mục trong [Kế hoạch MVP](docs/06-Lo-trinh/Ke-hoach-MVP.md) và dòng trạng thái tương ứng trong [Lộ trình tổng thể](docs/06-Lo-trinh/Lo-trinh-tong-the.md).
- **Phase 10–15 của dự án:** đọc đúng mục trong [Giai đoạn mở rộng](docs/06-Lo-trinh/Giai-doan-mo-rong.md), dòng trạng thái trong Lộ trình tổng thể và tài liệu riêng của phase nếu có.
- **BE-01 đến BE-11:** đọc dòng phase và phần chi tiết liên quan trong [Lộ trình backend](docs/06-Lo-trinh/Lo-trinh-backend.md). Nếu cách gọi phase còn mơ hồ và các cách hiểu dẫn đến công việc khác nhau, xác nhận lộ trình trước khi sửa.
- **ML-01 đến ML-12:** đọc dòng bước ở mục 3 và phần chi tiết ở mục 5 của [Lộ trình ML](docs/06-Lo-trinh/Lo-trinh-ML.md), rồi mục tương ứng trong Kế hoạch MVP mà bước đó hoàn thành.
- Từ mục phase, lần theo các đặc tả liên quan để xác định đầu vào, phạm vi, điều kiện phụ thuộc và tiêu chí hoàn thành. Đối chiếu những phần đã có trong repo để tránh làm lại. Chỉ cập nhật trạng thái ở lộ trình tương ứng khi có bằng chứng kiểm chứng và đã đáp ứng điều kiện đóng phase.

Ví dụ: với **BE-04**, đọc mục BE-04, sau đó tra các phần liên quan trong ERD PostgreSQL, Data Contract Backend–ML và Quyết định kỹ thuật. Với lỗi **CSV bị từ chối**, tìm mã lỗi trong đặc tả CSV, hợp đồng API và mã validator. Chỉ đọc lộ trình nếu lỗi ảnh hưởng đến phạm vi hoặc tiêu chí hoàn thành của một phase.

## Graphify

Khi bắt đầu phiên, kiểm tra `graphify-out/graph.json`. Nếu có, dùng
`graphify query` để định hướng khi tìm hiểu kiến trúc, luồng dữ liệu,
hoặc quan hệ giữa các tệp. Đối chiếu với mã và tài liệu trước khi sửa.

Nếu chưa có đồ thị, tiếp tục làm việc trực tiếp với repo. Chạy
`/graphify` để tạo đồ thị cục bộ khi cần, hoặc `/graphify --update`
để cập nhật sau khi mã hoặc tài liệu thay đổi đáng kể.
