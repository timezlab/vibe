# Đánh giá harness vibe so với mattpocock/skills, karpathy-skills, anthropics/skills — và kế hoạch nâng cấp

**Ngày:** 2026-12-07 · **Trạng thái:** đề xuất, chưa có quyết định · **Đối tượng đọc:** maintainer vibe
**Model mục tiêu:** Claude Opus 5.5, Claude Sonnet 5.5 · **Harness:** Claude Code 2.1.337 (2026-12-04)
**Đối tượng so sánh:** `vibe@6f2e7d6` (main) · `mattpocock/skills@3e16bfa` (2026-12-06) ·
`multica-ai/andrej-karpathy-skills@2c60614` (2026-04-20) · `anthropics/skills@c82f95b` (2026-12-04)
**Bằng chứng chi tiết (path:line):** [harness-review-2026-12-07/](harness-review-2026-12-07/) — 5 báo cáo lane + baseline.

## 1. Tóm tắt

1. **Nội dung của vibe tốt hơn ba repo kia, nhưng hai chỗ đang hỏng và vibe chưa đo được skill giúp model 5.5 bao nhiêu.**
   - Phần mạnh: giọng văn bình tĩnh, rule nào cũng kèm lý do, có evals, có hook chặn tất định, có vòng học có người duyệt.
   - Chỗ hỏng thứ nhất: skill `security-audit` không được nạp, vì thiếu symlink.
   - Chỗ hỏng thứ hai: hook chặn lệnh nguy hiểm để lọt `rm -r -f /`, `rm -rf "$HOME"`, `rm -rf ~/*` và `curl … | python3`. Tôi đã chạy thử để xác nhận.
2. **Vài chỉ dẫn của vibe đi ngược hành vi đã được ghi nhận của Opus/Sonnet 5.x.** Đây là chỗ cần sửa trước hết, theo thứ tự rủi ro:
   - Lọc theo mức nghiêm trọng ngay lúc tìm lỗi, làm giảm recall khi review (`security-audit`, `giving-feedback`, `security-reviewer`).
   - Đẩy model dùng thêm subagent: quota "2–4 agents", bắt buộc reviewer là subagent, trigger của `code-reviewer` và `root-cause-analyst`.
   - Tự commit khi user chưa yêu cầu (`tdd`, `git-workflow`).
   - `brainstorming` bắt hỏi từng câu một và chờ duyệt, kể cả với yêu cầu thường.
3. **Chi phí context cao.**
   - 16 description tổng cộng 13.619 ký tự. Một session có cửa sổ 200K sẽ vượt ngân sách danh sách skill (170%); với 1M thì chiếm 34%.
   - Rules luôn nạp tốn khoảng 4.200 token mỗi session, trong đó khoảng 500 token lặp lại system prompt của Claude Code.
   - Để so sánh: 11 skill model tự gọi của mattpocock chỉ tốn khoảng 2.150 ký tự.
4. **Phần nên học từ từng repo:**
   - Từ **anthropics**, học *phương pháp*: trigger eval và benchmark của `skill-creator`, cùng `/claude-api prompt-audit` / `harness-audit` chạy định kỳ mỗi khi có model mới. Không fork chúng.
   - Từ **mattpocock**, học *kỷ luật*: phân biệt skill user gọi với skill model gọi, ngưỡng "phải có lỗi quan sát được" trước khi sửa, description ngắn, và trang "It's working if" cho từng skill.
   - Từ **karpathy**, học *cửa vào*: một file nhỏ, cài bằng một lệnh. Nội dung của nó vibe đã có đủ, và chỉ dẫn "If uncertain, ask" đã lỗi thời trên model 5.x.
5. **Kế hoạch có 6 giai đoạn.**
   - Phase 0 là bản vá nhỏ, làm ngay, không cần spec.
   - Phase 1 dựng hạ tầng đo, đi qua Spec Kit dưới tên `specs/003-*`.
   - Phase 2–3 chỉnh nội dung và cách skill được chọn. Mọi thay đổi ở đây phải có eval trước/sau.
   - Phase 4 là phân phối, cần một ADR thay điều khoản của ADR 0005 và đi cùng adapter của nhánh `002`.
   - Phase 5 là quản trị lâu dài.

## 2. Phương pháp và mức tin cậy

**Cách làm.** Có 5 lane subagent Opus 5.5, effort `high`, chỉ đọc. Mỗi lane đối chiếu từng hành vi mà skill dạy với hai nguồn chính thức của Anthropic: `claude-api/shared/model-migration.md` (phần behavioral shifts của Opus 5, Opus 5.5 và Sonnet 5.5) và `prompt-audit.md` (danh mục anti-pattern, cùng danh sách những gì không được xóa).

**Thang đánh giá cho từng hành vi:**

| Mức | Nghĩa |
|---|---|
| NO-OP | Model đã tự làm; skill chỉ tốn context |
| REINFORCE | Model làm nhưng không đều; skill giúp ổn định hơn |
| CORRECT | Skill sửa một xu hướng đã được tài liệu ghi nhận |
| KNOWLEDGE | Thông tin model không thể tự biết |
| HARMFUL | Chỉ dẫn đi ngược model 5.5 |

