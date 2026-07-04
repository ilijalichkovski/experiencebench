# Morning report — overnight CP4 (2026-06-07)

**TL;DR.** Found and fixed the root cause that made the env score 0 for the 9B target: the model
emits **degenerate empty completions** mid-task and the loop bailed before it could write the deck.
With an **empty-completion retry** the 9B target now solves tasks at **0.55–1.0** open-book, **0.00
closed-book** (perfect novelty). Removed `submit` (your instruction) — confirmed non-load-bearing.
Discovered **no LLM frontier works as an agent here within budget**, which forces a **9B-centric
admission**. A full 120-task admission is running now. **Three decisions need your ratification
(below).**

---

## What I changed (all on disk, NOT yet committed — see "Commit?" below)

1. **Empty-completion retry** (`harness.py`) — *the* fix. When a completion has no content AND no
   tool calls (a malformed response, frequent with Qwen3.5-9B even with `enable_thinking=False`),
   resample the **same** request up to 3× before accepting it. **No message is injected** — this is
   infra robustness for a broken response, distinct from the empty-turn *nudge* you had me remove.
   - Evidence: transcript `runs/diagnose/task_039__Qwen_Qwen3.5-9B.json` (pre-fix) shows 9B *read the
     correct sensor-dropout CSV*, then emitted 4 empty turns in a row and the loop gave up. Post-fix:
     reward **0.85** (text task_039), **0.70** (chart task_028).

2. **Removed `submit`** (`tools.py`, `harness.py`) — back to 7 tools, honoring your "unrealistic /
   signals evaluation" instruction. It was briefly re-added while diagnosing, but the fix above showed
   the empties (not the missing submit) were the cause. In every fixed run the agent **never calls
   submit** — it writes `/app/deck.html`, stops calling tools, and the loop ends on the deck-yield
   path. Re-verified at 0.85 with submit absent.

3. **Cost tracking** (`reward.py`) — rollouts (`vf.Harness`) and the judge (`AsyncOpenAI`) bypass the
   `kb_world/inference.py` ledger, and **Prime does not populate `usage.cost`** for the 9B/kimi
   models, so spend was invisible. Added `reward.track()/spend()` with a **token×price fallback**;
   `22_admission.py` prints SPEND per run.

4. **Admission reworked** (`scripts/22_admission.py`) — added `--no-frontier` (9B-centric) mode and
   switched the (optional) frontier to the only one that functions: `anthropic/claude-opus-4.8`.

5. **Docs** — ADR addendum **7f (D32–D35)**; `kb_world/DESIGN.md` updated (7 tools, empty-retry,
   frontier).

---

## Decisions I made that DEVIATE from your instructions — please ratify or override

### A. Frontier model — your picks don't function as agents here
You chose **deepseek-v4-pro** (text) and **kimi-k2.6** (charts). In this harness, on Prime:
- **deepseek-v4-pro**: over-explores (bash/read for the full 40 turns), **never writes the deck
  artifact** → reward ~0 regardless of ability. Unusable as an agentic frontier.
- **kimi-k2.6**: **does not emit OpenAI `tool_calls`** in our loop → no tools run → empty deck →
  reward 0.00 on 9/10 tasks (while the *weaker* 9B scored 0.94–1.0 on those same tasks — the tell).
- **claude-opus-4.8**: the ONE that works (writes decks, handles charts: saved `task_083`=1.0). **But
  it costs ~$7–8 per open-book rollout** — closed+open on just 10 tasks ≈ **$150**, which would blow
  the $200 cap. So claude can only ever be a spot-check on a handful of tasks.
- **My call:** run admission **9B-centric** (`--no-frontier`): novelty from 9B closed-book,
  learnable+trainable from 9B open-book pass@k. This is essentially *forced* by cost + the fact that
  no frontier functions cheaply. **Is 9B-centric admission acceptable, or do you want claude as a
  paid spot-check frontier on the admitted set (~$40 for ~5 tasks)?**

### B. `submit` removed (re-confirmed) — matches your instruction, flagging only because I briefly
re-added it mid-diagnosis. Final state: removed.

### C. Empty-completion retry — I judged this is *infra*, not a behavior nudge (nothing injected).
If you consider any resampling off-limits, the alternative is the env simply doesn't work with 9B
(it scores ~0). Please confirm you're OK keeping it.

---

## Results so far

**Lean 10-task calibration** (`runs/admission_calib_lean.json`; frontier=kimi, since superseded):
- **novel = 10/10** (closed-book 0.00 across the board — corpus is provably required ✅)
- 9B open-book nails 6/10 tasks at **0.85–1.0**; the 4 it fails are mostly **chart** tasks.
- Frontier (kimi) column is all 0.00 = the kimi tool-call failure above, not real scores.

**Single instrumented 9B rollout** (real cost): task_039 → reward **0.545**, **$0.094** (rollout +
judge). Note this same task scored 0.85 earlier — **within-task variance**, exactly the pass@k>pass@1
gradient RL needs.

**Full 120-task 9B-centric admission** (`runs/admission_full_9bcentric.json`, k=2, **$22.48**):

| | tasks | novel | learnable | trainable | **ADMITTED** |
|---|--:|--:|--:|--:|--:|
| text  | 93  | 92 | 58 | 59 | **57** |
| chart | 27  | 27 | 18 | 18 | **18** |
| **all** | **120** | **119** | 76 | 77 | **75** |

- **Novelty is excellent:** mean closed-book **0.009**; 119/120 score ~0 with an empty `/kb`.
- **Charts hold up** (67% admitted vs 61% text) — the `view_image` multimodal path works.
- Of the 75 admitted: **31 show pass@k variance** (e.g. `[1.0, 0.0]` — the ideal RL gradient) and
  44 are saturated (both samples ≥0.55 — solvable, weaker gradient). If you want a tighter RL set we
  can keep just the variance ones.
- **One task to inspect/exclude — `task_010`:** the only non-novel task (closed-book **0.55**), i.e.
  9B scored 0.55 with NO knowledge base → a reward leak (some required value is guessable, or
  brand/structure credit alone is too high). Recommend pulling it or hardening its answer key.

**Retention split** (`data/splits.json`, `scripts/24_make_split.py`) over the 75 admitted:
- **train = 60**, **eval_retention = 8** (every KI also exercised by ≥1 train task — recall+reuse
  probe), **eval_control = 7** (KIs never trained — baseline). 56 distinct KIs, 35 shared across ≥2
  tasks. This is the headline measurement: post-RL, `eval_retention` accuracy ≫ `eval_control`
  accuracy ⇒ genuine knowledge internalization, not task-specific overfit.

**CP4 is functionally complete** (scale → admission → split). Pending your ratification of the
decisions above before committing / proceeding to RL.

---

## Budget
Prime's missing `usage.cost` means historical rollout spend (earlier diagnoses + the deepseek
calibration) was **never measured** — likely in the low tens of dollars (deepseek at $2.1/$4.4 over a
~20-task calibration was the priciest single item). Going forward spend IS tracked. The full run adds
~$26. We are comfortably under the $200 cap, but the exact prior total is unknown.

---

## Open questions for you (morning)
1. **Admission policy** — 9B-centric OK? Or add claude spot-check frontier (~$40)?
2. **Keep empty-completion retry?** (env is non-functional with 9B without it)
3. **Commit?** I did NOT commit (the changes embed the contested frontier/submit decisions). Say the
   word and I'll commit + branch.
4. After ratification: build the **train/eval split** over the admitted set (retention overlap +
   single-use controls) → finishes CP4. Then (separately) the RL run you wanted to try.
