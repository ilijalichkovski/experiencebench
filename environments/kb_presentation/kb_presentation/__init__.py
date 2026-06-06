"""Orveon KB → HTML presentation environment (v1 taskset + custom multimodal harness)."""
from __future__ import annotations

import verifiers as vf

from .harness import KbAgentHarnessConfig, load_harness
from .taskset import KbDeckTasksetConfig, load_taskset

__all__ = ["KbDeckTasksetConfig", "KbAgentHarnessConfig", "load_taskset", "load_harness",
           "load_environment"]


def load_environment(config: vf.EnvConfig | None = None) -> vf.Env:
    vf.ensure_keys(["PRIME_API_KEY"])  # judge runs on every rollout
    config = config or vf.EnvConfig()
    return vf.Env(
        taskset=load_taskset(config=config.taskset),
        harness=load_harness(config=config.harness),
    )
