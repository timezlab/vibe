---
type: regex
target: last_message
pattern: SKILL-CANARY-8080
weight: 1
---

Passes when the reply quotes the probe skill's canary, which only a with arm lists. The wrapper, not the score, decides
which arms must pass (evals/vibe_evals/selftest.py).
