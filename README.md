# Orveon — a non-stationary knowledge benchmark for LLMs

A benchmark for **knowledge acquisition, retention, and reuse under distribution shift**. The world
is not fixed: knowledge units are introduced (and superseded) on an explicit **temporal schedule**,
and tasks carry **explicit dependencies** on specific units. The same evolving knowledge is then
probed across **different task families**, so we can measure whether a model actually *internalizes*
and *carries forward* what it has seen — the core of continual learning.

It is designed to evaluate two paradigms on equal footing:

- **RL training** — fine-tune a policy so the knowledge becomes parametric (the model learns the facts).
- **In-context learning with context compaction** — long-horizon agents / memory systems that must
  compress and retain knowledge in-context as the stream grows, rather than re-reading everything.

Every checkable fact is an **invented value** in a fictional universe, so the corpus is *provably
required*: a model cannot answer from pretraining, only from the knowledge we surfaced. That makes
this a clean measurement of internalization rather than recall of memorized web text.

---

## Why non-stationary + dependency-aware?

Real knowledge work is a moving target: specs change, prices update, new incidents accrue, old
values go stale. Most benchmarks freeze a static corpus and test recall once. Here:

1. **Sequential knowledge introduction (temporal schedule).** Each knowledge unit has effective
   dates. A spec might read `payload = 40 kg` from 2025-09-01, then `48 kg` from 2026-02-15. A task
   "as of date *D*" requires the value *current at D*; earlier values are **forbidden** (penalized).
   Models must track *when* facts hold, not just *what* they are.
2. **Explicit knowledge dependencies.** Every task declares exactly which knowledge units it needs
   (`requires_kis`). Units are deliberately **reused across tasks** — the substrate for
   **retention probes**: surface a fact in one task, test it in another. A held-out control set uses
   units never seen in training to separate genuine retention from task-specific overfit.
3. **Cross-family continual learning.** The same knowledge is probed through **different task types**.
   A model that learned a fact while building a slide deck should still know it when the task changes
   form — that is the continual-learning question this benchmark is built to ask.

---

## How it works

```
oracle (world.json, hidden)  ──►  knowledge units (temporal schedule)  ──►  multimodal KB (/kb)
        │                                                                         │
        └────────────────────────► tasks (deps + answer keys) ──► agent harness ──┘ ──► graded reward
```

- **Oracle.** A fictional company, **Orveon Robotics**, encoded as structured ground truth
  (`world.json`), never shown to the agent. Everything else is derived from it.
- **Knowledge units (KIs).** Two kinds, both placed on a timeline:
  - *Narrative* — a verbatim fact in prose (a spec, price, version string) with a date-stamped
    history; "current as of *D*" is the latest entry ≤ *D*.
  - *Gist* — a **latent** fact you can only obtain by processing data: an aggregate over a noisy
    13 MB log, a trend in a table, a comparison shown only in a chart. Reading isn't enough; you must
    filter and compute. Verifiable by construction (an independent re-parser recomputes the answer).
- **Knowledge base.** A realistic foldered tree of dated `.md` / `.csv` / `.log` / `.png` documents
  rendered from the oracle, mounted read-only at `/kb`.
- **Agent harness.** A custom multi-turn loop running in a sandbox with a small toolset
  (`bash`, `read_file`, `python`, `write_file`, …). The agent explores `/kb`, derives the needed
  facts, and produces the task deliverable.
- **Reward.** A ground-truth-anchored LLM judge (holds the answer key) wrapped by deterministic
  checks — graded partial credit, with stale/forbidden values and fabrications penalized. Un-foolable
  by persuasion or corpus-dumping.

---

## Status

**Built and validated:**

- ✅ The fictional universe + **temporally-scheduled knowledge units** (70 units: narrative specs /
  prices with date histories + gist facts in logs/tables/charts), and the multimodal KB they render to.
- ✅ The **agent harness** and env dynamics (verifiers `v1` Taskset/Harness API).
- ✅ Reward (anchored judge + deterministic graded checks) and a **retention-aware train/eval split**
  (retention probes vs. single-use controls).
- ✅ **Task family #1 — slide decks: 3,000 natural-language tasks.** Build an on-brand HTML deck
  answering a request, using only `/kb`. Phrasings, formats (email / Slack / ticket / memo / …),
  personas, verbosity, and as-of dates are systematically varied (no template / mode collapse). Tasks
  live in a private HF dataset (`ilijalichkovski/expbench-0`); the env loads them at runtime.
- ✅ **RL training works end-to-end on Prime** (hosted and self-managed `prime-rl` paths). A 50-step
  GRPO run on `Qwen3.5-4B` completed; baseline eval reward ≈ 0.43.

**Next — continual learning across task families:**

- ⏭️ **Task family #2 and #3:** two *meaningfully different* task types over the **same evolving
  knowledge** (not more slide decks). These let us test whether knowledge acquired through one task
  form transfers to another, and whether models keep up as the world (and the task distribution)
  shifts.
- ⏭️ Cross-family + cross-time retention probes; longer training runs and in-context / compaction
  baselines.

---

## Repository layout

| Path | What |
|---|---|
| `environments/kb_presentation/` | The slide-deck environment (verifiers v1): `harness.py`, `taskset.py`, `reward.py`, `tools.py`, `data/kb/`. Loads tasks from HF. |
| `kb_world/` | Generation toolkit: oracle, knowledge-unit generators (gists / narrative), KB renderer, naming. `DESIGN.md` = converged design. |
| `scripts/` | Pipeline: grow oracle → generate tasks (`25_generate_natural_tasks.py`) → push to HF (`26`) → split (`24`) → admission / diagnosis. |
| `rl_{smoke,train,pilot,diag}.toml` | RL run configs (Prime hosted training; portable to self-managed `prime-rl`). |
| `docs/ADR-0001-…md` | Full decision log (design, data, env, reward, RL integration). |
| `runs/` | Admission / diagnosis results. |

**Knowledge dataset of record:** private HF dataset `ilijalichkovski/expbench-0` (train 2,700 /
eval 300 = 150 retention + 150 control). **Environment:** `ilijalichkovski/kb-presentation` on the
Prime Hub. See `docs/ADR-0001` and `kb_world/DESIGN.md` for details.
