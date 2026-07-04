"""ExperienceBench environment — non-stationary knowledge over the fictional Orveon Robotics KB;
three task families (deck/techdoc/code) dispatched by info.family (verifiers v1 taskset + custom
agent harness)."""
from __future__ import annotations

import verifiers as vf

from .harness import KbAgentHarnessConfig, kb_agent_program, load_harness
from .taskset import KbDeckTaskset, KbDeckTasksetConfig, load_taskset

__all__ = ["KbDeckTasksetConfig", "KbDeckTaskset", "KbAgentHarnessConfig",
           "kb_agent_program", "load_taskset", "load_harness", "load_environment"]


class KbEnvConfig(vf.EnvConfig):
    taskset: KbDeckTasksetConfig = KbDeckTasksetConfig()
    harness: KbAgentHarnessConfig = KbAgentHarnessConfig()


def load_environment(config: KbEnvConfig | None = None) -> vf.Env:
    vf.ensure_keys(["PRIME_API_KEY"])  # judge runs on every rollout
    config = config or KbEnvConfig()
    return vf.Env(
        taskset=load_taskset(config=config.taskset),
        harness=load_harness(config=config.harness),
    )
