# Contract: load-test request set

**Path:** `skills/<skill>/evals/load/requests.json`. There is one file per
skill, it is committed, and it is the canonical source. The runner cases that
`load` builds from it are temporary.

```json
{
  "skill": "giving-feedback",
  "requests": [
    {
      "id": "gf-en-01",
      "text": "Can you review this migration plan before I run it tonight? ...",
      "lang": "en",
      "expect": "load",
      "held_out": false
    },
    {
      "id": "gf-vi-03",
      "text": "Xem hộ mình cái PR này có ổn không, mai merge rồi",
      "lang": "vi",
      "expect": "load",
      "held_out": true
    },
    {
      "id": "gf-en-09",
      "text": "Explain why this regex backtracks so badly",
      "lang": "en",
      "expect": "no-load",
      "held_out": false,
      "note": "near-miss: explaining owns this"
    }
  ]
}
```

## Rules

`load` refuses with exit code 1 on any violation of rules 1–4.

1. There are at least 16 requests. Both `expect` values are present. At least
   one third of the requests have `lang: vi`, and every `vi` request reads as
   natural Vietnamese, not a translation of an `en` one.
2. About 40% are `held_out: true`, within 35–45%. The split covers both
   languages and both `expect` values.
3. Every `id` is unique within the set and never reused. Changing a request's
   `text` or `held_out` means retiring the old `id` and adding a new one.
4. The text contains no absolute paths, no `~/`, no real names and no secrets.
   Cases run in a sandbox, and the set is committed.
5. Should-not-load requests are near-misses: requests that a nearby skill
   owns, or that share vocabulary with this skill but ask for something else.
   An unrelated request ("what's the weather") tests nothing. `note` says
   which sibling skill should win, if any.
6. Should-load requests vary in shape. They include implicit asks, which
   describe the need without naming the skill or its trigger words, and not
   only explicit ones. For `evolve` and `instinct-review`, which are meant to
   be user-invoked, only explicit requests are `load`. Implicit ones are
   `no-load`.

## How a request becomes a runner case

The generated case has:

- `prompt.md`: `max_turns: 10`, `allowed_tools: [Read, Glob, Grep, Skill]`,
  and the body set to `text`.
- `case.yaml`: `execution.append_system_prompt` set to the rules text
  (research R3).
- one grader: `type: tool_used`, `tool: Skill`, `input_match: "vibe:<skill>"`,
  `arm: both`.
  - `min: 1` for `load`;
  - `min: 0` and `max: 0` for `no-load`.

Results are written to a LoadRecord ([data-model.md](../data-model.md)).
