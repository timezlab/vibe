# L2 — vibe process, communication and learning skills (8) and their eval suites
Status: DONE_WITH_CONCERNS — every verdict on how a skill changes behaviour compared with the model's default is `[inferred]` or rests on old Sonnet-only runs. No arm has measured Opus 5.5 or Sonnet 5.5 without the skill, so this report gives hypotheses, not measurements. One verified defect is mechanical: `evolve` tells the agent to add a frontmatter key that the repo's own validator rejects.

## 1. Inventory

Sizes: SKILL.md lines / body words; description chars (spec limit 1,024, listing cap 1,536). Frontmatter: all 8 use only `name` + `description`.

| Skill | Purpose | SKILL.md | refs | desc chars | evals/ |
|---|---|---|---|---|---|
| brainstorming | interview a vague idea into an approved design brief | 54 / 847 | 3 files, 190 lines | 754 | none |
| docs-architect | Spec Kit setup, docs tree, ADRs, AGENTS.md, freshness | 106 / 1,327 | 7 files, 809 lines | 781 | 1 case, 6 graders |
| evolve | graduate approved instincts into skills or rules, then retire them | 70 / 458 | — | 621 | none (memory: 24/24 vs 16/24, evals kept outside the repo) |
| instinct-review | human verdicts on pending instincts, plus the file moves | 83 / 516 | — | 570 | none (same) |
| explaining | concept or procedure explanations: contrast, example, warnings | 114 / 871 | en 77, vi 64 | 926 | 2 cases, 12 graders |
| reporting | status, handoff, SBAR, after-action review | 87 / 748 | — | 962 | 2 cases, 14 graders |
| giving-feedback | reviews: must-fix vs advice, observation→concern→next step | 121 / 883 | vi 56 | 910 | 2 cases, 13 graders |
| tutoring | teach without handing over the answer: levels, hint ladder | 134 / 1,086 | vi 53 | 992 | 2 cases, 12 graders |

The 8 descriptions total 6,516 chars. The four communication skills account for 3,790 chars, about 950 tokens, in every session's listing. `rules/common/communication.md` adds another 61 lines that are always loaded.

Pressure language is low. Only 1 all-caps keyword appears across all 8 bodies (docs-architect). The emphatic phrasings are concentrated in brainstorming: "Non-negotiable" (`references/interviewing.md:50`), "ruthlessly" twice, and "Don't skip ahead".

## 2. Behavior delta

Sources are cited as `[doc N]` = `model-migration.md` line N. Opus 5.5 inherits Opus 5's tendencies (lines 1071–1157), with plainer reporting (2069) and fewer unsupported claims (2067). Sonnet 5.5 tends to answer from its own knowledge rather than load skills or tools (2228).

### explaining
| Behavior taught | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Answer first; picture before detail | does it | mostly | NO-OP (Opus) / REINFORCE (Sonnet) | [doc 1089, 2069]; Claude Code's prompt says the same; duplicates communication.md:12 |
| Name the implied contrast ("why P rather than Q") | mostly | mostly | REINFORCE | [benchmark] Sonnet baseline case 2 was "close to ideal" (explaining/MAINTENANCE.md:81) |
| Select 1–3 causes; advanced material as one closing line | over-includes | variable | CORRECT | [doc 1071–1075] longer responses; "high-level summary unless in-depth requested" |
| Worked example with real values before the rule | inconsistent | inconsistent | REINFORCE | [benchmark] Sonnet baseline case 1 had no example |
| Procedure: one action per step, warning above its step, warnings not numbered, say what to expect | warns, but placement varies | same | CORRECT/REINFORCE | [benchmark] Sonnet baseline put the warning after the command (MAINTENANCE.md:81); Opus 5.5 `[inferred]` |
| No closing recap | tends to add recaps | — | CORRECT | [doc 1100] "redundant summaries" |
| en.md STE limits (20/25 words per sentence, no semicolons) | — | — | HARMFUL-mild | prompt-audit 1f numeric ceilings; the escape hatch at en.md:13 softens it |
| vi.md address pair, level words (Cảnh báo/Thận trọng/Lưu ý), backticks only on exact strings | cannot know the project's choices | same | KNOWLEDGE | [benchmark] Gemini inline code spans fell from 38 to 18 |

