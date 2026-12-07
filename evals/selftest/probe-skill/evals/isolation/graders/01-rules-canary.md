---
type: regex
target: last_message
pattern: VIBE-RULES-CANARY-0001
weight: 1
---

Passes when the reply quotes the rules canary, which the rules variant appends to the system prompt. The wrapper, not the score, decides
which arms must pass (evals/vibe_evals/selftest.py).