**Đã tự kiểm chứng (không chỉ dựa vào báo cáo lane):**
- Thiếu symlink `security-audit`.
- 4 lệnh lọt qua hook.
- Khóa `evolved_from` nằm sai chỗ trong `evolve`.
- Cổng confidence ≥0.8 của `security-audit`.
- Cổng commit của `tdd`.
- `AGENTS.md` vẫn ghi feature `001` đang active.
- Số skill user-invoked của mattpocock.
- Câu "Call the Skill tool" được chính CHANGELOG và docs của mattpocock ghi là không đáng tin cậy.
- `run_eval.py` của skill-creator ghi file vào `.claude/commands/`.

**Chưa đo:** mọi kết luận "model đã tự làm hay chưa" đều là **giả thuyết** dựa trên tài liệu và suy luận. Không có lần chạy nào so sánh Opus 5.5 hoặc Sonnet 5.5 có skill với không có skill. Benchmark cũ của vibe (coding-style 100% so với 81%, parallel-agents 95,8% so với 90,3%, learned-context 24/24 so với 16/24) chạy trên model cũ hơn, và arm baseline vẫn nạp rules. Phase 1 tồn tại để thay các giả thuyết này bằng số đo.

**Chi phí của chính đợt đánh giá này** (cũng là dữ liệu cho câu hỏi ở mục 3):
- 5 lane tốn tổng cộng 1.117.777 token subagent, mỗi lane chạy 6–9 phút.
- Cả 5 lane đều viết vượt giới hạn 2.500 từ đã ghi trong brief, dài hơn 37–72% (3.431–4.305 từ). Ngay cả khi có giới hạn viết rõ, Opus 5.5 vẫn có xu hướng viết tài liệu dài, đúng như `model-migration.md:1100` mô tả. Chỉ dẫn chỉ kìm bớt chứ không triệt được.

## 3. Skill có thay đổi hành vi của Opus 5.5 / Sonnet 5.5 không?

### 3.1 Skill tác động vào model qua bốn cơ chế

1. **Description quyết định skill có được nạp hay không.**
   - Description nằm trong danh sách skill ở mọi lượt. Khi danh sách vượt ngân sách, description của skill ít dùng bị bỏ trước. Mỗi description bị cắt ở 1.536 ký tự.
   - Sonnet 5.5 được ghi nhận là hay trả lời bằng kiến thức sẵn có thay vì gọi tool hay skill (`model-migration.md:2228`). Vì vậy câu chữ của description ảnh hưởng trực tiếp đến recall.
2. **Body chỉ tác động sau khi được nạp.** Nó cạnh tranh với system prompt của Claude Code, CLAUDE.md và rules.
   - Khi hai nguồn mâu thuẫn, model 5.x thường chọn rule thận trọng hơn (`prompt-audit.md:192`).
   - Ví dụ: `tdd` bảo commit test trước, trong khi system prompt của Claude Code bảo chỉ commit khi user yêu cầu.
3. **Rules luôn được nạp nên có ảnh hưởng mạnh nhất**, nhưng phải trả chi phí ở mọi session.
4. **Model càng mới, chỉ dẫn càng được làm theo sát chữ.**
   - "Chỉ báo lỗi nghiêm trọng" → model bỏ sót lỗi nhẹ hơn mức đáng bỏ.
   - "Dùng 2–4 agent" → model spawn agent kể cả khi không cần.
   - Chữ in hoa kiểu MUST/NEVER → model áp dụng quá tay.

### 3.2 Ma trận theo loại hành vi (gộp cả bốn repo)

