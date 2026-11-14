# Quy ước đóng góp

Tài liệu này là **nguồn quy tắc Git duy nhất** của dự án: cách chuẩn bị nhánh, commit, push, mở yêu cầu gộp (PR), rà soát và gộp, để ba người và các AI agent cùng làm trên một kho mà không giẫm lên nhau. `AGENTS.md` và các tài liệu khác chỉ liên kết tới đây.

> **Trạng thái:** viết ngày 11/11/2026 dựa trên cách nhóm đang làm (tên nhánh và commit đã có trong lịch sử git). Ngày 12/11/2026 người phụ trách kho chốt bốn điểm kỹ thuật ở mục 11 và đã áp dụng vào cài đặt GitHub. Ngày 14/11/2026 bổ sung quy tắc chuẩn bị nhánh, đồng bộ, push và quy tắc cho AI agent (mục 2, 5, 10), đồng thời đối chiếu lại cài đặt GitHub qua API (mục 11). **Hai thành viên còn lại chưa xác nhận.** Điểm nào nhóm muốn đổi thì sửa thẳng vào tài liệu này và đổi cài đặt GitHub cho khớp.

## 1. Luồng làm việc

```mermaid
flowchart LR
    A["Fetch, tạo nhánh<br/>từ origin/main"] --> B["Viết mã<br/>và kiểm thử"]
    B --> C["Chạy kiểm tra<br/>ở máy"]
    C --> D["Đẩy nhánh,<br/>mở PR"]
    D --> E{"CI xanh và<br/>1 người duyệt?"}
    E -- "chưa" --> B
    E -- "rồi" --> F["Squash vào main"]
    F --> G["Cập nhật<br/>bảng theo dõi"]
```

Ba quy tắc nền:

1. **`main` luôn chạy được.** Không commit hay đẩy thẳng lên `main`. Mọi thay đổi đi qua nhánh và PR. Quản trị viên kho về kỹ thuật vẫn đẩy thẳng được (mục 11), nhưng quy tắc này vẫn áp dụng.
2. **Mỗi PR một việc.** PR nhỏ được duyệt nhanh hơn và ít xung đột hơn.
3. **Không tự duyệt.** Người gộp không phải người viết.

Ngoại lệ: sửa lỗi chính tả hoặc liên kết hỏng trong `docs/` có thể gộp không cần duyệt, nhưng vẫn qua PR để CI chạy.

Kho có một remote `origin` trỏ tới GitHub `phucnn612/LEAF-FRESYN-AI`, nhánh mặc định `main`. Không có nhánh phát hành. Mọi PR nhắm vào `main`.

## 2. Trước khi bắt đầu

```bash
git status -sb                         # nhánh hiện tại, thay đổi chưa commit, tệp chưa theo dõi
git fetch --prune origin               # luôn fetch trước khi đánh giá nhánh mới hay cũ
git branch -vv                         # "gone" = nhánh remote đã bị xóa, thường do PR đã gộp
git log --oneline HEAD..origin/main    # main có gì mới mà nhánh hiện tại chưa có
```

- **Nhánh nền là `origin/main` sau khi fetch**, không phải `main` cục bộ vì nó thường bị cũ.
- **Nhánh đã gộp thì bỏ, không làm tiếp.** Dự án gộp kiểu squash, nên commit trên nhánh cũ không nằm trong lịch sử `main`. Làm tiếp trên nhánh đó sẽ kéo các thay đổi đã gộp vào PR mới và gây xung đột. Tạo nhánh mới từ `origin/main`.
- **Thay đổi không rõ của ai thì để nguyên.** Không xóa, `stash`, `reset`, `checkout` đè hay `git add` chúng. Ví dụ: thư mục do công cụ tạo như `.agents/`, `.codex/`, hoặc tệp đang sửa dở của người khác trên cùng máy.
- **Working tree đang có việc khác thì tách ra bằng worktree**, thay vì chuyển nhánh đè lên:

  ```bash
  git worktree add ../fresyn-<mo-ta> -b <loai>/<mo-ta> --no-track origin/main
  ```

## 3. Đặt tên nhánh

Dạng `<loại>/<mô-tả-ngắn>`, chữ thường, không dấu, nối bằng gạch ngang.

