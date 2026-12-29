"""Turns evidence into skill scores. Fixed rules only: nothing here guesses or uses AI.

points = points the source can give x depth of the work x how recent it is

Every number comes from scoring_rules.json. The website has a copy in
frontend/src/lib/scoring-rules.json, and a test checks that the two are the same.
"""

import json
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

RULES: dict[str, Any] = json.loads(
    Path(__file__).with_name("scoring_rules.json").read_text(encoding="utf-8")
)
SOURCE_POINTS: dict[str, int] = RULES["source_points"]
PROVEN_FROM: int = RULES["proven_from"]
GOALS: dict[str, list[str]] = RULES["goals"]

Source = Literal["github", "leetcode", "cv"]


@dataclass(frozen=True)
class Evidence:
    skill: str
    source: Source
    title: str
    detail: str
    # 0 to 1: how much of the source's points this one piece of work can earn.
    depth: float
    # When the work last changed. A CV line has no date, so its points never shrink.
    worked_at: datetime | None = None


@dataclass(frozen=True)
class SkillScore:
    skill: str
    github: int
    leetcode: int
    cv: int

    @property
    def total(self) -> int:
        return self.github + self.leetcode + self.cv


def step(steps: list[list[float]], amount: float) -> float:
    """The value of the highest step that the amount reaches, or 0 below the first one."""
    return max((value for start, value in steps if amount >= start), default=0)


def recency(worked_at: datetime | None, now: datetime) -> float:
    if worked_at is None:
        return 1
    days = (now - worked_at).days
    return next(
        band["share"]
        for band in RULES["recency"]
        if band["up_to_days"] is None or days <= band["up_to_days"]
    )


def points(item: Evidence, now: datetime) -> float:
    return SOURCE_POINTS[item.source] * item.depth * recency(item.worked_at, now)


def score_skills(evidence: Iterable[Evidence], now: datetime) -> list[SkillScore]:
    sums: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for item in evidence:
        sums[item.skill][item.source] += points(item, now)
    scores = [
        SkillScore(
            skill,
            # The tiny amount stops 12.5 from landing on either side by chance.
            **{s: min(limit, int(got[s] + 0.5 + 1e-6)) for s, limit in SOURCE_POINTS.items()},
        )
        for skill, got in sums.items()
    ]
    return sorted(scores, key=lambda score: (-score.total, score.skill))


def overall_score(goal: str | None, totals: dict[str, int]) -> int | None:
    """The average over every skill the goal needs. A missing skill counts as 0."""
    if goal not in GOALS:
        return None
    needed = GOALS[goal]
    return int(sum(totals.get(skill, 0) for skill in needed) / len(needed) + 0.5)
