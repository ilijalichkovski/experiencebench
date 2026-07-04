# kb-presentation

ExperienceBench environment — a non-stationary knowledge environment set at the fictional **Orveon
Robotics** (verifiers v1 class API: taskset + custom agent harness). **One env, three task families**
over a temporally-evolving knowledge base — the continual-learning benchmark. (The `kb-presentation`
package name is a mild historical misnomer; it began as decks-only.)

The agent is an analyst at the fictional **Orveon Robotics** working ONLY from the company knowledge
base mounted read-only at `/kb` in a Prime Sandbox. Every checkable fact is an invented oracle value
(provably required; calibration: **98.8% novel** closed-book). Knowledge units are introduced on a
temporal schedule and reused across tasks → retention probes; a held-out control split = never-trained
units.

## Task families (dispatched by `info.family`)
| family | deliverable | reward = weighted… |
|---|---|---|
| `deck` | `/app/deck.html` (on-brand HTML deck) | values .45 · judge .30 · brand .15 · len .10 |
| `techdoc` | `/app/DOC.md` (structured doc, `required_sections`) | values .40 · sections .20 · judge .30 · len .10 |
| `code` | `/app/solution.py` (`catalog` dict embedding recalled values) | exec .15 · bindings .55 · judge .30 |

300 tasks/family (900 total), split 255 train / 22 eval_retention / 23 eval_control.

## Structure
- **Harness** (`harness.py`): one `kb_agent_program` driving the policy via the v1 runtime, owning a
  Prime Sandbox (upload KB → tool loop → read the family's deliverable). Parameterised by `info.family`
  for deliverable-path + system prompt. **Code family** is executed in the live sandbox and a fixed
  dotted-path extractor resolves `info.expected_bindings` → `state["code_exec"]`. Sandbox-failure
  tolerant; never raises; one model request/turn; JSON-serializable state (prime-rl invariants).
- **Reward** (`reward.py`): `compose(deliverable, info, judge, code_exec)` dispatches per family
  (`_compose_deck` / `_compose_techdoc` / `_compose_code`) — graded partial credit × soft penalties
  (stale ×0.4, off-brand, broken, fabricated). The judge is ground-truth-anchored.
- **Taskset** (`taskset.py`): `families` config filter selects one or more families (one per curriculum
  phase). Loads from **bundled** `data/tasks_{deck,techdoc,code}/` if present, else from the HF mirror
  **`ilijalichkovski/expbench-1`**. Metrics: `judge_overall`, `values_present`, `sections_present`,
  `code_exec_ok`, … The judge requires `PRIME_API_KEY`; the HF fallback requires `HF_TOKEN`.
- **Data** (`data/`): `world.json` (oracle), `kb/` (rendered docs + funcspec tables + assets), and the
  bundled task families. Backups / legacy dirs are excluded from the wheel.

## Run (RL)
```
# Sequential continual-learning curriculum (deck → techdoc → code), from repo root:
prime train rl_cl_1_deck.toml    -e HF_TOKEN -e PRIME_API_KEY
prime train rl_cl_2_techdoc.toml -e HF_TOKEN -e PRIME_API_KEY   # set model = phase-1 checkpoint
prime train rl_cl_3_code.toml    -e HF_TOKEN -e PRIME_API_KEY   # set model = phase-2 checkpoint

# single-family / smoke:
prime train rl_smoke.toml -e HF_TOKEN -e PRIME_API_KEY
```
Select a family in a TOML via `[env.taskset] families = ["techdoc"]`.

## Per-family validation
`python scripts/35_eval_one_per_family.py` runs one real rollout per family locally (against the cloned
verifiers v1 runtime) and confirms the harness writes the right deliverable + the code family executes
(`code_exec_ok`, `bindings_correct`).

The **in-context / agentic** baseline that runs through the same task stream lives in `icl/`
(`run_icl.py`) — see the repo README.
