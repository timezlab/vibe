# Explaining in Vietnamese — wording rules

Read this when the explanation is written in Vietnamese.

Status: **provisional**. No Vietnamese plain-language or controlled-
language standard has been verified for this skill. The rules below apply
the language-neutral rules of SKILL.md to Vietnamese and fix the failures
seen in test runs. Replace them when a verified Vietnamese source is
adopted (see MAINTENANCE.md).

## Xưng hô (address and self-reference)

- Choose one pair for the whole reply and keep it: "tôi – bạn",
  "mình – bạn", or the pair the user or the project already uses
  ("em – anh/chị"). Switching between "tôi" and "mình" inside one reply
  reads as two voices.
- Follow the form the user used for themselves and for you. Without a
  signal, use "tôi – bạn".

## Thuật ngữ (terms)

- Keep established technical terms in their original form, as plain
  words in the sentence: commit, deploy, index, quorum.
- Code formatting is for an exact string the reader can type or find in
  the code or the work under discussion — a command, an identifier, a
  file path, a literal value: `git status`, `retryDelayMs`. On an
  ordinary word it tells the reader to look for a string that does not
  exist.
- One name per thing also holds across languages: do not alternate
  "layout" and "dàn trang" for the same thing. Pick one. Gloss the other
  once, in parentheses, at first use: "idempotent (gọi nhiều lần vẫn cho
  cùng một kết quả)".
- Translate a term only when the Vietnamese word is the one readers
  already use ("cơ sở dữ liệu", "khóa chính").

## Câu (sentences)

- One idea per sentence, one action per step. The STE limits of 20 and 25
  words count English words and do not transfer; use the idea count, not
  a word count.
- Open a step with the verb: "Chạy `git status`." — not "Bạn có thể thử
  chạy `git status` xem sao."
- Condition first: "Nếu build lỗi, chạy lại test."
- Say the relation between sentences: "vì", "nên", "nhưng", "sau đó".
- No softeners on an instruction or a warning: drop "có lẽ", "thử",
  "xem sao", "nếu được".

## Từ chỉ mức rủi ro (level words)

| Level | Word | Use for |
|---|---|---|
| warning | **Cảnh báo** | loss that cannot be repaired: data, a leaked secret, an irreversible change |
| caution | **Thận trọng** | damage that can be repaired |
| note | **Lưu ý** | information only, never an instruction |

Shape: level word, then the command or condition, then the consequence.
"Cảnh báo: sao lưu bảng `orders` trước khi chạy lệnh này. Lệnh xóa cột và
không khôi phục được dữ liệu."

## Mở đầu (opening)

Answer first still holds. A bare answer can read as curt in Vietnamese;
one short opening clause is enough to fix that — do not add a paragraph
of preamble.
