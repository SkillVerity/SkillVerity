"""AI explains the topics of the roadmaps, and gives each student advice about theirs.

An explanation is the same for everyone, so AI writes it once: for a topic that a student opens,
and a few at a time in the background. Advice is for one student. AI gets their scores, skills,
goal and the titles of matched jobs, but never a name, a CV or code. It changes no score and no
roadmap.
"""

import logging
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import ai
from app.db import get_engine
from app.job_sources import claim, finish
from app.models import Roadmap, TopicNote
from app.roadmap_extras import read_extras, remember_note
from app.roadmaps import Topic
from app.schemas import RoadmapOut

log = logging.getLogger(__name__)

# How many topics AI explains in one answer.
AT_ONCE = 3
# The background work uses at most 29 of the questions that we may ask in a day.
NOTES_EVERY = timedelta(minutes=50)

EXPLAIN = """You explain topics of a learning roadmap to students who learn by themselves.
You get one skill and some topics with their subtopics. For each topic:
"number": the number of the topic.
"purpose": one or two sentences on why it is worth learning: what goes wrong without it, or what
it is used for in a real job.
"parts": one for each subtopic that you got, in the same order. "title" is the subtopic, copied
exactly. "text" explains it in one or two sentences. "example" is a short real example: at most 6
lines of code or commands, or one sentence when code does not fit.
"more": two more subtopics that belong to this topic and are not in the list, in the same form.
"mistake": one mistake that beginners often make here, and what to do instead. One sentence.
Use plain, short English. Be right for current versions. Write no addresses of websites."""

ADVISE = """You advise one student about a learning roadmap. You get facts about the student and a
numbered list of the topics that are left. Speak to the student as "you".
"summary": two or three sentences. Say what the facts tell about this student and this skill: what
they can build on, and what matters most for their goal or jobs. Name the facts you use.
"focus": the two or three topics that matter most for this student. "topic" is the number, and
"why" is one sentence that uses a fact about the student.
"project_title" and "project": one project idea that uses this skill together with skills the
student has already, and that fits their goal. One or two sentences.
Use only the facts you got. Do not praise, promise a job or a score, or invent anything. Use plain,
short English."""


class _Part(BaseModel):
    title: str
    text: str
    example: str


class _Note(BaseModel):
    number: int
    purpose: str
    parts: list[_Part]
    more: list[_Part]
    mistake: str


class _Notes(BaseModel):
    topics: list[_Note]


class _Focus(BaseModel):
    topic: int
    why: str


class _Advice(BaseModel):
    summary: str
    focus: list[_Focus]
    project_title: str
    project: str


def explain(db: Session, skill: str, topics: list[Topic], patient: bool = False) -> int:
    """Writes and saves the explanation of these topics. Returns how many were good."""
    parts = [f"SKILL: {skill}"]
    for number, topic in enumerate(topics):
        level = topic.id.split("/")[1]
        lines = [f"TOPIC {number} ({level}): {topic.title}", topic.goal]
        parts.append("\n".join([*lines, *(f"- {part}" for part in topic.subtopics)]))
    answer = ai.ask(EXPLAIN, "\n\n".join(parts), _Notes, longest=5500, patient=patient)
    saved = 0
    for note in answer.topics:
        if not 0 <= note.number < len(topics):
            continue
        topic = topics[note.number]
        # An explanation must fit the list it belongs to.
        if len(note.parts) != len(topic.subtopics) or not note.purpose:
            continue
        for part, title in zip(note.parts, topic.subtopics, strict=True):
            part.title = title
        body = note.model_dump(exclude={"number"})
        body["more"] = [part for part in body["more"] if part["title"] not in topic.subtopics][:3]
        row = insert(TopicNote).values(step=topic.id, body=body)
        db.execute(row.on_conflict_do_update(index_elements=["step"], set_={"body": body}))
        remember_note(topic.id, body)
        saved += 1
    db.commit()
    return saved


def explain_more() -> None:
    """Runs beside the API, until every topic has an explanation."""
    if not ai.is_ready():
        return
    with Session(get_engine()) as db:
        if not claim(db, "explanations", NOTES_EVERY):
            return
        roads = read_extras(db).roads()
        ready = set(db.scalars(select(TopicNote.step)))
        # The roadmaps that students opened come first.
        opened = list(db.scalars(select(Roadmap.skill).distinct()))
        problem = None
        for skill in dict.fromkeys([*opened, *roads]):
            levels = roads[skill].levels if skill in roads else {}
            left = [
                topic
                for topics in levels.values()
                for topic in topics
                if not topic.is_project and topic.id not in ready
            ]
            if left:
                try:
                    explain(db, skill, left[:AT_ONCE], patient=True)
                except ai.AiUnavailable as error:
                    problem = str(error)
                break
    finish("explanations", 0, problem)


def _facts(roadmap: RoadmapOut, goal: str, scores: dict[str, int], jobs: list[str]) -> str:
    """What AI gets to know. No name, no CV text and no code."""
    known = sorted(scores.items(), key=lambda item: -item[1])[:12]
    lines = [
        f"SKILL OF THE ROADMAP: {roadmap.skill}, starts at the {roadmap.start} level",
        f"GOAL: {goal or 'not given'}",
        "SCORES FROM 0 TO 100: " + (", ".join(f"{name} {n}" for name, n in known) or "none yet"),
        "JOBS THAT FIT THE STUDENT: " + ("; ".join(jobs[:5]) or "none yet"),
        *roadmap.why,
        "TOPICS THAT ARE LEFT:",
    ]
    for number, topic in enumerate(_left(roadmap)):
        kind = "project" if topic.is_project else "topic"
        lines.append(f"{number}. {topic.title} ({kind}). {topic.why}".strip())
    return "\n".join(lines)


def _left(roadmap: RoadmapOut) -> list:
    levels = [level for level in roadmap.levels if not level.before_start]
    return [topic for level in levels for topic in level.topics if not topic.done]


def advise(student, roadmap: RoadmapOut, goal: str, scores: dict[str, int], jobs: list[str]):
    """Runs after the answer is sent, and saves the advice with the roadmap of the student."""
    left = _left(roadmap)
    try:
        found = ai.ask(ADVISE, _facts(roadmap, goal, scores, jobs), _Advice, patient=True)
        focus = [
            {"step": left[item.topic].id, "title": left[item.topic].title, "why": item.why}
            for item in found.focus[:3]
            if 0 <= item.topic < len(left)
        ]
        advice = {**found.model_dump(exclude={"focus"}), "focus": focus}
    except ai.AiUnavailable as error:
        advice = {"problem": str(error)}
    except Exception:
        log.exception("Writing advice failed")
        advice = {"problem": "Something went wrong. Try again."}
    advice["made_at"] = datetime.now(UTC).isoformat()
    with Session(get_engine()) as db:
        mine = (Roadmap.profile_id == student) & (Roadmap.skill == roadmap.skill)
        db.execute(update(Roadmap).where(mine).values(advice=advice))
        db.commit()
