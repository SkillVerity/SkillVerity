"""AI makes a roadmap for a skill that our own files do not have. It runs in the background.

1. AI writes the levels, topics, subtopics and projects.
2. It is saved in the same form as our own files, so everything else works the same. The student
   can read it now, after about 10 seconds.
3. The web is searched for each topic, AI chooses from what was found, and we open each page.
   About a minute later the links are there too.

Students can use it at once, with a label that says AI made it. An admin can correct it, accept it
or remove it. It is made once, and after that everyone can use it.
"""

import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import ai
from app.db import get_engine
from app.link_finder import Want, find_links
from app.models import AiRoadmap, Roadmap
from app.roadmaps import LEVELS, ROADS, Level, Link, read_road
from app.skills import NAMES, file_name, skills_in_order

log = logging.getLogger(__name__)

# The AI service allows a limited number of questions a day, and one roadmap needs about 10.
A_DAY_FOR_ONE = 3
A_DAY_FOR_ALL = 8
# Longer than the slowest one. After this, a stopped server is the likely reason.
STALE_AFTER = timedelta(minutes=10)

WRITE = f"""You write a detailed roadmap to learn one skill, for students who want a first job in
software. The user message is the name of a skill.
"is_skill": false when it is not a real skill, tool, language or subject that people learn to work
in software, data, design of software, networks or security. Then leave the rest empty.
"name": the usual name of the skill, such as "Rust" or "AWS". At most 30 letters.
"needs": skills to learn first, at most two, only from this list: {", ".join(NAMES)}.
"basic", "medium" and "advanced": each has 3 or 4 topics in the best order to learn them, and one
project. Basic starts at zero. After medium, a student can do a first job. Advanced is about large,
fast and safe systems.
A topic has: "title" (2 to 5 words), "goal" (one short sentence that says what the student can do
after it), "subtopics" (4 to 6 short names of exact things to learn, in order, such as "Borrowing
with &"), and "hours" (2 to 10).
A project has: "title", "goal" (what to build, one sentence), "must" (3 to 5 things it must be able
to do) and "hours" (4 to 25). It uses the topics of its level, and is never a to-do list.
Use plain, short English. Be right for the current version. Do not repeat a topic."""


class _Need(BaseModel):
    skill: str
    level: Level


class _Topic(BaseModel):
    title: str
    goal: str
    subtopics: list[str]
    hours: int


class _Project(BaseModel):
    title: str
    goal: str
    must: list[str]
    hours: int


class _Level(BaseModel):
    topics: list[_Topic]
    project: _Project


class _Outline(BaseModel):
    is_skill: bool
    name: str
    needs: list[_Need]
    basic: _Level
    medium: _Level
    advanced: _Level


class CannotMake(Exception):
    """The message is safe to show."""


def _clean(text: str, longest: int) -> str:
    """One line, without the sign that separates the parts of a line."""
    return " ".join(text.replace("|", "-").split())[:longest].strip()


def _sentence(text: str) -> str:
    """A capital letter at the start and no dot at the end, like our own files."""
    text = _clean(text, 200).rstrip(".")
    return text[:1].upper() + text[1:]


def _link_line(link: Link) -> str:
    if link.kind == "watch":
        return f"watch {link.title} | {link.source} | {link.url.rpartition('=')[2]}"
    return f"{link.kind} {link.title} | {link.url}"


def write_text(outline: _Outline, links: list[list[Link]]) -> str:
    """The roadmap in the form that read_road() reads. `links` has a list for each topic."""
    lines = [f"needs {need.skill} {need.level}" for need in outline.needs if need.skill in ROADS]
    left = iter(links)
    for name in LEVELS:
        level: _Level = getattr(outline, name)
        lines.append(f"## {name}")
        for topic in level.topics:
            lines.append(f"# {_clean(topic.title, 50)} | {min(max(topic.hours, 1), 20)}")
            # A word such as "read" at the start of a line has a meaning in our files.
            lines.append(f"goal {_sentence(topic.goal)}")
            lines += [f"- {_clean(part, 80)}" for part in topic.subtopics[:6]]
            lines += [_link_line(link) for link in next(left, [])]
        project = level.project
        lines.append(f"! {_clean(project.title, 50)} | {min(max(project.hours, 1), 40)}")
        lines.append(f"goal {_sentence(project.goal)}")
        lines += [f"- {_clean(part, 100)}" for part in project.must[:5]]
    return "\n".join(lines)


def why_not_right(skill: str, text: str) -> str | None:
    """What is missing in a roadmap, as a sentence. Also used when an admin changes one."""
    try:
        road = read_road(skill, text)
    except (ValueError, KeyError, AttributeError, TypeError):
        return "A line is not in the right form. Look at the lines around your change."
    if tuple(road.levels) != LEVELS:
        return "It needs the levels basic, medium and advanced, in this order."
    for name, topics in road.levels.items():
        *lessons, project = topics or [None]
        if project is None or not project.is_project or any(item.is_project for item in lessons):
            return f"The {name} level needs one project, at its end."
        if len(lessons) < 2:
            return f"The {name} level needs at least two topics."
        for topic in topics:
            if not topic.goal or len(topic.subtopics) < 2:
                return f"“{topic.title}” needs one line with its goal, and two or more subtopics."
            if len(topic.id) > 120:
                return f"“{topic.title}” is too long."
            if not all(link.url.startswith("https://") for link in topic.links):
                return f"“{topic.title}” has a link that does not start with https://."
    if any(needed not in ROADS or level not in LEVELS for needed, level in road.needs):
        return "A skill after “needs” is not one of ours, or its level is missing."
    ids = [topic.id for topics in road.levels.values() for topic in topics]
    return "Two topics in one level have the same name." if len(ids) != len(set(ids)) else None


