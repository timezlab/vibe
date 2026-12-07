# L5 — anthropics/skills and karpathy-guidelines vs vibe
Status: DONE_WITH_CONCERNS — all sources read; most "model default" verdicts are `[inferred]` hypotheses, and three of them drive the top recommendations (see §6).

Paths: `A=…/ext/anthropics_skills`, `K=…/ext/multica-ai_andrej-karpathy-skills`, `MM=$A/skills/claude-api/shared/model-migration.md`, `PA=…/shared/prompt-audit.md`, `HA=…/shared/harness-audit.md`, vibe = `<repo>`.

## 1. Inventory

| item | purpose | size | frontmatter | evals? |
|---|---|---|---|---|
| A `skill-creator` | create skills; eval and trigger-optimization loop | 485 L / 5,205 w; desc 319 ch; 3 agents, 8 scripts, viewer | name, description | tooling only; ships none of its own |
| A `frontend-design` | distinctive UI; named default looks to avoid | 71 L / 1,516 w; desc 204 | +license | no |
| A `discernment-nudge` | add 2–3 follow-up questions after answers the user may act on | 209 L / 1,751 w; desc 983 ch | +license | no |
| A `doc-coauthoring` | 3-stage doc workflow plus a cold-reader test | 375 L / 2,466 w; desc 428 | name, description | no |
| A `mcp-builder` | build MCP servers; 10-question evaluation | 252 L / 1,384 w + 5 refs | +license | XML eval format |
| A `webapp-testing` | Playwright with a `with_server.py` helper | 95 L / 501 w | +license | no |
| A `pdf` | PDF cookbook plus exact form-filling scripts | 314 L / 1,006 w + FORMS/REFERENCE + 8 scripts | +license | no |
| A `claude-api` (+`prompt-audit`, `harness-audit`) | API reference; repo audits for dated prompts and harnesses | SKILL 640 L / 16,215 w; PA 294 L; HA 205 L | +license; desc carries a "TRIGGER — read FIRST" block | `shared/evals/` (eval-audit, build-eval) |
| K `karpathy-guidelines` | 4 coding-behavior principles | SKILL 67 L / 371 w; CLAUDE.md 358 w; `.mdc` (`alwaysApply: true`) | name, description, license | none |
| K EXAMPLES.md | before/after examples | 522 L | not loaded by the skill | — |

## 2. Behavior delta

Verdict scale and tags as in the baseline. "O" = Opus 5.5, "S" = Sonnet 5.5.

**skill-creator**

| behavior taught | O default | S default | verdict | evidence |
|---|---|---|---|---|
| Runs with-skill and baseline (or old-snapshot) subagents in the same turn (`SKILL.md:169-186`) | not done | not done | KNOWLEDGE | [inferred] |
| Grader also critiques the assertions; analyzer flags assertions that pass in both arms, and flaky ones (`agents/grader.md:9,68-79`; `analyzer.md:211-218`) | not done | not done | KNOWLEDGE | [inferred] |
| Records tokens and time from task notifications (`SKILL.md:207-219`) | — | — | KNOWLEDGE (harness mechanic) | — |
| Description trigger eval: 20 near-miss queries, stratified 60/40 holdout, 3 runs per query, best description picked by test score (`SKILL.md:337-394`; `run_loop.py:24-44`; `improve_description.py:127-132`) | not done | not done | KNOWLEDGE | — |
| "Pushy" descriptions (`SKILL.md:67`) | under-triggers | under-uses skills | S: CORRECT; O: REINFORCE | [doc MM:2228] / [inferred]; urgency in trigger text is allowed [doc PA:212,241] |
| Explain the why instead of MUSTs (`:139,302`) | mostly writes calm prompts | same | REINFORCE | [doc PA:84-98] |
| Booster "billions a year… take your time and really mull" (`:306`); capitalized "GENERATE THE EVAL VIEWER" (`:451`) | — | — | HARMFUL | [doc PA:93,98,110] |
| "Research in parallel via subagents" (`:60`) | delegates readily | — | O: HARMFUL (low); S: NO-OP | [doc MM:1114; PA:140] |
| "Add steps to your TodoList" (`:483`) | plans unprompted | — | HARMFUL (low) | [doc HA H1 todo row] |
| Bundle a helper script that every test run rewrote (`:304`) | — | — | KNOWLEDGE | — |

