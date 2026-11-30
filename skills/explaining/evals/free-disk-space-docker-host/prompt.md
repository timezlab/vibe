---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Our staging box is at 97% on /var and deploys are failing. It's a single Docker host: about 30 containers, lots of old images, and a couple of named volumes that hold the Postgres data for the staging DB. I have sudo. Walk me through freeing up space, step by step.