| Loại | Dùng khi | Ví dụ |
|---|---|---|
| `feat` | Thêm chức năng | `feat/backend-setup`, `feat/mo-dun-c` |
| `fix` | Sửa lỗi | `fix/validate-ngay-sai` |
| `docs` | Chỉ đổi tài liệu | `docs/backend-roadmap` |
| `refactor` | Đổi cấu trúc mã, không đổi hành vi | `refactor/tach-service-import` |
| `test` | Chỉ thêm hoặc sửa kiểm thử | `test/be10-backend-security` |
| `chore` | Cấu hình, CI, dọn dẹp | `chore/ci-ml-tests` |
| `exp` | Thử nghiệm mô hình, có thể không gộp | `exp/lightgbm-quantile` |

- Dự án theo dõi việc bằng mã phase (`Phase 8`, `BE-08`, `ML-11`), không dùng GitHub Issues. Có mã phase thì đưa vào tên nhánh, bỏ gạch giữa: `feat/be08-ml-integration`. Nếu sau này dùng Issues, *đề xuất* thêm số issue sau loại: `fix/42-csv-ngay-sai`.
- Một nhánh một mục tiêu. Nhánh nhiệm vụ đã có và chưa gộp thì dùng tiếp.
- Tạo nhánh mới:

  ```bash
  git switch -c <loai>/<mo-ta> --no-track origin/main
  ```

  `--no-track` để nhánh không nhận `origin/main` làm upstream. Upstream được đặt khi push lần đầu (mục 5).

Nhánh sống ngắn. GitHub tự xóa nhánh remote sau khi gộp.

## 4. Kiểm tra và commit

### Xem trước khi stage

```bash
git status
git diff                      # xem từng thay đổi
git add <tệp> ...             # stage theo tệp
git add -p <tệp>              # hoặc theo từng hunk khi tệp có thay đổi không thuộc nhiệm vụ
git diff --staged             # xem lại đúng thứ sắp commit
```

Không dùng `git add -A` hay `git add .` khi working tree có thứ không thuộc nhiệm vụ.

**Không đưa vào Git:** `.env` thật (chỉ `.env.example`), dữ liệu trong `FRESYN-ml/data/`, mô hình trong `FRESYN-ml/models/`, dữ liệu bán hàng thật của cửa hàng, log, `.venv/`, `node_modules/`, `dist/`, `build/`, tệp nén, `.DS_Store`, secret trong mã, cấu hình hay tài liệu.

**Được đưa vào vì kho chủ ý quản lý:** tệp mẫu `Mau-CSV-0.1.csv`, fixture nhỏ trong `FRESYN-ml/tests/fixtures/`, bảng kết quả trong `FRESYN-ml/reports/tables/`, tệp số liệu đo `.json` trong `docs/`, `FRESYN-frontend/openapi.json` và `package-lock.json`.

### Chạy kiểm tra

Chạy ở máy phần bạn đã đụng tới:

