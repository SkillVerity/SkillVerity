import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.scoring import GOALS, RULES, Evidence, overall_score, recency, score_skills, step

NOW = datetime(2026, 12, 30, tzinfo=UTC)


def item(source, depth, days=None, skill="Python"):
    worked_at = None if days is None else NOW - timedelta(days=days)
    return Evidence(skill, source, "title", "detail", depth, worked_at)


def test_the_website_shows_the_same_rules():
    copy = Path(__file__).parents[2] / "frontend/src/lib/scoring-rules.json"
    assert json.loads(copy.read_text(encoding="utf-8")) == RULES


def test_the_approved_sample_student_gets_the_approved_scores():
    """Ayesha from the designs: GitHub 22, LeetCode 14 and CV 11. A quiz adds up to 40."""
    scores = {
        row.skill: row
        for row in score_skills(
            [
                item("github", 0.4, 4),
                item("github", 0.22, 40),
                item("github", 0.16, 210),
                item("leetcode", 0.9, 2),
                item("cv", 0.45),
                item("cv", 0.3),
                item("cv", 0.3, skill="Docker"),
            ],
            NOW,
        )
    }
    python = scores["Python"]
    assert (python.github, python.leetcode, python.cv, python.total) == (22, 14, 11, 47)
    assert scores["Docker"].total == 5


@pytest.mark.parametrize(
    ("days", "share"),
    [(-1, 1), (0, 1), (30, 1), (31, 0.9), (180, 0.9), (181, 0.75), (365, 0.75), (366, 0.5)],
)
def test_older_work_counts_for_less(days, share):
    assert recency(NOW - timedelta(days=days), NOW) == share


def test_no_source_gives_more_than_its_limit():
    (row,) = score_skills([item(s, 1, 0) for s in ("github", "quiz", "leetcode", "cv")] * 5, NOW)
    assert (row.github, row.quiz, row.leetcode, row.cv, row.total) == (30, 40, 15, 15, 100)


def test_a_cv_alone_never_proves_a_skill():
    (row,) = score_skills([item("cv", 1)] * 10, NOW)
    assert row.total < RULES["proven_from"]


def test_overall_counts_missing_skills_as_zero():
    assert (
        overall_score(
            "Backend developer", {"Python": 78, "REST APIs": 64, "PostgreSQL": 61, "Docker": 6}
        )
        == 52
    )
    assert overall_score("Data engineer", {"Python": 50}) == 25
    assert overall_score(None, {"Python": 50}) is None


def test_steps_and_goals_are_usable():
    assert [step([[1, 0.2], [5, 0.4]], n) for n in (0, 1, 4, 5, 99)] == [0, 0.2, 0.2, 0.4, 0.4]
    from app.skills import NAMES

    assert all(skill in NAMES for skills in GOALS.values() for skill in skills)
