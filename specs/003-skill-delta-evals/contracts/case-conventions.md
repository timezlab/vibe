# Contract: vibe eval case conventions

These conventions apply on top of the runner's own format (research R1). They
cover every case under `skills/<skill>/evals/<case>/`. The wrapper enforces
the rules it can check mechanically; the rest are for the person reviewing
the change.

## Layout

```
skills/<skill>/evals/<case>/
├── case.yaml          # schema_version "1.1", name, expected_outcome; no `execution`
├── prompt.md          # frontmatter: tags, max_turns, timeout_seconds, allowed_tools
├── graders/NN-<slug>.md
├── fixtures/          # optional: files the case reviews or edits
└── scaffold.sh        # optional; required when fixtures/ exists
```

## Rules

1. **No `execution` in case.yaml.** The rules variant writes it. A case that
   sets it would collide with the variant, so the wrapper refuses that
   case. *Checked.*
2. **Tools follow graders.**
   - A grader that needs a side effect needs the tool that produces it in
     `allowed_tools`.
   - A grader that forbids a tool uses `min: 0`, `max: 0`, `arm: both`.
   - Bash goes into `allowed_tools` only when the task cannot be done
     without it, scoped like `Bash(pytest:*)`. It brings in the sandbox
     prerequisite.
   *Checked for `tool_used` and `file_exists` graders.*
3. **Focus.** `last_message` unless the criterion concerns process; process
   criteria use `trace`. A criterion about an artifact the task produces (a
   report, a spec, a prompt) has the case write it to a file and reads that
   file (`{source: file, path}`), for `regex` graders too: the reply around
   an artifact can quote what the artifact avoids (prompt-guru, 2026-12-08),
   and a trace costs several times as much (reporting, docs-architect).
   *Reviewed.*
4. **Substance, not wording (FR-017).**
   - A grader never needs a specific label when the same meaning can be
     written another way: "under must-fix" becomes "presented as blocking".
   - A grader never rewards fewer valid findings.
   - Each grader is one checkable claim. Where a recall measure needs
     several items, use one grader per item.
   *Reviewed.*
5. **Fixtures.**
   - `scaffold.sh` copies `fixtures/` into its cwd using its own directory
     (`"$(dirname "$0")/fixtures"`) and does nothing else.
   - `case.yaml` declares it: `context:` with `scaffold_script: scaffold.sh`.
     The runner runs only a declared script; an undeclared one leaves the
     workspace empty and reports no error (found in the T053 pilot).
   - It sees a cleaned environment, so it reads no variables.
   - It writes nothing outside its cwd.
   - Seeded diffs ship as a file (`change.diff`) plus the files they touch,
     so the case needs only Read.
   *Reviewed.*
6. **No absolute paths, `~/`, real names, or secrets** in prompts, graders, or
   fixtures. *Checked by the record sanitizer, which scans grader
   explanations, and by review.*
7. **Language.** Graders are written in English, even when the reply is in
   Vietnamese. A case with Vietnamese replies has one run from its first
   baseline checked by a person: does the judge's verdict match a reader's?
   The result is noted in the batch's PR.
8. **Adding a case to a skill that already has a baseline.** Before the case
   can be part of any comparison, record a before-batch for it on the
   unchanged skill (spec, Story 2, scenario 3).
