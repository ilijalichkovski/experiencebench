# ExperienceBench — a non-stationary knowledge benchmark for LLMs

A benchmark for **knowledge acquisition, retention, and reuse under distribution shift**. The world
is not fixed: knowledge units are introduced (and superseded) on an explicit **temporal schedule**,
and tasks carry **explicit dependencies** on specific units. The same evolving knowledge is then
probed across **three different task families**, so we can measure whether a model actually
*internalizes* and *carries forward* what it has seen — the core of continual learning.

It is designed to evaluate two paradigms on equal footing, ideally through the **same agentic harness**:

- **RL training** — fine-tune a policy so the knowledge becomes parametric (baked into weights).
- **In-context learning with context compaction** — long-horizon agents that must compress and retain
  knowledge in-context as the task stream grows, rather than re-reading everything.

Every checkable fact is an **invented value** in a fictional universe (Orveon Robotics), so the corpus
is *provably required*: a model cannot answer from pretraining, only from the knowledge we surfaced.
A full calibration confirms this — **98.8% of tasks are unguessable without the KB** (see *Calibration*).

---

## Why non-stationary + dependency-aware?

Real knowledge work is a moving target: specs change, prices update, new incidents accrue, old values
go stale. Most benchmarks freeze a static corpus and test recall once. Here:

1. **Sequential knowledge introduction (temporal schedule).** Every knowledge unit and its source
   document carry an `introduced_at` date, so the KB literally **grows over time**. A task "as of date
   *D*" sees only knowledge introduced ≤ *D*, and must use the value *current at D* (earlier values are
   **forbidden** and penalized). Models must track *when* facts hold, not just *what* they are. Tasks
   depend on units sometimes near their introduction, sometimes long after → a memory probe.
2. **Explicit knowledge dependencies + deep recombination.** Every task declares exactly which units it
   needs (`requires_kis`). ~30–50% of tasks depend on 2–4 units and require a **computed** answer
   (a ratio, delta, best-of, or tradeoff), so listing raw values fails — rewarding "knowledge in mind,"
   not transcription. Units are reused across tasks (retention probes); a held-out **control** split
   uses units never trained, separating genuine retention from task-specific overfit.
3. **Cross-family continual learning.** The same knowledge is probed through **three task types**. A
   model that learned a fact while building a slide deck should still know it when asked to write a
   technical doc or a code module — that is the continual-learning question this benchmark asks.

---

## The three task families (one env, one evolving KB)

All families live in **one verifiers environment**, dispatched by `info.family`. Each deliverable must
**embed recalled fact-values** (closed-book it fails), so all three are genuine internalization tests.

| family | deliverable | what it tests | reward = weighted… |
|---|---|---|---|
| **deck** | `/app/deck.html` — on-brand HTML slide deck | retrieve + present current specs on-brand | values .45 · judge .30 · brand .15 · length .10 |
| **techdoc** | `/app/DOC.md` — structured Markdown doc | author a complete doc with required sections + verbatim current specs / fault codes | values .40 · sections .20 · judge .30 · length .10 |
| **code** | `/app/solution.py` — Python module | a `catalog` dict whose values ARE the recalled facts; **executed in-sandbox** and checked against ground-truth `expected_bindings` | exec .15 · bindings .55 · judge .30 |

**300 tasks per family (900 total)**, ordered by `as_of`, split **255 train / 22 eval_retention /
23 eval_control** each. Reward is graded partial credit with soft penalties (stale ×0.4, off-brand,
broken, fabricated) — un-foolable by persuasion or corpus-dumping, and a smooth RL gradient.

---

## How it works

```
oracle (world.json, hidden)
  └─► knowledge units (temporal schedule: introduced_at + value timeline)
        └─► substantial multimodal KB (/kb: datasheets, fault-code refs, release notes, logs, charts)
              └─► tasks (family + deps + answer key) ─► agent harness ─► deliverable ─► graded reward
```

- **Oracle.** The fictional company **Orveon Robotics**, encoded as structured ground truth
  (`world.json`, never shown): **14 entities, 214 facts, 132 knowledge units, 35 documents**. Each
  entity clusters 8–15 attributes onto one datasheet (substantial ~4.5k-char docs), plus a
  **functional-spec layer** (fault codes, operating modes, I/O interfaces, config params) that feeds
  the techdoc/code families. Generated deterministically (`SEED=7`).
- **Knowledge units (KIs).** A verbatim fact (spec / price / version / fault code) with a date-stamped
  history; "current as of *D*" is the latest entry ≤ *D*. (Earlier *gist* units — latent facts you must
  compute from a noisy log / table / chart — remain supported; see `kb_world/DESIGN.md`.)
- **Knowledge base.** A realistic foldered tree of dated `.md` / `.csv` / `.log` / `.png` docs rendered
  from the oracle; funcspec docs (fault-code / interface references) render **deterministically** as
  exact Markdown tables. Mounted read-only at `/kb`.