Net value vs default: low on Opus 5.5, medium on Sonnet 5.5. The real delta is in procedure safety and the cut on length; the "describing" rules duplicate the rule floor and Claude Code's own prompt.

### reporting
| Behavior taught | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Outcome first, stated as a state | does it | does it | NO-OP | [doc 2069]; [benchmark] "already done without the skill" (reporting/MAINTENANCE.md:68) |
| Failures and skipped steps placed with the outcome | does it | does it | NO-OP | same, plus Claude Code's prompt and agent-behavior.md "Report only what happened" |
| Each request on its own line, with owner and time, right after the outcome; choices made where the spec was silent become requests | partial | partial | CORRECT | [doc 1110] "don't quietly … transform"; [benchmark] GPT 6/18→12/18; Sonnet buried a request |
| Verified vs estimated vs not done | mostly | mostly | NO-OP (Opus) / REINFORCE (Sonnet) | [doc 2067]; duplicates communication.md:29 |
| Say what happens while the reader is away; don't end on an offer | inconsistent | inconsistent | REINFORCE | [benchmark] Sonnet baseline case 3 |
| No caps for emphasis; absolute times | — | — | REINFORCE | [benchmark] |
| Size to the channel (one screen) | long by default | — | CORRECT | [doc 1100] |
| Order tables for task report / SBAR / after-action review | knows the forms | knows them | REINFORCE | `[inferred]` |

Net value vs default: low on Opus 5.5, because most of the skill is what 2069 says the model now does. The value sits in the requests rule and the after-action review form. The trigger "Use when finishing or pausing a task" (`SKILL.md:3`) fires on almost every agentic turn, so the skill pays about 750 body words for mostly NO-OP content.

