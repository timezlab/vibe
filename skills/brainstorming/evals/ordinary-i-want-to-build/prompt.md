---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

I want to build a small CLI that renames photos by their EXIF date: it takes a folder, reads each JPEG's DateTimeOriginal, and renames the file to YYYY-MM-DD_HHMMSS.jpg. Python is fine.
