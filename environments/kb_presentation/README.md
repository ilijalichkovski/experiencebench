# kb-presentation

Orveon Robotics KB → HTML presentation builder. A retention-probing RL environment (verifiers
0.1.14, v1 taskset + custom multimodal agent harness) targeting `Qwen/Qwen3.5-9B`.

The agent is an analyst at the fictional **Orveon Robotics** who must build a polished, on-brand
HTML slide deck answering a natural-language request, using ONLY the company knowledge base mounted
read-only at `/kb` in a Prime Sandbox. Every checkable fact is an invented oracle value, so the
corpus is provably required (novelty); knowledge items are reused across tasks as retention probes.

## Structure
- **Harness** (`harness.py`): host-side agent loop driving the policy via `state.get_client`, owning
  a Prime Sandbox (upload KB → 7-tool loop → read `/app/deck.html`). Empty-completion retry for
  Qwen3.5; `enable_thinking=false`.
- **Tools** (`tools.py`): `bash`, `read_file`, `write_file`, `edit`, `python`, `view_image`,
  `todo_write` (no `submit` — the episode ends when the agent stops calling tools after writing the
  deck, or at `max_turns`).
- **Reward** (`reward.py`): graded partial credit = weighted(required-values, anchored judge, brand,
  length) × soft penalties (stale/off-brand/broken/fabricated).
- **Taskset** (`taskset.py`): loads tasks from the **private HF dataset
  `ilijalichkovski/expbench-0`** (HF `train` split = 2,700 train; HF `eval` split = 150 retention +
  150 control). The 3,000 task JSONs are NOT packaged. Requires `HF_TOKEN` at runtime; the judge
  requires `PRIME_API_KEY`.

## Run
```
prime train rl_smoke.toml -e HF_TOKEN -e PRIME_API_KEY   # 5-step smoke
prime train rl_pilot.toml -e HF_TOKEN -e PRIME_API_KEY   # full run
```