def known_name(asked: str, more: list[str]) -> str | None:
    """Our name for what a student typed, such as "Go" for "golang"."""
    for name in (*NAMES, *more):
        if name.lower() == asked.lower():
            return name
    skills = skills_in_order(asked)
    # Only when it is the whole text: "React Native" is not "React".
    if len(skills) == 1 and asked.lower() in _other_names(skills[0]):
        return skills[0]
    return None


def _other_names(skill: str) -> set[str]:
    return {skill.lower(), *NAMES[skill]}


def start(db: Session, person, asked: str, **choices) -> int:
    """Saves that a roadmap is wanted. make() does the work after that."""
    today = datetime.now(UTC) - ai.DAY
    made = db.scalar(select(func.count()).where(AiRoadmap.created_at > today))
    if made >= A_DAY_FOR_ALL:
        raise ai.AiUnavailable("AI made enough new roadmaps for today. Try again tomorrow.")
    ai.count_use(db, person, "roadmap.asked", a_day=A_DAY_FOR_ONE)
    row = AiRoadmap(asked=asked.lower(), asked_by=person, **choices)
    db.add(row)
    db.commit()
    return row.id


def make(number: int, opened: Callable[[uuid.UUID, str], None]) -> None:
    """Runs after the answer is sent. The database is closed while AI works: it can take minutes.

    `opened` gets the student and the skill, as soon as the student can read the roadmap.
    """
    with Session(get_engine()) as db:
        row = db.get(AiRoadmap, number)
        asked, student = row.asked, row.asked_by
        others = list(db.scalars(select(AiRoadmap.skill).where(AiRoadmap.skill.is_not(None))))
    try:
        skill, outline = _write(asked, others)
        if outline is None:
            _open_known(number, skill)
            opened(student, skill)
            return
        # The student can start to read now. The links come a little later.
        is_new = _save_text(number, skill, write_text(outline, []))
        opened(student, skill)
        if is_new:
            _save_text(number, skill, write_text(outline, _links(skill, outline)), last=True)
    except (CannotMake, ai.AiUnavailable) as error:
        _fail(number, str(error))
    except Exception:
        log.exception("Making a roadmap failed")
        _fail(number, "Something went wrong while we made this roadmap. Try again.")


def _write(asked: str, others: list[str]) -> tuple[str, _Outline | None]:
    """Returns the name of the skill and its roadmap. None: we have that roadmap already."""
    outline = ai.ask(WRITE, asked, _Outline, longest=6000, patient=True)
    skill = _clean(outline.name, 30)
    if not outline.is_skill or not skill:
        raise CannotMake(f"“{asked}” is not a skill for work in software, so we made no roadmap.")
    files = {file_name(name): name for name in (*NAMES, *others)}
    known = known_name(skill, others) or files.get(file_name(skill))
    if known:
        return known, None
    if problem := why_not_right(skill, write_text(outline, [])):
        log.warning("AI wrote a roadmap that is not complete: %s", problem)
        raise CannotMake("AI did not write a complete roadmap. Try again.")
    return skill, outline


def _links(skill: str, outline: _Outline) -> list[list[Link]]:
    topics = [topic for name in LEVELS for topic in getattr(outline, name).topics]
    try:
        return find_links([Want(skill, topic.title, topic.subtopics) for topic in topics])
    except ai.AiUnavailable:
        # A roadmap without links is still useful: each topic has a search on YouTube.
        return []


def _open_for_asker(db: Session, row: AiRoadmap, skill: str) -> None:
    if row.asked_by:
        choices = {"for_myself": row.for_myself, "level": row.level}
        new = insert(Roadmap).values(profile_id=row.asked_by, skill=skill, **choices)
        db.execute(new.on_conflict_do_nothing())


def _save_text(number: int, skill: str, text: str, last: bool = False) -> bool:
    """False when it is not needed any more."""
    with Session(get_engine()) as db:
        row = db.get(AiRoadmap, number)
        if row is None:  # An admin removed it.
            return False
        taken = select(AiRoadmap.id).where(AiRoadmap.skill == skill, AiRoadmap.id != number)
        if db.scalar(taken):
            _open_for_asker(db, row, skill)
            db.delete(row)
            db.commit()
            return False
        if row.status == "writing":
            _open_for_asker(db, row, skill)
        row.skill, row.status = skill, "ready" if last else "linking"
        # An admin who changed the text in the meantime wins.
        if not row.accepted:
            row.content = text
        db.commit()
        return True


def _open_known(number: int, skill: str) -> None:
    with Session(get_engine()) as db:
        row = db.get(AiRoadmap, number)
        if row:
            _open_for_asker(db, row, skill)
            db.delete(row)
            db.commit()


def _fail(number: int, problem: str) -> None:
    with Session(get_engine()) as db:
        row = db.get(AiRoadmap, number)
        # When the text is there already, only the links are missing.
        if row:
            row.status = "ready" if row.content else "failed"
            row.problem = None if row.content else problem
            db.commit()
