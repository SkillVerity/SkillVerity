"""Makes a roadmap personal, and says why each part is there.

Everything here is a fixed rule, worked out again at every visit from what we know now: the scores,
the quiz, the libraries in the student's own projects and the jobs that match. No AI.

It only suggests. A student can start at any level, also at one they know already.
"""

from dataclasses import dataclass, field
from math import ceil

from app.roadmaps import LEVELS, ROADS, Level, Topic
from app.schemas import LinkOut, NeedOut, RoadLevelOut, RoadmapOut, TopicOut
from app.scoring import PROVEN_FROM

# From this score we think someone knows the basics.
BASICS_FROM = 25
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


def _topic_out(topic: Topic, skill: str, about: About, before_start: bool) -> TopicOut:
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
        links=[LinkOut(**vars(link)) for link in topic.links],
    )


def make_roadmap(
    skill: str, about: About, level: Level | None, for_myself: bool, hours_a_week: int
) -> RoadmapOut:
    """`level` is where the student chose to start, or None to follow the score."""
    road = ROADS[skill]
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
        for_myself=for_myself,
        hours_a_week=hours_a_week,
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
                    _topic_out(topic, skill, about, LEVELS.index(name) < LEVELS.index(start))
                    for topic in topics
                ],
            )
            for name, topics in road.levels.items()
        ],
    )
