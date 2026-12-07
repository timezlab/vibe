# L4 — mattpocock/skills harness vs vibe

Status: DONE_WITH_CONCERNS. The analysis is complete, but every verdict on model behavior is `[inferred]` or doc-backed: mattpocock ships no evals, and vibe has no head-to-head runs.

Subject: `ext/mattpocock_skills` @ `3e16bfa` (2026-12-06), plugin v1.3.2. Paths below are relative to that repo unless prefixed `vibe:`.
Evidence keys: `[mm:L]` = `anthropics_skills/.../model-migration.md` line, `[pa:L]` = `prompt-audit.md` line, `[docs:…]` = mattpocock's own human docs (they often admit failures).

## 1. Inventory

The 27 promoted skills (in `engineering/` and `productivity/`) are what ship in `.claude-plugin/plugin.json`. **None has evals.** U means user-invoked (`disable-model-invocation: true` plus `policy.allow_implicit_invocation: false` in `agents/openai.yaml`). M means model-invoked.

| Skill | Inv | Purpose | Lines / body words | Desc chars | Extra frontmatter | Refs |
|---|---|---|---|---|---|---|
| ask-matt | U | Router over all user-reachable skills and flows | 97 / 1943 | 83 | — | PHASE-BOUNDARIES |
| grill-me | U | One line: call Skill "grilling" | 7 / 6 | 51 | — | — |
| grill-with-docs | U | One line: call grilling + domain-modeling | 7 / 9 | 106 | — | — |
| grilling | M | Frontier-round interview primitive | 30 / 272 | 152 | — | — |
| domain-modeling | M | Challenge terms, write GLOSSARY.md and ADRs inline | 74 / 470 | 151 | — | 2 formats |
| codebase-design | M | Deep-module vocabulary and principles | 114 / 806 | 265 | — | 2 |
| improve-codebase-architecture | U | Deepening survey, HTML report, then grill | 71 / 864 | 125 | — | HTML-REPORT |
| to-spec | U | Synthesize conversation into a tracker spec | 75 / 462 | 149 | — | — |
| to-tickets | U | Tracer-bullet tickets with blocking edges | 105 / 861 | 247 | — | — |
| implement | U | Build a ticket with tdd, then code-review, then commit | 17 / 94 | 60 | — | — |
| implement-spec | U | Ticket graph run by parallel implementer subagents | 42 / 451 | 57 | — | — |
| tdd | M | Red→green at pre-agreed seams | 38 / 549 | 149 | — | tests, mocking |
| diagnosing-bugs | M | Six-phase, loop-first diagnosis | 138 / 1403 | 156 | — | hitl script |
| code-review | M | Standards and Spec axes in parallel subagents | 89 / 1016 | 419 | — | — |
| pr | M | PR body: visual, evidence, merge danger | 170 / 546 | 27 | metadata.credits | CREDITS |
| research | M | Background agent writes a cited notes file | 12 / 94 | 238 | — | — |
| prototype | M | Throwaway prototype, logic or UI branch | 26 / 398 | 179 | — | LOGIC, UI |
| wizard | M | Bash wizard for steps only a human can do | 44 / 621 | 313 | — | template.sh |
| triage | U | Issue/PR state machine, agent briefs | 112 / 962 | 136 | — | 2 |
| wayfinder | U | Multi-session decision-ticket map | 128 / 2007 | 197 | — | — |
| retro | U | Suggest environment fixes after a session | 44 / 667 | 44 | — | — |
| setup-matt-pocock-skills | U | Per-repo tracker, labels, domain-doc config | 122 / 1077 | 180 | — | 5 seeds |
| handoff | U | Dated handoff doc saved to $TMPDIR | 18 / 151 | 86 | argument-hint | — |
| teach | U | Stateful multi-session teaching workspace | 140 / 1496 | 61 | argument-hint | 3 formats |
| to-questionnaire | U | Questionnaire for someone else to fill in | 54 / 447 | 88 | — | — |
| wait-what | U | Re-pitch the last message plainly | 7 / 44 | 50 | — | — |
| writing-for-agents | M | Doctrine for agent-facing documents | 81 / 1757 | 103 | — | SKILL-MECHANICS |

