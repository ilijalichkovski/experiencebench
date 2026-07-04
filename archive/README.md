# archive/ — frozen v1 / CP1–CP4 lineage

This directory preserves the earlier, superseded version of the benchmark for historical reference
(the **single "slide-deck" task family** era, before the CP5 redesign into three task families over a
temporally-evolving KB — see `../docs/ADR-0001` §7h and `../README.md`).

**These files are frozen and are NOT maintained.** They are kept so collaborators can see how the
project evolved. They will **not run** against the current tree — several import modules that were
removed or refactored during cleanup (`kb_world/world.py`, `kb_world/kb_render.py`,
`kb_world/procedural/*`, the old HF dataset `expbench-0`). Do not import from `archive/`.

## Contents
- `scripts/` — the v1/CP1–CP4 generation & admission pipeline: `20/20b_grow_*` (oracle + narrative KIs),
  `21_generate_tasks` / `25_generate_natural_tasks` (deck task generation), `22_admission`
  (closed/open-book admission), `23_diagnose`, `24_make_split`, `26_push_dataset_hf` (→ `expbench-0`),
  and the `cp3_*` / `cp4_*` checkpoints.
- `kb_world/` — v1 procedural-gist modules no longer used by the v2 oracle: `gists.py`,
  `gist_render.py`, `naming.py`, `seed_world.py`.
- `docs/` — `MORNING-REPORT-2026-06-07.md` (a CP4 status snapshot).
- `runs/` — v1 admission/diagnosis outputs and per-model deck trajectories (`diagnose/`).
- `rl_pilot.toml` — the v1 single-family RL config (targets `expbench-0`).

## The current (CP5) equivalents
| v1 (here) | current |
|---|---|
| `scripts/20*,21,25` (build + deck tasks) | `scripts/30_build_world2.py`, `scripts/3{1,2,3}_generate_*_tasks.py`, `scripts/taskgen_common.py` |
| `scripts/22_admission.py` | `icl/run_calibration.py` (novelty + learnability via OpenCode) |
| `scripts/26_push_dataset_hf.py` (`expbench-0`) | `scripts/34_push_dataset_hf.py` (`expbench-1`) |
| `kb_world/{world,kb_render,gists,gist_render}.py` | `kb_world/{world2,render2,render_common,oracle}.py` |
| `rl_pilot.toml` | `rl_cl_{1,2,3}_*.toml` (sequential curriculum) |