- **Agent harness.** A custom multi-turn loop in a Prime Sandbox with a small toolset
  (`bash`, `read_file`, `python`, `write_file`, `edit`, `view_image`, `todo_write`). One
  `kb_agent_program` parameterised by family writes the family's deliverable; the code family is then
  executed in-sandbox and its bindings extracted.
- **Reward.** A ground-truth-anchored LLM judge (holds the answer key) wrapped by deterministic checks,
  dispatched per family.

---

## Two ways to run a continual-learning method

**1. RL training (knowledge → weights).** Sequential curriculum over the `families` filter:

```
prime train rl_cl_1_deck.toml    -e HF_TOKEN -e PRIME_API_KEY   # phase 1: deck
prime train rl_cl_2_techdoc.toml -e HF_TOKEN -e PRIME_API_KEY   # phase 2: techdoc (resume from p1 ckpt)
prime train rl_cl_3_code.toml    -e HF_TOKEN -e PRIME_API_KEY   # phase 3: code    (resume from p2 ckpt)
```

Each phase trains one family and evals prior families too (forgetting / retention). RL works end-to-end
on Prime (a 50-step GRPO run on `Qwen3.5-4B` completed earlier; baseline reward ≈ 0.43).

**2. In-context learning + compaction (knowledge → context).** Stream an agent (OpenCode → Prime
`Qwen3-235B-A22B-Instruct`) through the task sequence in **one persistent session**, growing the KB on
disk as `as_of` advances, scoring each task with the **same reward**:

```
PRIME_API_KEY=… python icl/run_icl.py --family techdoc --split eval_retention --n 20
```

OpenCode auto-compacts the session as it grows, so this is a realistic *in-context-CL-with-compaction*
baseline. Measured cost ≈ **$0.038/task (~$34 for all 900)**. The agent gets the same per-family system
prompts as the RL harness for a fair comparison. `icl/export_session.py` dumps any run's full trajectory.

**Unified harness (planned, ADR D49).** prime-rl produces **LoRA adapters**; `prime deployments create`
serves a trained checkpoint on Prime Inference at the same OpenAI-compatible endpoint OpenCode targets —
so a trained policy can run through the *same* OpenCode harness, making the only variable
**in-context+compaction vs. weight-baked**.

---

## Calibration (task quality, validated)

`icl/run_calibration.py` runs every task **independently** (not continual), twice: **novelty** =
closed-book (empty KB) should score low; **learnability** = given ONLY that task's dependency docs
should score high. Run over all 900 tasks with the strong Qwen model via OpenCode:

- **Novelty — 889/900 (98.8%)** score < 0.30 closed-book (deck 98.7% · techdoc 98.0% · code 99.7%;
  mean closed ≈ 0.02–0.05). The corpus is genuinely load-bearing.
- **Learnability — ~78–83%/family** clear 0.60 when the agent actually writes a deliverable (deck 83 ·
  techdoc 81 · code 78%). The raw per-run number is depressed by an OpenCode+Qwen **write-reliability**
  artifact (early-stop without writing, worst on `fault_code_reference` techdocs) — a harness issue,
  not task design (proven by an 81%-wrote vs 24%-retry split).
- **11 non-novel leakers** flagged to harden/exclude. Per-task data in `runs/calibration_summary.json`.

Follow-ups (ADR D51): best-of-k for a definitive learnability number, a write-nudge prompt fix, and
hardening the leakers.

---

## Repository layout

| Path | What |
|---|---|
| `environments/kb_presentation/` | The env (verifiers v1): `harness.py` (family-dispatched agent loop + code execution), `taskset.py` (`families` filter, metrics), `reward.py` (per-family `compose`), `data/` (KB, `world.json`, bundled `tasks_{deck,techdoc,code}/`). |
| `kb_world/` | Oracle + KB toolkit: `world2.py` (v2 oracle: rich entities + funcspec + `introduced_at`), `render2.py` (substantial + deterministic docs), `oracle.py`, gist generators, `DESIGN.md`. |
| `scripts/` | `30_build_world2.py` (build/swap oracle), `taskgen_common.py` + `3{1,2,3}_generate_*_tasks.py` (per-family tasks), `34_push_dataset_hf.py`, `35_eval_one_per_family.py` (per-family rollout validation). |
| `icl/` | ICL/agentic harness: `run_icl.py` (persistent-session stream), `run_calibration.py` (novelty/learnability), `export_session.py`, `opencode.json` (Prime provider). NOT packaged in the env. |
| `rl_cl_{1,2,3}_*.toml` | Sequential continual-learning curriculum (deck → techdoc → code). |
| `rl_{smoke,train,pilot}.toml` | Single-run RL configs. |
| `docs/ADR-0001-…md` | Full decision log (design → data → env → reward → RL → CP5: families, temporal KB, ICL, calibration). |
| `runs/` | Calibration + admission results (`calibration_summary.json`, …). |

**Dataset of record:** tasks are **bundled in the env wheel** and mirrored to the private HF dataset
**`ilijalichkovski/expbench-1`** (train 765 / eval 135). **Environment:**
**`ilijalichkovski/kb-presentation` v0.2.0** on the Prime Hub. See `docs/ADR-0001` and
`kb_world/DESIGN.md` for details.
