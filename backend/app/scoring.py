"""Turns evidence into skill scores. Fixed rules only: nothing here guesses or uses AI.

points = points the source can give x depth of the work x how recent it is

Every number comes from scoring_rules.json. The website has a copy in
frontend/src/lib/scoring-rules.json, and a test checks that the two are the same.
"""

import json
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

Source = Literal["github", "quiz", "leetcode", "cv"]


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
    # From a private repository. Companies see the points, never the project.
    private: bool = False


@dataclass(frozen=True)
class SkillScore:
    skill: str
    github: int
    quiz: int
    leetcode: int
    cv: int

    @property
    def total(self) -> int:
        return self.github + self.quiz + self.leetcode + self.cv


def step(steps: list[list[float]], amount: float) -> float:
    """The value of the highest step that the amount reaches, or 0 below the first one.

    Example: with steps [[1, 0.2], [10, 0.6]], an amount of 12 gives 0.6.
    """
    best = 0
    for start, value in steps:
        if amount >= start and value > best:
            best = value
    return best


def recency(worked_at: datetime | None, now: datetime, rules: dict[str, Any] = RULES) -> float:
    """Newer work counts for more. Work without a date keeps all its points."""
    if worked_at is None:
        return 1
    days = (now - worked_at).days
    for band in rules["recency"]:
        # The last band has no end, so there is always an answer.
        if band["up_to_days"] is None or days <= band["up_to_days"]:
            return band["share"]
    return 1


def points(item: Evidence, now: datetime, rules: dict[str, Any] = RULES) -> float:
    """`rules` can be the rules of an older check, so its points still add up."""
    return rules["source_points"][item.source] * item.depth * recency(item.worked_at, now, rules)


def private_points(
    items: Iterable[Evidence], github: int, now: datetime, rules: dict[str, Any] = RULES
) -> int:
    """How many of the GitHub points of a skill are there only because of private projects."""
    public = 0.0
    has_private = False
    for item in items:
        if item.private:
            has_private = True
        elif item.source == "github":
            public += points(item, now, rules)
    if not has_private:
        return 0
    return max(0, github - min(rules["source_points"]["github"], _round_half_up(public)))


def _round_half_up(value: float) -> int:
    # The tiny amount stops 12.5 from landing on either side by chance.
    return int(value + 0.5 + 1e-6)


def score_skills(
    evidence: Iterable[Evidence], now: datetime, rules: dict[str, Any] = RULES
) -> list[SkillScore]:
    # Step 1: add up the points for each skill, separately for each source.
    sums: dict[str, dict[str, float]] = {}
    for item in evidence:
        if item.skill not in sums:
            sums[item.skill] = {"github": 0, "quiz": 0, "leetcode": 0, "cv": 0}
        sums[item.skill][item.source] += points(item, now, rules)

    # Step 2: no source can give more than its limit.
    most = rules["source_points"]
    scores = []
    for skill, got in sums.items():
        score = SkillScore(
            skill=skill,
            github=min(most["github"], _round_half_up(got["github"])),
            quiz=min(most["quiz"], _round_half_up(got["quiz"])),
            leetcode=min(most["leetcode"], _round_half_up(got["leetcode"])),
            cv=min(most["cv"], _round_half_up(got["cv"])),
        )
        scores.append(score)

    # Step 3: the highest score first, and the same scores in alphabetical order.
    scores.sort(key=lambda score: (-score.total, score.skill))
    return scores


def overall_score(goal: str | None, totals: dict[str, int]) -> int | None:
    """The average over every skill the goal needs. A missing skill counts as 0."""
    if goal not in GOALS:
        return None
    needed = GOALS[goal]
    total = 0
    for skill in needed:
        total += totals.get(skill, 0)
    return int(total / len(needed) + 0.5)