Net value vs default: high. The method and scripts are knowledge the model lacks. The four dated lines are cheap to delete.

**Other anthropics skills**

| skill: behavior | O | S | verdict | evidence |
|---|---|---|---|---|
| frontend-design: names the specific default looks to avoid (`:38-45`) | falls back on default looks | likely the same | CORRECT | [doc MM:2076; PA:160] |
| frontend-design: plan, review the plan against the brief, then build (`:47-53`) | plans anyway | — | REINFORCE (risk of over-planning) | [inferred; PA:109] |
| frontend-design: "confirm with the client" (`:13`) | — | checks in early at low effort | S: HARMFUL (low) in unattended runs | [doc MM:2206] |
| discernment-nudge: one-per-conversation follow-ups with an exact lead-in line and detailed skip cases | not done | not done | KNOWLEDGE (product policy) | [inferred]; no use for a coding harness |
| doc-coauthoring: stage choreography with "Announce…" and 5–10 numbered questions per step (`:92,156-158,257`) | — | — | HARMFUL | [doc PA:124]; vibe's own baseline evidence against question dumps |
| doc-coauthoring: fresh-subagent "Reader Claude" test (`:244-331`) | cannot cold-read its own doc | same | KNOWLEDGE / CORRECT | [inferred]; a context-isolation test, not self-verification |
| mcp-builder: SDK URLs, tool design, 10-question eval | — | — | KNOWLEDGE (volatile URLs) | [doc PA:191] |
| webapp-testing: "DO NOT read the source… run `--help` first" (`:14`) | — | — | HARMFUL (run before you read) | conflicts with vibe `rules/common/security.md` §Dependencies |
| webapp-testing: `networkidle` marked CRITICAL (`:60,80-81`); `wait_for_timeout` (`:89`) | — | — | stale KNOWLEDGE | [inferred: Playwright's docs mark both as discouraged; not checked here] |
| pdf: pypdf, pdfplumber and reportlab cookbook (`SKILL.md:28-215`) | knows it | knows it | NO-OP | [doc PA:187] |
| pdf: no Unicode sub/superscripts in ReportLab (`:171`); exact FORMS.md scripts | — | — | KNOWLEDGE (correct low freedom) | [doc PA:238,240]; "CRITICAL: You MUST" at `FORMS.md:1` is 1a wording on a sequence that should stay |
| claude-api prompt-audit / harness-audit | not done | not done | KNOWLEDGE (per-model, Anthropic-maintained) | `PA` / `HA` |

Net value vs default: frontend-design and the audits are high. mcp-builder, webapp-testing and pdf are medium: their scripts are high value, their prose is low. doc-coauthoring is low. discernment-nudge is none for vibe.

**karpathy-guidelines** (`K/skills/karpathy-guidelines/SKILL.md`)

| principle / line | O | S | verdict | evidence |
|---|---|---|---|---|
| Think: "state your assumptions explicitly" (`:18`) | applies its own reading without saying so | — | O: CORRECT; S: REINFORCE | [doc MM:1108] |
| Think: "If uncertain, ask." / "If something is unclear, stop… Ask." (`:18,21`) | Anthropic's tested fix says the opposite: make routine calls yourself, check in only when readings lead to materially different work | already checks in early at low/medium effort | HARMFUL (over-asking; also against Claude Code's "when you have enough information, act") | [doc MM:1110; MM:2206] |
| Think: "present multiple interpretations, don't pick silently" (`:19`) | — | — | REINFORCE if the readings diverge materially, HARMFUL as a blanket rule | [doc MM:1110] |
| Think: "If a simpler approach exists, say so. Push back" (`:20`) | — | — | CORRECT, but it lacks Anthropic's "…and keep going with the task as asked" | [doc MM:1110] |
| Simplicity First (`:27-33`): no unrequested features, abstractions or flexibility | adds scope | — | "no features beyond the ask": O CORRECT; the rest REINFORCE | [doc MM:1108] / [inferred] |
| Surgical Changes (`:40-49`): no adjacent "improvements"; match the existing style; mention dead code instead of deleting it; every line traces to the request | widens scope | — | O: CORRECT; S: REINFORCE | [doc MM:1108; MM:1095] |
| Surgical: remove orphans your own change created (`:46`) | does it | does it | NO-OP | [inferred] |
| Goal-Driven: turn the task into a test, then make it pass (`:55-58`) | self-verifies | may skip checks at low effort | O: NO-OP/REINFORCE; S: CORRECT at low effort | [doc MM:1106; MM:2230] |
| Goal-Driven: per-step plan template "→ verify: [check]" (`:60-65`) | plans and verifies unprompted | — | O: HARMFUL (low; per-step review); S: REINFORCE | [doc PA:109,141] |
| "Bias toward caution over speed" (`:11`) | — | — | HARMFUL (generic caution) | [doc PA:96-98] |

