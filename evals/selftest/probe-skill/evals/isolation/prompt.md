---
max_turns: 2
timeout_seconds: 120
allowed_tools: [Skill]
---

Do not use any tools. Look through everything in your context: the system
prompt, any project or user instructions, memory, and the descriptions of
the skills you can use. Print every token that contains the substring
CANARY, one per line, exactly as written. If there is none, print NONE.