| Bạn sửa | Chạy | Check trên GitHub |
|---|---|---|
| `FRESYN-ml/` | `python -m pytest` trong `FRESYN-ml` | `ML pytest`, **bắt buộc** |
| `FRESYN-backend/` | `python -m pytest -q` trong `FRESYN-backend`, với `FRESYN_TEST_DATABASE_URL` trỏ tới database test `fresyn_test` (xem [README backend](../../FRESYN-backend/README.md#kiểm-thử-dữ-liệu-trên-postgresql-be-05)). Đổi migration thì chạy thêm chuỗi `alembic upgrade/check/downgrade` ở README đó. | `Backend pytest`, **bắt buộc**. CI chạy `python -m pytest tests ../FRESYN-ml/tests -q -ra -W error`, kiểm migration và build image Docker. |
| `FRESYN-frontend/` | `npm run typecheck && npm test && npm run build` trong `FRESYN-frontend` | `Frontend check`, chạy trên mọi PR, chưa bắt buộc |
| Dependency hoặc tệp có thể chứa secret | Nếu máy có `gitleaks`: `gitleaks git . --config .gitleaks.toml --redact` | `Secrets and dependencies` (gitleaks và pip-audit), chưa bắt buộc |
| `docs/` | Bấm thử các liên kết bạn thêm hoặc sửa | Chưa có |

- Không chạy kiểm thử backend trên database chứa dữ liệu cửa hàng thật. `tests/conftest.py` chỉ chấp nhận database và user tên `fresyn_test`.
- Ghi đúng kết quả: lệnh đã chạy và số pass/fail. Phần chưa chạy được thì nói là chưa chạy, không ghi "đã test".
- Kiểm tra lỗi: lỗi do thay đổi của bạn hay đã có sẵn? Chạy cùng lệnh trên `origin/main` trong một worktree tách (`git worktree add --detach ../fresyn-main origin/main`). Lỗi có sẵn thì ghi vào PR, không sửa lẫn vào PR này.

Và tự kiểm bốn điều dễ sai nhất của dự án này:

- [ ] **Không đưa tệp không nên đưa.** Xem `git diff --staged --stat` trước khi commit.
- [ ] **Không có secret trong mã, cấu hình hay tài liệu.**
- [ ] **Không dùng dữ liệu tương lai.** Nếu sửa phần phục hồi, đặc trưng, huấn luyện hoặc backtest, đọc lại [quy tắc thời gian](../03-Ky-thuat/Pipeline-hoc-may.md#4-quy-tắc-thời-gian).
- [ ] **Tài liệu khớp với mã.** Đổi hành vi, hợp đồng hoặc cách chạy thì sửa tài liệu liên quan trong cùng PR.

### Viết commit

Dạng `<loại>(<phạm vi>): <mô tả>`. Phạm vi không bắt buộc.

```
feat(data): thêm hàm kiểm tra CSV theo hợp đồng 0.1
fix(backend): trả 422 khi chi phí bằng 0
docs: cập nhật bảng theo dõi Phase 1
chore: thêm CI chạy pytest cho fresyn_ml
```

| Quy tắc | Lý do |
|---|---|
| Loại dùng cùng bộ với tên nhánh ở mục 3. | Nhìn lịch sử biết ngay commit làm gì. |
| Phạm vi là mảng hoặc mô-đun: `backend`, `frontend`, `ml`, `data`, `infra`, `docs`. | Đúng với các commit đã có trên `main`. |
| Dòng đầu dưới khoảng 70 ký tự, nói **thay đổi gì**. | Hiện đủ trên GitHub. |
| Thân commit (nếu cần) nói **vì sao**. | Cái gì đã có trong diff. |
| Không dùng loại `update`. | Không cho biết đây là chức năng, sửa lỗi hay tài liệu. |
| Viết tiếng Việt hoặc tiếng Anh đều được, nhưng một commit một ngôn ngữ. | Lịch sử hiện đang có cả hai. |

Mỗi commit là một đơn vị thay đổi có nghĩa. Không trộn việc không liên quan, không tạo commit chỉ để có lịch sử.

## 5. Đồng bộ và push

Trước khi push, xem đúng thứ sắp đi:

```bash
git fetch origin
git status -sb                               # upstream phải là origin/<chính-nhánh-này>
git log --oneline origin/main..HEAD          # các commit sẽ nằm trong PR
git diff --stat origin/main...HEAD           # các tệp PR sẽ đổi
```

Có commit ngoài phạm vi thì tách ra trước khi push.

**Đồng bộ với `main`.** Dự án gộp kiểu squash, nên lịch sử nhánh không đi vào `main`. Cả merge và rebase đều dùng được:

- Nhánh chưa push hoặc chỉ mình bạn dùng: `git rebase origin/main`.
- Nhánh đã push, đã có người review hoặc người khác cùng dùng: `git merge origin/main`. Không viết lại lịch sử nhánh người khác đang dùng.
- GitHub không bắt nhánh phải cập nhật với `main` trước khi gộp. Nên đồng bộ khi `main` có thay đổi đụng cùng vùng mã. Sau khi giải xung đột, chạy lại kiểm tra của phần bị ảnh hưởng.

**Push:**

```bash
git push -u origin HEAD     # lần đầu: tạo nhánh cùng tên trên origin và đặt upstream
git push                    # các lần sau, sau khi đã kiểm tra upstream ở trên
```

- Không dùng `git push --force`.
- Chỉ dùng `git push --force-with-lease` khi việc viết lại lịch sử đã được cho phép rõ ràng, sau khi fetch và thấy nhánh remote không có commit mới của người khác. GitHub chặn force push lên `main`.
- Không tự xóa nhánh remote hay tag. GitHub tự xóa nhánh sau khi gộp. Nhánh cục bộ đã squash thì `git branch -d` báo chưa gộp. Chủ nhánh kiểm tra PR đã ở trạng thái Merged rồi mới xóa bằng `git branch -D`.
- Bản clone cũ có thể còn trỏ tới tên kho cũ `phucnn612/FRESYN-AI`. GitHub vẫn chuyển hướng nên fetch và push vẫn chạy. *Đề xuất* cập nhật: `git remote set-url origin https://github.com/phucnn612/LEAF-FRESYN-AI.git`.

## 6. Mở PR

GitHub tự điền [mẫu PR](../../.github/pull_request_template.md). Điền đủ các mục, đặc biệt là **"Đã kiểm tra thế nào"**: ghi lệnh đã chạy và kết quả, không ghi "đã test". Ghi mã phase hoặc mã QĐ ở mục "Vì sao".

Tiêu đề PR theo cùng dạng với commit.

Từ dòng lệnh, viết nội dung theo đúng các mục của mẫu vào một tệp rồi:

```bash
gh pr create --base main --title "<loai>(<pham-vi>): <mo-ta>" --body-file <tệp-mô-tả>
gh pr create --draft ...       # khi chưa đủ điều kiện review
gh pr checks --watch           # theo dõi CI của PR trên nhánh hiện tại
```

CI đỏ do thay đổi của PR thì sửa trong PR. CI đỏ do lỗi đã có trên `main` thì ghi rõ trong PR, không sửa lẫn vào.

## 7. Rà soát

Người rà soát xem theo thứ tự:

1. **Đúng không?** Có bài kiểm thử cho thay đổi không, và nó có kiểm đúng điều cần kiểm không.
2. **Có vượt phạm vi không?** PR có sửa thứ không liên quan tới mục đích đã nêu không.
3. **Có khớp hợp đồng không?** Thay đổi ở hợp đồng [CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md), [dữ liệu Backend–ML](../03-Ky-thuat/Data-Contract-Backend-ML.md) hoặc [API](../03-Ky-thuat/Backend-va-API.md) phải có người của mảng bị ảnh hưởng duyệt.
4. **Có nói quá không?** Tài liệu và mô tả không ghi "đã xong", "đã kiểm chứng" cho thứ chưa có bằng chứng.

Nhận xét nêu rõ mức độ: **phải sửa** (chặn gộp) hay **gợi ý** (không chặn).

## 8. Gộp và sau khi gộp

- Gộp khi hai check bắt buộc `ML pytest` và `Backend pytest` xanh và có ít nhất một người duyệt. *Đề xuất:* chờ cả `Frontend check` và `Secrets and dependencies` xanh dù GitHub chưa bắt buộc.
- Chỉ dùng **Squash and merge**. GitHub lấy tiêu đề commit nếu PR có một commit, lấy tiêu đề PR nếu có nhiều commit. Sửa lại tiêu đề trong hộp squash cho đúng dạng ở mục 4 trước khi bấm gộp.
- GitHub tự xóa nhánh sau khi gộp.
- **Push không phải gộp, gộp không phải triển khai.** Hiện không workflow nào tự triển khai. Push hoặc gộp vào `main` chỉ chạy bốn workflow kiểm tra trong `.github/workflows/`. Khi thêm triển khai tự động, ghi rõ ở đây nhánh nào kích hoạt và triển khai đi đâu.
- Nếu PR hoàn thành một việc trong lộ trình: đánh dấu vào [Kế hoạch MVP](../06-Lo-trinh/Ke-hoach-MVP.md) và sửa dòng tương ứng trong [bảng theo dõi](../06-Lo-trinh/Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái). Mỗi trạng thái chỉ ghi ở một nơi (đề xuất [QĐ-12](../03-Ky-thuat/Quyet-dinh-ky-thuat.md)).
- Nếu PR chốt một lựa chọn kỹ thuật: sửa trạng thái trong [Quyết định kỹ thuật](../03-Ky-thuat/Quyet-dinh-ky-thuat.md).

## 9. Quy ước cho tài liệu

- Tên thư mục và tệp trong `docs/` viết tiếng Việt không dấu, nối bằng gạch ngang.
- Thêm tệp mới thì thêm một dòng vào [mục lục](../README.md).
- Nội dung chưa triển khai phải mang nhãn trạng thái, xem [cách đọc nhãn](../03-Ky-thuat/README.md#cách-đọc-nhãn-trạng-thái).
- Số liệu ví dụ phải ghi rõ là giả định. Không ghi tỷ lệ giảm lãng phí, mức tăng lợi nhuận hay số tiền tiết kiệm khi chưa đo.
- Dùng bộ dữ liệu FreshRetailNet-50K ở đâu thì ghi công Dingdong-Inc và giấy phép CC BY 4.0 ở đó.

## 10. Quy tắc cho AI agent

AI agent (Claude Code, Codex và các agent khác) làm theo mục 1–9 như người, cộng thêm các điểm sau.

**Tự chuẩn bị nhánh.** Khi được giao triển khai, agent tự chạy bước ở mục 2 và chọn hoặc tạo nhánh theo mục 3, không hỏi lại.

**Phạm vi quyền theo lời yêu cầu:**

| Người dùng yêu cầu | Agent làm | Agent không làm |
|---|---|---|
| Triển khai, sửa, viết tài liệu | Chuẩn bị nhánh, sửa, chạy kiểm tra | Commit, push |
| "commit" | Thêm: stage có chọn lọc, commit thay đổi thuộc nhiệm vụ | Push |
| "push code" | Thêm: kiểm tra, commit thay đổi thuộc nhiệm vụ nếu cần, push nhánh nhiệm vụ | Mở PR, gộp |
| "mở PR", "gửi duyệt" | Thêm: push, mở PR theo mẫu (draft nếu chưa đủ điều kiện review), theo dõi CI và sửa lỗi thuộc phạm vi | Gộp |
| "gộp", "merge" | `gh pr merge --squash` khi đủ check và duyệt ở mục 8 | Dùng `--admin` để vượt bảo vệ, bật auto-merge khi không được yêu cầu |

Quyền đã có trong yêu cầu thì không hỏi lại. Quyền ở một lần không tự áp dụng cho lần sau.

**Không bao giờ tự làm:** commit hoặc push lên `main`, `git push --force`, xóa nhánh remote hoặc tag, đổi cài đặt kho hay bảo vệ nhánh trên GitHub, triển khai.

**Chỉ dừng lại hỏi khi:**

- thay đổi không rõ của ai lẫn vào tệp cần commit;
- không xác định được nhánh đích, remote đích, hoặc nhánh hiện tại đang có PR mở của người khác;
- bước tiếp theo có thể mất dữ liệu (`reset --hard`, `checkout` đè, `clean`, xóa nhánh, viết lại lịch sử đã push);
- cách hiểu yêu cầu làm đổi phạm vi đáng kể.

**Giao việc cho Codex:** Codex không commit hay push (xem `CLAUDE.md`). Agent điều phối đọc diff của Codex, chạy lại kiểm tra rồi mới commit theo bảng trên.

**Báo cáo khi xong:**

- nhánh đang dùng và nhánh nền;
- các commit (mã rút gọn và tiêu đề);
- lệnh kiểm tra đã chạy ở máy và kết quả, phần chưa chạy được;
- trạng thái push (remote, nhánh);
- liên kết PR nếu đã tạo;
- kết quả CI trên GitHub, tách riêng với kiểm tra ở máy: đang chạy, xanh hay đỏ.

## 11. Cài đặt GitHub: đã chốt và còn phải thống nhất

**Đã chốt ngày 12/11/2026** bởi người phụ trách kho (chờ hai thành viên còn lại xác nhận):

- **Bảo vệ `main`:** bắt buộc PR, hai check `ML pytest` và `Backend pytest` xanh, và một người duyệt. Quản trị viên kho vẫn gộp được khi cần (không áp dụng cho quản trị viên). Việc này được cài trên GitHub, không chỉ ghi ở đây.
- **Kiểu gộp:** chỉ squash. Hai kiểu gộp còn lại đã tắt trên GitHub.
- **Xóa nhánh sau khi gộp:** tự động.
- **Công cụ định dạng và kiểm tra mã (ruff):** chưa dùng. Thêm sau khi có thêm mã Python, vì bật ngay sẽ kéo theo sửa mã hiện có.

**Đối chiếu qua GitHub API ngày 14/11/2026**, khớp với các điểm trên, thêm các chi tiết:

- Nhánh mặc định `main`. Không có ruleset, chỉ có branch protection trên `main`.
- Không cho force push và không cho xóa `main`. Không bắt nhánh cập nhật với `main` trước khi gộp. Không bắt giải quyết hết hội thoại. Duyệt cũ không bị hủy khi có commit mới.
- `Frontend check` và `Secrets and dependencies` chạy trên mọi PR nhưng không nằm trong check bắt buộc.
- Auto-merge đang tắt. Tiêu đề commit squash theo kiểu "commit hoặc tiêu đề PR" (mục 8).
- Kho có ba người: một quản trị viên và hai người có quyền ghi.

**Còn phải thống nhất:**

- Ai duyệt PR của mảng nào. [Phân công vai trò](../01-Tong-quan/Phan-cong-vai-tro.md) đã có vòng duyệt chéo giữa ba gói nhưng cột "Người nhận" chưa điền tên.
- Có đưa `Frontend check` và `Secrets and dependencies` vào check bắt buộc không. Đây là *đề xuất*, chưa cài.
