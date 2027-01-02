"""Makes a roadmap personal, and says why each part is there.

Everything here is a fixed rule, worked out again at every visit from what we know now: the scores,
the quiz, the libraries in the student's own projects and the jobs that match. AI only adds texts
and links to it (roadmap_helper.py and link_finder.py), and those are marked as made by AI.

It only suggests. A student can start at any level, also at one they know already.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from math import ceil

from app.models import Roadmap
from app.roadmap_extras import Extras
from app.roadmaps import LEVELS, Level, Link, Topic
from app.schemas import LinkOut, NeedOut, RoadLevelOut, RoadmapOut, TopicOut
from app.scoring import PROVEN_FROM
from app.skills import NAMES

# From this score we think someone knows the basics.
BASICS_FROM = 25
# AI needs a few minutes to find the links of a new roadmap.
STALE_AFTER = timedelta(minutes=10)
ENOUGH: dict[Level, int] = {"basic": BASICS_FROM, "medium": PROVEN_FROM, "advanced": 75}


@dataclass
class About:
    """What we know about one student."""

    # {"Python": {"total": 38, "quiz": 0, "github": 24, "cv": 14}}
    scores: dict[str, dict[str, int]] = field(default_factory=dict)
    # The parts of each library in their own code: {"React": {"state", "forms"}}.
    used: dict[str, set[str]] = field(default_factory=dict)
    # How many of their matched jobs ask for each skill.
    jobs: dict[str, int] = field(default_factory=dict)
    done: set[str] = field(default_factory=set)
    # What AI explained about each topic.
    notes: dict[str, dict] = field(default_factory=dict)

    def score(self, skill: str) -> int:
        return self.scores.get(skill, {}).get("total", 0)


def _listed(items: list[str]) -> str:
    """Such as "state, forms and lists"."""
    return " and ".join(filter(None, [", ".join(items[:-1]), items[-1]])) if items else ""


def suggested_level(score: int) -> Level:
    if score >= PROVEN_FROM:
        return "advanced"
    return "medium" if score >= BASICS_FROM else "basic"


def _why_this_start(skill: str, about: About, start: Level, chosen: bool) -> str:
    score = about.score(skill)
    suggested = suggested_level(score)
    if chosen and start != suggested:
        again = " again" if LEVELS.index(start) < LEVELS.index(suggested) else ""
        return (
            f"You chose to start at the {start} level{again}. From your score of {score} we would"
            f" suggest the {suggested} level."
        )
    if skill not in NAMES:
        return (
            f"We cannot measure {skill} yet, so you start with the basics. Choose another level if"
            " you know it already."
        )
    if not score:
        return f"We found no {skill} in your work yet, so you start with the basics."
    names = {"quiz": "quiz", "github": "GitHub", "cv": "CV"}
    points = about.scores[skill]
    parts = [f"{name} {points[key]}" for key, name in names.items() if points.get(key)]
    reason = {
        "basic": "That is not enough to skip the basics, so you start at the basic level",
        "medium": "That shows you know the basics, so you start at the medium level",
        "advanced": "You have proven this skill, so you start at the advanced level",
    }[start]
    return f"Your {skill} score is {score} ({_listed(parts)}). {reason}."


def _link_out(link: Link, by_ai: bool, extras: Extras) -> LinkOut:
    return LinkOut(**vars(link), **extras.figures(link.url), by_ai=by_ai)


def _topic_out(
    topic: Topic, skill: str, about: About, before_start: bool, extras: Extras
) -> TopicOut:
    hours, why = topic.hours, ""
    used = [part for part in topic.seen if part in about.used.get(skill, set())]
    new = [part for part in topic.seen if part not in used]
    if topic.skill and about.score(topic.skill) >= PROVEN_FROM:
        hours = ceil(hours / 2)
        why = f"You have proven {topic.skill} ({about.score(topic.skill)}), so this is a review."
    elif used and new:
        why = f"Your projects already use {_listed(used)}. New for you: {_listed(new)}."
    elif used:
        hours = ceil(hours / 2)
        why = f"Your projects already use {_listed(used)}, so this can be a short review."
    elif before_start:
        why = "Your score says you know this. Open it when you want to learn it again."
    return TopicOut(
        id=topic.id,
        title=topic.title,
        is_project=topic.is_project,
        goal=topic.goal,
        why=why,
        hours=hours,
        done=topic.id in about.done,
        subtopics=topic.subtopics,
        links=[
            _link_out(link, by_ai, extras)
            for link, by_ai in extras.links_of(topic, made_by_ai=extras.row_of(skill) is not None)
        ],
        note=about.notes.get(topic.id),
    )


def _links_coming(made: dict | None) -> bool:
    if made is None or made["status"] != "linking":
        return False
    # After this, the server stopped and nobody is looking any more.
    return datetime.fromisoformat(made["created_at"]) > datetime.now(UTC) - STALE_AFTER


def make_roadmap(row: Roadmap, about: About, extras: Extras) -> RoadmapOut:
    """`row.level` is where the student chose to start, or None to follow the score."""
    skill, level = row.skill, row.level
    road = extras.roads()[skill]
    made = extras.row_of(skill)
    start = level or suggested_level(about.score(skill))
    why = [_why_this_start(skill, about, start, chosen=level is not None)]
    if jobs := about.jobs.get(skill, 0):
        one = jobs == 1
        why.append(
            f"{jobs} of your matched jobs {'asks' if one else 'ask'} for {skill}. Most first jobs"
            " need the basic and medium levels."
        )
    return RoadmapOut(
        skill=skill,
        score=about.score(skill),
        for_myself=row.for_myself,
        hours_a_day=row.hours_a_day,
        by_ai=made is not None,
        checked=made is None or made["accepted"],
        links_coming=_links_coming(made),
        measured=skill in NAMES,
        advice=row.advice,
        paid=[_link_out(link, True, extras) for link in extras.paid(skill)],
        start=start,
        suggested=suggested_level(about.score(skill)),
        why=why,
        needs=[
            NeedOut(
                skill=needed,
                level=how_far,
                score=about.score(needed),
                ready=about.score(needed) >= ENOUGH[how_far],
            )
            for needed, how_far in road.needs
        ],
        levels=[
            RoadLevelOut(
                name=name,
                before_start=LEVELS.index(name) < LEVELS.index(start),
                topics=[
                    _topic_out(
                        topic, skill, about, LEVELS.index(name) < LEVELS.index(start), extras
                    )
                    for topic in topics
                ],
            )
            for name, topics in road.levels.items()
        ],
    )
