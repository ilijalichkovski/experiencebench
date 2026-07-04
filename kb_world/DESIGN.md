# ExperienceBench — KB & oracle design

A non-stationary, retention-probing benchmark. The agent works ONLY from the company knowledge base
of the fictional **Orveon Robotics**; every checkable fact is an arbitrary invented value, so the
corpus is provably required. Full decision history in `docs/ADR-0001`.

> **Current architecture (CP5): three task families over ONE temporally-evolving KB.** See the next
> section. The rest of this doc (gist generation, KB realism, reward, models) still applies; the
> deck-only framing below is the v1 origin. The v2 oracle is `kb_world/world2.py` → `world.json`.

## CP5 — three families + temporally-evolving knowledge (current)

One verifiers env, three task families dispatched by `info.family`, over one KB whose knowledge units
are introduced on a schedule:

- **Families.** `deck` (`/app/deck.html`), `techdoc` (`/app/DOC.md`, structured doc with
  `required_sections`), `code` (`/app/solution.py`, a `catalog` dict that EMBEDS recalled values,
  executed in-sandbox and checked vs ground-truth `expected_bindings`). Each deliverable embeds recalled
  fact-values → closed-book it fails. 300 tasks/family (900 total), split 255/22/23.
- **v2 oracle (`world2.py`, `render2.py`, `scripts/30`).** 14 rich entities, each clustering 8–15
  attributes onto ONE datasheet `source_doc_id` → substantial ~4.5k-char docs (no more 1-line docs).
  A **functional-spec layer** (fault codes / operating modes / I/O interfaces / config params) becomes
  `funcspec` facts → flows into `ki_answer_key`/`required_values`, giving techdoc/code real material.
  Funcspec docs (fault-code / interface references) render **deterministically** as exact Markdown
  tables; only narrative docs use the LLM. Output: 14 entities, 214 facts, 132 KIs, 35 docs, `SEED=7`.
- **Temporal schedule (`introduced_at`).** Every KI/doc has an `introduced_at`; the KB grows over time
  (`available_kis(world, as_of)` = introduced ≤ as_of). Tasks depend on KIs near *and* far from their
  introduction (`select_kis` mixes recent + old → memory probe). Orthogonal to the value-timeline
  (stale/forbidden via `current_value`). 37 → 132 KIs become available across the schedule.
- **Deep recombination.** ~30–50% of tasks need 2–4 KIs and a *computed* answer (ratio/delta/best-of);
  the computed value is in `required_values` so raw operands don't pass — rewards internalised
  knowledge over transcription.
- **Generation pipeline.** `scripts/taskgen_common.py` (shared lib: `available_kis`, `select_kis`,
  `build_info`, curriculum/splits) + `scripts/3{1,2,3}_generate_*_tasks.py` per family →
  `scripts/34_push_dataset_hf.py` mirrors to HF `ilijalichkovski/expbench-1` (tasks are also bundled
  in the env wheel).
