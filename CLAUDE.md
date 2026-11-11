@AGENTS.md

## 5. Giao việc cho Codex

Máy này đã cài Codex CLI (`codex`, đăng nhập qua ChatGPT). Codex tự đọc `AGENTS.md`
và `.codex/config.toml`, nên bạn có thể bỏ phần lặp lại quy tắc dự án trong bản giao việc.

**Bạn điều phối công việc.** Tự lập kế hoạch, giao việc và kiểm chứng kết quả trước khi báo người dùng.
Dùng kết quả từ Codex làm đầu vào để tự đánh giá và viết câu trả lời cuối.

### Việc nên giao

- **Rà soát độc lập** để lấy ý kiến từ một mô hình khác về diff, nhất là phần backend, kiểm tra CSV và quy tắc tránh dùng dữ liệu tương lai trong pipeline ML.
- **Triển khai có đặc tả rõ ràng** trên các tệp bạn không sửa, ví dụ thêm endpoint hoặc viết kiểm thử từ đặc tả.
- **Thay đổi theo quy tắc trên nhiều tệp**, như tái cấu trúc hoặc sửa hàng loạt lỗi ruff/mypy.
- **Gỡ lỗi khó** sau khi bạn đã thử hai cách mà vẫn chưa giải quyết được.

Tự làm các việc sau:

- Lập kế hoạch, chia việc và quyết định kiến trúc.
- Thiết kế UI/UX và viết nội dung tiếng Việt cho người dùng.
- Các việc cần hỏi người dùng hoặc phụ thuộc nhiều vào ngữ cảnh của cuộc trò chuyện này.
- Việc nhỏ chỉ cần vài lệnh, khi tự làm nhanh hơn viết bản giao việc.
- Kiểm chứng cuối cùng bằng cách đọc diff, chạy kiểm thử và báo cáo.

### Cách gọi Codex

Truyền lời nhắc qua stdin, ghi phản hồi cuối của Codex vào tệp trong thư mục tạm của phiên
(`$SCRATCH` là đường dẫn đó) và chạy nền (`run_in_background`) vì mỗi lượt có thể mất vài phút.

```bash
# Rà soát thay đổi chưa commit ở chế độ chỉ đọc
codex exec review --uncommitted -o "$SCRATCH/codex-review.md"

# Hỏi hoặc phân tích ở chế độ chỉ đọc
cat "$SCRATCH/brief.md" | codex exec -s read-only --ephemeral --color never -o "$SCRATCH/codex-out.md" -

# Triển khai sau khi người dùng đồng ý giao quyền ghi tệp
cat "$SCRATCH/brief.md" | codex exec -s workspace-write --color never -o "$SCRATCH/codex-out.md" -

# Tiếp tục phiên trước. Lượt đầu cần chạy không có --ephemeral
codex exec resume --last -o "$SCRATCH/codex-out.md" "Câu hỏi tiếp theo..."
```

Ghi mỗi bản giao việc vào một tệp có đủ thông tin để đọc độc lập:

- Mục tiêu.
- Tệp và thư mục Codex được phép sửa, cùng những tệp cần giữ nguyên.
- Tiêu chí hoàn thành và lệnh kiểm thử cụ thể. Với backend, xem `FRESYN-backend/README.md`.
- Quy tắc rõ ràng về việc không commit hoặc push, trả lời bằng tiếng Việt, liệt kê tệp đã đổi và lệnh đã chạy.

### Quy tắc an toàn

- Mặc định dùng `-s read-only`. Chỉ dùng `workspace-write` khi người dùng đã duyệt việc ghi tệp.
  Không dùng `danger-full-access` hay cờ `--dangerously-bypass-*`.
- Tránh để Codex và bạn sửa cùng một tệp. Với thay đổi lớn hoặc song song, dùng `--worktree`.
- Không đưa thông tin bí mật, giá trị trong `.env` hay dữ liệu bán hàng thật vào bản giao việc.
  `FRESYN-backend/.env` chứa `DATABASE_URL`, nên khi giao chạy kiểm thử, yêu cầu Codex tránh cơ sở dữ liệu chứa dữ liệu cửa hàng thật.
- Tự kiểm chứng kết quả của Codex. Đọc `git diff`, chạy lại kiểm thử và xem xét từng phát hiện trước khi báo cáo hoặc sửa. Nói rõ phần việc Codex đã thực hiện.

## Graphify

Khi bắt đầu phiên, kiểm tra `graphify-out/graph.json`. Nếu có, dùng
`graphify query` để định hướng khi tìm hiểu kiến trúc, luồng dữ liệu,
hoặc quan hệ giữa các tệp. Đối chiếu với mã và tài liệu trước khi sửa.

Nếu chưa có đồ thị, tiếp tục làm việc trực tiếp với repo. Chạy
`/graphify` để tạo đồ thị cục bộ khi cần, hoặc `/graphify --update`
để cập nhật sau khi mã hoặc tài liệu thay đổi đáng kể.