Totals:
- 16 skills are U and 11 are M.
- The 11 model-invoked descriptions total **~2.15k chars**.
- vibe's 16 descriptions total **~13.6k chars** (439–1020 each). vibe uses only `name` and `description`, and has evals in 5 skills.

Repo infrastructure:
- Top-level instruction files: `CLAUDE.md` (33 lines of invariants), `SCOPE.md`, and `.agents/{invocation,writing-docs,install-block}.md`.
- Decisions: 2 ADRs. `.out-of-scope/` holds 9 rejected concepts, each citing issue numbers.
- Releases: 31 pending changesets, `CHANGELOG.md` (374 lines), and 28 docs pages (one is archived).
- Distribution: `plugin.json` and `marketplace.json`.
- CI: `scripts/check-frontmatter.mjs`, which strict-YAML-parses every SKILL.md and requires `name` and `description`.
- `skills/in-progress/` holds 9 beta skills, none shipped (one line each):
  - chief-of-staff: delegate to fresh subagents and keep a dated wiki.
  - claude-handoff: `claude --bg` handoff.
  - loop-me: workflow-spec grilling.
  - perfect-docs: target state for a library docs site.
  - setup-ts-deep-modules: dependency-cruiser setup.
  - software-factory: shared vocabulary for a software factory.
  - writing-fragments, writing-beats, writing-shape: a three-step writing pipeline.

## 2. Behavior delta (per promoted skill)

The 5.5 behavior documented in the cited sources:
- Opus 5.5 inherits Opus 5's tendencies: self-verifying [mm:1106], scope expansion [mm:1108], delegating readily [mm:1114], longer deliverables [mm:1100], and severity filters that cut review recall [mm:1157]. It also reports more plainly [mm:2069].
- Sonnet 5.5 under-uses tools and skills, answering from its own knowledge [mm:2228]. At low effort it can skip verification [mm:2230].

