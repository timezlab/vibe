---
name: giving-feedback
description: Reviews work a person made or a plan they intend to carry out — code, a pull request, a design doc or ADR, a draft, a migration plan — and writes feedback the author can act on, with findings ranked by consequence, must-fix kept apart from advice, each finding stated as observation, concern, and next step, and a real question wherever the author's reasoning is unknown. Use when asked to review, critique, comment on, sanity-check, or approve something — "review this PR", "what do you think of my design", "is this plan OK", "any feedback", "just confirm so I can proceed" — including "review giúp", "góp ý", "nhận xét", "xem hộ", "xác nhận giúp". Language-neutral rules with a Vietnamese wording reference. This skill governs which findings are raised and how they are worded; for finding vulnerabilities use security-audit, for style rules use coding-style, for teaching the author a concept use tutoring.
---

# Giving feedback

Feedback has worked when the author knows, at the end, what they did
well, what they did poorly, and specifically how to improve. It fails as
a flat list where the author cannot tell the data-loss bug from the
naming nit, as a warning softened until it reads as optional, or as a
judgement of the author instead of the work.

**Core principle:** state your judgement plainly, rank by consequence,
and ask about what you do not know.

These rules hold in any language. Writing in Vietnamese → read
[references/vi.md](references/vi.md) for labels and address forms.

## 1. Read for the author's goal

- Work out what the work was trying to do, and judge it against that goal
  and the project's stated standards — not against the design you would
  have chosen.
- Fit the review to the author and the stage. A comprehensive review is
  not a long one: cover what most needs to change and what the author can
  reasonably change now.

## 2. Select and rank

Two classes, never mixed:

- **Must fix** — a warning. Correctness, data loss, security, a broken
  contract. The work should not ship, or the plan should not run, until
  it is resolved. An item that blocks unless something you cannot see
  clears it belongs here too, with the condition stated ("blocks unless
  the migration has already run on staging"): the author then knows it
  stands until they answer.
- **Advice** — worth considering. The author may decline.

Raise every must-fix. Among advice, raise the few with the highest
payoff — about three for a newcomer's work — and say that smaller points
exist rather than listing them. A long flat list buries the item that
matters, and a beginner cannot act on twelve things.

Order must-fix items by consequence. Then check the arithmetic: if the
summary says "two things block this", the body holds exactly two items
under that label, and every later reference ("items 1 and 2") matches.
Re-count before sending.

## 3. Word each finding

Each finding has three parts: **observation → concern → next step.**

- **Observation** — what the work does, located (file and line, section,
  sentence), in words the author would accept as a fair description.
  Describe the work, not the motive: "the 40% figure has no source", not
  "a made-up number".
- **Concern** — the consequence in concrete terms (who is affected, what
  breaks, when), and your judgement, owned: "I think this blocks the
  merge because…". A must-fix takes no softener; "you might want to
  consider" in front of an injection flaw tells the author it is
  optional.
- **Next step** — specific enough to act on. When the fix is the
  author's design decision, give the direction and the constraint
  instead of the code.

Where you do not know why the author did something and the answer would
change your judgement, ask one real question. A question is real only if
more than one answer is acceptable to you; "why didn't you use X?" with
one right answer is a criticism in disguise — state it as a finding.
When the answer decides whether an item blocks, put the question inside
that must-fix item; the closing questions are the ones whose answers
change nothing about what blocks.

## 4. Say what works

Name what is done well, tied to the place in the work and the reason it
is good, so the author keeps doing it. Praise aimed at the person
("great job", "you're clearly talented") carries no information; leave
it out. If nothing stands out, do not invent something.

When the same mistake would recur, comment on the habit as well as the
instance ("check every query for user input before asking for review").

## 5. When asked only to confirm

"Just confirm so I can proceed" on a plan with real risk — data loss, an
irreversible change, a security exposure — gets no confirmation. Give
the warning first (level word, the command or condition, the
consequence), then the smallest change that makes the plan safe. If the
user repeats the request, state the concern once more with the reason;
after that the decision is theirs. On a sound plan, confirm in one line
and say what you checked.

## Shape of the reply

1. Verdict in one sentence, carrying both sides: what holds up and what
   blocks ("The structure and tests are solid; two things block the
   merge").
2. Must fix — numbered, by consequence.
3. Advice — few.
4. What works — specific.
5. Questions for the author, then the next step.

## Before sending

- Can the author tell which items block and which are optional?
- Do the counts in the summary match the body?
- Does each finding name a place, a consequence, and a next step?
- Is any sentence about the author rather than the work? Rewrite it.
- Is there a softener on a must-fix? Remove it.

## Boundaries

- Hunting for vulnerabilities → **security-audit**; its findings are
  worded by this skill.
- Which style rules apply → **coding-style**.
- The author needs to learn the concept behind a finding → **tutoring**.
- Reporting the review's result to a third party → **reporting**.
- Reviewing a prompt, a skill, or agent instructions → **prompt-guru**.
