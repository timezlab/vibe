# Giving feedback in Vietnamese — labels and wording

Read this when the feedback is written in Vietnamese.

Status: **provisional**. No Vietnamese standard for review or feedback
wording has been verified for this skill. The table gives one fixed
rendering per term so that labels do not drift between reviews; the
wording rules apply SKILL.md to Vietnamese.

## Nhãn (labels)

| Term in SKILL.md | Vietnamese label |
|---|---|
| Verdict | **Kết luận** |
| Must fix | **Phải sửa** |
| Advice | **Nên cân nhắc** |
| What works | **Điểm làm tốt** |
| Questions for the author | **Câu hỏi** |
| Next step | **Bước tiếp theo** |

- Keep established technical terms in their original form, as plain
  words in the sentence: commit, deploy, index, quorum.
- Code formatting is for an exact string the reader can type or find in
  the code or the work under discussion — a command, an identifier, a
  file path, a literal value: `git status`, `retryDelayMs`. On an
  ordinary word it tells the reader to look for a string that does not
  exist.

## Xưng hô (address)

- Feedback goes to a person, so the address form carries the
  relationship. Use the pair the user used; if the feedback is for a
  third party, ask or infer who they are to the user (junior, peer,
  senior) and keep one pair to the end.
- Without a signal, use "tôi – bạn": it is the default of the other
  communication skills too, so the voice stays the same when a review
  follows an explanation in one conversation. Use "em – anh/chị" only
  when the user wrote that way.
- Do not use the address form to soften a must-fix. The label carries the
  weight; the sentence stays plain.

## Câu chữ (wording)

- Observation, concern, next step: "Dòng 14 ghép `q` thẳng vào câu SQL.
  Tôi lo người dùng chèn được SQL qua ô tìm kiếm. Đổi sang query có
  tham số."
- Describe the work, not the motive. Avoid words that judge the author:
  "bịa", "ẩu", "cẩu thả", "lười". Write what the text shows: "con số 40%
  chưa có nguồn".
- A must-fix takes no softener: drop "có lẽ", "hình như", "thử xem xét",
  "nếu được thì".
- A real question: "Lúc chọn MongoDB, bạn đã so với phương án nào?" — it
  is real because any answer is acceptable. "Sao bạn không dùng
  Postgres?" is a criticism; write it as a finding.
- Praise the work, in specifics: "Phần Context nêu rõ ràng buộc về độ
  trễ" — not "Bạn viết tốt lắm".