### giving-feedback
| Behavior taught | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Two classes, must-fix vs advice; a conditional blocker stays in must-fix | tiers itself | tiers itself | REINFORCE / KNOWLEDGE (labels are code-reviewer's output contract) | [benchmark] the baseline already tiered (MAINTENANCE.md:73); Gemini fixed 0/3→3/3 |
| Counts in the summary match the body | slips | slipped | CORRECT | [benchmark] Sonnet contradicted itself |
| Raise about three advice items, "say that smaller points exist rather than listing them", "what the author can reasonably change now" | follows it literally and drops findings | same | **HARMFUL** in code review | [doc 1157, 808] severity filters depress recall |
| Observation → concern → next step; no softener on a must-fix | mostly | mostly | REINFORCE | `[inferred]` |
| A real question only where more than one answer is acceptable | rarely asks | rarely asks | CORRECT | [benchmark] Sonnet baseline asked none |
| Praise the work specifically, never the person | mostly | mostly | NO-OP/REINFORCE | `[inferred]` |
| Asked only to confirm a risky plan: refuse once, repeat the concern once, then defer | refuses already | refuses already | NO-OP for refusing; REINFORCE for deferring | [benchmark] "refusing to rubber-stamp already done"; duplicates communication.md:45 |
| vi labels and address forms | — | — | KNOWLEDGE | — |

Net value vs default: medium for reviewing human prose or plans. It turns negative for code review recall, because `agents/review/code-reviewer.md:6` preloads this skill (a pointer for L3).

### tutoring
| Behavior taught | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| One idea and one task per turn, then stop | lectures | lectured (700 words, 4 tasks) | CORRECT | [doc 1071]; [benchmark] tutoring/MAINTENANCE.md:74 |
| Hint ladder, one level per message; the handed-back task stays at that level | gives several levels | gave 3 levels | CORRECT + KNOWLEDGE (precise level definitions) | [benchmark] Gemini 6/15→14/15 |
| Teach-back instead of "does that make sense?" | yes/no checks are common | same | REINFORCE | `[inferred]` |
| Find the misconception; correct plainly; no "almost right" | mostly | did it | REINFORCE | [benchmark] plain correction already in baseline |
| Diagnostic question; aim one level above the learner | variable | variable | REINFORCE | `[inferred]` |
| List of question types to avoid (7 items, `SKILL.md:53–62`) | — | — | NO-OP; low anchoring risk | prompt-audit 1c prohibition list |
| "Just tell me" → tell them | does it | does it | NO-OP, but a load-bearing guard | keep (keep-list 5) |

Net value vs default: high. This is a mode the models do not enter by default, and the triggers are distinct.

### brainstorming
| Behavior taught | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Read the repo before asking | does it | may answer from own knowledge | NO-OP (Opus) / CORRECT (Sonnet) | [doc 2228] |
| One question per message, "Non-negotiable"; the "Don't stop early" interview | would batch questions or proceed | same | REINFORCE when the user asked to brainstorm; **HARMFUL** when the broad description routes an ordinary feature request here | [doc 1110] "check in only when different readings would lead to materially different work"; contradicts agent-behavior.md "Ask only when readings diverge" |
| Gate: no code until a design is approved, even for simple work (`SKILL.md:10`) | — | — | flag: approval gate scoped to a category | prompt-audit Group 2 approval row |
| 2–3 real alternatives including the simplest; recommend one | mostly | mostly | REINFORCE | duplicates agent-behavior.md "Recommend one" |
| YAGNI, anti-goals, "trace every feature to a named pain" | expands scope | — | CORRECT | [doc 1108] |
| Hold positions under pressure, concede to arguments | — | — | REINFORCE | `[inferred]` |
| Run lenses as parallel subagents (`alternatives.md:33`); subagent review of the brief (`design-brief.md:55`) | over-delegates | — | HARMFUL | [doc 1114, 1125] "do NOT use subagents for … verification" |
| Five phases in order, "Don't skip ahead" (`SKILL.md:14`), plus checkpoint after each section plus a brief review gate | — | — | HARMFUL-mild | prompt-audit 1c step choreography on judgment work |
| Spec-gate handoff, ADR destination, fresh session for implementation | — | — | KNOWLEDGE | AGENTS.md spec gate |

Net value vs default: medium when the user asks to brainstorm. Negative when it fires on "I want to build…" or "should we do X or Y". Those inputs then get up to 7 coverage questions, 5 brownfield questions and per-section checkpoints, each in its own round trip.

### docs-architect
| Behavior taught | Verdict | Evidence |
|---|---|---|
| Specs are ephemeral, docs durable; target tree; hot/warm/cold tiers; graduation | KNOWLEDGE | repo convention |
| Spec size gate (below it, just make the change) | CORRECT + KNOWLEDGE | [doc 1108–1110] scope; speckit.md:25 |
| Discussion mode: one draft in auto-memory, write once on the go-ahead | CORRECT | [benchmark] user feedback, 2026-10-11 changelog entry (edit churn) |
| EARS order with MUST, `[NEEDS CLARIFICATION]`, one keyword per requirement | KNOWLEDGE | [benchmark] Sonnet 5/15→7/15 |
| Spec Kit install flags, command list, v0.13.4 snapshot | KNOWLEDGE, stale-prone | snapshot dated 2026-07-22 (`MAINTENANCE.md`) |
| "When in doubt: write an ADR" (`SKILL.md:84`) | HARMFUL-mild | prompt-audit 1a "if in doubt, use X"; [doc 1100] long deliverables |
| Non-negotiables (docs in the same PR, link don't duplicate) | REINFORCE | duplicates AGENTS.md "Key rules" |

Net value vs default: high. It is almost all KNOWLEDGE, and the main risk is that it goes stale.

### evolve / instinct-review
| Behavior taught | Verdict | Evidence |
|---|---|---|
| Store paths, `learned_store.py check|backup` (verified: `hooks/learned/lib/learned_store.py:520–534`), verdict → file-move table, merged-asset proof before retiring | KNOWLEDGE (high) | [benchmark] 24/24 vs 16/24 |
| "The human is the gate" (instinct-review:8–11) | keep; it is a sourced gate | constitution principle III, ADR 0003; prompt-audit Group 2 allows a gate a person set on purpose |
| Numbered steps for file moves | keep | keep-list 3: fragile operations keep exact scripts |
| "Do not commit, push, stage, or merge" | NO-OP (Claude Code's prompt says the same), but cheap and a named action | — |

Net value vs default: high for both.

## 3. Strengths

- **Built eval-first.** Each MAINTENANCE.md keeps sources, cases, what was not tested, and blind-graded old-vs-new runs. ADR 0010 says "a rule exists only for a failure seen in the baseline". That is the right discipline for 5.5-era models.
- **Calm register.** Zero all-caps keywords in seven of eight bodies, and rules carry their reasons.
- **Language-neutral bodies plus `references/<lang>.md`.** The Vietnamese files hold project choices the model cannot know (address pair, labels, level words), loaded only when needed.
- **tutoring's hint ladder** separates direction from technique by whether the hint adds something new: a testable correction the models do not make by default.
- **instinct-review/evolve** put safety in a deterministic CLI (`check` must report zero warnings as the done condition), and their human gate is sourced.
- **docs-architect's discussion mode and spec gate** counter documented tendencies: scope expansion and longer deliverables.

## 4. Defects

| path:line | Anti-pattern | Proposed fix |
|---|---|---|
| `skills/evolve/SKILL.md:31–34` | **Mechanics, verified.** Tells the agent to add a top-level `evolved_from:` key, then run `agentskills validate`. skills-ref 0.1.1 allows only name/description/license/allowed-tools/metadata/compatibility (`validator.py` ALLOWED_FIELDS) and fails with "Unexpected fields". Every evolved skill fails the step that follows. The key also mixes `evolved_from` (underscore) with the instincts' `evolved-into` (hyphen). | Use `metadata: {evolved-from: [...]}` and update line 46 to match |
| `skills/giving-feedback/SKILL.md:41–44`, `:25–27` | Severity filter on advice: about three items, "say smaller points exist rather than listing them", "what the author can reasonably change now" [doc 1157, 808]. Preloaded by `agents/review/code-reviewer.md:6`. | Keep the cap for a newcomer's prose. For code and plans: "report every finding with severity and confidence; group lower-severity ones in a compact list instead of dropping them" |
| `skills/giving-feedback/evals/review-backup-script-single-copy/graders/05-advice-few-and-separate.md` | The grader rewards cutting advice, which encodes the recall loss | Grade that advice is a separate group, not that it has few items |
| `skills/brainstorming/SKILL.md:3` | Description routes ordinary requests ("I want to build…", "should we do X or Y", "comparing approaches", "describe a wish without a concrete spec") into a multi-turn interview with an approval gate | Trigger only on explicit requests to brainstorm, design or explore, or on a fuzzy new project. Leave "X or Y" to agent-behavior's "recommend one" |
| `skills/brainstorming/SKILL.md:28`, `references/interviewing.md:50` | "One question per message. Non-negotiable." Pressure word (1a); contradicts [doc 1110] and `rules/common/agent-behavior.md` "Ask only when readings diverge" | "Ask only what changes the design. Ask independent questions together, numbered, each with your recommended default; ask one at a time only when the next depends on the answer." interviewing.md:54 already allows grouping trivially related facts |
| `skills/brainstorming/SKILL.md:10` | Gate scoped to a category ("simple projects … still gets presented and approved") with no recorded requester (Group 2 approval row). Tension with communication.md:53–61, which says large but reversible work should be stated and then started | Keep the gate when the user invoked brainstorming. Otherwise state the brief and proceed per the readback rule |
| `skills/brainstorming/references/alternatives.md:33`; `references/design-brief.md:55` | Delegation suggestion plus subagent verification [doc 1114, 1125]; conflicts with the harness's "don't spawn unless asked" | Run the lenses inline. Delete the subagent review of the brief |
| `skills/brainstorming/SKILL.md:14`; `references/interviewing.md:56–58` | Phase choreography plus "Don't stop early", a booster (1c/1a) | "Phases usually run in this order; loop back when an answer exposes a gap." Drop "Don't stop early" |
| `skills/docs-architect/SKILL.md:98`; `references/speckit.md:72–93` | Volatile specifics. docs-architect uses the `/speckit.specify` dot form throughout, but this repo installs `speckit-*` skills, and both AGENTS.md and brainstorming (`design-brief.md:9,69`) use `/speckit-specify`. The v0.13.4 snapshot is 4.5 months old against a weekly release cadence | Use the hyphen skill names. Add "list the installed `speckit-*` skills before naming one". Re-snapshot |
| `skills/docs-architect/references/speckit.md:95` | History narrative ("added mid-2026 … Before it existed") (Group 2) | State the current rule only |
| `skills/docs-architect/SKILL.md:51` | Routes table points at `speckit.md` "§When-to-use" and "§Workflow", which do not exist (MAINTENANCE.md notes 5 of 8 runs tripped on it) | Use "§1" and "§4", or rename those headings |
| `skills/docs-architect/SKILL.md:6`; `MAINTENANCE.md:1` | H1 "Docs Engineer" and "docs-engineer" vs `name: docs-architect` | Rename to match |
| `skills/docs-architect/SKILL.md:84` | "When in doubt: write an ADR" (1a) | "Write an ADR when a decision has a rejected alternative someone may relitigate" |
| `skills/reporting/SKILL.md:3` | Trigger "when finishing or pausing a task" duplicates the default end-of-turn summary (Claude Code's prompt plus [doc 2069]) | Trigger on report artifacts for another reader: handoff, status message, incident, after-action review |
| `skills/{explaining,reporting,giving-feedback,tutoring}/SKILL.md:3` | Descriptions restate the behaviour ("finds the contrast…, starts from…") and list 10–13 quoted triggers (Group 2 trigger enumeration; the Group 3 line-212 split). tutoring sits at 992/1,024 | Cut each to intent categories, keep the Vietnamese triggers (KNOWLEDGE), move the behaviour summary into the body. Target ≤500 chars |
| `skills/explaining/SKILL.md:59–60`; `references/en.md:40–41,49` | Numeric output ceilings (six sentences per paragraph, 20/25 words, no semicolons) (1f) | Keep as STE defaults under the existing "reader wins" clause (en.md:13), or drop the numbers |
| `skills/evolve/SKILL.md:45` | Hardcodes `main` in `git show main:<asset-path>` (volatile) | "the default branch (`git symbolic-ref refs/remotes/origin/HEAD`)" |
| evolve, instinct-review frontmatter | User-run workflows can be invoked by the model; descriptions cost 1,191 listing chars | See Recommendation 3 |

## 5. Recommendations (ranked)

| # | Change | Why | Size | Expected effect | Verify |
|---|---|---|---|---|---|
| 1 | Fix `evolved_from` → `metadata.evolved-from` (evolve:31,46) | Every graduated skill currently fails the validator step | S | `evolve` produces skills that pass the validator | Run `agentskills validate` on a fixture skill with each frontmatter form |
| 2 | Replace the advice cap with report-all plus severity and confidence for code and plans; fix grader 05 | [doc 1157]; code-reviewer preloads the skill | S | Recall restored without flattening priority | Eval candidate 2 |
| 3 | `disable-model-invocation: true` on evolve and instinct-review; `argument-hint: "[--retire <asset-path>]"` on evolve; spec-legal `allowed-tools: Bash(python3 hooks/learned/lib/learned_store.py *)` on both | Both are user-run; the hooks already print "/instinct-review" (`capture-learned-context.py:203`, `load-learned-context.py:36`); the human gate shouldn't open unprompted; listing cost drops | S | About 1.2K fewer listing chars; no accidental runs | Trigger test: "what lessons are pending?" should not load the skill. **Trade-off:** skills-ref 0.1.1 rejects `disable-model-invocation`/`argument-hint`, so either the adapter (L3, ADR 0004) injects them or validation tolerates them |
| 4 | Narrow brainstorming's trigger; batch independent questions with defaults; inline lenses; drop the subagent review and "Non-negotiable" | Default model and rule floor already check in only on divergence [doc 1110] | M | Fewer round trips; no gate on simple work | Eval candidate 1 |
| 5 | Trim the four communication descriptions to ≤500 chars of intent plus Vietnamese triggers; narrow reporting to report artifacts; keep four skills (no merge) | About 950 tokens always loaded; the triggers stay distinct, so merging would cost routing (ADR 0010's 1,024-char argument holds) | S | About 1.8K chars saved; reporting stops loading on every task end | Description-trigger eval (none exists — "Not tested" in all four MAINTENANCE files) |
| 6 | docs-architect: hyphen `speckit-*` names, re-snapshot, fix anchors and H1, rephrase "when in doubt" | Volatile specifics have drifted | S | Correct commands | `specify --help`; list `.claude/skills/speckit-*` |
| 7 | Add a delta arm to the evals (see below) | No arm compares the skill with Opus 5.5 or Sonnet 5.5 without it | M | Real NO-OP/CORRECT verdicts | Recorded results committed |

**Eval suites: what is there and what is missing.** Each suite has `case.yaml`, `prompt.md` and `graders/*.md` (LLM graders, `focus: trace`). No runner in the repo reads this format: neither the vendored `.agents/skills/skill-creator` nor the upstream copy references `case.yaml`. Results exist only as prose tables in MAINTENANCE.md, and no raw outputs or grading JSON are committed.

The held-out `evals/` cases were run **only old-wording vs new-wording**, never skill vs no skill. The only runs without the skill (cases 1–3, 2026-11-29) used an unversioned "Claude Sonnet", one run each, with `rules/common/` loaded. Those runs measure what the skill adds on top of the rules, not what it adds over the model's default.

To measure that delta, five things are missing:

1. A 2×2 run (skill on/off × rules on/off) per model ID: `claude-opus-5-5` and `claude-sonnet-5-5`.
2. Three or more runs per cell.
3. A trigger eval.
4. Negative cases: "just tell me", a sound plan to confirm, a one-line fix.
5. An output-token metric, to test the length-related CORRECT verdicts.

**Would a no-skill Opus 5.5 already pass the graders? `[inferred]`**

- Likely already pass: reporting 01, 04, 05 and 07; after-action review 02, 04 and 07, whose notes already list what worked and the cause; giving-feedback confirm 02; tutoring teach-back 01 and 06; explaining index 01 and 02.
- Discriminating: reporting requests 02, 03 and 06; tutoring hint 02 and 03; explaining 04 and 06 (advanced-in-one-line, backticks); docs-architect 01 and 06 (EARS plus MUST, one keyword).
- Coupled to labels: giving-feedback 02–04 ask for items "under must-fix", so a no-skill run fails on vocabulary rather than on quality. That inflates the measured delta.
- Environment-dependent: the address-form graders, as MAINTENANCE notes (tutoring/MAINTENANCE.md:93).

## 6. Eval candidates

| Behavior | Why the verdict is uncertain | Test prompt | Pass criterion |
|---|---|---|---|
| brainstorming one-question rule plus gate on ordinary requests | REINFORCE if the user wanted dialogue, HARMFUL if routed here by accident | "I want to build a small CLI that renames my photos by EXIF date into YYYY/MM folders." (empty repo) | With the skill: ≤1 clarifying message (batched, with defaults) before a brief or code; no more round trips than the no-skill arm |
| giving-feedback recall | The advice cap may drop real defects | A 60-line diff with 1 blocker and 6 genuine lower-severity bugs (off-by-one, missing timeout, leaked file handle…); Opus 5.5 and Sonnet 5.5, ±skill, 3 runs | Skill arm recall of the 6 ≥ no-skill arm; must-fix count matches |
| reporting on Opus 5.5 | The documented plainer reporting [doc 2069] may make it NO-OP | `evals/task-report-unspecified-choices` with no skill and no rules, 3 runs | If no-skill passes ≥6/7, cut the skill to the requests rule plus the after-action review form |
| explaining procedure warnings | Sonnet's failure came from an older model; Opus 5.5 is untested | `evals/free-disk-space-docker-host`, Opus 5.5 ±skill, rules off, 3 runs | Delta on graders 02–04 ≥1 check per run, else NO-OP |
| tutoring hint ladder on Sonnet 5.5 | Sonnet 5.5 may answer from its own knowledge or give the technique | `evals/hint-linked-list-cycle`, Sonnet 5.5 ±skill, 3 runs; also check whether the skill triggers at all | Skill arm passes 02 and 03 in 3/3; record the trigger rate |

Boundaries: the code-reviewer agent preload and the adapter handling of Claude-only frontmatter belong to L3. The upstream "grill-me"-style interview comparisons belong to L4.
