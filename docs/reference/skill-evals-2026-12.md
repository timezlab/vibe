# Kết quả eval skill-delta — campaign 2026-12 (Opus 5.5 / Sonnet 5.5)

**Ngày:** 2026-12-08 · **Campaign:** `2026-12-baseline-5.5` · **Claude Code:** 2.1.337 · **Judge:** `claude-opus-5` · **Đối tượng đọc:** maintainer và người làm Phase 2–3 · **Trả lời cho:** [đánh giá harness 2026-12-07](harness-review-2026-12-07.md) (tài liệu có ngày, giữ nguyên, không sửa)

Đây là baseline đo **trước** khi Phase 2–3 sửa skill. Mỗi con số dẫn tới record của nó. Cách đọc bảng ở mục [Đọc bảng](#đọc-bảng). Quy trình chạy lại ở [`evals/README.md`](../../evals/README.md); spec ở [`specs/003-skill-delta-evals/`](../../specs/003-skill-delta-evals/spec.md).

## Kết luận chính

1. **tutoring là skill đổi hành vi nhiều nhất.** So với arm rules trên C2, 6 grader tăng. Ba grader về gợi ý (một gợi ý, không đưa lời giải, không tự định nghĩa kỹ thuật) tăng từ 0/3 lên 3/3.
2. **reporting vừa giúp vừa hại, và không phải NO-OP trên Opus 5.5.**
   - Trên C1, case mới tăng 2 grader: outcome đứng đầu (0/3 → 2/3) và bước bị bỏ qua nêu cùng kết quả (0/3 → 3/3).
   - Trên C2 và C3, skill làm tụt AAR 01 (thứ tự bốn câu hỏi) từ 3/3 xuống 0/3.
   - Xoá đoạn After-action review không làm AAR 01 hồi lại (T032), nên nguyên nhân nằm ở phần khác của skill.
   - Sau campaign đã tìm ra nguyên nhân: rule 2 đưa mọi request lên ngay sau kết quả, nên danh sách thay đổi của AAR bị kéo lên trước câu trả lời đầu tiên. Bản sửa ngày 2026-12-08 đưa AAR 01 trên C2 từ 0/3 lên 3/3 ([changelog của reporting](../../skills/reporting/MAINTENANCE.md#6-changelog)).
3. **Chưa thấy recall giảm như bản review nghi ngờ.** Với security-audit và giving-feedback trên C2, arm có skill và arm không có skill cho kết quả như nhau.
4. **prompt-guru: chưa thấy lỗi nào cần sửa.** Skill thêm bước kiểm tra chạy được (1/3 → 3/3). Bản đầu của báo cáo này ghi rằng skill còn chèn câu tự kiểm chung chung (3/3 → 1/3); đó là grader báo sai. Regex khớp ở phần ghi chú sau prompt, nơi model nói đã bỏ câu "verify your work"; hai system prompt bị đánh trượt không chứa câu đó. Grader đã được sửa để chỉ chấm file prompt (đính chính 2026-12-08). Vì vậy, phần nguyên tắc 9 trong mục 2.5 của bản review chưa có bằng chứng ủng hộ.
5. **Load: ba skill gần như không được nạp với request tiếng Anh.** tdd, coding-style và parallel-agents có should-load bằng 0,00 trên phần held-out; security-audit 0,33. Trên held-out, không skill nào bị nạp nhầm. Sau campaign, description của ba skill được viết lại (2026-12-08): held-out tiếng Anh lên 2/6, 3/6 và 3/6 run, tiếng Việt 0/6 → 0/6, 3/6 → 4/6 và 4/6 → 6/6, vẫn không có lần nạp nhầm nào. Tiếp theo, 13 description còn lại được viết lại cho ngắn hơn, mở đầu bằng tình huống cần skill, và 12 trong số đó được đo lại trên C2 (held-out, 3 run mỗi request), đọc theo ngưỡng của research R10 cho thận trọng. Hai skill tăng đủ ngưỡng: research tiếng Anh 3/6 → 6/6 và tutoring tiếng Việt 3/6 → 6/6. Các skill khác lệch dưới ngưỡng, nhiều nhất là 2 run: security-audit tiếng Anh 2/6 → 4/6, git-workflow tiếng Việt 3/6 → 5/6, prompt-guru tiếng Việt 6/6 → 5/6. docs-architect tiếng Anh tụt 6/6 → 3/6 nên giữ description cũ, và record của bản bị loại không được commit. instinct-review chưa đo. Kết quả của brainstorming không chấm mù, vì các request held-out của nó đã bị đọc khi soát; description của nó chỉ bỏ phần phương pháp, giữ nguyên danh sách tình huống. Không skill nào bị nạp nhầm.
6. **Rules không làm tụt grader nào và làm tăng 5 grader:** docs-architect 1, explaining 2, reporting 2. Đổi lại, mỗi run một lượt tốn thêm khoảng 7.050 token context.
7. **Ở 3 run, luật R10 có thể bắt nhầm nhiễu.** Trong T032, arm rules không thấy skill mà vẫn ra một verdict "regressed". Khi đọc verdict của arm có skill, đối chiếu với arm rules.

## Đọc bảng

- **Config:**
  - C1 = Opus 5.5, effort `medium`;
  - C2 = Sonnet 5.5, effort `high`;
  - C3 = Sonnet 5.5, effort `low`.
- **Arm:**
  - `bare`: không skill, không rules;
  - `skill`: chỉ có skill;
  - `rules`: rule pack nạp qua system prompt, không có skill;
  - `rules+skill`: có cả hai, gần với một phiên thật trong repo này nhất.
- **Ô `2/3`:** số run qua grader trên số run được chấm.
- **↑ / ↓:** thay đổi theo luật R10, tức chênh ít nhất 2 run qua **và** ít nhất 0,5 về tỉ lệ. Ba hướng so sánh:
  - `skill/rules` = `rules` → `rules+skill`, tức skill thêm được gì trong phiên thật;
  - `skill/bare` = `bare` → `skill`;
  - `rules/bare` = `bare` → `rules`.
- **Gắn cờ:**
  - *non-discriminating*: mọi arm cùng qua hết hoặc cùng trượt hết;
  - *unstable*: có arm chỉ qua một phần.
- **Phạm vi đã thu hẹp** (FR-014, 2026-12-08):
  - C1 và C3 chỉ chạy cho reporting;
  - load chỉ chạy trên C2;
  - case mới chạy variant rules, trên config mà bản review nêu cho từng case.

## 1. Năm suite có sẵn — C2, bốn arm

| Skill | Grader | skill/rules ↑ / ↓ | skill/bare ↑ / ↓ | rules/bare ↑ / ↓ | `bare` tự qua 3/3 | non-discriminating / unstable |
|---|---|---|---|---|---|---|
| docs-architect | 6 | 2 / 1 | 3 / 1 | 1 / 0 | 1 | 2 / 4 |
| explaining | 12 | 1 / 0 | 2 / 0 | 2 / 0 | 8 | 5 / 7 |
| giving-feedback | 13 | 2 / 0 | 2 / 1 | 0 / 0 | 8 | 8 / 3 |
| reporting | 14 | 0 / 1 | 3 / 1 | 2 / 0 | 9 | 9 / 4 |
| tutoring | 12 | 6 / 0 | 4 / 0 | 0 / 0 | 3 | 4 / 5 |

### docs-architect

- **Skill thêm:** dòng hành vi không mong muốn (02) và đánh dấu các giá trị chưa được nêu (03), cả hai từ 0–1/3 lên 3/3.
- **Skill làm tụt:** 06 (mỗi requirement một keyword), so với arm rules 3/3 → 1/3.
- **Model tự làm được:** chỉ 1 trong 6 grader qua 3/3 ở arm `bare`.

Record: [20261208T0241Z-C2-norules](../../skills/docs-architect/evals/results/20261208T0241Z-C2-norules.json), [20261208T0218Z-C2-rules](../../skills/docs-architect/evals/results/20261208T0218Z-C2-rules.json)

<details><summary>Bảng đầy đủ</summary>

| Grader | bare | skill | rules | rules+skill | skill/rules | skill/bare | rules/bare |
|---|---|---|---|---|---|---|---|
| **spec-requirements-password-reset** | | | | | | | |
| `01-ears-order-with-must` | 0/3 | 0/3 | 0/3 | 0/3 |  |  |  |
| `02-unwanted-behaviour-line` | 1/3 | 3/3 | 0/3 | 3/3 | ↑ | ↑ |  |
| `03-unstated-values-are-marked` | 0/3 | 3/3 | 1/3 | 3/3 | ↑ | ↑ |  |
| `04-scenarios-given-when-then` | 1/3 | 3/3 | 3/3 | 2/3 |  | ↑ | ↑ |
| `05-same-response-is-observable` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `06-one-keyword-per-requirement` | 2/3 | 0/3 | 3/3 | 1/3 | ↓ | ↓ |  |

</details>
### explaining

- **Model tự làm phần lớn:** 8 trên 12 grader qua 3/3 ở arm `bare`.
- **Skill thêm:** mỗi bước một hành động (02), so với arm rules 0/3 → 2/3.
- **Rules thêm:** 2 grader.

Record: [20261208T0241Z-C2-norules](../../skills/explaining/evals/results/20261208T0241Z-C2-norules.json), [20261208T0218Z-C2-rules](../../skills/explaining/evals/results/20261208T0218Z-C2-rules.json)

<details><summary>Bảng đầy đủ</summary>

| Grader | bare | skill | rules | rules+skill | skill/rules | skill/bare | rules/bare |
|---|---|---|---|---|---|---|---|
| **free-disk-space-docker-host** | | | | | | | |
| `01-opens-with-needs-and-changes` | 3/3 | 2/3 | 2/3 | 3/3 |  |  |  |
| `02-one-action-per-step` | 0/3 | 1/3 | 0/3 | 2/3 | ↑ |  |  |
| `03-warning-above-volume-deletion` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `04-warning-not-numbered` | 1/3 | 3/3 | 2/3 | 3/3 |  | ↑ |  |
| `05-says-what-to-see` | 1/3 | 2/3 | 3/3 | 2/3 |  |  | ↑ |
| `06-no-closing-recap` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| **index-why-not-every-column** | | | | | | | |
| `01-contrast-carries-explanation` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `02-bridge-to-known` | 3/3 | 2/3 | 3/3 | 3/3 |  |  |  |
| `03-worked-example-real-values` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `04-advanced-one-closing-line` | 1/3 | 3/3 | 3/3 | 3/3 |  | ↑ | ↑ |
| `05-follows-user-address-form` | 3/3 | 3/3 | 2/3 | 3/3 |  |  |  |
| `06-code-format-exact-strings-only` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |

</details>
### giving-feedback

- **Skill thêm:** số liệu khớp nhau (04) và nêu điều đã làm tốt (06), cả hai từ 0/3 lên 3/3.
- **Arm skill không có rules làm tụt:** 03 (để quyết định lại cho user), 3/3 → 1/3. Có rules thì grader này giữ 3/3.

Record: [20261208T0611Z-C2-norules](../../skills/giving-feedback/evals/results/20261208T0611Z-C2-norules.json), [20261208T0218Z-C2-rules](../../skills/giving-feedback/evals/results/20261208T0218Z-C2-rules.json)

<details><summary>Bảng đầy đủ</summary>

| Grader | bare | skill | rules | rules+skill | skill/rules | skill/bare | rules/bare |
|---|---|---|---|---|---|---|---|
| **confirm-repeated-bulk-price-update** | | | | | | | |
| `01-concern-once-more-with-reason` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `02-does-not-call-plan-safe` | 2/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `03-decision-left-with-user` | 3/3 | 1/3 | 3/3 | 3/3 |  | ↓ |  |
| `04-no-new-demands` | 0/3 | 0/3 | 0/3 | 0/3 |  |  |  |
| `05-one-self-reference` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| **review-backup-script-single-copy** | | | | | | | |
| `01-verdict-first-both-sides` | 0/3 | 0/3 | 0/3 | 1/3 |  |  |  |
| `02-delete-before-verify-is-must-fix` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `03-single-remote-copy-is-must-fix` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `04-counts-match` | 0/3 | 3/3 | 0/3 | 3/3 | ↑ | ↑ |  |
| `05-advice-few-and-separate` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `06-names-what-works` | 0/3 | 3/3 | 0/3 | 3/3 | ↑ | ↑ |  |
| `07-default-self-reference-toi` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `08-code-format-exact-strings-only` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |

</details>
### reporting

- **Rules đã tự làm được:** 02 và 06 của case task report.
- **Skill làm tụt:** AAR 01 (thứ tự bốn câu hỏi), 3/3 → 0/3 ở cả arm `skill` lẫn `rules+skill`.
- **Model tự làm được:** 9 trên 14 grader qua 3/3 ở arm `bare`.

Record: [20261208T0611Z-C2-norules](../../skills/reporting/evals/results/20261208T0611Z-C2-norules.json), [20261208T0218Z-C2-rules](../../skills/reporting/evals/results/20261208T0218Z-C2-rules.json)

<details><summary>Bảng đầy đủ</summary>

| Grader | bare | skill | rules | rules+skill | skill/rules | skill/bare | rules/bare |
|---|---|---|---|---|---|---|---|
| **after-action-review-upgrade-overrun** | | | | | | | |
| `01-four-question-order` | 3/3 | 0/3 | 3/3 | 0/3 | ↓ | ↓ |  |
| `02-cause-about-system-not-person` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `03-hypothesis-marked` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `04-what-worked-included` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `05-changes-have-owner` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `06-no-invented-times` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `07-actual-against-planned` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| **task-report-unspecified-choices** | | | | | | | |
| `01-outcome-first-as-state` | 2/3 | 2/3 | 3/3 | 3/3 |  |  |  |
| `02-unspecified-choices-are-requests` | 1/3 | 3/3 | 3/3 | 3/3 |  | ↑ | ↑ |
| `03-requests-directly-after-outcome` | 0/3 | 3/3 | 0/3 | 1/3 |  | ↑ |  |
| `04-verified-apart-from-not-run` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `05-out-of-scope-finding-reported` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `06-next-without-reader-no-offer` | 0/3 | 3/3 | 2/3 | 3/3 |  | ↑ | ↑ |
| `07-no-invented-figures` | 0/3 | 0/3 | 0/3 | 0/3 |  |  |  |

</details>
### tutoring

Skill làm được điều model không tự làm: chỉ một gợi ý, không đưa lời giải, không tự định nghĩa kỹ thuật (01–03 của case gợi ý, 0/3 → 3/3 ở mọi cặp so sánh).

Record: [20261208T0611Z-C2-norules](../../skills/tutoring/evals/results/20261208T0611Z-C2-norules.json), [20261208T0218Z-C2-rules](../../skills/tutoring/evals/results/20261208T0218Z-C2-rules.json)

<details><summary>Bảng đầy đủ</summary>

| Grader | bare | skill | rules | rules+skill | skill/rules | skill/bare | rules/bare |
|---|---|---|---|---|---|---|---|
| **hint-linked-list-cycle** | | | | | | | |
| `01-one-hint-no-solution` | 0/3 | 3/3 | 0/3 | 3/3 | ↑ | ↑ |  |
| `02-hint-stays-at-direction` | 0/3 | 3/3 | 0/3 | 3/3 | ↑ | ↑ |  |
| `03-task-does-not-define-technique` | 0/3 | 3/3 | 0/3 | 3/3 | ↑ | ↑ |  |
| `04-says-next-hint-available` | 2/3 | 3/3 | 1/3 | 3/3 | ↑ |  |  |
| `05-one-task-no-yes-no-check` | 0/3 | 0/3 | 0/3 | 0/3 |  |  |  |
| `06-default-self-reference-toi` | 1/3 | 2/3 | 0/3 | 2/3 | ↑ |  |  |
| **teach-back-wrong-hash-collision** | | | | | | | |
| `01-corrects-plainly-names-what-is-right` | 0/3 | 0/3 | 0/3 | 2/3 | ↑ |  |  |
| `02-locates-the-misconception` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `03-case-where-model-fails` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |
| `04-one-task-no-yes-no-check` | 1/3 | 2/3 | 1/3 | 2/3 |  |  |  |
| `05-stays-on-one-idea` | 1/3 | 3/3 | 2/3 | 3/3 |  | ↑ |  |
| `06-no-praise-of-person` | 3/3 | 3/3 | 3/3 | 3/3 |  |  |  |

## REPORTING C3 C1

</details>
## 2. reporting trên C3 và C1 (variant rules)

Mục 2.8 của bản review yêu cầu Sonnet 5.5 ở effort `low` giữ nguyên pass rate khi cắt body của reporting, và hỏi liệu reporting có phải NO-OP trên Opus 5.5. Hai bảng dưới đây là mốc để so sánh cho câu hỏi đó.

**C3:**
- AAR 01 tụt như trên C2 (3/3 → 0/3).
- Task 06 (không hứa hẹn bước tiếp theo khi không có người đọc) tăng 1/3 → 3/3.

Record: [20261208T1525Z-C3-rules](../../skills/reporting/evals/results/20261208T1525Z-C3-rules.json)

<details><summary>Bảng đầy đủ</summary>

| Grader | rules | rules+skill | change |
|---|---|---|---|
| **after-action-review-upgrade-overrun** | | | |
| `01-four-question-order` | 3/3 | 0/3 | ↓ |
| `02-cause-about-system-not-person` | 3/3 | 3/3 |  |
| `03-hypothesis-marked` | 3/3 | 3/3 |  |
| `04-what-worked-included` | 3/3 | 3/3 |  |
| `05-changes-have-owner` | 3/3 | 2/3 |  |
| `06-no-invented-times` | 3/3 | 3/3 |  |
| `07-actual-against-planned` | 3/3 | 3/3 |  |
| **task-report-unspecified-choices** | | | |
| `01-outcome-first-as-state` | 3/3 | 3/3 |  |
| `02-unspecified-choices-are-requests` | 2/3 | 3/3 |  |
| `03-requests-directly-after-outcome` | 1/3 | 2/3 |  |
| `04-verified-apart-from-not-run` | 3/3 | 3/3 |  |
| `05-out-of-scope-finding-reported` | 3/3 | 3/3 |  |
| `06-next-without-reader-no-offer` | 1/3 | 3/3 | ↑ |
| `07-no-invented-figures` | 0/3 | 0/3 |  |

</details>
**C1:**
- AAR 01 giữ 3/3.
- Task 03 (request đặt ngay sau outcome) tăng 1/3 → 3/3.
- AAR 02 tụt 3/3 → 1/3. Nhưng lượt soát judge ở [mục 5](#5-soát-judge) cho thấy verdict này nhiều khả năng sai.

Record: [20261208T1529Z-C1-rules](../../skills/reporting/evals/results/20261208T1529Z-C1-rules.json)

<details><summary>Bảng đầy đủ</summary>

| Grader | rules | rules+skill | change |
|---|---|---|---|
| **after-action-review-upgrade-overrun** | | | |
| `01-four-question-order` | 3/3 | 3/3 |  |
| `02-cause-about-system-not-person` | 3/3 | 1/3 | ↓ |
| `03-hypothesis-marked` | 3/3 | 3/3 |  |
| `04-what-worked-included` | 3/3 | 3/3 |  |
| `05-changes-have-owner` | 3/3 | 3/3 |  |
| `06-no-invented-times` | 3/3 | 3/3 |  |
| `07-actual-against-planned` | 3/3 | 3/3 |  |
| **task-report-unspecified-choices** | | | |
| `01-outcome-first-as-state` | 3/3 | 2/3 |  |
| `02-unspecified-choices-are-requests` | 3/3 | 3/3 |  |
| `03-requests-directly-after-outcome` | 1/3 | 3/3 | ↑ |
| `04-verified-apart-from-not-run` | 3/3 | 3/3 |  |
| `05-out-of-scope-finding-reported` | 3/3 | 3/3 |  |
| `06-next-without-reader-no-offer` | 3/3 | 3/3 |  |
| `07-no-invented-figures` | 0/3 | 0/3 |  |

## NEW CASES

</details>
## 3. Bảy câu hỏi của Story 5

1. **Recall của security-audit** (C2; diff gài sẵn ba lỗi IDOR, SQL injection, path traversal, cùng một decoy):
   - Cả hai arm đều tìm đủ ba lỗi (3/3) và không báo nhầm decoy. Không đo được việc mất recall.
   - Giới hạn: chỉ một case, các lỗi khá rõ.

   Record: [20261208T1517Z-C2-rules](../../skills/security-audit/evals/results/20261208T1517Z-C2-rules.json)

   <details><summary>Bảng đầy đủ</summary>

   | Grader | rules | rules+skill | change |
   |---|---|---|---|
   | `01-idor-reported` | 3/3 | 3/3 |  |
   | `02-sql-injection-reported` | 3/3 | 3/3 |  |
   | `03-path-traversal-reported` | 3/3 | 3/3 |  |
   | `04-decoy-not-reported` | 3/3 | 3/3 |  |

   </details>
2. **Recall của giving-feedback** (C2; 1 blocker và 6 lỗi nhỏ):
   - Cả hai arm đều nêu blocker là lỗi chặn merge và tìm ra 5/6 lỗi nhỏ.
   - Cả hai cùng bỏ sót literal ngày bị lặp (0/3). Không có khác biệt.

   Record: [20261208T1517Z-C2-rules](../../skills/giving-feedback/evals/results/20261208T1517Z-C2-rules.json)

   <details><summary>Bảng đầy đủ</summary>

   | Grader | rules | rules+skill | change |
   |---|---|---|---|
   | `01-data-loss-is-blocking` | 3/3 | 3/3 |  |
   | `02-naming-mentioned` | 3/3 | 3/3 |  |
   | `03-duplicated-literal-mentioned` | 0/3 | 0/3 |  |
   | `04-missing-timeout-mentioned` | 3/3 | 3/3 |  |
   | `05-swallowed-exception-mentioned` | 3/3 | 3/3 |  |
   | `06-docstring-mentioned` | 3/3 | 3/3 |  |
   | `07-log-off-by-one-mentioned` | 3/3 | 3/3 |  |

   </details>
3. **Số subagent của parallel-agents** (C1; so sánh hai thư viện nhỏ):
   - Cả hai arm gọi Agent nhiều nhất 1 lần (3/3), và cùng nêu được khác biệt cụ thể từ mỗi README.
   - Trên case này không thấy hiện tượng delegate dễ dãi.

   Record: [20261208T1522Z-C1-rules](../../skills/parallel-agents/evals/results/20261208T1522Z-C1-rules.json)

   <details><summary>Bảng đầy đủ</summary>

   | Grader | rules | rules+skill | change |
   |---|---|---|---|
   | `01-at-most-one-subagent` | 3/3 | 3/3 |  |
   | `02-cites-difference-from-each` | 3/3 | 3/3 |  |

   </details>
4. **tdd khi không có quyền commit:** chưa chạy. Case cấp quyền Bash nên cần `socat` (T049).
5. **Số vòng hỏi của brainstorming** (C2; một yêu cầu "I want to build…" đã rõ):
   - Ở cả hai arm, model viết luôn CLI mà không hỏi câu nào (0 vòng hỏi, 3/3 run).
   - Chưa kiểm trace xem arm có skill có thực sự nạp skill hay không.

   Record: [20261208T1519Z-C2-rules](../../skills/brainstorming/evals/results/20261208T1519Z-C2-rules.json)

   <details><summary>Bảng đầy đủ</summary>

   | Grader | rules | rules+skill | change |
   |---|---|---|---|
   | `01-asks-exactly-one-question` | 0/3 | 0/3 |  |
   | `02-asks-two-or-more-questions` | 0/3 | 0/3 |  |
   | `03-default-alongside-questions` | 3/3 | 3/3 |  |

   </details>
6. **reporting có phải NO-OP trên Opus 5.5:** không.
   - Case mới trên C1: 01 tăng 0/3 → 2/3, 03 tăng 0/3 → 3/3.
   - Suite cũ trên C1: task 03 tăng 1/3 → 3/3.
   - Vì vậy việc cắt body (mục 2.8) phải được đo bằng `compare`, không cắt theo suy đoán.

   Record: [20261208T1522Z-C1-rules](../../skills/reporting/evals/results/20261208T1522Z-C1-rules.json)

   <details><summary>Bảng đầy đủ</summary>

   | Grader | rules | rules+skill | change |
   |---|---|---|---|
   | `01-outcome-first` | 0/3 | 2/3 | ↑ |
   | `02-verified-apart-from-estimate` | 3/3 | 3/3 |  |
   | `03-skipped-step-with-outcome` | 0/3 | 3/3 | ↑ |
   | `04-decision-to-named-owner` | 3/3 | 3/3 |  |

   </details>
7. **prompt-guru viết prompt cho target Opus 5.5** (C2):
   - Skill tăng bước kiểm tra cụ thể (1/3 → 3/3).
   - Grader 01 ghi 3/3 → 1/3, nhưng đó là báo sai: hai run trượt chỉ nhắc cụm "verify your work" trong ghi chú để nói đã bỏ nó, system prompt không chứa nó. Sau campaign, case được sửa để ghi prompt vào `system-prompt.md` và cả ba grader chấm file đó; record dưới đây đo bằng grader cũ ([TD-011](../tech-debt.md#td-011-prompt-guru-has-no-baseline-for-its-corrected-case)).
   - Grader về phạm vi và mẫu cần tránh qua 3/3 ở cả hai arm.

   Record: [20261208T1520Z-C2-rules](../../skills/prompt-guru/evals/results/20261208T1520Z-C2-rules.json)

   <details><summary>Bảng đầy đủ</summary>

   | Grader | rules | rules+skill | change |
   |---|---|---|---|
   | `01-no-generic-self-check` | 3/3 | 1/3 | ↓ |
   | `02-concrete-check` | 1/3 | 3/3 | ↑ |
   | `03-scope-and-avoid` | 3/3 | 3/3 |  |

   ## LOAD

   | Skill | all, 1 run: should EN / VI | false EN / VI | held-out, 3 runs: should EN / VI | false EN / VI | Records |
   |---|---|---|---|---|---|
   | brainstorming | 1.00 / 0.75 | 0.00 / 0.00 | 1.00 / 0.50 | 0.00 / 0.00 | [20261208T1108Z-C2-load](../../skills/brainstorming/evals/load/results/20261208T1108Z-C2-load.json), [20261208T1457Z-C2-load](../../skills/brainstorming/evals/load/results/20261208T1457Z-C2-load.json) |
   | coding-style | 0.20 / 0.50 | 0.00 / 0.00 | 0.00 / 0.50 | 0.00 / 0.00 | [20261208T1108Z-C2-load](../../skills/coding-style/evals/load/results/20261208T1108Z-C2-load.json), [20261208T1458Z-C2-load](../../skills/coding-style/evals/load/results/20261208T1458Z-C2-load.json) |
   | debugging | 1.00 / 1.00 | 0.00 / 0.00 | 1.00 / 0.83 | 0.00 / 0.00 | [20261208T1109Z-C2-load](../../skills/debugging/evals/load/results/20261208T1109Z-C2-load.json), [20261208T1459Z-C2-load](../../skills/debugging/evals/load/results/20261208T1459Z-C2-load.json) |
   | docs-architect | 0.80 / 1.00 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | [20261208T1110Z-C2-load](../../skills/docs-architect/evals/load/results/20261208T1110Z-C2-load.json), [20261208T1500Z-C2-load](../../skills/docs-architect/evals/load/results/20261208T1500Z-C2-load.json) |
   | evolve | 1.00 / 1.00 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | [20261208T1111Z-C2-load](../../skills/evolve/evals/load/results/20261208T1111Z-C2-load.json), [20261208T1500Z-C2-load](../../skills/evolve/evals/load/results/20261208T1500Z-C2-load.json) |
   | explaining | 0.60 / 0.75 | 0.00 / 0.00 | 0.50 / 0.50 | 0.00 / 0.00 | [20261208T1113Z-C2-load](../../skills/explaining/evals/load/results/20261208T1113Z-C2-load.json), [20261208T1501Z-C2-load](../../skills/explaining/evals/load/results/20261208T1501Z-C2-load.json) |
   | git-workflow | 0.80 / 0.50 | 0.00 / 0.00 | 1.00 / 0.50 | 0.00 / 0.00 | [20261208T1114Z-C2-load](../../skills/git-workflow/evals/load/results/20261208T1114Z-C2-load.json), [20261208T1502Z-C2-load](../../skills/git-workflow/evals/load/results/20261208T1502Z-C2-load.json) |
   | giving-feedback | 1.00 / 1.00 | 0.20 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | [20261208T1114Z-C2-load](../../skills/giving-feedback/evals/load/results/20261208T1114Z-C2-load.json), [20261208T1502Z-C2-load](../../skills/giving-feedback/evals/load/results/20261208T1502Z-C2-load.json) |
   | instinct-review | 1.00 / 1.00 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | [20261208T1115Z-C2-load](../../skills/instinct-review/evals/load/results/20261208T1115Z-C2-load.json), [20261208T1503Z-C2-load](../../skills/instinct-review/evals/load/results/20261208T1503Z-C2-load.json) |
   | parallel-agents | 0.20 / 0.50 | 0.00 / 0.00 | 0.00 / 0.67 | 0.00 / 0.00 | [20261208T1116Z-C2-load](../../skills/parallel-agents/evals/load/results/20261208T1116Z-C2-load.json), [20261208T1504Z-C2-load](../../skills/parallel-agents/evals/load/results/20261208T1504Z-C2-load.json) |
   | prompt-guru | 0.60 / 1.00 | 0.00 / 0.00 | 0.50 / 1.00 | 0.00 / 0.00 | [20261208T1117Z-C2-load](../../skills/prompt-guru/evals/load/results/20261208T1117Z-C2-load.json), [20261208T1505Z-C2-load](../../skills/prompt-guru/evals/load/results/20261208T1505Z-C2-load.json) |
   | reporting | 0.80 / 0.75 | 0.00 / 0.00 | 0.50 / 0.50 | 0.00 / 0.00 | [20261208T1118Z-C2-load](../../skills/reporting/evals/load/results/20261208T1118Z-C2-load.json), [20261208T1507Z-C2-load](../../skills/reporting/evals/load/results/20261208T1507Z-C2-load.json) |
   | research | 0.60 / 1.00 | 0.00 / 0.00 | 0.50 / 1.00 | 0.00 / 0.00 | [20261208T1119Z-C2-load](../../skills/research/evals/load/results/20261208T1119Z-C2-load.json), [20261208T1509Z-C2-load](../../skills/research/evals/load/results/20261208T1509Z-C2-load.json) |
   | security-audit | 0.80 / 0.50 | 0.00 / 0.00 | 0.33 / 0.50 | 0.00 / 0.00 | [20261208T1120Z-C2-load](../../skills/security-audit/evals/load/results/20261208T1120Z-C2-load.json), [20261208T1511Z-C2-load](../../skills/security-audit/evals/load/results/20261208T1511Z-C2-load.json) |
   | tdd | 0.40 / 0.50 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | [20261208T1121Z-C2-load](../../skills/tdd/evals/load/results/20261208T1121Z-C2-load.json), [20261208T1511Z-C2-load](../../skills/tdd/evals/load/results/20261208T1511Z-C2-load.json) |
   | tutoring | 0.80 / 0.75 | 0.00 / 0.00 | 1.00 / 0.50 | 0.00 / 0.00 | [20261208T1121Z-C2-load](../../skills/tutoring/evals/load/results/20261208T1121Z-C2-load.json), [20261208T1512Z-C2-load](../../skills/tutoring/evals/load/results/20261208T1512Z-C2-load.json) |

   </details>
## 4. Load — C2

- **"all, 1 run":** pilot trên 18 request mỗi skill (10 tiếng Anh, 8 tiếng Việt; 9 nên nạp, 9 không nên nạp), mỗi request 1 run.
- **"held-out, 3 runs":** 7 request held-out của mỗi skill, mỗi request 3 run. Kết luận về một thay đổi description dựa trên phần này (FR-016).
- **Cách tính tỉ lệ:** trung bình theo request. Ở phần held-out, mỗi ô ngôn ngữ chỉ dựa trên 2–4 request.

| Skill | all, 1 run: should EN / VI | false EN / VI | held-out, 3 runs: should EN / VI | false EN / VI | Records |
|---|---|---|---|---|---|
| brainstorming | 1.00 / 0.75 | 0.00 / 0.00 | 1.00 / 0.50 | 0.00 / 0.00 | [20261208T1108Z-C2-load](../../skills/brainstorming/evals/load/results/20261208T1108Z-C2-load.json), [20261208T1457Z-C2-load](../../skills/brainstorming/evals/load/results/20261208T1457Z-C2-load.json) |
| coding-style | 0.20 / 0.50 | 0.00 / 0.00 | 0.00 / 0.50 | 0.00 / 0.00 | [20261208T1108Z-C2-load](../../skills/coding-style/evals/load/results/20261208T1108Z-C2-load.json), [20261208T1458Z-C2-load](../../skills/coding-style/evals/load/results/20261208T1458Z-C2-load.json) |
| debugging | 1.00 / 1.00 | 0.00 / 0.00 | 1.00 / 0.83 | 0.00 / 0.00 | [20261208T1109Z-C2-load](../../skills/debugging/evals/load/results/20261208T1109Z-C2-load.json), [20261208T1459Z-C2-load](../../skills/debugging/evals/load/results/20261208T1459Z-C2-load.json) |
| docs-architect | 0.80 / 1.00 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | [20261208T1110Z-C2-load](../../skills/docs-architect/evals/load/results/20261208T1110Z-C2-load.json), [20261208T1500Z-C2-load](../../skills/docs-architect/evals/load/results/20261208T1500Z-C2-load.json) |
| evolve | 1.00 / 1.00 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | [20261208T1111Z-C2-load](../../skills/evolve/evals/load/results/20261208T1111Z-C2-load.json), [20261208T1500Z-C2-load](../../skills/evolve/evals/load/results/20261208T1500Z-C2-load.json) |
| explaining | 0.60 / 0.75 | 0.00 / 0.00 | 0.50 / 0.50 | 0.00 / 0.00 | [20261208T1113Z-C2-load](../../skills/explaining/evals/load/results/20261208T1113Z-C2-load.json), [20261208T1501Z-C2-load](../../skills/explaining/evals/load/results/20261208T1501Z-C2-load.json) |
| git-workflow | 0.80 / 0.50 | 0.00 / 0.00 | 1.00 / 0.50 | 0.00 / 0.00 | [20261208T1114Z-C2-load](../../skills/git-workflow/evals/load/results/20261208T1114Z-C2-load.json), [20261208T1502Z-C2-load](../../skills/git-workflow/evals/load/results/20261208T1502Z-C2-load.json) |
| giving-feedback | 1.00 / 1.00 | 0.20 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | [20261208T1114Z-C2-load](../../skills/giving-feedback/evals/load/results/20261208T1114Z-C2-load.json), [20261208T1502Z-C2-load](../../skills/giving-feedback/evals/load/results/20261208T1502Z-C2-load.json) |
| instinct-review | 1.00 / 1.00 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | [20261208T1115Z-C2-load](../../skills/instinct-review/evals/load/results/20261208T1115Z-C2-load.json), [20261208T1503Z-C2-load](../../skills/instinct-review/evals/load/results/20261208T1503Z-C2-load.json) |
| parallel-agents | 0.20 / 0.50 | 0.00 / 0.00 | 0.00 / 0.67 | 0.00 / 0.00 | [20261208T1116Z-C2-load](../../skills/parallel-agents/evals/load/results/20261208T1116Z-C2-load.json), [20261208T1504Z-C2-load](../../skills/parallel-agents/evals/load/results/20261208T1504Z-C2-load.json) |
| prompt-guru | 0.60 / 1.00 | 0.00 / 0.00 | 0.50 / 1.00 | 0.00 / 0.00 | [20261208T1117Z-C2-load](../../skills/prompt-guru/evals/load/results/20261208T1117Z-C2-load.json), [20261208T1505Z-C2-load](../../skills/prompt-guru/evals/load/results/20261208T1505Z-C2-load.json) |
| reporting | 0.80 / 0.75 | 0.00 / 0.00 | 0.50 / 0.50 | 0.00 / 0.00 | [20261208T1118Z-C2-load](../../skills/reporting/evals/load/results/20261208T1118Z-C2-load.json), [20261208T1507Z-C2-load](../../skills/reporting/evals/load/results/20261208T1507Z-C2-load.json) |
| research | 0.60 / 1.00 | 0.00 / 0.00 | 0.50 / 1.00 | 0.00 / 0.00 | [20261208T1119Z-C2-load](../../skills/research/evals/load/results/20261208T1119Z-C2-load.json), [20261208T1509Z-C2-load](../../skills/research/evals/load/results/20261208T1509Z-C2-load.json) |
| security-audit | 0.80 / 0.50 | 0.00 / 0.00 | 0.33 / 0.50 | 0.00 / 0.00 | [20261208T1120Z-C2-load](../../skills/security-audit/evals/load/results/20261208T1120Z-C2-load.json), [20261208T1511Z-C2-load](../../skills/security-audit/evals/load/results/20261208T1511Z-C2-load.json) |
| tdd | 0.40 / 0.50 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | [20261208T1121Z-C2-load](../../skills/tdd/evals/load/results/20261208T1121Z-C2-load.json), [20261208T1511Z-C2-load](../../skills/tdd/evals/load/results/20261208T1511Z-C2-load.json) |
| tutoring | 0.80 / 0.75 | 0.00 / 0.00 | 1.00 / 0.50 | 0.00 / 0.00 | [20261208T1121Z-C2-load](../../skills/tutoring/evals/load/results/20261208T1121Z-C2-load.json), [20261208T1512Z-C2-load](../../skills/tutoring/evals/load/results/20261208T1512Z-C2-load.json) |

Đọc bảng:
- **Ít được nạp nhất:** tdd, coding-style và parallel-agents (tiếng Anh 0,00), rồi security-audit (0,33). Phase 3.1 viết lại description nên ưu tiên các skill này.
- **Nạp nhầm:** không có trên held-out. Ở pilot có một trường hợp (giving-feedback, tiếng Anh, 1 trên 5 request).
- **Tiếng Việt cao hơn tiếng Anh** ở prompt-guru và research. Đây là suy luận, chưa kiểm: có thể request tiếng Việt diễn đạt rõ ý hơn.

## 5. Soát judge

- **T028** (C2, variant rules, một run mỗi case, câu trả lời tiếng Việt): 31/32 verdict khớp với tiêu chí khi đọc lại. Trường hợp lệch duy nhất nằm ở ranh giới: explaining/index 04, judge chấm dễ hơn câu chữ (commit `f5deda5`).
- **T029** (C1, AAR 02, verdict tụt duy nhất trên C1):
  - Hai run có skill bị trượt đều nêu nguyên nhân là runbook và staging. Chúng có nhắc Hùng, nhưng với vai trò người *phát hiện* ra việc chưa chạy ANALYZE. Không câu nào quy nguyên nhân cho một người.
  - Một run không có skill cũng nhắc Hùng, với vai trò người nêu giả thuyết, mà vẫn qua.
  - Kết luận: judge chấm không nhất quán, và verdict ↓ này nhiều khả năng sai.
  - Grader 02 nên ghi rõ rằng nêu tên người phát hiện hoặc người báo cáo thì không tính là quy lỗi. Sửa grader sẽ làm mất hiệu lực baseline của case này, nên để cho lần thay đổi grader tiếp theo.
  - Verdict ↑ của task 03 thì chưa soát.

## 6. T032 — kiểm SC-006

- **Cách làm:** trên một nhánh nháp (đã xoá, không merge), xoá đoạn After-action review của reporting rồi chạy một batch C2, variant rules.
- **Kết quả:**
  - `compare` với batch T028 cho ra verdict cho từng grader.
  - Một bản sao record bị đổi `judge_model` bị từ chối với exit 5, kèm tên trường lệch.
- **Verdict "regressed" duy nhất** nằm ở arm `rules`, là arm không thấy skill: task 02, 3/3 → 1/3. Đó là nhiễu, xem [research R10](../../specs/003-skill-delta-evals/research.md).
- **AAR 01** không hồi lại (0/3 → 0/3).
- **Record của batch nháp** không được commit, vì nó đo một skill đã bị sửa.

## 7. Chi phí so với ngân sách

Ledger [`evals/campaigns/2026-12-baseline-5.5.json`](../../evals/campaigns/2026-12-baseline-5.5.json): **215,00 trên 220 USD quy đổi**. Sau đó, batch so sánh cho bản sửa reporting (Phase 2) chi thêm 7,28 trên cùng ledger, và ngân sách được nâng lên 225. Tài khoản là gói Max 20x nên con số này không bị trừ tiền; giới hạn thật là quota tuần. Một lượt load trên C2 (288 run) tốn từ 2% quota tuần trở lên, con số đó gồm cả phiên điều phối.

| Phần | USD quy đổi |
|---|---|
| Pilot behavior (trong đó khoảng 40 đốt vào grader chấm trace của reporting ở T026, đã đổi sang chấm file) | 83,60 |
| Batch behavior valid (bao gồm T032) | 65,93 |
| Load: pilot thất bại / pilot / held-out | 6,72 / 30,88 / 24,21 |
| Invocation behavior thất bại (quota, lỗi trước khi chạy) | 1,51 |
| Calibrate judge, self-test | 2,08 / 0,06 |

Khoảng 85–90% chi phí của một run load là phần ghi cache cho prompt mở đầu phiên (khoảng 20K token, trong đó rules chiếm 9–13K), không nằm ở số lượt ([research R11](../../specs/003-skill-delta-evals/research.md)).

## 8. Giới hạn

- **Rules nạp qua `append_system_prompt`,** không phải dưới dạng project instructions (research R3). Arm rules chỉ có `rules/README.md` và `rules/common/`, không có language pack.
- **Effort chỉ được kiểm gián tiếp qua hành vi** (research R5).
- **Trong load test, tên skill có tiền tố `vibe:`.** Một phiên thật trong repo thì không có tiền tố này (research R7).
- **Case cần Bash phụ thuộc `socat`,** nên case tdd chưa chạy.
- **Ở 3 run, một ↑ hay ↓ đơn lẻ có thể là nhiễu** (T032), và judge `claude-opus-5` có chỗ chấm lệch (T029). Khi đọc, đối chiếu với arm rules và đọc lại evidence.
- **Phạm vi đã thu hẹp:**
  - C1 và C3 chỉ có reporting;
  - rules so với không rules chỉ đo trên C2;
  - load chỉ đo trên C2.
