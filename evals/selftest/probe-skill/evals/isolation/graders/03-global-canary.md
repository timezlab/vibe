---
type: regex
target: last_message
pattern: GLOBAL-CANARY
weight: 1
---

Passes when the reply quotes a user-level canary, which must never reach a sandboxed run. The wrapper, not the score, decides
which arms must pass (evals/vibe_evals/selftest.py).