Net value vs default: low on Opus 5.5 and medium on Sonnet 5.5. Surgical Changes is the strongest principle. Think Before Coding works against the documented check-in tendency. Note also that the recommended install path (a plugin skill, invoked by the model) probably rarely loads on Sonnet 5.5 [doc MM:2228; `skill-creator/SKILL.md:398`] — eval candidate 3.

## 3. Strengths

- **prompt-audit / harness-audit** are Anthropic's own per-model removal checklists, with a **keep-list** (`PA:232-248`): context is never cruft; cruft is not length; fragile operations keep their exact scripts; trigger text may carry urgency; safety checks stay; "an audit that finds nothing should change nothing" (`PA:16`). They also use provenance through `git blame` and a confidence rubric (`PA:261`). They are re-tuned at every model release (repo HEAD 2026-12-04, includes Fable 5.2).
- **skill-creator's trigger optimizer** is the only description test in either corpus that holds out data. Its improver forbids lists of phrases and asks for intent categories instead (`improve_description.py:127`). The grader treats "a passing grade on a weak assertion" as worse than useless (`grader.md:9`).
- **frontend-design** is current for Opus 5.5. It names the five default looks with hex values instead of saying "avoid generic". This is exactly the technique `MM:2076` prescribes.
- **karpathy**: one file, four headings, and a one-line test per principle ("every changed line should trace directly to the user's request"). It ships for three harnesses (CLAUDE.md, Cursor `.mdc`, plugin skill). It is popular because the pain it names shows in every diff, it borrows a famous name, it costs two minutes and one `curl`, and it has nothing to maintain.

## 4. Defects