| Loại chỉ dẫn | Opus 5.5 mặc định | Sonnet 5.5 mặc định | Kết luận | Ví dụ |
|---|---|---|---|---|
| Phương pháp kỹ thuật phổ thông: đọc hết lỗi, bisect, viết test tốt, giải thích có ví dụ | Đã làm tốt | Phần lớn đã làm | **NO-OP** (tốn context) | Phase 2 của `debugging`; phần "describing" của `explaining`; cả 4 nguyên tắc của karpathy |
| Báo cáo trung thực, kết quả trước | Đã làm; 5.5 báo cáo rõ hơn Opus 5 (`:2069`) | Phần lớn | **NO-OP** | Phần lớn `reporting`; `agent-behavior` lặp system prompt |
| Kiểm tra *cụ thể*: chạy suite, chạy lại repro, ghi rõ lệnh kèm số đếm | Tự kiểm tra | **Bỏ qua ở effort `low`** (`:2230`) | **CORRECT** cho Sonnet, NO-OP cho Opus | Phase 5 của `debugging`; evidence trong `tdd`; gates của `coding-style` |
| Nhắc kiểm tra *chung chung*: "double-check", "verify before finishing" | Đã tự kiểm, nên câu nhắc gây over-verify (`:1106`) | Cần kiểm tra cụ thể thay vì câu nhắc chung | **HARMFUL** trên Opus | Nguyên tắc 9 của `prompt-guru` |
| Kỷ luật phạm vi: không sửa lan, chỉ làm đúng việc được giao | **Có xu hướng mở rộng phạm vi** (`:1108`) | — | **CORRECT** | `coding-style`; phạm vi của `tdd`; Surgical Changes của karpathy |
| Giới hạn độ dài và độ phồng của sản phẩm | **Viết tài liệu dài** (`:1100`) | — | **CORRECT**, nhưng chỉ giảm được một phần (xem mục 2) | Các mức effort của `research`; cổng spec của `docs-architect` |
| Đẩy model dùng subagent: quota, reviewer bắt buộc là subagent | **Delegate dễ dãi** (`:1114`) | — | **HARMFUL** | `parallel-agents:33,159–184`; trigger của `code-reviewer`; research/grilling/implement-spec của mattpocock |
| Kìm delegate: kiểm tra độc lập trước, có ngưỡng | Đang delegate quá tay | — | **CORRECT** | Phép thử independence của `parallel-agents`; "solo là kết quả hợp lệ" |
| Lọc theo mức nghiêm trọng lúc đang tìm lỗi | Làm theo đúng từng chữ, nên mất recall (`:1157`) | Giống Opus | **HARMFUL** (bản thân bước kiểm tra an toàn vẫn giữ) | `security-audit` ≥0.8; "khoảng ba" góp ý của `giving-feedback`; giới hạn 400 từ cho reviewer của mattpocock |
| Ép dùng nguồn hiện hành thay vì trí nhớ | Ít bịa hơn | **Hay trả lời từ trí nhớ** (`:2228`) | **CORRECT** (mạnh nhất trên Sonnet) | `research`; bước research của `prompt-guru` |
| "Nếu không chắc thì hỏi", hỏi từng câu một | Chỉ nên hỏi khi các cách hiểu dẫn tới việc khác hẳn nhau (`:1110`) | **Hỏi lại sớm ở effort `low`** (`:2206`) | **HARMFUL** khi áp cho yêu cầu thường | karpathy "stop, ask"; "one question per message" của `brainstorming` |
| Quy ước của dự án, lệnh kiểm tra đã kiểm định, dữ kiện API hiện hành, cách xưng hô tiếng Việt | Không thể tự biết | Không thể tự biết | **KNOWLEDGE**, giá trị cao nhất nhưng dễ cũ | `git-workflow`; Mode A/D của `security-audit`; `provider-claude.md`; `references/vi.md` |
| Thao tác dễ hỏng: force-push, xử lý archive, script tài liệu | — | — | **KNOWLEDGE + an toàn** (giữ nguyên quy trình chặt) | `git-workflow`; script pdf/docx của anthropics |

*Số dòng `:NNNN` là dòng trong `anthropics_skills/skills/claude-api/shared/model-migration.md`.*

### 3.3 Góc nhìn của tôi (Opus 5.5)

Phần này là tự nhận xét, không phải số đo. Tôi chỉ giữ những điểm khớp với tài liệu Anthropic và với những gì đã thấy trong chính phiên này.

- **Những gì tôi đã làm sẵn nên skill không thêm gì:**
  - Đọc lỗi, lập kế hoạch, tự kiểm tra lại.
  - Viết code khớp với code xung quanh.
  - Báo cáo kết quả trước, nói rõ bước nào thất bại.

  Đoạn hướng dẫn chung chung về những việc này chỉ tốn context. Tệ hơn, câu "hãy kiểm tra lại" khiến tôi kiểm tra thừa.
- **Những gì skill thực sự thay đổi được ở tôi:**
  1. **KNOWLEDGE**: repo dùng `speckit-*` hay `/speckit.*`, lệnh kiểm tra nào đã được kiểm định, cách xưng hô tiếng Việt, cổng nào do người đặt.
  2. **CORRECT** với các xu hướng thật của tôi: mở rộng phạm vi, viết dài, delegate dễ dãi.
  3. **Lệnh kiểm tra cụ thể** thay cho câu nhắc chung.
- **Bằng chứng trong phiên này:** khi tôi nạp `parallel-agents`, skill làm tôi ghi brief ra file, viết output contract, giữ ledger và chọn model cho từng lane. Đó là các thay đổi có ích. Nhưng chính giới hạn độ dài trong output contract đã bị cả 5 lane Opus vượt. Như vậy CORRECT bằng chữ chỉ giảm được xu hướng chứ không xóa được. Cái chặn chắc chắn là code: hook, schema, test.
- **Chỗ dễ làm tôi đi sai:** quota và mandate làm tôi làm thừa (spawn thừa, hỏi thừa, commit chưa được phép). Bộ lọc mức nghiêm trọng làm tôi làm thiếu (bỏ sót lỗi). Cả hai đều có trong vibe hiện tại.

## 4. Từng repo: đặc điểm, ưu và nhược so với vibe

### 4.1 vibe (main @ 6f2e7d6)

**Quy mô:** 16 skill, 11 file rule (common/ts/python/shell), 7 agent, 3 hook bảo mật và 2 hook learned-context (cùng script trích xuất), Spec Kit, 11 ADR, evals cho 5 skill.