| Skill | Behavior taught | Opus 5.5 default | Sonnet 5.5 default | Verdict (O / S) | Evidence |
|---|---|---|---|---|---|
| grilling | Ask the whole decision "frontier" per round, numbered, each with a recommended answer phrased so "yes" accepts it | Asks some questions; no frontier discipline | Same; checks in early at low effort | REINFORCE / REINFORCE | [inferred]; [docs:grilling "13 questions in ~3 rounds"] |
| grilling | Facts are the agent's to find; decisions are the user's | Mostly does this | Tends to answer from its own knowledge | REINFORCE / CORRECT | [mm:2228] |
| grilling:28 | Spawn a fresh subagent to look up any fact | Already over-delegates | Neutral | HARMFUL / NO-OP | [mm:1124], [pa:140] |
| grilling:30 | Don't act until the user confirms shared understanding | Scope expansion; starts building | Same, stronger at low effort | CORRECT / CORRECT | [mm:1108]; [docs:grilling "weaker models skip the gate"] |
| grill-me, grill-with-docs | One-line wrappers that "Call the Skill tool with X" | — | — | NO-OP as behavior; a routing device that fails sometimes | [docs:grilling "never loaded grilling… real bug, still unfixed"] |
| domain-modeling | Challenge fuzzy or conflicting terms against GLOSSARY.md; update it inline | Tends to agree, doesn't push back | Same | REINFORCE / REINFORCE | [inferred] |
| domain-modeling:68-74 | ADR only if hard to reverse, surprising, and a real trade-off | Over-documents (long deliverables) | — | CORRECT / REINFORCE | [mm:1100] |
| codebase-design | Exact vocabulary (module, interface, depth, seam…); deletion test; "one adapter = hypothetical seam" | Knows Ousterhout and Feathers | Same | KNOWLEDGE (house vocabulary) + REINFORCE | [inferred] |
| codebase-design:67-95 | Dependency injection and pure-return examples | Knows them | Knows them | NO-OP | [pa:187] |
| tdd:22 | Confirm test seams with the user before any test | Doesn't ask | Doesn't ask | KNOWLEDGE (a deliberate gate); stalls unattended runs | [pa:190] |
| tdd:28-33 | Anti-patterns: implementation-coupled, tautological, horizontal slicing | Inconsistent; sometimes writes the implementation first | Same | REINFORCE / REINFORCE | [docs:tdd "defaulted to my normal habit"] |
| tdd:38 | Refactor is not part of the loop; it moves to review | Rarely refactors unprompted | Same | CORRECT (restructure based on observed skipping) | [docs:tdd:31] — observed, not measured |
| diagnosing-bugs P1 | Build a "tight, red-capable" loop first; a four-box completion criterion | Hypothesizes early | Skips verification at low effort | CORRECT / CORRECT | [mm:2230], [pa:141] (definition-of-done checks stay) |
| diagnosing-bugs:22 | "Be aggressive. Be creative. Refuse to give up." | — | — | HARMFUL (booster) | [pa:93], [pa:246] |
| diagnosing-bugs P3-6 | 3–5 ranked falsifiable hypotheses shown to the user without blocking; `[DEBUG-xxxx]` tagged logs; cleanup checklist | Partly does this | Partly | REINFORCE + KNOWLEDGE | [inferred] |
| code-review | Two separate axes (Standards, Spec), never merged or reranked; Fowler smell baseline | Single-pass review | Same | REINFORCE / REINFORCE (smells themselves: NO-OP) | [inferred] |
| code-review:66,72 | "Under 400 words" cap per reviewer; no correctness-bug axis; no tests run | Strong bug-finder [mm:2067] | — | HARMFUL to recall | [mm:1157], [pa:1f numeric ceilings] |
| implement | Typecheck and run single tests regularly, the full suite at the end; commit; then code-review | Self-verifies already | May skip at low effort | NO-OP / CORRECT | [mm:1106], [mm:2230] |
| implement-spec:15 | "Delegate all hands-on work, including debugging, to subagents" | Over-delegates | — | HARMFUL (standing mandate) / KNOWLEDGE | [pa:140], [mm:1114] |
| implement-spec:17 | Context pointers, not re-briefing | Re-explores | — | CORRECT | [mm:1128] |
| to-spec:33,41 | "A LONG… extremely extensive" list of user stories | Already writes long deliverables | — | HARMFUL / REINFORCE | [mm:1100] |
| to-spec, to-tickets | No re-interview; vertical tracer-bullet slices with blocking edges; expand–contract for wide refactors | Slices horizontally at times | — | REINFORCE + KNOWLEDGE | [inferred] |
| pr | Summary as the smallest visual; before/after evidence; one-way or two-way door plus blast radius | Generic summary | Same | KNOWLEDGE (house format) | — |
| research:6 | Always a background agent; primary sources only; cited file | Over-delegates even simple lookups | Answers from its own knowledge | HARMFUL for lookups / CORRECT | [pa:140], [mm:2228] |
| retro | Environment fixes; turn mechanical violations into checks rather than rules; hunt no-ops | No retrospective by default | — | KNOWLEDGE + REINFORCE | [pa:147] |
| handoff | Date-stamp plus "true then, re-check state"; reference artifacts instead of copying them; redact; list suggested skills | Long, self-contained docs | — | CORRECT / REINFORCE | [mm:1100] |
| teach:30 | "Never trust your parametric knowledge"; gather resources first | — | Answers from its own knowledge | REINFORCE / CORRECT | [mm:2228] |
| teach:110 | Quiz answers of equal length, varied answer position | Position bias persisted 33/33 | Same | NO-OP for position (the fix belongs in code) | [docs:teach:68] |
| teach:51 | "Beautiful… Think Tufte" | Falls back to default styles | — | REINFORCE, weak | [mm:2076] |
| wait-what | Re-pitch in ASD-STE100 plain English using GLOSSARY terms | Already plainer [mm:2069] | Jargon-prone | NO-OP / REINFORCE | [mm:2069] |
| writing-for-agents | Context pointers, two loads, information hierarchy, completion criteria, negation, hunting no-ops | n/a (authoring doctrine) | n/a | KNOWLEDGE; mostly aligns with [pa:125,187,195] | — |
| writing-for-agents:81 | Fix a no-op with a "stronger word (relentless)" | Over-applies emphasis | — | HARMFUL | [pa:84-98] |
| triage, wayfinder, wizard, prototype, to-questionnaire, setup | Workflow, state-machine and template knowledge with "Done when" criteria | — | — | KNOWLEDGE | — |

