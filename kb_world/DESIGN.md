# Orveon KB benchmark — converged design (Env 1: HTML decks)

A retention-probing RL environment. The agent is an analyst at the fictional **Orveon Robotics**
who builds an on-brand HTML slide deck answering a task, using ONLY the company knowledge base.
Every checkable fact is an arbitrary invented value, so the corpus is provably required. Full
decision history in `docs/ADR-0001`.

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

## Admission (`scripts/22_admission.py`) — per task, single-task isolation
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

## Pipeline
```
kb_world/kb_render.py        narrative base -> world.json + foldered KB
scripts/20_grow_oracle.py    + gist KIs (procedural, verifiable, foldered)
scripts/20b_grow_narrative.py + narrative KIs (synthetic facts -> short LLM docs)
scripts/21_generate_tasks.py  deck tasks v1 (templated; superseded by 25 — mode-collapsed prose)
scripts/25_generate_natural_tasks.py  deck tasks v2: 3,000 NATURAL tasks (Qwen-235B prose rewrite,
                              systematically-rotated format/persona/tone/date diversity; value-free,
                              leak-audited). Splits: train 2700 / eval_retention 150 / eval_control 150.
scripts/22_admission.py       novelty/learnability/trainability (9B-centric --no-frontier) -> admitted
scripts/24_make_split.py      retention-aware split over an admitted set
```
Scale plan: generation is free/cheap; **the RL run is the admission** (GRPO self-ignores
zero-gradient tasks), so we train on the full 2,700 pool and hold out 300 eval (retention+control).

## Status / scope
CP0–CP3 done; CP4 = scale + admission. Three envs will share this universe (email, eng-docs next)
for cross-env retention. Current round is build-only (no Hub push / RL).