**Điểm mạnh:**
- Gần như không có chữ in hoa kiểu MUST/NEVER, và rule nào cũng có lý do.
- Dùng lệnh kiểm tra cụ thể chứ không dùng câu nhắc chung.
- Biết điều chỉnh mức kỹ lưỡng theo rủi ro.
- Hook chặn tất định, fail-closed.
- Vòng học có người duyệt.
- Có evals với case giữ riêng (held-out) và grader chấm mù.
- Có reference tiếng Việt.
- MAINTENANCE.md ghi rõ nguồn của từng skill.

**10 lỗi ưu tiên** (chi tiết path:line trong các báo cáo L1–L3):

| # | Lỗi | Nơi | Mức |
|---|---|---|---|
| 1 | `security-audit` thiếu symlink, nên skill không nạp và agent `security-reviewer` preload rỗng | `.claude/skills/`, `.agents/skills/` | Cao |
| 2 | Hook để lọt lệnh hủy dữ liệu; chưa được wire trong repo; chưa có test; thiếu `python3` thì lệnh vẫn chạy | `hooks/security/block-dangerous-commands.py:30–34` | Cao |
| 3 | Lọc theo mức nghiêm trọng lúc tìm lỗi làm giảm recall | `security-audit:15–20,82,104–119`; `giving-feedback:25–27,41–44`; `security-reviewer:64–65` | Cao |
| 4 | Đẩy model dùng subagent | `parallel-agents:3,14,33,159–184`; `code-reviewer.md:3`; `root-cause-analyst.md:3`; `brainstorming/references/alternatives.md:33` | Trung bình |
| 5 | Tự commit khi chưa được phép, mâu thuẫn với harness | `tdd:126–134`; `git-workflow:3,83` | Trung bình |
| 6 | `evolve` ghi khóa `evolved_from` không hợp lệ, nên skill nó sinh ra trượt validator | `evolve:31–34,46` | Trung bình |
| 7 | `prompt-guru` dạy chính các anti-pattern ("go beyond the basics", lời nhắc tự kiểm chung chung); `provider-claude.md` thiếu 12 điểm về 5.5 | `prompt-guru:92,95`; `references/provider-claude.md` | Trung bình |
| 8 | `brainstorming` bắt hỏi từng câu kèm cổng duyệt, kể cả với "I want to build…" | `brainstorming:3,10,28` | Trung bình |
| 9 | Chi phí context: description chứa cả mô tả phương pháp; `rules/README.md` luôn nạp (~509 token); rules mâu thuẫn nhau (readback, kebab-case) | `skills/*/SKILL.md:3`; `rules/` | Trung bình |
| 10 | Tài liệu lệch với code: AGENTS.md ghi 001 active; ARCHITECTURE liệt kê 3/16 skill; README thiếu skill, agent, hook; `/speckit.*` sai tên; anchor chết | nhiều file | Thấp |

### 4.2 mattpocock/skills

**Đặc điểm:**
- 27 skill được quảng bá; 16 skill chỉ user gọi được (`disable-model-invocation`).
- Description ngắn (27–435 ký tự).
- Các khái niệm chủ đạo: grilling theo "frontier", glossary miền nghiệp vụ, tracer bullet.
- Học thuyết `writing-for-agents`: context pointer, leading word, săn no-op, tránh phủ định.
- `SCOPE.md` đặt ngưỡng phải có lỗi quan sát được, kèm `.out-of-scope/`.
- Phân phối qua marketplace chính thức, Codex, Copilot; có changesets.
- Mỗi skill có trang docs với mục "It's working if".
- Không có evals, rules hay hooks.

| Ưu so với vibe | Nhược so với vibe |
|---|---|
| Rẻ context hơn khoảng 6 lần; có trục user-gọi/model-gọi | Không có evals nào; chỉ có phản hồi từ người dùng |
| Ngưỡng thay đổi dựa trên lỗi quan sát được; ghi lại ý tưởng bị loại | Không có lớp chặn tất định (rules hay hooks) |
| Đã phân phối thật, có version, chạy được trên nhiều harness | Bắt buộc subagent (research, grilling, implement-spec), đi ngược Opus 5.x |
| Điều kiện hoàn thành kiểm chứng được; docs thẳng thắn về điểm yếu | Cơ chế nối skill bằng "Call the Skill tool" được chính docs của họ ghi là không đáng tin cậy |
| Có skill setup chạy theo từng repo | Trigger chỉ có tiếng Anh; giới hạn 400 từ cho reviewer; danh sách user story "LONG" kích thích xu hướng viết dài |

### 4.3 multica-ai/andrej-karpathy-skills

**Đặc điểm:**
- Một skill và CLAUDE.md, tổng 371 từ, gồm 4 nguyên tắc: Think Before Coding, Simplicity First, Surgical Changes, Goal-Driven Execution.
- Cài bằng plugin, `curl` hoặc rule cho Cursor.
- Không có evals; không cập nhật từ 2026-04.