- **Calibration (`icl/run_calibration.py`).** Each task run independently, twice: novelty (closed-book,
  empty KB → low) and learnability (only the task's dependency docs → high). Result: **novelty 98.8%**
  (889/900); learnability ~78–83%/family when the agent writes a deliverable (a harness write-
  reliability artifact, not task design, depresses the raw number); 11 non-novel leakers to harden.

---

## v1 origin — converged design (Env 1: HTML decks)

The agent is an analyst who builds an on-brand HTML slide deck answering a task, using ONLY the KB.

## The universe (oracle)
`world.json` is structured ground truth (never shown to the agent). Authored narrative facts +
generated gist facts; the KB and every task's answer key are derived from it. Two KI types:

- **Narrative KI** — a verbatim fact in dense prose (specs, prices, version strings, policies) with
  a timeline; "current as-of D" = latest point ≤ D, earlier values are *forbidden* (temporal).
- **Gist KI** — a *latent-essence* fact you can only get by processing data (a log/table/chart):
  e.g. "739 dock-collisions in Q1", "16% fewer failures Q3 vs Q2", "NB-WEST is the worst site".

KIs are deliberately **reused across tasks** (and, later, envs) — the substrate for retention probes.

## Gist-first verifiable generation (`kb_world/gists.py`, `gist_render.py`)
A **gist = template × theme × params**; the data is constructed to embody it, so it is verifiable
**by construction** (an independent reproduce-check re-parses any modality and recomputes the
assertions via a filter→aggregate spec).
- **7 templates:** aggregate, ranking, period_delta, trend, correlation, anomaly, threshold.
- **11 themes:** fleet/battery/sensors/drones (ops), manufacturing, supply-chain, software/firmware
  (engineering), support, finance, security, deployments.
- **Shape ⊥ modality:** any gist renders as a **log / table / chart**, chosen randomly among
  realistic options (minimal constraints: finance/QA KPIs are tables/charts, not raw logs).
- **Rich + noisy:** logs/tables carry signal events among distractor events across many fields
  (ts/id/src/sev/evt/…) → the agent must FILTER then aggregate (mere reading isn't enough). Charts
  show the aggregate (PNG, load-bearing for the multimodal solver).
- Each gist KI = a judge-checked **statement** + deterministic **required_values** + a value-free
  **topic** (used to write task prompts without leaking answers).

## KB realism
Docs live in a natural folder tree (`announcements/`, `engineering/releases/`, `finance/exports/`,
`operations/logs/`, `products/`, …) with realistic, varied filenames (`kb_world/naming.py`).
No procedurally-fake names; event logs use irregular timestamps + random ids.

## The environment (v1, verifiers 0.1.14)
`environments/kb_presentation/` — `vf.Env(taskset, harness)`.
- **Harness = custom multimodal agent loop** (`harness.py`): runs host-side, drives the solver via
  `state.get_client`, and owns a **Prime Sandbox** (create → upload KB → loop → read `/app/deck.html`
  → delete). `enable_thinking=false` for Qwen3.5 (thinking-mode emits tool calls as unparsed XML;
  llama.cpp#20837). KB is the only knowledge source. **Empty-completion retry:** Qwen3.5-9B
  frequently returns degenerate empty completions (no content, no tool calls) mid-task; the loop
  resamples the same request up to 3× before accepting one (infra robustness, no injection). This
  was the difference between 0 and ~0.85 reward for the 9B target.
- **7 tools** (`tools.py`): `bash`, `read_file`, `write_file`, `edit`, `python` (persistent REPL),
  `view_image` (returns a chart PNG as a user-role image message — Prime rejects images in tool
  messages), `todo_write` (planning). **No `submit`** — the episode ends when the agent stops
  calling tools after writing the deck, or hits `max_turns=40`.
- **Taskset** (`taskset.py`): `load_tasks` reads `data/tasks/*.json`; rows carry the deck
  instruction (value-free topics) + `info` answer key (`required_values`, `forbidden_values`,
  `required_insights`=gist statements, brand tokens, assets, `requires_kis`) + a retention-aware
  train/eval split.

## Reward (`reward.compose`, graded partial credit)
`reward = weighted(values_present .45, judge_overall .30, brand .15, length .10)` × soft penalties
(stale ×0.4, off-brand hex ×0.6, unparsed ×0.5, fabricated assets ×0.85), clipped to [0,1]. The
**ground-truth-anchored judge** (`Qwen/Qwen3-235B-A22B-Instruct-2507`) holds the answer key and
checks coverage/correctness/on-brand/structure → un-foolable; corpus-dumping is penalized
(stale-value discount) yet partial work earns partial credit (RL gradient).

## Admission (v1: `archive/scripts/22_admission.py`) — per task, single-task isolation
Superseded in CP5 by `icl/run_calibration.py` (novelty + learnability via the OpenCode harness).
1. **novel** — frontier closed-book (empty `/kb`) reward < 0.30
2. **learnable** — frontier open-book reward > 0.60
3. **trainable** — 9B open-book pass@k > pass@1
Frontier = `moonshotai/kimi-k2.6` (multimodal, all tasks). `deepseek/deepseek-v4-pro` was dropped:
as an agent it over-explores and never writes the deck artifact (reward ~0), so it can't measure
learnability. Target/RL = `Qwen/Qwen3.5-9B` (multimodal).

## Models & budget
| role | model | $/Mtok in·out |
|---|---|---|
| solver / RL target | Qwen/Qwen3.5-9B | 0.18 · 0.54 |
| generator + judge | Qwen/Qwen3-235B-A22B-Instruct-2507 | 0.10 · 0.20 |
| frontier (all tasks) | moonshotai/kimi-k2.6 | 0.95 · 4.0 |

`kb_world/inference.py` keeps a persistent cost ledger with a hard cap. Procedural data costs $0.

## Pipeline (v1 — archived)
The v1 single-deck-family pipeline below now lives under `archive/scripts/` (frozen, not maintained;
see `archive/README.md`). The CURRENT CP5 pipeline is `scripts/30_build_world2.py` (oracle + KB),
`scripts/3{1,2,3}_generate_*_tasks.py` + `scripts/taskgen_common.py` (per-family tasks),
`scripts/34_push_dataset_hf.py` (→ HF `expbench-1`), and `icl/run_calibration.py` (novelty/learnability).
```
(v1 kb_render.py — removed; its standalone helpers were extracted to kb_world/render_common.py)
archive/scripts/20_grow_oracle.py       + gist KIs (procedural, verifiable, foldered)
archive/scripts/20b_grow_narrative.py   + narrative KIs (synthetic facts -> short LLM docs)
archive/scripts/21_generate_tasks.py    deck tasks v1 (templated; superseded by 25)
archive/scripts/25_generate_natural_tasks.py  deck tasks v2: 3,000 NATURAL tasks (Qwen-235B rewrite,
                              rotated format/persona/tone/date diversity; value-free, leak-audited)
archive/scripts/22_admission.py         novelty/learnability/trainability -> admitted
archive/scripts/24_make_split.py        retention-aware split over an admitted set
```
Scale plan: generation is free/cheap; **the RL run is the admission** (GRPO self-ignores
zero-gradient tasks), so we train on the full 2,700 pool and hold out 300 eval (retention+control).

## Status / scope
CP0–CP4 done (single deck family, RL works end-to-end on Prime). **CP5 done**: three task families
(deck/techdoc/code) over the temporally-evolving v2 KB in ONE env (`ilijalichkovski/kb-presentation`
v0.2.0; tasks mirrored to HF `expbench-1`), sequential curriculum configs (`rl_cl_{1,2,3}_*.toml`),
a standalone ICL/agentic harness (`icl/run_icl.py`), and a full 900-task novelty/learnability
calibration. Open follow-ups (ADR D51): best-of-k learnability, a write-nudge prompt fix for
`fault_code_reference`, harden/exclude the 11 leakers, and the unified-harness checkpoint path (D49).