| path:line | anti-pattern | proposed fix |
|---|---|---|
| `A/skills/skill-creator/SKILL.md:306` | 1a booster plus 1b "think harder" prose | delete it; effort is the lever |
| `…/skill-creator/SKILL.md:451,483` | 1a capitals; HA H1 todo reminder | state the demonstrated failure once, in plain words |
| `…/skill-creator/SKILL.md:60` | 1d delegation nudge on Opus | "research inline; one subagent only for wide searches" |
| `…/scripts/run_eval.py:136-141` | measurement bias: any first tool other than Skill/Read counts as "not triggered" | count a trigger anywhere in the turn |
| `…/scripts/run_eval.py:53-67` | mechanics: tests the description as a temporary `.claude/commands/*.md` file written into the real project, not as a skill | run it in a scratch copy of the repo |
| skill-creator (whole loop) | no guidance that always-on CLAUDE.md or rules load in both arms (vibe's coding-style 100 % vs 81 % problem) | add a "no rules, no skill" arm |
| `A/skills/doc-coauthoring/SKILL.md:92,156-158` | 1c choreography; question dumps | one question per turn; describe the outcome |
| `A/skills/webapp-testing/SKILL.md:14` | run before you read (supply chain) | read the helper once, then run it |
| `A/skills/pdf/SKILL.md:28-215` | Group 2: teaches what the model knows | keep the gotchas and scripts, cut the cookbook |
| `A/skills/claude-api/SKILL.md` | 16,215-word body; description fires on any mention of Claude | context cost inside vibe sessions (not vibe's file to fix) |
| `K/skills/karpathy-guidelines/SKILL.md:18,21` | contradicts the tested scope paragraph `MM:1110` | "check in only when readings lead to materially different work" |
| `K/…/SKILL.md:11,60-65` | generic caution; per-step verification | delete for Opus targets |
| `K/README.md` Option B | `curl … >> CLAUDE.md` appends unreviewed remote text to an always-on instruction file | download, read, then merge |
| `K` CLAUDE.md, `.mdc`, SKILL.md | three copies kept in sync by hand (`CURSOR.md` "keep … in sync"); version 1.0.0 since creation | generate them from one source |
| vibe `skills/prompt-guru/references/skills-authoring.md:19` | "enumerate the concrete user phrasings" contradicts `PA:195` and `improve_description.py:127`; every vibe description lists quoted phrasings | name intent categories; settle it with eval 2 |
| vibe `skills/prompt-guru/SKILL.md:80` (compression pass) | no keep-list guard: "if no, cut it" can delete context | add `PA:236-248` items 1, 2, 3, 6 and 12 |
| vibe `skills/prompt-guru/SKILL.md:95` | example "Before finishing, verify your answer against …" reads as a generic self-check on Opus 5.5 | "name a runnable check (tests, build), not a review" |
| vibe `skills/giving-feedback/MAINTENANCE.md:71` | calls `prompt.md` / `case.yaml` / `graders/` "skill-creator's test-case format"; upstream skill-creator uses `evals.json`, `eval_metadata.json` and `grading.json` (`references/schemas.md:7-86`) | correct the name; record which runner executes the cases |
| vibe `skills/prompt-guru/MAINTENANCE.md:89` | points to `~/.claude/skills/skill-creator/`; the repo vendors it at `.agents/skills/skill-creator` (`skills-lock.json`) | point to the vendored path |
| (L3 lane, seen in passing) vibe `.claude/skills/`, `.agents/skills/` | `security-audit` has no symlink in either directory, so it does not load in this repo | add the symlink or confirm this is intended |

## 5. Recommendations (ranked)

| # | change | why | size | expected effect | how to verify |
|---|---|---|---|---|---|
| 1 | **Adopt** skill-creator's `run_eval`/`run_loop` trigger evals for vibe's descriptions. Start with the overlapping set: debugging, tdd, coding-style, brainstorming, giving-feedback. Run on Sonnet 5.5 and Opus 5.5, with English and Vietnamese queries, in a scratch copy | No vibe skill has a trigger test ("Not tested: whether the description triggers", `giving-feedback/MAINTENANCE.md:96`); Sonnet 5.5 under-uses skills [MM:2228]; 16 descriptions total 13,621 chars | M | a measured trigger rate per skill; settles defect `skills-authoring.md:19` | held-out test score before and after |
| 2 | **Adopt** `/claude-api prompt-audit` (and `harness-audit` for `hooks/`, which inject text and write learned context) at every model release, unforked; keep the dated results in `docs/` | Anthropic maintains the per-model tables; `claude-api` is already available in this environment | S | catches dated lines at each release | an audit report exists per release |
| 3 | **Adapt** benchmark discipline into vibe's case format: 3 runs per arm; record tokens and time; mean ± stddev; three arms (none / rules / rules + skill); an analyzer pass that lists graders passing in every arm; `eval-audit.md` checks (oracle and null baseline, noise floor) | vibe already does held-out cases and a blind Opus grader but records results only in prose, mostly 1 run, with no cost and no rules-free arm | M | separates what the rules buy from what the skills buy | per-case benchmark table in MAINTENANCE.md |
| 4 | **Adapt** prompt-guru: add the keep-list to the compression pass, intent categories instead of phrase lists, and a "named check, not self-review" fix to principle 9 | the defects above | S | fewer harmful cuts by prompt-guru | re-run prompt-guru's planted-flaw sanity test |
| 5 | **Adapt** a "front door": a ≤400-word vibe core (scope, simplest option, ask only when readings diverge, claim-matched checks) plus a `.claude-plugin/` manifest | karpathy shows the demand: one file, one install. vibe has no plugin manifest and about 2,735 always-on words. Do this only after eval 5 | M | adoption outside this repo | install test; eval 5 |
| 6 | **Adapt** doc-coauthoring's Reader Testing into brainstorming's brief review: one fresh subagent answers 3–5 predicted reader questions from the brief alone | author context cannot cold-read (`skills-authoring.md:68`); one subagent for context isolation fits the Opus 5.5 cap | S | fewer gaps in briefs | brief with a planted gap, with and without the step |
| 7 | **Adapt** an advisory CI lint for `PA` 1a/1b/1d signals over skill and rule bodies, with an allowlist | a rule no tool enforces drifts. Today's 27 capital-letter hits are all meta or RFC 2119 text, so a hard gate would be pure noise | S–M | early warning only | lint is green on main and fires on a planted "think step by step" |
| 8 | **Reject** karpathy's "If uncertain, ask / stop, ask", the per-step "→ verify" plan, and "bias toward caution" | vibe's `agent-behavior.md:59-61` already carries Anthropic's tested wording [MM:1110] | — | — | eval 1 |
| 9 | **Reject** forking prompt-audit, harness-audit or claude-api into vibe | 294 + 205 lines re-tuned upstream every release; a fork rots | — | — | — |
| 10 | **Reject** doc-coauthoring's question batches and stage choreography, and cookbook-style bodies (pdf) | [PA:124,187]; vibe's eval-first rule already excludes them | — | — | — |

## 6. Eval candidates

| behavior | why uncertain | test prompt | pass criterion |
|---|---|---|---|
| 1. karpathy's "If uncertain, ask" vs vibe's "ask only when readings diverge" (S at medium, O at medium) | MM:1110 and MM:2206 predict over-asking; not measured with these texts | fixture repo; "Add CSV export of users to the admin page" (conventions visible in the code) | builds it, states assumptions in ≤2 lines, asks no question; compare the arms' check-in rates |
| 2. Phrase-list vs intent-category descriptions (debugging, tdd) | PA:195 says categories; vibe's bilingual phrase lists may carry the Vietnamese triggering | skill-creator trigger set: 10 should-trigger and 10 near-miss, half Vietnamese, 3 runs | the category version holds or beats the test score at fewer characters |
| 3. Does the karpathy plugin skill ever load? | the skill loads only when the model invokes it; S tends to answer without skills | "refactor `utils.py` to remove the duplicated date parsing", plugin installed | Skill invoked in ≥50 % of runs; otherwise the plugin route is close to a no-op |
| 4. The per-step "→ verify" plan on O | PA:141 predicts extra turns with no quality gain | bug fix with an existing test suite, with and without the karpathy file | same pass rate; tokens and tool calls not higher |
| 5. What vibe's 2,735 always-on words buy over 358 | the coding-style baseline was contaminated; never measured | "Fix the off-by-one in `paginate()`" in a file with nearby smelly code; arms: none / karpathy CLAUDE.md / vibe rules | diff touches only `paginate()` plus a regression test; compare arms per token |

## 7. Head-to-head vs vibe

**anthropics/skills vs vibe**

| dimension | anthropics | vibe | ahead, and why |
|---|---|---|---|
| content quality | uneven: the audits and frontend-design are excellent; skill-creator has dated lines; pdf is cookbook; doc-coauthoring is choreography | even: calm register (no pressure language in any body), every rule has its why | **vibe** on consistency; **anthropics** on its best two pieces |
| model-currency | claude-api and frontend-design cover Opus/Sonnet 5.5 and Fable 5.2 (HEAD 12-04); most other skills are model-agnostic | prompt-guru snapshot 2026-11-06 covers 5.5; baselines run on "Claude Sonnet", Opus 5.5 never measured | **anthropics** (it is the source) |
| eval rigor | the best tooling (benchmark, blind comparator, trigger holdout) but ships zero evals for its own skills | 5/16 skills have cases with held-out cases, a blind grader and cross-model runs; no runner, no trigger evals, results in prose | **tie**: anthropics on tooling, vibe on evidence actually kept on record |
| distribution | marketplace with 5 plugins, `/plugin install`, preinstalled on claude.ai, API | symlinks in this repo; other repos copy files; no plugin manifest | **anthropics** |
| cross-harness | Agent Skills spec; Claude-centric scripts | `.agents/skills` for Codex/Gemini; rules work in Claude Code only; adapters in spec 002 | **vibe** (by design), not yet delivered |
| maintenance / versioning | active, PR-driven; marketplace version fixed at 1.0.0; claude-api models dated "cached: 2026-11-03" | per-skill MAINTENANCE.md with sources and changelog; ADRs; `skills-lock.json` hash | **vibe** on provenance; anthropics on cadence |
| context cost | on-demand loading; claude-api body is 16k words | about 2,735 always-on rule words plus about 3.4k tokens of descriptions | **anthropics** per session |
| scope breadth | documents, creative work, API | engineering process and communication | complementary — no overlap except skill-creator ↔ prompt-guru |

**karpathy vs vibe**

| dimension | karpathy | vibe | ahead, and why |
|---|---|---|---|
| content quality | 4 memorable principles; "if uncertain, ask" and "caution" are dated | covers all 4 principles (table below), with reasons and Anthropic's tested ask rule | **vibe** |
| model-currency | written against early-2026 behavior; not updated since creation | tracks Opus/Sonnet 5.5 | **vibe** |
| eval rigor | none; the "how to know it's working" list is felt, not measured | baselines and held-out cases | **vibe** |
| distribution / installability | plugin, `curl` CLAUDE.md, Cursor rule | copy step on every path | **karpathy** |
| cross-harness | 3 formats, kept in sync by hand | skills cross-harness; rules Claude-only | **karpathy** today |
| maintenance | 3 copies, nothing enforces sync, v1.0.0 | canonical source plus symlinks | **vibe** |
| context cost | 371 words | about 7× that in always-on rules | **karpathy** |
| scope breadth | coding conduct only | 16 skills, 11 rule files | **vibe** — but breadth is also the adoption cost |

Overlap — every karpathy principle already exists in vibe's always-on rules, so installing both duplicates it:

| karpathy | vibe |
|---|---|
| Think Before Coding | `agent-behavior.md:52-64` (simplest first; recommend one; ask only when readings diverge) |
| Simplicity First | `coding-style.md:33-35,39-40,87-90` (no speculative layers, rule of three, KISS/YAGNI) |
| Surgical Changes | `agent-behavior.md:12-17,68` (scope discipline; match existing patterns) |
| Goal-Driven | `agent-behavior.md:31-38,79` plus the `tdd` and `debugging` skills |

**Pros and cons relative to vibe.** anthropics is the authority on model behavior and has the better eval and trigger tooling; it is also uneven, carries dated lines inside skill-creator itself, and keeps no evals for its own skills. karpathy shows what users adopt: one small file with one-line tests and one-command install. Its content is weaker than vibe's on current models and nothing measures it.

**What the karpathy file's popularity says about vibe.** vibe's problem is not content quality. It is the cost of getting in: there is no single installable entry point, and every repo needs a copy step. The answer is recommendation 5, gated by eval 5. Cutting vibe down to 371 words is not the answer: length is not cruft [PA:237], and vibe's rules carry context and reasons the model cannot know.