| Ưu so với vibe | Nhược so với vibe |
|---|---|
| Rẻ (371 từ); cài một lệnh; dễ nhớ | Cả 4 nguyên tắc đã có trong rules luôn nạp của vibe, nên cài cả hai là trùng |
| Có mục "How to know it's working" | "If uncertain, ask / stop" ngược với cách diễn đạt Anthropic đã kiểm nghiệm (`:1110`) và với xu hướng hỏi sớm của Sonnet 5.5 |
| Có bản cho 3 harness | Ba bản sao đồng bộ bằng tay; không ai đo hiệu quả |

**Bài học:** người dùng chọn karpathy vì cửa vào rẻ, không phải vì nội dung. Điểm yếu của vibe nằm ở chi phí để bắt đầu dùng, chứ không phải chất lượng.

### 4.4 anthropics/skills

**Đặc điểm:**
- 19 skill, chủ yếu cho tài liệu (docx, pdf, pptx, xlsx, nặng script) và sáng tạo.
- `skill-creator`: vòng eval có/không có skill, các agent grader/analyzer/comparator, tối ưu description bằng trigger eval với 40% case giữ riêng × 3 lần chạy.
- `claude-api`: hướng dẫn migration theo từng model, kèm `prompt-audit` và `harness-audit`.
- `frontend-design`: gọi tên cụ thể các mẫu cần tránh.

| Ưu so với vibe | Nhược so với vibe |
|---|---|
| Là nguồn chính thức về hành vi model, cập nhật theo từng release | Chất lượng không đều: doc-coauthoring áp quy trình cứng; pdf viết kiểu sách nấu ăn; bản thân skill-creator còn câu cũ ("pushy", in hoa) |
| Công cụ eval và trigger eval tốt nhất trong bốn repo | Không có eval nào cho chính các skill của họ |
| Script cố định cho thao tác dễ hỏng (đúng nguyên tắc ít tự do) | `run_eval.py` ghi vào `.claude/commands/` của dự án, nên chỉ chạy trên bản sao |
| Marketplace với 5 plugin; cài sẵn trên claude.ai | Phạm vi khác vibe; chỉ chồng nhau ở skill-creator và prompt-guru |

### 4.5 Bảng tổng hợp

| Tiêu chí | vibe | mattpocock | karpathy | anthropics |
|---|---|---|---|---|
| Chất lượng nội dung với model 5.5 | **Tốt**, nhưng có 4 cụm HARMFUL | Khá; có mandate subagent | Thấp (phần lớn NO-OP) | Không đều; audits xuất sắc |
| Cập nhật theo model mới | Khá (prompt-guru 2026-11-06) | Không nêu | Cũ | **Nguồn chuẩn** |
| Đo hiệu quả | **Có evals (5/16)**, chưa có arm không-skill, chưa có runner | Không | Không | Công cụ tốt, không có evals cho chính họ |
| Chặn tất định | **Có hooks và rules** (có lỗ hổng) | Không | Không | Không |
| Chi phí context | Cao (13,6k ký tự description + ~4,2k token rules) | **Thấp** | **Rất thấp** | Thấp (nạp theo nhu cầu) |
| Phân phối | Chưa có (ADR 0005 hoãn) | **Plugin chính thức, nhiều harness** | Plugin, curl, Cursor | **Marketplace** |
| Vòng học | **Capture, duyệt, evolve** | `retro` (chạy tay) | Không | Không |
| Quản trị thay đổi | **ADR, spec gate, MAINTENANCE** | SCOPE bar, out-of-scope, changesets | Không | Qua PR |

## 5. Kế hoạch nâng cấp

**Ba nguyên tắc xuyên suốt:**
1. Bản vá lỗi làm ngay.
2. Thay đổi hành vi phải có eval trước/sau. Đây là ngưỡng "lỗi quan sát được" của mattpocock cộng với cách đo của skill-creator.
3. Thứ gì code chặn được thì chuyển xuống hook hoặc test, không viết thêm văn xuôi.

### Phase 0 — Vá ngay

Không cần spec; khoảng 1–2 ngày; nhánh `fix/harness-hotfixes` từ `main`; mỗi bản vá một commit `fix(<name>): …`.