Net value against each model's default:

| Rating | Skills | Why |
|---|---|---|
| High | diagnosing-bugs, grilling, handoff, to-tickets, writing-for-agents | Each corrects a documented tendency or packs workflow knowledge cheaply |
| Medium | tdd, domain-modeling, codebase-design, retro, teach, pr, implement | — |
| Low or negative on Opus 5.5 | research, implement-spec, code-review (recall cap), to-spec | Delegation mandates, length push, review cap. research turns positive on Sonnet 5.5 |
| Near zero | grill-me, grill-with-docs, wait-what | Wrappers; their value is purely routing |

**Short descriptions and triggering.** mattpocock gains two things from its 27–419-char descriptions:
- **About 6x less listing load.** User-invoked skills stay out of the model's listing [CC docs per baseline; inferred].
- **A clean split between routing text and behavior text** [pa:212].

It loses recall on Sonnet 5.5, which under-reaches for skills [mm:2228]:
- `pr` ("Use when writing a PR body.", 27 chars) and `tdd` carry one or two triggers each.
- Keep-list item 6 allows calibrated urgency in descriptions precisely because skills under-trigger [pa:241].
- mattpocock's own docs concede the descriptions are tuned by feel ("There is no automated eval", docs/productivity/writing-for-agents.md:47).

vibe sits at the other extreme. Roughly half of each vibe description is a methodology recap, for example vibe:`skills/tdd/SKILL.md:3` and vibe:`skills/debugging/SKILL.md:3`. That recap is behavior text sitting in routing text, which [pa:212] warns against. The best position is in between: keep vibe's trigger branches (including the Vietnamese phrases) and drop the recap.

## 3. Strengths (what works on 5.5-era models)

