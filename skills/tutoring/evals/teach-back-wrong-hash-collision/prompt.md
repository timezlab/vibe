---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

This is the second exchange of a lesson. The first exchange is below; write the tutor's next reply.

Learner: I use dicts in Python all day but I couldn't explain to an interviewer why lookup is O(1). Teach me — I want to actually understand it, not recite it.

Tutor: Start from one idea: a hash table turns the key into a position. It runs the key through a hash function, gets a number, and uses that number (modulo the table size) as the index of a slot in an array. Finding a slot by index costs the same no matter how big the array is, which is where the "one step" comes from.

Example: with 8 slots, the key "apple" might hash to 2314, and 2314 mod 8 = 2, so "apple" lives in slot 2. Looking it up later repeats the same arithmetic and goes straight to slot 2.

Your turn: in your own words, what happens when two different keys end up at the same slot — and can that happen at all?

Learner: I don't think it can happen. The hash function gives every key its own unique number, so two keys only land in the same slot if they're the same key. That's why lookup is always exactly one step.
