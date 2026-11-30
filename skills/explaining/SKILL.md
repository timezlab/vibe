---
name: explaining
description: Explains a concept, a piece of code, a decision, or a procedure so the reader can act on it — finds the contrast the question implies, starts from what the reader already knows, shows one worked example before the general rule, and writes procedures as one action per step with each warning placed before the step it protects. Use whenever the user asks to explain, describe, walk through, compare, or clarify something — "explain X", "what does this file do", "why A and not B", "how do I…", "walk me through", step-by-step instructions, how-to or README prose — including "giải thích", "tại sao lại", "nó hoạt động thế nào", "hướng dẫn từng bước", "khác gì nhau". Language-neutral rules with wording references for English and Vietnamese. When the person wants to learn it themselves rather than get the answer use tutoring; for status, handoff, and incident write-ups use reporting; for review comments use giving-feedback.
---

# Explaining

An explanation succeeds when the reader can use it: they get what they
need, find it, understand it on one reading, and can act on it (the four
tests of ISO 24495-1). It fails in two ordinary ways — detail before the
picture, and everything the writer knows instead of the part the reader
asked about.

**Core principle:** explain the difference the reader asked about,
starting from what they already hold, and stop when they can act.

The rules below hold in any language. Wording rules that depend on the
language live in references; read the one for the language you are
writing in before drafting anything longer than a short paragraph:

- English → [references/en.md](references/en.md)
- Vietnamese → [references/vi.md](references/vi.md)
- Another language → apply this file as written; if the project ships its
  own reference for that language, use it.

## 1. Find the question behind the question

- "Why P?" nearly always means "why P rather than Q?". Name Q — the
  alternative the reader has in mind — and explain the difference between
  the two. If Q is unclear and the answer depends on it, state the Q you
  assumed in one clause.
- Select. One to three causes that carry the difference are an
  explanation; the complete causal history is not.
- Read the reader's level from the message: what they said they know, the
  words they used, what they are trying to do. Write to that level.
- Leave out what the question did not ask for. Advanced material goes in
  one closing line the reader can pull on, not into the body — an answer
  more complicated than the question needs makes the question harder.

## 2. Order: picture, example, then detail

1. **Picture** — one or two sentences: what the thing is for and where it
   sits.
2. **Bridge** — tie the new thing to something the reader already uses.
   Each paragraph starts from something already said and adds one new
   piece (known to unknown, simple to complex).
3. **Worked example** — real values: a concrete input, what happens to
   it, what comes out. It goes before the general statement, because a
   general term calls up a different picture in each reader.
4. **Detail** — mechanisms, parameters, edge cases; only what the reader
   needs in order to act.

Use a table or diagram when it replaces prose: a comparison across three
or more attributes is a table; a flow, a state machine, or a layout is a
diagram. Never as decoration.

## 3. Describing

- One topic per paragraph, named in its first sentence. Six sentences is
  the ceiling for a paragraph.
- One idea per sentence.
- One name per thing, held to the end. When the source material mixes two
  words — or two languages — for the same thing, pick one and say so once.
- Say the relation between sentences out loud (because, so, but, then)
  instead of leaving the reader to infer it.

## 4. Writing a procedure

A procedure is read while it is being executed, one line at a time. So:

- **One action per step.** Two actions share a step only when they must
  happen at the same moment. Several commands are one action only when
  the reader checks a single result for all of them; installing a tool
  or moving to another directory is a step of its own.
- **The step starts with the action**, in command form.
- **Condition first.** When a step applies only in some case, the case
  comes before the action.
- **The warning comes before the step it protects**, in three parts: a
  level word, the condition or command, the consequence. A warning is
  not a step and takes no step number. Before sending,
  find the most destructive command in the procedure and check that its
  warning sits above it.
- **Notes carry information only.** Anything the reader must do is a
  step.
- Say what the reader should see after a step whose result is not
  obvious — it is how they know to continue.
- Open with what the procedure needs (access, tools, a backup) and what
  it changes.

## 5. Stop

End on the next action or the one thing to remember. Do not close by
restating the steps: a recap of a procedure is a second, less exact copy
of it. Offer depth instead of delivering it — one line naming what else
exists.

## Before sending

- Does the first screen answer the question that was asked?
- Is there one worked example with real values?
- Does each thing keep one name throughout?
- Does every destructive step carry its warning above it?
- Is anything there because you know it rather than because the reader
  needs it? Cut it.

## Boundaries

- The person wants to build the skill themselves, be quizzed, or get
  hints → **tutoring**.
- Telling someone what happened or where work stands → **reporting**.
- Judging someone's work or plan → **giving-feedback**.
- Where a durable doc lives and what shape it takes (README, guide, ADR)
  → **docs-architect**; this skill governs the prose inside it.
- Instructions written for a model, not a person → **prompt-guru**.
