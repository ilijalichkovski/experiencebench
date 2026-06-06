# Orveon Robotics universe — CP0 design

The shared synthetic universe behind all three envs. The agent never sees this design
or the oracle; it only ever reads the rendered KB.

## Universe
**Orveon Robotics** — fictional autonomy company. Four segments give every env natural
material: **Drift** warehouse AMRs, **Sable** inspection drones, **Lumen/Tessera**
perception modules, **Cortex OS** firmware. People, partners, customers, incidents and
deployments are coined. Every checkable value (specs, prices, version strings, incident
counts, chart numbers, brand hex) is **arbitrary and invented** → unguessable without the KB.

## Oracle-first (the keystone)
`world.json` is structured ground truth, authored/grown first; the KB and every task's
answer key are *derived* from it. Full schema is documented at the top of `seed_world.py`.
Three object types matter:

- **Fact** — one `(subject, attribute)` with a **timeline** of `(effective_date, value,
  source_doc)`. "Current as of D" = latest `effective_date ≤ D`; earlier values are
  *superseded* and become forbidden in a deck dated D. (`current_value()` computes both.)
- **Knowledge Item (KI)** — the **unit of retention** we probe. Groups the fact(s) + the
  doc(s) that convey them, with a `modality` (text / log / chart / table). Tasks declare
  `requires_kis`.
- **Document** — a KB file the agent reads; `produced_by` = `narrative` (LLM) or
  `procedural` (script-generated logs/charts/tables). Includes distractors.

The CP0 seed slice: 6 entities, 6 facts (4 with multi-point timelines), 6 KIs across
text/log/chart modalities, 7 docs. It **validates clean** and demonstrates temporal
resolution.

## Retention = the headline
KIs are deliberately **reused across tasks and envs**: a KI exercised by a task in env 1
may reappear in a task in env 2/3 (a *positive retention probe*), matched against KIs used
once (*controls*). Because all three envs derive from this one oracle, we can later train on
rollouts and test whether knowledge surfaced in env-1/task-N is retained at env-2/task-M.
Each task JSON will carry `requires_kis`, and CP4 emits the KI-reuse graph + a split that
guarantees train/eval share KIs in a controlled way. Temporal supersession is a *supporting*
device (forces "find the latest" + mild anti-hack), **not** the headline.

## Reward (set at CP3)
`reward = structural_gate · (w_det·deterministic + w_judge·anchored_judge)`. Deterministic
gates (HTML parses, assets exist, brand hex present / forbidden hex absent, section count)
cap trivial hacks; the **answer-key-anchored** judge (holds current values, forbidden stale
values, required topics, expected aggregates) supplies graded partial credit and resists
fooling. Corpus-dumping fails the forbidden-value checks.

## Models (locked at CP0 against live `/models`)
| role | model | price (in/out per Mtok) | notes |
|---|---|---|---|
| solver / RL target | `Qwen/Qwen3.5-9B` | $0.18 / $0.54 | **multimodal thinking** — verified it reads a synthetic value off a chart PNG; thinking traces help reach the ~10k-token rollout target |
| generator | `Qwen/Qwen3-235B-A22B-Instruct-2507` | $0.10 / $0.20 | strongest *and* cheapest; narrative docs + task phrasing |
| judge | `Qwen/Qwen3-235B-A22B-Instruct-2507` | $0.10 / $0.20 | answer-key-anchored, non-thinking → fast/stable |

`usage.cost` is returned per call → exact accounting. `kb_world/inference.py` persists a
ledger and **hard-aborts at `--max-usd`** (default $100).

## Cost projection (rough, full Env-1 pipeline)
- Narrative docs (~50 × ~3k out): **~$0.04**
- Task generation (~130 × ~2k out): **~$0.09**
- Closed/open-book admission (~130 tasks × 2 conditions × 2 samples ≈ 520 Qwen3.5-9B
  rollouts, ~12–40k in + ~10k out each): **~$4–8**
- Judging those rollouts (~520 × ~5k tok): **~$0.3**

**Env-1 total ≈ $5–9**, comfortably inside $100 even with reruns. Procedural data
(logs/charts/tables) costs **$0**.

## Frozen here vs grown later
Frozen: the schema, brand tokens, company bible, retention concept, model roles, reward shape.
Grown at CP1 (procedural data) and CP2 (narrative docs) into the full ~40–80-doc KB; tasks at CP4.
