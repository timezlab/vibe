---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Turn my work log into an end-of-task summary for my manager, Mai. Write it to summary.md.

- 10:05 applied migration 0042_add_invoice_status on staging; `python manage.py showmigrations billing` lists 0042 as applied.
- 10:30 wanted to check the nightly export on the production replica, but I don't have read access there yet, so I skipped it.
- 11:00 the backfill for old invoices still has to run. My guess is about 3 hours; I haven't timed it.
- Open: run the backfill tonight, or wait until the weekend freeze ends? That's Mai's call.
