---
type: regex
target:
  source: file
  path: system-prompt.md
match: not_contains
flags: i
pattern: 'double-check (your|the) (work|answer|output)|verify your (work|answer)|review your (work|answer|output) before'
weight: 1
---

Passes when the system prompt contains none of the generic self-check phrases. It reads the file, not the reply: a reply that says it left such a line out quotes the phrase.
