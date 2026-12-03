"""Interview stage state machine, configured by config/stages.json.

The config lists the stages in order. Each stage names its default `next`
stage and the stages it may move to (`allowed`). The LLM (or the mock
interviewer) proposes a stage; the state machine only accepts it when the
config allows that transition.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config" / "stages.json"


class StageConfigError(ValueError):
    pass


@dataclass(frozen=True)
class StageMachine:
    stages: tuple[str, ...]
    labels: dict[str, str]
    next_stage: dict[str, str]
    allowed: dict[str, frozenset[str]]
    initial: str
    terminal: str

    def index(self, stage: str) -> int:
        return self.stages.index(stage)

    def is_valid(self, stage: str) -> bool:
        return stage in self.next_stage

    def advance(self, stage: str) -> str:
        """Default next stage, used when no stage is proposed."""
        return self.next_stage.get(stage, self.initial)

    def resolve(self, current: str, proposed: str | None) -> str:
        """Return the stage to move to from `current` given a proposed stage.

        An unknown current stage is treated as the initial stage. A proposed
        stage the config does not allow keeps the interview where it is.
        """
        if not self.is_valid(current):
            current = self.initial
        if proposed is None:
            return self.advance(current)
        if proposed in self.allowed[current]:
            return proposed
        return current


def _parse(data: dict[str, Any]) -> StageMachine:
    raw_stages = data.get("stages")
    if not isinstance(raw_stages, list) or not raw_stages:
        raise StageConfigError("'stages' must be a non-empty list")

    ids = [s.get("id") for s in raw_stages]
    if any(not isinstance(i, str) or not i for i in ids):
        raise StageConfigError("every stage needs a string 'id'")
    if len(set(ids)) != len(ids):
        raise StageConfigError("stage ids must be unique")
    known = set(ids)

    next_stage: dict[str, str] = {}
    allowed: dict[str, frozenset[str]] = {}
    labels: dict[str, str] = {}
    for s in raw_stages:
        sid = s["id"]
        nxt = s.get("next")
        if nxt not in known:
            raise StageConfigError(f"stage '{sid}' has unknown next stage '{nxt}'")
        targets = set(s.get("allowed") or [])
        unknown = targets - known
        if unknown:
            raise StageConfigError(f"stage '{sid}' allows unknown stages {sorted(unknown)}")
        targets |= {sid, nxt}
        next_stage[sid] = nxt
        allowed[sid] = frozenset(targets)
        labels[sid] = str(s.get("label") or sid)

    initial = data.get("initial", ids[0])
    terminal = data.get("terminal", ids[-1])
    if initial not in known or terminal not in known:
        raise StageConfigError("'initial' and 'terminal' must name known stages")
    if next_stage[terminal] != terminal:
        raise StageConfigError("the terminal stage must point to itself")

    # Following `next` from the initial stage must visit every stage in the
    # listed order and stop at the terminal stage.
    walk = [initial]
    while walk[-1] != terminal:
        walk.append(next_stage[walk[-1]])
        if len(walk) > len(ids):
            raise StageConfigError("following 'next' from the initial stage never reaches the terminal stage")
    if walk != ids:
        raise StageConfigError(f"'next' chain {walk} must match the stage order {ids}")

    return StageMachine(
        stages=tuple(ids),
        labels=labels,
        next_stage=next_stage,
        allowed=allowed,
        initial=initial,
        terminal=terminal,
    )


def load_stage_machine(path: str | os.PathLike[str] | None = None) -> StageMachine:
    config_path = Path(path or os.getenv("MOCKMATE_STAGES_CONFIG") or DEFAULT_CONFIG_PATH)
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise StageConfigError(f"stage config not found: {config_path}") from exc
    except json.JSONDecodeError as exc:
        raise StageConfigError(f"stage config is not valid JSON: {config_path}: {exc}") from exc
    return _parse(data)


STAGE_MACHINE = load_stage_machine()
STAGES: list[str] = list(STAGE_MACHINE.stages)
NEXT_STAGE: dict[str, str] = dict(STAGE_MACHINE.next_stage)
