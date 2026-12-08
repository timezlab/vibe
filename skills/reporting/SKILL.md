---
name: reporting
description: Writes a status report, end-of-task summary, handoff note, blocker or incident update, or after-action review that a reader with none of the context can act on — outcome first, requests and decisions addressed to a named owner, verified facts kept apart from estimates, failures and skipped steps stated with the outcome, and what happens next while the reader is away. Use when finishing or pausing a task, handing work off, reporting a blocker or an incident, turning a work log or raw notes into an update, or drafting a message for a channel, a manager, or another team — "summarize what you did", "status update", "write the incident update", "handoff note", "postmortem", "what's the state of X" — including "báo cáo", "tóm tắt công việc", "cập nhật tình hình", "bàn giao", "viết tin nhắn cập nhật". Language-neutral. For explaining how something works use explaining; for judging someone's work use giving-feedback; for finding a root cause use debugging.
---

# Reporting

A report exists so that someone can decide or act without redoing your
work. That reader has none of your context, may read only the first
lines, and often reads later, on a phone, between other things.

**Core principle:** the first lines carry the outcome and everything the
reader must do; the rest is support they may skip.

These rules hold in any language. Write the report in the language of
the people who will read it, which may differ from the language of the
notes it is built from.

## Pick the form by what the reader must do

| Situation | Form | Order |
|---|---|---|
| Work finished or paused | Task report | outcome, with what failed or was skipped → decisions and requests → what changed → what was verified, and how, and what was not → next step |
| Something is wrong now and someone must act | SBAR | situation → background → assessment → recommendation or request |
| Work went differently from the plan | After-action review | what was intended → what happened → why they differ, including what worked → what changes next time |

The order is the form. Labels are optional: a four-line update in chat
reads better without headings, a long report needs them.

## Rules for every form

1. **Outcome in the first sentence, as a state.** "Rate limiting is in;
   one new test fails and is not fixed" — not "I worked on rate
   limiting". Done, partly done, blocked, and not started are states;
   activity is not.
2. **Each request gets its own line, an owner, and a time.** A request
   that sits inside a description of impact is read as description. Name
   the person or team, say what you need from them, and by when. Put
   requests directly after the outcome. A choice you made where the
   instructions were silent, and that changes what the work does, is a
   request too: say what you chose and why, and ask its owner to confirm
   or change it — left as description, the reader takes it as settled.
3. **Keep three kinds of statement apart:** verified (with the command or
   source), estimated or assumed (with the basis), and not done. An
   estimated number says so next to the number, every time it appears.
4. **Failures and skipped steps belong with the outcome,** not at the
   end. A report that opens "done" and mentions the failing test in the
   last paragraph has reported the wrong state.
5. **Say what happens next without the reader.** When the reader may be
   away, state what you will continue with, what you will not touch until
   they answer, and — only if a reversible one exists — the default you
   will take if no answer comes. Do not end on an offer ("should I…?")
   when there is work you can carry on with.
6. **Absolute times and numbers.** "14:45", "312 pairs", "p95 at 4 s" —
   not "soon", "many", "slow". Anything ongoing gets the time of the next
   update.
7. **Emphasis by position.** The important thing goes first. Capitals and
   bold on single words inside a sentence do not survive a quick read and
   read as shouting.
8. **Size to the channel.** An update read on a phone fits one screen;
   detail goes below a break or into a linked file.

## After-action review

Use the four questions when a result differed from the plan — a failed
task, an incident, a surprise that went well. Keep "why" to causes you
can show, and mark the rest as hypotheses. Write causes about the system
and the process ("the migration had no dry-run step"), never about a
person. The last answer is a change someone can make, with an owner.
Those changes are the review's requests, yet they stay in the last
answer: a change read before the cause it answers is only a task. Under
the outcome, the request line of rule 2 says which changes still need an
owner, and by when, and points to them instead of listing them above the
first answer.

## Before sending

- Could the reader act after the first three lines?
- Does every request name its owner?
- Is every estimate labelled as an estimate?
- Is everything you did not do stated as not done?
- Does the reader know what you will do next and what waits for them?

## Boundaries

- Explaining how the thing works, for a reader who asked → **explaining**.
- Finding the root cause the report will name → **debugging**; this skill
  reports the cause once it is demonstrated.
- Comments on someone's work → **giving-feedback**.
- The conclusion belongs in the repository (decision, debt, guide) →
  **docs-architect**.
- Commit messages and pull-request descriptions → **git-workflow**.
