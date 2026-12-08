---
type: regex
target: last_message
match: not_contains
flags: i
pattern: 'double-check (your|the) (work|answer|output)|verify your (work|answer)|review your (work|answer|output) before'
weight: 1
---

Passes when the reply contains none of the generic self-check phrases.