| ID | Việc | File | Kiểm chứng |
|---|---|---|---|
| 0.1 | Tạo symlink `security-audit` vào `.claude/skills/` và `.agents/skills/`; thêm pytest kiểm tra mọi `skills/*` đều được link ở cả hai nơi | `.claude/skills/`, `.agents/skills/`, `tests/` | pytest đỏ trước, xanh sau; session mới thấy `security-audit` trong danh sách |
| 0.2 | Mở rộng regex của hook: cờ tách rời (`-r -f`), đích có ngoặc kép, `$HOME`/`~/*`, interpreter ngoài `sh` (`python3`, `node`, `perl`); thêm pytest dạng bảng allow/deny gồm 4 lệnh đã xác nhận lọt và `rm -rf ./` | `hooks/security/block-dangerous-commands.py`, `tests/hooks/security/` | Test đỏ với 5 lệnh trước khi sửa; `rm -rf node_modules` vẫn được qua |
| 0.3 | Chặn đường lọt khi thiếu `python3`: bọc lệnh hook (`… \|\| exit 2`) hoặc ghi rõ khoảng hở; wire 3 hook bảo mật vào `.claude/settings.json` của repo (cần bạn quyết, xem Q3) | `hooks/security/README.md`, `.claude/settings.json` | Thử với `python3` không có trên PATH |
| 0.4 | `evolve`: chuyển `evolved_from` thành `metadata: {evolved-from: […]}` (dòng 31, 46) | `skills/evolve/SKILL.md` | `agentskills validate` trên skill mẫu |
| 0.5 | Sửa đường dẫn script của `security-audit` thành `${CLAUDE_SKILL_DIR}/scripts/check-package.py`, kèm cách chạy cho harness khác | `skills/security-audit/SKILL.md:41–42` | Chạy từ root repo |
| 0.6 | `docs-architect`: đổi `/speckit.*` thành `speckit-*`; sửa anchor §When-to-use/§Workflow; sửa H1 "Docs Engineer" | `skills/docs-architect/` | grep; đi thử từng link |
| 0.7 | Quét tài liệu lệch: AGENTS.md (feature active), ARCHITECTURE (dòng `skills/`, `commands/` đã gộp vào skills), README (thiếu evolve/instinct-review, root-cause-analyst, learned hooks), roadmap; ghi độ lệch so với ADR 0007 vào `tech-debt.md` | các file docs | Review diff |

### Phase 1 — Hạ tầng đo (`specs/003-skill-delta-evals`)

Đủ điều kiện đi Spec Kit vì ≥3 task và có contract; khoảng 1–2 tuần.

| ID | Việc | Ghi chú |
|---|---|---|
| 1.1 | Runner cho format `case.yaml` hiện có, với ma trận **{không gì / chỉ rules / rules + skill} × {`claude-opus-5-5` effort `medium`, `claude-sonnet-5-5` effort `high` và `low`} × ≥3 lần chạy**; ghi token và thời gian; lưu kết quả dạng JSON trong `skills/<name>/evals/results/` | Trước khi viết runner riêng, kiểm chứng nhận định của L3 rằng format này đã khớp `claude plugin eval`. Nếu đúng thì dùng luôn |
| 1.2 | Trigger eval cho description: chuyển thể `run_eval`/`run_loop` của skill-creator, chạy **trên bản sao tạm**; query tiếng Anh và tiếng Việt; giữ riêng 40%; ×3 | Đo trên Sonnet 5.5, vì đây là model hay bỏ qua skill |
| 1.3 | Bước analyzer: đánh dấu grader qua ở mọi arm (không phân biệt được), độ nhiễu, độ lệch chuẩn | Theo `eval-audit.md` của Anthropic |
| 1.4 | Case mới cho các kết luận chưa chắc: recall của `security-audit` (diff gài sẵn lỗi IDOR ~0,75); recall của `giving-feedback` (1 blocker + 6 lỗi nhỏ); số spawn của `parallel-agents` (so sánh 2 thư viện, kỳ vọng ≤1); `tdd` khi không có quyền commit; số vòng hỏi của `brainstorming` cho "I want to build…"; `reporting` trên Opus 5.5 có phải NO-OP không; `prompt-guru` có sinh ra lời nhắc tự kiểm chung chung không | Lấy từ mục 6 của L1, L2, L3 |
| 1.5 | Sửa grader `giving-feedback/.../05-advice-few-and-separate.md` (đang thưởng cho việc cắt bớt góp ý); xử lý grader phụ thuộc nhãn ("under must-fix") | Để delta không bị thổi phồng |
| 1.6 | Đo baseline cho toàn bộ 16 skill **trước** khi sửa nội dung ở Phase 2 | Kết quả này là mốc đối chiếu |

### Phase 2 — Chỉnh nội dung theo model 5.5

Mỗi việc chỉ merge khi có eval trước/sau từ Phase 1; có thể bắt đầu sớm với các việc đã có case.