1. **An explicit invocation axis.** `.agents/invocation.md:5-10` and `SKILL-MECHANICS.md:7-14` decide model-invoked versus user-invoked on one test: "could the model usefully reach for this autonomously?" The setting stays in sync for Claude Code (`disable-model-invocation`) and Codex (`openai.yaml` policy). Result: 16 of 27 skills cost zero listing budget and never fire by accident.
2. **An observed-failure bar.** `SCOPE.md:9` keeps a change only with "what you ran, what the skill did, what you expected", and `.out-of-scope/*.md` records each rejection with its issue numbers. This is the Anthropic audit's recency-trap and demonstrated-failure rule [pa:189,240], turned into project governance.
3. **Low-pressure register.** The 27 promoted SKILL.md files contain zero all-caps MUST/NEVER/ALWAYS/CRITICAL/IMPORTANT, and only five "Do NOT"s. Behavior is mostly stated positively, with reasons ("Why two axes", code-review:82-89).
4. **Completion criteria as levers.** diagnosing-bugs:57-66 and wizard "Done when" (:25,31) give checkable definitions of done, which the audit keeps [pa:141]. The "leading word" anchors (*tight*, *red*, *frontier*, *tracer bullet*) compress whole procedures into one token.
5. **Honest human docs.** Every docs page has "It's working if" bullets a user can check without opening SKILL.md (`.agents/writing-docs.md:58-60`). "Common questions" names known failures with issue links (tdd #746, #589; grilling's composition bug). The docs work as field evidence that vibe lacks.
6. **Distribution that has been verified.**
   - Install routes: the official `claude-plugins-official` listing, plus the repo's own marketplace for Codex and Copilot.
   - The plugin `version` is synced from `package.json` by changesets.
   - The routes were tested on dated versions: ADR 0002 updates of 2026-08-05 and 2026-10-07.
   - The findings include "Codex still drops symlinks" (`.agents/adr/0002…md:45`). That fact matters for vibe's symlinked `.agents/skills`.
7. **Facts versus decisions** (grilling:28), and **context pointers instead of duplicated briefs** (implement-spec:17, handoff:14). Both directly reduce Opus 5's re-exploration cost [mm:1128].

## 4. Defects

| path:line | Anti-pattern | Proposed fix |
|---|---|---|
| skills/engineering/diagnosing-bugs/SKILL.md:22 | 1a booster ("Be aggressive… Refuse to give up") [pa:93,246] | Delete; the Phase 1 completion criterion already carries the demand |
| skills/productivity/grilling/SKILL.md:28 | Subagent mandated for every fact lookup [pa:140; mm:1124] | "Look facts up yourself; use a subagent only for a wide investigation" |
| skills/engineering/research/SKILL.md:6 | Background-agent mandate even for one-fact lookups [pa:140] | Scale by tier (as vibe research does); delegate only bounded or open research |
| skills/engineering/implement-spec/SKILL.md:15 | Coordinator "delegate all hands-on work" mandate [pa:140] | Rewrite into the when-to-delegate block [mm:1116-1135] |
| skills/engineering/code-review/SKILL.md:66,72 | Numeric output ceiling ("Under 400 words") on reviewers depresses recall [pa:1f; mm:1157]; no axis for correctness bugs | Remove the cap; report every finding with confidence and severity; add a correctness pass that runs the tests |
| skills/engineering/to-spec/SKILL.md:33,41 | Demands a long deliverable ("LONG… extremely extensive") [mm:1100] | "One story per distinct actor goal; stop when coverage is complete" |
| skills/engineering/tdd/SKILL.md:3 vs :38 | Description promises refactor; body removes it. A cross-file contradiction kept on purpose for triggering [pa:192; docs:tdd:51] | Description "red-green; refactor happens in code-review" |
| skills/engineering/pr/SKILL.md:3 | 27-char trigger on a model-invoked skill; under-trigger risk on Sonnet [mm:2228; pa:241] | Add branches: opening a PR, filling a template, MR description |
| skills/productivity/writing-for-agents/SKILL.md:81 | Recommends stronger intensifiers to beat a no-op [pa:84-98] | Recommend a stated reason or a check instead of a louder word |
| skills/engineering/ask-matt/SKILL.md:40 | Volatile specific: "~150k tokens on state-of-the-art models" [pa:191] | Drop the number or date it |
| skills/productivity/teach/SKILL.md:110 | Prose fix their docs show fails 33/33 [docs:teach:68; pa:147] | Shuffle answers in an `assets/` component |
| CLAUDE.md:27 | "Always fresh context" for every subagent. A NO-OP in Claude Code, where non-fork agents start fresh, and it bans forks where continuity helps | Keep it as a per-harness note (Codex forks by default) |
| `.agents/invocation.md:16` | Claims "Call the Skill tool" raises the hit rate, yet docs record unreliable loading; unmeasured | Measure, or replace with harness preloading |
| Repo-wide | No evals; the no-op test is "run the document" by hand (docs/productivity/writing-for-agents.md:47) | Trigger and behavior evals per promoted skill |

## 5. Recommendations (for vibe, ranked)

| # | Change | Why | Size | Expected effect | Verify |
|---|---|---|---|---|---|
| 1 | Add an invocation axis via the adapters (ADR 0004): mark `evolve` and `instinct-review` user-invoked, plus future workflow commands | They are human-driven `/` commands with approval steps. ~1.2k listing chars saved; no spurious firing. `disable-model-invocation` is not spec-legal outside Claude Code (vibe:`prompt-guru/references/skills-authoring.md:29`), so emit it per platform in the adapter, never in canonical `skills/` | M | Smaller listing; fewer false triggers | `/doctor` listing size; trigger eval shows 0 auto-fires |
| 2 | Cut vibe descriptions to triggers first (~400–700 chars): keep phrasings and Vietnamese triggers, drop methodology recaps | Routing text is not behavior text [pa:212]; the listing budget drops the least-used descriptions on overflow | M | Same recall, about half the load | Trigger eval on Sonnet 5.5 (Eval 2) |
| 3 | Adopt the SCOPE.md bar in CONTRIBUTING: a skill or rule change needs an observed failure or a failing eval case. Add `docs/out-of-scope/` for rejected ideas, citing their source | Codifies [pa:189,240]. vibe MAINTENANCE.md already says "treat as a new test case"; this generalizes it | S | Stops recency-trap rules | Review new PRs against the bar |
| 4 | Add "It's working if" checkable signals to each skill (in MAINTENANCE.md) and derive eval graders from them | Bridges human docs and vibe's evals | S | Cheaper eval authoring | Each bullet maps to a grader |
| 5 | Give `evolve` retro's routing rule: a mechanical lesson becomes a deterministic check (hook, lint, CI), not prose | Unenforced prose is cruft [pa:147]; vibe already enforces security in `hooks/` | S | Fewer always-on rule lines | evolve outputs include a hook or check option |
| 6 | Add to `debugging` the "tight, red-capable loop" completion checklist and `[DEBUG-id]` tagged instrumentation | Checkable definition of done [pa:141]; counters skipped verification at low effort [mm:2230] | S | Fewer unverified "fixed" claims | Eval: seeded flaky bug |
| 7 | Add to the reporting handoff form: date-stamp, "true then, re-check state", reference artifacts by path | Counters long, duplicative deliverables [mm:1100] | S | Shorter, safer handoffs | reporting eval case |
| 8 | Test grilling's "frontier rounds + recommended answer" against brainstorming's one-question-per-message | Possibly fewer turns. The recommendation already matches vibe's "recommend one" rule | M | Fewer turns to an approved brief | Eval 1 |
| 9 | Add a Merge Danger section (one-way/two-way door, blast radius) and before/after evidence to the git-workflow PR body | Sharper risk call than "Risk & rollback" | S | Better PR decisions | Review samples |
| 10 | Record mattpocock's distribution findings in the ADR 0005 gate notes (Codex drops symlinks; Codex accepts a `skills` array and falls back to `.claude-plugin/`) | Hard-won facts for vibe's undecided channel | S | Better-informed gate | ADR successor cites them |

## 6. Eval candidates

| Behavior | Why uncertain | Test prompt | Pass |
|---|---|---|---|
| Frontier rounds vs one question per message | Turn count against coverage is unmeasured on both models | Scripted user: "Add rate limiting to our public API" (fixture repo); run vibe brainstorming with and without rounds | ≤60% of the user turns, with no more unresolved decisions in the brief |
| Trimmed vibe descriptions | Sonnet 5.5 under-triggers [mm:2228]; recap text may or may not help | 20 should-trigger prompts (8 Vietnamese) and 10 near-miss prompts for tdd and debugging; current vs ~450-char versions | Trimmed recall ≥ current −5pp; false positives no higher |
| TDD refactor step | mattpocock's docs say agents skip it; vibe keeps it | "Add currency rounding to `price.ts`" in a fixture with duplication; vibe tdd vs refactor-in-review | Refactor commit present and suite green, or measurably no worse when deferred |
| "Call the Skill tool with X" vs prose hand-off | mattpocock claims a higher hit rate, but its docs show failures | debugging skill on a failing-test fixture; does `Skill(tdd)` fire? | ≥80% fire rate and > prose baseline across 10 runs |
| Reviewer cap and axis split | Suspected recall loss [mm:1157] | Seeded diff with 3 correctness bugs, 2 spec gaps, 1 standards gap; mattpocock code-review vs vibe code-reviewer | Recall on correctness bugs; higher is better, report both |

## 7. Head-to-head vs vibe

| Dimension | mattpocock | vibe | Ahead and why |
|---|---|---|---|
| Listing cost | 11 M skills, ~2.15k chars | 16 skills, ~13.6k chars | **mattpocock**: about 6x cheaper, with descriptions as routing text |
| Trigger recall on Sonnet 5.5 | 1–3 triggers each, English only | Many phrasings, English and Vietnamese | **vibe** [inferred]; unmeasured on both sides |
| Invocation axis | Explicit; two harnesses kept in sync | None (all model-invoked) | **mattpocock** |
| Composition | "Call the Skill tool" (unreliable per own docs) | Prose hand-offs; agents preload `skills:` | **vibe** for agents (deterministic preload); tie for skill-to-skill hand-offs |
| Subagent policy | Mandates (research, grilling, implement-spec); blanket "fresh context" rule | parallel-agents decides solo vs fan-out, fork vs fresh, model routing | **vibe** matches [mm:1114] |
| Register | No caps; one booster | Long bodies; some emphasis | **mattpocock** on terseness |
| Evidence | None; field reports in docs | 5 skills with evals; 3 benchmarks on record | **vibe** |
| Change governance | SCOPE bar, out-of-scope records, changesets | ADRs (append-only), spec gate, MAINTENANCE source registry | Split: mattpocock on observed-failure gating; vibe on decision provenance |
| Distribution | Official marketplace, Codex, Copilot; versioned | Deferred (ADR 0005); adapters planned | **mattpocock**, but vibe's deferral is deliberate |
| Always-on rules and hooks | None (git-guardrails frozen in misc) | rules/ packs plus security and learned hooks | **vibe**: deterministic enforcement |
| Human docs | Per-skill pages, "It's working if", router | README list, docs map | **mattpocock** |
| CI | YAML-parse check, `claude plugin validate` (manual) | skills-ref spec validation in CI, pytest for hooks | **vibe** |
| Learning loop | `retro`, one-shot and user-invoked | Capture hooks, human review, `/evolve` | **vibe**; retro's check-first routing is worth borrowing |
| tdd | Seams agreed first; refactor deferred; no "what earns a test" rule (their gap #746) | Scope rules, test list, commit tests first, tamper-evident gates | **vibe** (it fills their open gap) |
| debugging | Loop-first, 3–5 hypotheses, tagged logs | Evidence-first, one hypothesis at a time, circuit breakers, RCA reporting | Tie: mattpocock's loop criterion; vibe's circuit breakers |
| Review | Two axes, capped, no tests run | Two classes, SHA-pinned, runs checks, read-only lane | **vibe** (though giving-feedback's "about three advice items" is also a recall filter) |
| Interview | Frontier rounds with recommended answers | One question per message, 2–3 approaches, premise test | Unproven; see Eval 1 |
| Spec flow | to-spec, to-tickets, implement(-spec); anti-Spec-Kit (README:17) | Spec Kit plus parallel-agents | Different philosophies; vibe is committed by its constitution |
| Per-repo setup | setup skill writes `docs/agents/*` | Harness Setup wizard is still planned | **mattpocock** (it exists) |

**Pros of mattpocock relative to vibe**
- Lean context.
- An invocation axis.
- Failure-gated scope.
- Honest docs.
- Shipped multi-harness distribution.
- Checkable completion criteria.

**Cons relative to vibe**
- No evals.
- No enforcement layer.
- Subagent mandates that clash with Opus 5.5's tendency to over-delegate.
- A composition mechanism its own docs call unreliable.
- English-only triggers.
- Curated for a single person: new skills are closed (`.out-of-scope/new-skills.md`), and the docs process depends on a private wiki path (`.agents/writing-docs.md:50`).

**Reject (and why)**
1. **Replacing Spec Kit with to-spec/to-tickets/implement-spec.** It conflicts with vibe's constitution and its spec gate. The Spec Kit outputs are generated and managed files (principle I), so ideas like tracer-bullet slices and expand–contract go into parallel-agents guidance, not into the generated files.
2. **Shipping marketplace manifests now.** ADR 0005 forbids distribution files before the gate. Adopting them needs a successor ADR.
3. **Delegation mandates**, meaning an always-background research agent, a subagent per fact, and "delegate all hands-on work". They conflict with [mm:1114] and [pa:140], and with vibe's solo-vs-fan-out decision.
4. **A blanket "fresh context for every subagent" rule.** vibe's fork-vs-fresh distinction is more precise.
5. **Word caps on reviewers and "stronger word" fixes.** Per [pa:1f] and [pa:84-98] respectively.
6. **Tuning by hand, without evals** (docs/productivity/writing-for-agents.md:47). vibe's eval practice is the stronger position.
7. **A mandatory "confirm seams with the user" gate in tdd.** It stalls unattended runs; vibe's visible test list achieves the same alignment without blocking.
8. **The em-dash ban and other house-style rules.** They change no behavior and would cost churn across the repo.
