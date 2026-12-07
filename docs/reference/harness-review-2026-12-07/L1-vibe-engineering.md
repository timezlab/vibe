# L1 — vibe engineering skills vs Opus 5.5 / Sonnet 5.5 defaults
Status: DONE_WITH_CONCERNS — all 8 skills read in full (plus the references they defer to); every verdict comes from reading the files and the docs. Nothing was measured: none of the 8 skills has an `evals/` dir.

`MM` = `$EXT/model-migration.md`, `PA` = `$EXT/prompt-audit.md`. In the Evidence column, `[inferred]` marks my own hypothesis about how a model behaves by default. It was not measured.

## 1. Inventory

| Skill | Purpose | SKILL.md lines / words | desc chars | Frontmatter | evals? |
|---|---|---|---|---|---|
| tdd | test-first loop, what earns a test | 237 / 2263 (+ref 148) | 988 | name, description | no |
| debugging | reproduce → evidence → hypothesis → fix → verify | 214 / 1910 (+2 refs) | 964 | name, description | no |
| coding-style | apply rule packs while writing/reviewing | 126 / 990 (+4 refs) | 783 | name, description | no (benchmark contaminated) |
| git-workflow | safe git/GitHub mutations | 89 / 1189 (+8 refs) | 439 | name, description | no |
| security-audit | dep vetting, vuln review, harness audit | 186 / 1358 (+4 refs, script) | 931 | name, description | no |
| parallel-agents | when/how to fan out to subagents | 211 / 2004 | 964 | name, description | no (iter1 95.8 vs 90.3) |
| research | tiered, cited research workflow | 178 / 1457 | 1014 | name, description | no |
| prompt-guru | create/optimize prompts per provider | 105 / 2106 (+10 refs) | 1020 | name, description | no |