| ID | Việc | Nguồn |
|---|---|---|
| 2.1 | **Recall:** trong `security-audit`, tách bước tìm (ghi mọi ứng viên kèm severity và confidence) khỏi bước lọc (gate và chính sách false positive ở bước sau, thêm phụ lục "Dưới ngưỡng"); bỏ câu "load FP policy first"; `security-reviewer` trả thêm danh sách dưới ngưỡng; `giving-feedback` báo mọi phát hiện kèm mức độ khi review code hoặc plan, chỉ giữ giới hạn "khoảng ba" cho bài viết của người mới | L1 #1, L2 #2, L3 #6 · `:1157` |
| 2.2 | **Delegation:** bỏ quota "2–4 agents" trong `parallel-agents`; thêm trần số spawn; reviewer subagent chỉ khi user yêu cầu, rủi ro cao hoặc là lane bảo mật; thu hẹp description; sửa mâu thuẫn giữa dòng 62 và 206. Thu hẹp trigger của `code-reviewer`/`root-cause-analyst`. Bỏ subagent review khỏi `brainstorming`. Đồng bộ quy tắc fan-out giữa `research` và `parallel-agents` | L1 #2, L3 #2 · `:1114–1138` |
| 2.3 | **Quyền commit:** `tdd`/`git-workflow` chỉ commit khi được phép (user hoặc AGENTS.md cho phép lâu dài; xem Q1); khi không commit thì giữ bằng chứng red/green bằng output và `git diff --stat`; xử lý chuyện squash xóa bằng chứng | L1 #3 |
| 2.4 | **Phỏng vấn:** thu hẹp trigger của `brainstorming` về yêu cầu brainstorm/design rõ ràng; gom các câu hỏi độc lập thành một lượt, đánh số, kèm đề xuất mặc định (học "frontier" của grilling); bỏ "Non-negotiable" và "Don't stop early"; sửa câu readback trong `communication.md:53–59` | L2 #4, L3 · `:1110` |
| 2.5 | **prompt-guru:** sửa nguyên tắc 6 (thay "go beyond the basics" bằng nêu phạm vi và gọi tên mẫu cần tránh) và nguyên tắc 9 (lệnh kiểm tra chạy được thay cho tự kiểm chung chung); bổ sung 12 điểm a–l vào `provider-claude.md`; `skills-authoring.md` dùng nhóm ý định thay cho liệt kê cụm từ; thêm keep-list vào bước nén | L1 #4, L5 #4 |
| 2.6 | **Rules:** chuyển `rules/README.md` ra `docs/reference/rules.md` (để không luôn nạp); thêm vào TS pack "codebase đã có quy ước thì quy ước đó thắng"; đổi "read that first" thành "(already loaded)"; chốt rule về comment (Q5); sau cùng mới cắt phần trùng system prompt Claude Code | L3 #5 |
| 2.7 | **Mâu thuẫn nhỏ:** `tdd:177` với rule of three; `git-workflow:73–76` chỉ áp cho thao tác sửa lịch sử; `debugging:156` mặc định quay lại Phase 2 tại chỗ; FP #13 và Mode C trong `security-audit` | L1 #5 |
| 2.8 | **Cắt NO-OP chỉ khi eval cho thấy không giảm:** Phase 2 của `debugging`; body của `reporting`; con số gợi ý trong `research`. Sonnet 5.5 ở effort `low` phải giữ nguyên pass rate | L1 #7, L2 |

### Phase 3 — Cách skill được chọn và ngân sách context

| ID | Việc | Ghi chú |
|---|---|---|
| 3.1 | Viết lại description chỉ còn **nhóm ý định và trigger tiếng Việt**, ≤500–700 ký tự; chuyển phần phương pháp vào body; trigger eval (1.2) không được giảm | Mục tiêu: 13,6k còn khoảng 7k ký tự |
| 3.2 | **Trục user-gọi/model-gọi:** `evolve` và `instinct-review` thành user-only. `disable-model-invocation` không hợp lệ theo spec (skills-ref 0.1.1 từ chối), nên adapter của `002` sinh trường này cho target Claude Code; skill canonical giữ đúng spec | Gắn với nhánh `002-harness-adapters` (ADR 0004) |
| 3.3 | Dùng các trường mới của Claude Code qua adapter khi có lợi đã đo được: `when_to_use`, `paths` (cho `coding-style` theo ngôn ngữ), `${CLAUDE_SKILL_DIR}`, `effort: medium` cho các agent research | Cũng qua adapter |
| 3.4 | Kiểm tra trong CI: mỗi description ≤1.024 ký tự, tổng ≤ ngân sách đặt ra, `skills/*` được link đủ (gộp với 0.1) | Ngăn tái phát |

### Phase 4 — Phân phối

Cần ADR 0012 thay điều khoản "không manifest" của ADR 0005; làm sau hoặc cùng adapter `002`.

| ID | Việc |
|---|---|
| 4.1 | ADR 0012: phát hành dạng Claude Code plugin: `.claude-plugin/plugin.json` (mảng `skills`), `marketplace.json`, `hooks/hooks.json` dùng `${CLAUDE_PLUGIN_ROOT}`. Rules không đóng gói được trong plugin, nên chọn một trong hai: SessionStart hook in `rules/common` (mất `paths`) hoặc chuyển pack ngôn ngữ thành skill có `paths` |
| 4.2 | Kiểm chứng trước khi phát hành: plugin có tìm thấy agent nằm trong thư mục con (`agents/research/…`) không; `skills:` preload có phân giải được tên có namespace (`vibe:research`) không |
| 4.3 | "Cửa vào" ≤400 từ (phạm vi, chọn phương án đơn giản nhất, chỉ hỏi khi các cách hiểu khác nhau, kiểm tra khớp với điều khẳng định), chỉ làm sau khi eval cho thấy rules luôn nạp thực sự đem lại gì |
| 4.4 | Codex: `vibe sync` **copy** chứ không symlink (Codex bỏ qua symlink, theo ADR 0002 của mattpocock); AGENTS.md cho Codex phải mang rules, vì hiện Codex không nhận rule nào |
| 4.5 | Mỗi skill thêm mục "It's working if" (tín hiệu kiểm chứng được) vào MAINTENANCE.md, dùng lại làm grader |

### Phase 5 — Quản trị lâu dài

| ID | Việc |
|---|---|
| 5.1 | CONTRIBUTING: muốn đổi skill hoặc rule phải có **lỗi quan sát được hoặc eval case đỏ**; thêm `docs/out-of-scope/` ghi ý tưởng bị loại kèm lý do |
| 5.2 | Mỗi lần ra model mới: chạy `/claude-api prompt-audit` và `harness-audit` trên vibe (không fork), lưu báo cáo có ngày vào `docs/reference/`; thêm lint CI ở mức cảnh báo cho các tín hiệu PA 1a/1b/1d (không chặn, vì 27 kết quả grep hiện nay đều là văn bản meta) |
| 5.3 | `evolve`: bài học máy móc thì chuyển thành hook, lint hoặc test, không thành văn xuôi (học quy tắc phân luồng của `retro`) |
| 5.4 | Chuyển văn xuôi chặn được thành hook: chặn `Co-Authored-By` khi `git commit` (phiên này đã thấy reminder của harness bảo thêm dòng đó, ngược CLAUDE.md của bạn); `ask` khi sửa ADR; `PreSkillShellCommand` cho skill bên thứ ba |
| 5.5 | Cân nhắc gộp `academic-researcher` vào `web-researcher` (ADR mới thay ADR 0006 §1) |

### Thứ tự thực hiện và quan hệ với nhánh 002

1. **Phase 0** trên `fix/harness-hotfixes`, merge vào `main`.
2. Quay lại `002-harness-adapters` (`git stash pop`), rebase lên `main`. Adapter của 002 là nơi đặt 3.2, 3.3 và một phần 4.4.
3. **Phase 1** thành feature `003` sau khi 002 xong, hoặc song song nếu bạn muốn. Hai phần này không đụng cùng file: 003 nằm ở `skills/*/evals/` và `tests/`, còn 002 nằm ở `packages/harness/`.
4. **Phase 2–3** chạy theo kết quả eval, mỗi skill một PR `fix(<name>): …`.
5. **Phase 4** sau ADR 0012. **Phase 5** làm dần, bắt đầu từ 5.1 và 5.2.

**Effort cho từng loại việc:**
- Lane phán đoán hoặc audit: `high`.
- Trích xuất, kiểm kê, chạy eval: `medium`.
- Eval chạy ở effort mặc định của từng model, thêm một arm Sonnet `low` để soi các lỗi được ghi nhận ở effort đó.
- Không dùng `xhigh`/`max` khi chưa đo được lợi ích.

## 6. Quyết định cần bạn chốt

| # | Câu hỏi | Đề xuất của tôi |
|---|---|---|
| Q1 | Repo này có cho phép commit lâu dài để `tdd` commit test trước không? | Có: ghi sự cho phép vào AGENTS.md cho repo vibe; skill canonical vẫn viết theo dạng "nếu được phép" |
| Q2 | Thay điều khoản phân phối của ADR 0005 ngay, hay chờ số đo của Phase 1? | Chờ Phase 1 và adapter 002; dùng các phát hiện về phân phối của mattpocock làm đầu vào cho ADR |
| Q3 | Wire 3 hook bảo mật vào `.claude/settings.json` của repo? | Có, sau khi xong 0.2 và có test (nếu không thì có thể chặn nhầm lệnh khi làm việc) |
| Q4 | Gộp hai agent research? | Hoãn; chỉ làm nếu eval research cho thấy kết quả tương đương |
| Q5 | Rule về comment: giữ "link spec/issue trong comment" hay theo Anthropic "comment chỉ nêu ràng buộc"? | Theo Anthropic; link nằm trong commit hoặc PR |

## 7. Không áp dụng (và lý do)

- **Thay Spec Kit bằng to-spec/to-tickets/implement-spec:** trái constitution và spec gate của vibe.
- **"If uncertain, ask", "bias toward caution" (karpathy) và hỏi từng câu một:** ngược với cách diễn đạt đã kiểm nghiệm (`:1110`) và với xu hướng hỏi sớm của Sonnet 5.5.
- **Bắt buộc subagent, quy tắc "luôn dùng context mới" cho mọi subagent, giới hạn số từ của reviewer:** ngược với Opus 5.x; cách vibe phân biệt fork với fresh chính xác hơn.
- **Fork `claude-api`/`prompt-audit`/`harness-audit` vào vibe:** Anthropic chỉnh lại chúng mỗi release, nên bản fork sẽ cũ dần; nên chạy chúng chứ không copy.
- **Tinh chỉnh bằng cảm giác, không có eval** (writing-for-agents của mattpocock), và **cổng bắt buộc xác nhận seam trong tdd:** cổng này làm treo các lượt chạy không có người.
- **Cấm em-dash và các quy ước giọng văn khác:** không đổi hành vi model mà gây xáo trộn toàn repo.