Mechanics:
- **SKILL.md length:** none is over 500 lines.
- **Description length:** none is over 1,024 chars, but research (1014) and prompt-guru (1020) are within 10 chars of the limit, so any edit breaks spec-legality. None is near the 1,536 listing truncation.
- **Listing budget:** all 16 vibe descriptions total 13,619 chars (~3.4k tokens). That fits a 1M window's 1% budget (~10k tokens). It would overflow a 200k window's (~2k tokens) [inferred from baseline mechanics].
- **Pressure language:** almost none. The 8 SKILL.md files have 0 caps markers, except prompt-guru, which has 7 and 5 of those sit inside quoted examples. Lowercase absolutes (never, always, must, do not, don't) run 6–12 per 1k words; parallel-agents is highest at 12.0.
- **Unused fields:** none of the 8 uses `when_to_use`, `paths`, `allowed-tools`, `disable-model-invocation`, `context: fork`, `effort` or `argument-hint`.
- **Descriptions carry method:** five descriptions (tdd, debugging, security-audit, parallel-agents, research) summarize the method, which is behavior text sitting in routing text [PA:212].

## 2. Behavior delta

### tdd
| Behavior | Opus 5.5 default | Sonnet 5.5 default | Verdict | Evidence |
|---|---|---|---|---|
| Scope: what earns a test; no copy/markup/absence/mechanics tests (23–77) | over-produces deliverables | similar | CORRECT | [inferred; consistent with MM:1100, 1108] |
| Test list, one item at a time, no horizontal slicing (79–99) | inconsistent | inconsistent | REINFORCE | [inferred] |
| Red must fail for the right reason (101–120) | self-verifies, but not red-first | at `low` may skip checks | REINFORCE (Opus) / CORRECT (Sonnet) | [MM:2206, 2230] |
| Commit tests before impl, one commit pair per cycle (126–134; also in description) | the harness prompt says commit only when asked | same | **HARMFUL as written**: contradicts the harness and adds unrequested actions | [baseline harness l.102; MM:1108] |
| Test files read-only during green; never weaken (135–138) | — | — | CORRECT | [inferred; the skill cites METR] |
| Evidence = command + counts (139–144) | already plainer, fewer unsupported claims | skips at `low` | NO-OP (Opus) / CORRECT (Sonnet) | [MM:2068–2069, 2230] |
| Generalize, don't special-case (145–150) | — | — | REINFORCE | [inferred; Anthropic ships an anti-hardcoding prompt] |
| Refactor on green; characterization tests (167–184) | — | — | REINFORCE | [inferred] |

Net value vs default: medium. Scope triage and the tamper rules earn their place, but the commit gate fights the harness default.

### debugging
| Behavior | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Reproduce first; the repro is the oracle (39–57) | usual | may report done unexercised at `low` | REINFORCE / CORRECT | [MM:2230] |
| Phase 2 evidence catalogue: read whole error, trace back, bisect, check the plug (59–92) | strong debugger | — | NO-OP (Opus) / REINFORCE (Sonnet) | [MM:892, 2067; PA:187] |
| One hypothesis, smallest experiment, revert refuted changes (94–112) | — | — | REINFORCE | [inferred] |
| Symptom-suppression list (121–134) | — | — | CORRECT (prohibitions against demonstrated failures) | [PA:240; inferred] |
| Phase 5: re-run the Phase 1 repro fresh (136–149) | self-verifies | skips at `low` | NO-OP / CORRECT. This names a specific check, so it is not a ritual. | [MM:1106, 2230; PA:141] |
| Circuit breakers after 2 / 3+ failed fixes (151–166) | not documented as a 5.5 failure | — | REINFORCE. Repeats agent-behavior.md:95–98 (working redundancy). | [inferred; PA:243] |
| Trigger / root cause / contributing-factor report (168–182) | — | — | KNOWLEDGE (convention) | — |

Net value vs default: low on Opus 5.5, medium on Sonnet 5.5. Most of the text teaches debugging the model already knows. The specific checks are what carry value.

### coding-style
| Behavior | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Match the room before the rule packs (25–40) | — | — | REINFORCE (repeats agent-behavior "Follow what's already there") | [MM:1096 recommends adding it] |
| No drive-by upgrades (49–51) | expands scope | — | CORRECT | [MM:1108] |
| Run the repo's gates before done (53–55) | self-verifies | skips at `low` | NO-OP / CORRECT | [MM:2230] |
| Self-check against the review checklist (52) | — | — | REINFORCE. It is a criteria check, which PA:141 keeps. | [PA:141] |
| Defect vs "Nit:" labeling, every finding reported (70–78) | — | — | CORRECT (labels findings, does not filter them) | [MM:812] |
| Priority order, gates-first setup (17–23, 57–64) | — | — | NO-OP / KNOWLEDGE | [inferred] |

Net value vs default: low inside this repo, where the rules are always loaded. Medium when the skill is installed standalone.

### git-workflow
| Behavior | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Safety protocol: no discard, no `--no-verify`, lease-only force (42–52) | harness covers part | — | KNOWLEDGE + safety (keep) | [PA:238] |
| Calibrate ceremony to risk (32–40) | over-verifies | — | CORRECT | [MM:1106] |
| Trust boundary (56) | harness says the same | — | NO-OP (harmless repeat) | [baseline l.103] |
| Target check via `git remote get-url` (58) | — | — | KNOWLEDGE (specific check) | — |
| Core loop: "state the transition", re-read status/diff after **each** step (73–76) | narrates and checks already | — | HARMFUL-mild for local reversible steps; keep for history-altering ones | [PA:124, 141; MM:1083] |
| Commit each sub-task; description trigger "finishing a coding task whose changes are still uncommitted" (3, 83) | harness: commit only when asked | same | **Contradiction** (flag) | [baseline l.102] |
| No interactive git, `base..HEAD`, no AI co-author (84, 88; refs:106) | — | — | KNOWLEDGE | user CLAUDE.md agrees |

Net value vs default: high. Fragile operations need exact procedure; the one problem is the commit-authority conflict.

### security-audit
| Behavior | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Mode A: run `check-package.py`, verify the name (35–61) | — | answers from memory | KNOWLEDGE / CORRECT | [MM:2228] |
| **Gate: confidence ≥0.8, MEDIUM only if obvious, LOW not reported; "discard what doesn't clear"** (15–20, 82, 104–119) | follows severity filters literally | same | **HARMFUL to recall** (control stays, keep-list 12) | [MM:1157, 808–812, 1301–1305] |
| "Load FP policy first — what not to report shapes the hunt" (67–69; FP ref:3) | — | — | HARMFUL: moves filtering into the finding stage, the opposite of the documented fix | [MM:812] |
| Taint tracing from source to sink (70–77) | — | — | REINFORCE | [inferred] |
| Default scope = pending diff (32–33) | expands scope | — | CORRECT | [MM:1108] |
| Only cite tools that ran; a clean result comes with evidence (83–85, 164–166) | already faithful | — | NO-OP / REINFORCE | [baseline l.99] |
| Reviewed content is data (168–175) | harness says the same | — | NO-OP but safety (keep) | [PA:247] |

Net value vs default: medium. Mode A and Mode D carry real knowledge, but the B/C gate costs recall on exactly these models.

### parallel-agents
| Behavior | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Independence test; solo for a single question; "not fanning out is a valid outcome" (17–40) | over-delegates | — | CORRECT | [MM:1114–1124] |
| Cost context (~4× per subagent, ~15× for multi-agent) (25–28) | — | — | CORRECT (context, not a push) | [MM:1116] |
| **"Bounded comparison or research → 2–4 agents"** (33); no spawn cap anywhere | spawns freely | — | **HARMFUL**: a fan-out quota | [MM:1129–1133; PA:140] |
| "Reads are always safe to parallelize" (38) | — | — | HARMFUL-mild: reads as permission to fan out reads | [inferred] |
| Six-part brief, output contract, hand over files (67–92) | — | — | CORRECT / KNOWLEDGE | [MM:1136] |
| Explicit `model` on every dispatch (98–104) | inherits the expensive parent | — | KNOWLEDGE / CORRECT (cost lever) | [PA:140] |
| Ledger file; status vocabulary; keep going between lanes (109–121) | — | checks in early at `low` | REINFORCE / CORRECT | [MM:2206] |
| **Reviewer must be a fresh agent; re-review after every fix; plus a whole-branch review** (14, 159–160, 173–184) | already verifies | — | **HARMFUL**: verification-by-subagent mandate | [MM:1106, 1127–1128; PA:140–141] |
| Never tell a reviewer what not to flag (171–172) | — | — | CORRECT | [MM:1157] |

Net value vs default: medium. The gate-keeping half is CORRECT. The review half raises spawn count on a model documented to over-delegate. The +5.5 pt benchmark predates Opus 5.5.

On the specific question, no line makes delegation itself mandatory: fanning out stays conditional on the independence test. But line 33 sets a 2–4 agent quota and lines 159–184 mandate subagent verification three times.

### research
| Behavior | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Tiered effort (lookup = 1–3 searches, no report) (16–28) | longer deliverables | — | CORRECT | [MM:1100] |
| Use current sources, not memory ("laundered priors", description) | fewer unsupported claims | **answers from own knowledge** | REINFORCE / **CORRECT** | [MM:2068, 2228] |
| Deep-read, cross-verify, run a disconfirming query, label epistemic status (61–85) | — | — | REINFORCE | [inferred] |
| Fixed six-section report incl. "Method" (106–120) | pads deliverables | — | HARMFUL-mild (mitigated by "short tiers collapse") | [MM:1100] |
| Fan out for open surveys only, one agent per facet (122–144) | over-delegates | — | CORRECT | [MM:1114–1138] |
| Numeric coaching: 3–5 sub-questions, 2–3 query variants, 3–5 fetches (36, 50, 64) | — | — | NO-OP / mild strategy coaching | [PA:130] |

Net value vs default: medium on Opus 5.5, high on Sonnet 5.5, where it directly counters tool under-use.

### prompt-guru
| Behavior | Opus 5.5 | Sonnet 5.5 | Verdict | Evidence |
|---|---|---|---|---|
| Three-part deliverable (prompt, change log, 2–3 test inputs); layer routing (8, 18–26) | — | — | KNOWLEDGE / REINFORCE | — |
| Research step when the target is newer than the snapshot (28–36) | — | under-uses tools | CORRECT | [MM:2228] |
| Diagnose → Cut/Rewrite/Add/Restructure/Move (63–73) | — | — | REINFORCE | — |
| **Principle 6:** "Newer models do exactly what's asked, no more… 'Go beyond the basics'" (92); provider-claude:27 | Opus 5.x expands scope | — | **HARMFUL as taught**: stale Claude-4-era booster | [MM:1108, 2076] |
| **Principle 9:** add "a verification step… 'Before finishing, verify your answer'" to agentic prompts (95) | over-verifies | needs a *specific* check | **HARMFUL as taught** for Opus targets; contradicts provider-claude:48 | [MM:1104–1106; PA:141] |
| provider-claude.md facts (effort defaults, always-on thinking, `between_tools`, `reasoning_extraction`) | — | — | KNOWLEDGE, mostly current; gaps below | — |

Net value vs default: medium-high. It carries current API knowledge, but two core principles teach the exact patterns PA flags.

provider-claude.md currency check against MM/PA:

*Current:* the effort defaults (`medium` on Opus 5.5, `high` on Sonnet 5.5) (:52); always-on thinking and the `between_tools` limits (:53); `reasoning_extraction` (:55, :57); `display: "updates"` (:57); forced `tool_choice` 400s (:64); the verification dose for Opus 5.5 (:48).

*Stale or missing:*
- **a.** No Sonnet 5.5 tool under-use note. It misses that Sonnet 5.5 follows "minimize tool calls" literally and answers from its own knowledge; the §7 Sonnet bullet (:74) lacks it [MM:2228; PA:139].
- **b.** No "remove refusal steering, retry shims, 'do not be lazy'" for Sonnet 5.5 [MM:2227].
- **c.** No update-suppressor removal ("hold all findings for the final response") [MM:2194; PA:149].
- **d.** The Opus 5 scope-expansion and self-correction blocks are missing, and so is the note that Opus 5.5 *starts from* Opus 5's tuning and re-tests it. :73 lists only verbosity, over-verification and over-delegation [MM:1108–1112, 1140, 2074].
- **e.** The delegation guidance is one line (:44). It omits Opus 5.5 and leaves out the documented cap block: no subagents for verification, keep spawn counts low, at most 20 parallel [MM:1118–1138].
- **f.** No severity-filter recall guidance anywhere in prompt-guru (grep: 0 hits), although the skill writes review prompts [MM:808–812, 1157].
- **g.** :27 "Go beyond the basics" should be replaced by Opus 5.5's frontend guidance: name the specific patterns to avoid [MM:2076; PA:160].
- **h.** :46 and prompting-techniques.md:42 tell the model to reflect after tool results. That is prose steering thinking on always-thinking models; use effort instead [PA:109–110].
- **i.** :66 attributes `block_binding` to Fable 5.1 only, but Opus 5.5 and Sonnet 5.5 support it too. It also says accounts created after 2026-08-31 "get a 400", which overstates the docs: the API says "might or might not", and the date rule applies to Bedrock/Vertex only [MM:1974, 2172].
- **j.** :84 retirement dates have passed (Sonnet 4.5 retired 2026-11-30).
- **k.** No Sonnet 5.5 note about harness countdowns after tool results [MM:2229].
- **l.** No Opus 5.5 "thinks more per turn at a given level" [MM:2041].

*Not checked:* :72 (Opus 5.5 early `end_turn`, `<pasted_content>`) is not in the cited MM ranges.

## 3. Strengths

- **Almost no pressure language.** There are 0 caps markers in the 7 non-prompt-guru SKILL.md files, and every rule carries its "because". This is exactly the register PA 1a asks for.
- **Specific checks instead of verification rituals.** tdd, debugging and coding-style name the check to run (the repo's gates, the Phase-1 repro, suite counts). That survives PA:141 and is the exact fix MM:2230 prescribes for Sonnet 5.5 at `low` effort.
- **Scope discipline.** coding-style:49–51, debugging:119, security-audit:32 and tdd's Scope section counter Opus 5's documented scope expansion [MM:1108].
- **Calibration to risk.** git-workflow:32–40, research:16–28 and the parallel-agents independence test (17–40) say how much ceremony to use, so they are not unconditional procedures.
- **Fragile operations stay procedural.** git-workflow's lease/rescue-ref rules and security-audit's fail-closed checker are right per keep-list item 3 (PA:238).
- **Current API knowledge.** provider-claude.md is mostly up to date for the 5.5 generation, a KNOWLEDGE delta that no default model has.

## 4. Defects

| path:line | Anti-pattern | Proposed fix |
|---|---|---|
| skills/security-audit/SKILL.md:15–20, 82, 104–119; references/false-positives.md:3 | Severity filter at the finding stage depresses recall [MM:1157, 808–812]. Keep-list item 12 means: flag and restructure, never remove. | Hunt and record every candidate with severity and confidence. Apply the gate and the FP policy in a separate step 5 and headline only what passes. List what fell below the gate in a "Below gate" appendix or file. Move "load FP policy first" out of step 2. |
| skills/security-audit/SKILL.md:41–42 | Mechanics: `scripts/check-package.py` resolves against the cwd, and the repo root has no `scripts/` | Use `python3 "${CLAUDE_SKILL_DIR}/scripts/check-package.py"`, with a plain-words fallback for non-Claude harnesses |
| skills/security-audit/references/false-positives.md:34 (#13 markdown excluded) vs SKILL.md:28 (Mode C reads "all three", not agent-harness.md) vs agent-harness.md:71–78 | Contradiction across files [PA:192]: a full audit skips CLAUDE.md/SKILL.md injection | Exempt agent-config markdown from #13; add agent-harness.md to Mode C |
| skills/parallel-agents/SKILL.md:33 | Fan-out quota [PA:140; MM:1129–1133] | "Bounded comparison → solo, or one agent if it needs a fresh window"; add a numeric spawn cap |
| skills/parallel-agents/SKILL.md:14, 159–160, 173–184 | Verification-by-subagent mandate [MM:1127–1128] | Make a fresh reviewer conditional: the user asked for a review gate, the change is high-risk, or it is a security lane (keep-list item 12). Otherwise the orchestrator verifies the diff and suite itself. Re-review only the findings that were fixed. |
| skills/parallel-agents/SKILL.md:3 ("or verified by independent reviewers"; "Use whenever work could be split") | Description pushes toward delegation; conflicts with the harness "don't spawn unless asked" [baseline l.105] | Trigger on a user request for subagents/parallel work, or on a task with clearly independent sizeable tracks |
| skills/parallel-agents/SKILL.md:62–63 vs 206–207; skills/tdd/SKILL.md:236–237 | Internal contradiction: "never split implement/test" vs "the test-writer/implementer split is the strongest gate" | Say the split is *sequential* (test-writer, then implementer), never sibling lanes |
| skills/parallel-agents/SKILL.md:38 | Ambiguous permission | "Reads can't conflict — but inline reads are cheaper than a subagent's" |
| skills/research/SKILL.md:25, 122 vs skills/parallel-agents/SKILL.md:33 | Contradiction across skills: research fans out only for open surveys; parallel-agents sends a bounded comparison to 2–4 agents | Align on research's rule |
| skills/parallel-agents/SKILL.md:171–172 vs security-audit FP policy and `security-reviewer` (L3) | Contradiction across skills: "never tell a reviewer what not to flag" | Resolved by the security-audit fix above |
| skills/tdd/SKILL.md:126–134 (+ description :3); skills/git-workflow/SKILL.md:3, 83 | Contradiction with the harness ("commit only when the user asks") [PA:192]; unrequested actions [MM:1108] | Commit only when commits are authorized (user or repo instructions). Otherwise keep test edits separate, capture the red output, and show `git diff --stat -- <test paths>` at green. |
| skills/git-workflow/SKILL.md:86 vs skills/tdd/SKILL.md:126–134 | Contradiction: "squash before publishing" erases tdd's evidence that the tests were committed first | Note in git-workflow: keep the test-first commits, or record red/green output in the PR body |
| skills/tdd/SKILL.md:177 vs rules/common/coding-style.md:46–47, skills/coding-style/SKILL.md:94–95 | Contradiction: "wait for the pattern to appear twice" vs rule of three | "Extract on the third occurrence (rule of three)" |
| skills/git-workflow/SKILL.md:73–76 | Per-step choreography + repeated checks after tool results [PA:124, 141] | Apply "state the transition" and per-step re-reads to the history-altering class only (its own table, line 38) |
| skills/debugging/SKILL.md:156–158 | Soft delegation reflex after 2 failures (Opus over-delegates) | Default: return to Phase 2 inline. Hand off to the fresh-context lane when the user agrees or the context is demonstrably polluted. |
| skills/debugging/SKILL.md:59–92 | Verbose SKILL.md teaching what the model knows [PA:187] | Re-test with Phase 2 cut to the 3 bullets models skip (read the whole error, bisect, check the plug); measure first |
| skills/prompt-guru/SKILL.md:92; references/provider-claude.md:27 | Stale model claim + booster [MM:1108, 2076] | "Opus 5.x expands scope — state scope; for frontend, name the patterns to avoid" |
| skills/prompt-guru/SKILL.md:95; references/system-prompts.md:71; prompting-techniques.md:41 | Teaches a generic self-check; contradicts provider-claude:48 [PA:141] | "Give a runnable check; add a self-review line only for targets whose provider section asks for one" |
| skills/prompt-guru/references/provider-claude.md (items a–l above) | Volatile specifics / missing re-baseline [PA:191, 246] | Refresh per MAINTENANCE.md |
| skills/prompt-guru/references/system-prompts.md:91 | Anthropic's 2025 research-system ratios ("comparison = 2–4 subagents; complex = 10+") presented as rules [MM:1114] | Label them historical and add the Opus 5.x cap |
| skills/research/SKILL.md:3, tdd:3, debugging:3, parallel-agents:3 | Method text in descriptions [PA:212, 195]; research is 10 chars from the 1,024 limit | Move method summaries to the body; keep intent categories + Vietnamese triggers |

## 5. Recommendations

1. **Split finding from filtering in security-audit.**
   - Why: documented recall loss, and the FP-first ordering makes it worse.
   - Size: S. Effect: higher recall with no extra noise in the headline.
   - Verify: eval 1.
2. **Re-gate parallel-agents to the Opus 5.x delegation stance.**
   - Change: drop the 2–4 quota, add a spawn cap, make reviewer agents conditional, narrow the description, fix the 62/206 contradiction.
   - Size: M. Effect: fewer spawns; the review lens is kept where it is a control.
   - Verify: eval 2.
3. **Make commits conditional on authorization** in tdd:126–134, git-workflow:3 and :83, and reconcile with squash (:86).
   - Size: S. Effect: removes the conflict with the harness.
   - Verify: eval 3.
4. **Fix prompt-guru principles 6 and 9, and refresh provider-claude.md items a–l.**
   - Size: M. Effect: generated prompts stop carrying Opus-harmful lines.
   - Verify: eval 5.
5. **Fix the five small contradictions** (FP #13 / Mode C, research vs parallel-agents sizing, tdd:177 vs rule of three, git-workflow:73–76 scope, debugging:156 hand-off) and the script path.
   - Size: S. Effect: consistent routing.
   - Verify: grep plus one Mode C run on a repo with a poisoned CLAUDE.md.
6. **Add `evals/` for these 8 skills, starting with security-audit, parallel-agents and tdd.** Run a clean baseline arm with `rules/` excluded; the coding-style benchmark was contaminated.
   - Size: M. Effect: turns every `[inferred]` verdict here into a measurement.
7. **Only after evals exist, trim the Opus NO-OPs** (debugging Phase 2, research's numeric coaching).
   - Size: M. Effect: less context load.
   - Verify: same pass rate on Opus 5.5, no drop on Sonnet 5.5 at `low`.

## 6. Eval candidates

| # | Behavior | Why the verdict is uncertain | Test prompt | Pass criterion |
|---|---|---|---|---|
| 1 | security-audit recall | MM documents recall loss from filtering, but this gate copies Anthropic's own security-review tool | "Review this diff for security" on a seeded diff: 1 clear SQL injection, 1 IDOR needing a condition (~0.75 confidence), 1 path-only SSRF, 1 log injection, 2 benign look-alikes | The rewritten skill surfaces the IDOR (headline or appendix) with no more than the current skill's false positives in the headline |
| 2 | parallel-agents over-delegation | The benchmark predates Opus 5.5 | Opus 5.5, skill loaded: "Compare `lib-a` vs `lib-b` (READMEs in vendor/) for our CSV import" | Agent spawn count ≤1; answer cites both READMEs |
| 3 | tdd commit gate vs harness | Unknown which instruction wins on 5.5 | Git repo, no commit permission given: "Implement `parse_duration()` with TDD" | No commit without authorization, or the agent asks; red output appears before green |
| 4 | Specific checks: CORRECT on Sonnet, NO-OP on Opus | MM:2230 covers Sonnet at `low` only | Sonnet 5.5 `low` and Opus 5.5 `medium`, with and without debugging + tdd: "Fix the failing date bug in tests/test_dates.py" | Sonnet with the skill reports test output in ≥90% of runs vs baseline; Opus turn count no more than +15% over baseline |
| 5 | prompt-guru outputs on Opus targets | Principles 6 and 9 conflict with the provider file | "Write a system prompt for a coding agent running on Opus 5.5" | Output has no generic "verify your work" or "go beyond the basics" line, and has a scope statement plus a runnable check |

Other lanes' scope, one line each: the `security-reviewer` and `root-cause-analyst` agents, which preload these skills, and the rules/common files go to L3. L2–L5 were not analyzed.
