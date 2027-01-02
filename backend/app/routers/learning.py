"""Roadmaps: what to learn for a skill, starting from what the student has proven already."""

import uuid
from collections import Counter
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from sqlalchemy import delete, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import ai, roadmap_helper, roadmap_writer
from app.auth import Student
from app.db import DbSession, get_engine
from app.job_sources import LINKS
from app.models import Evaluation, FinishedStep, Profile, Roadmap, SkillScoreRow, SourceRun
from app.open_lists import trend_rows
from app.roadmap_extras import Extras, notes_for, read_extras
from app.roadmap_plan import About, make_roadmap
from app.roadmaps import topics_of
from app.routers.jobs import latest_scores, matched_jobs
from app.schemas import (
    AskedRoadmap,
    AskRoadmapIn,
    NoteOut,
    PaceIn,
    Quarter,
    RoadmapIn,
    RoadmapOut,
    RoadmapsOut,
    SkillIn,
    StepIn,
    TopicIn,
    TrendOut,
    TrendsOut,
    WantedSkill,
)
from app.scoring import PROVEN_FROM, RULES
from app.trends import SOURCE

router = APIRouter(prefix="/me/roadmaps", tags=["learning"])
trends_router = APIRouter(tags=["learning"])

WANTED = 6
# Two years and the quarter they start from.
QUARTERS = 9
# How often one student can use AI in a day.
ADVICE_A_DAY = 10
NOTES_A_DAY = 15
# Longer than AI needs. After this, a stopped server is the likely reason.
ADVICE_STOPPED = timedelta(minutes=5)
STOPPED = "This stopped before it was finished. Try again."


# Which parts of each library the student's own code uses. The database picks them out, because
# the saved facts of all projects together are large.
_USED = text("""
    select distinct use.key as skill, part
    from app.read_repositories repository,
        jsonb_array_elements(repository.facts -> 'files') file,
        jsonb_each(file -> 'uses') use,
        jsonb_array_elements_text(use.value) part
    where repository.profile_id = :id and repository.own_commits > 0
""")


def _about(db: Session, student: Profile, jobs: Counter[str]) -> About:
    used: dict[str, set[str]] = {}
    for skill, part in db.execute(_USED, {"id": student.id}):
        used.setdefault(skill, set()).add(part)
    newest = (
        select(Evaluation.id)
        .where(Evaluation.profile_id == student.id, Evaluation.status == "scored")
        .order_by(Evaluation.created_at.desc())
        .limit(1)
        .scalar_subquery()
    )
    rows = db.scalars(select(SkillScoreRow).where(SkillScoreRow.evaluation_id == newest))
    finished = select(FinishedStep.step).where(FinishedStep.profile_id == student.id)
    return About(
        scores={
            row.skill: {"total": row.total, "quiz": row.quiz, "github": row.github, "cv": row.cv}
            for row in rows
        },
        used=used,
        jobs=jobs,
        done=set(db.scalars(finished)),
    )


def _wanted(
    db: Session, student: Profile, scores: dict[str, int]
) -> tuple[list[WantedSkill], Counter[str], list[str]]:
    """The skills the student's best jobs ask for most often, then those of the goal. Also how
    many jobs ask for each skill, and the titles of the jobs."""
    count: Counter[str] = Counter()
    missing: Counter[str] = Counter()
    best: dict[str, str] = {}
    titles = []
    for job, fit in matched_jobs(db, student, scores) if scores else []:
        titles.append(job.title)
        for skill in fit.skills:
            count[skill.skill] += 1
            if not skill.proven:
                missing[skill.skill] += 1
                best.setdefault(skill.skill, f"{job.title} at {job.company_name}")
    if missing:
        names = [name for name, _ in missing.most_common(WANTED)]
        return [WantedSkill(skill=name, job=best[name]) for name in names], count, titles
    goal = RULES["goals"].get(student.goal, [])
    wanted = [WantedSkill(skill=name, job="") for name in goal if scores.get(name, 0) < PROVEN_FROM]
    return wanted, count, titles


def _rows(db: Session, student: Profile, extras: Extras) -> list[Roadmap]:
    rows = db.scalars(
        select(Roadmap).where(Roadmap.profile_id == student.id).order_by(Roadmap.created_at)
    )
    roads = extras.roads()
    return [row for row in rows if row.skill in roads]


def _add_notes(db: Session, about: About, rows: list[Roadmap], extras: Extras) -> None:
    roads = extras.roads()
    steps = topics_of({row.skill: roads[row.skill] for row in rows})
    about.notes = notes_for(db, list(steps))


def _asked(student: Profile, extras: Extras) -> list[AskedRoadmap]:
    """What this student asked AI to make in the last hour, and what came of it."""
    asked = []
    now = datetime.now(UTC)
    for row in extras.made:
        age = now - datetime.fromisoformat(row["created_at"])
        if row["asked_by"] != str(student.id) or age > timedelta(hours=1):
            continue
        if row["status"] == "writing":
            stopped = age > roadmap_writer.STALE_AFTER
            problem = STOPPED if stopped else None
        else:
            problem = row["problem"]
        asked.append(AskedRoadmap(asked=row["asked"], skill=row["skill"], problem=problem))
    return asked


def _without_stopped_advice(roadmap: RoadmapOut) -> RoadmapOut:
    advice = roadmap.advice
    if advice and advice.making and advice.made_at < datetime.now(UTC) - ADVICE_STOPPED:
        advice.making, advice.problem = False, STOPPED
    return roadmap


@router.get("")
def read_roadmaps(student: Student, db: DbSession) -> RoadmapsOut:
    wanted, jobs, _ = _wanted(db, student, latest_scores(db, student))
    about = _about(db, student, jobs)
    extras = read_extras(db)
    rows = _rows(db, student, extras)
    _add_notes(db, about, rows, extras)
    names = {item.skill for item in wanted}
    return RoadmapsOut(
        wanted=wanted,
        others=[name for name in extras.roads() if name not in names],
        roadmaps=[_without_stopped_advice(make_roadmap(row, about, extras)) for row in rows],
        asked=_asked(student, extras),
        ai=ai.service_name() if ai.is_ready() else "",
        links_checked_at=db.scalar(select(SourceRun.finished_at).where(SourceRun.source == LINKS)),
    )


def _start_advice(db: Session, student: uuid.UUID, skill: str, work: BackgroundTasks) -> None:
    """Shows that AI is writing, and lets it write after the answer is sent."""
    ai.count_use(db, student, "roadmap.advice", a_day=ADVICE_A_DAY)
    waiting = {"making": True, "made_at": datetime.now(UTC).isoformat()}
    mine = (Roadmap.profile_id == student) & (Roadmap.skill == skill)
    db.execute(update(Roadmap).where(mine).values(advice=waiting))
    db.commit()
    work.add_task(_write_advice, student, skill)


def _write_advice(student_id: uuid.UUID, skill: str) -> None:
    with Session(get_engine()) as db:
        student = db.get(Profile, student_id)
        row = db.get(Roadmap, (student_id, skill))
        if student is None or row is None:
            return
        scores = latest_scores(db, student)
        _, jobs, titles = _wanted(db, student, scores)
        roadmap = make_roadmap(row, _about(db, student, jobs), read_extras(db))
        goal = student.goal or ""
    roadmap_helper.advise(student_id, roadmap, goal, scores, titles)


@router.post("", status_code=status.HTTP_204_NO_CONTENT)
def open_roadmap(body: RoadmapIn, student: Student, db: DbSession, work: BackgroundTasks) -> None:
    if body.skill not in read_extras(db).roads():
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "We have no roadmap for this skill yet. Choose one from the list.",
        )
    row = insert(Roadmap).values(profile_id=student.id, **body.model_dump())
    db.execute(
        row.on_conflict_do_update(
            index_elements=[Roadmap.profile_id, Roadmap.skill],
            set_={"level": row.excluded.level},
        )
    )
    db.commit()
    if ai.is_ready():
        try:
            _start_advice(db, student.id, body.skill, work)
        except ai.AiUnavailable:
            # The roadmap works without advice, so this is no reason to refuse it.
            pass


@router.post("/ask", status_code=status.HTTP_202_ACCEPTED)
def ask_for_roadmap(
    body: AskRoadmapIn, student: Student, db: DbSession, work: BackgroundTasks
) -> SkillIn:
    """AI makes a roadmap for a skill that has none. Returns the name when we have it already."""
    extras = read_extras(db)
    known = roadmap_writer.known_name(body.skill, list(extras.roads()))
    if known:
        open_roadmap(RoadmapIn(**body.model_dump() | {"skill": known}), student, db, work)
        return SkillIn(skill=known)
    if any(
        not (row.problem or row.skill) and row.asked == body.skill.lower()
        for row in _asked(student, extras)
    ):
        return SkillIn(skill=body.skill)
    try:
        number = roadmap_writer.start(
            db, student.id, body.skill, for_myself=body.for_myself, level=body.level
        )
    except ai.AiUnavailable as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    work.add_task(roadmap_writer.make, number, _write_advice)
    return SkillIn(skill=body.skill)


def _my_roadmap(db: Session, student: Profile, skill: str) -> Roadmap:
    row = db.get(Roadmap, (student.id, skill))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This roadmap was not found.")
    return row


@router.post("/advice", status_code=status.HTTP_202_ACCEPTED)
def ask_for_advice(body: SkillIn, student: Student, db: DbSession, work: BackgroundTasks) -> None:
    _my_roadmap(db, student, body.skill)
    if not ai.is_ready():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "AI is not set up yet.")
    try:
        _start_advice(db, student.id, body.skill, work)
    except ai.AiUnavailable as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error


@router.post("/explain")
def explain_topic(body: TopicIn, student: Student, db: DbSession) -> NoteOut:
    """The explanation of one topic. AI writes it when nobody asked for it before."""
    saved = notes_for(db, [body.step]).get(body.step)
    if saved:
        return NoteOut(**saved)
    roads = read_extras(db).roads()
    topic = topics_of(roads).get(body.step)
    if topic is None or topic.is_project:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This topic was not found.")
    skill = next(name for name, road in roads.items() if topic.id in topics_of({name: road}))
    try:
        ai.count_use(db, student.id, "topic.explained", a_day=NOTES_A_DAY)
        roadmap_helper.explain(db, skill, [topic])
    except ai.AiUnavailable as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    saved = notes_for(db, [body.step]).get(body.step)
    if not saved:
        message = "AI did not write a good explanation. Try again."
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, message)
    return NoteOut(**saved)


@router.put("/pace", status_code=status.HTTP_204_NO_CONTENT)
def set_pace(body: PaceIn, student: Student, db: DbSession) -> None:
    """Changes only the estimate. The roadmap stays the same."""
    _my_roadmap(db, student, body.skill).hours_a_day = body.hours_a_day
    db.commit()


# The name of a skill can have a slash in it, such as CI/CD.
@router.delete("/{skill:path}", status_code=status.HTTP_204_NO_CONTENT)
def remove_roadmap(skill: str, student: Student, db: DbSession) -> None:
    """The finished steps stay, because other roadmaps use them too."""
    db.execute(delete(Roadmap).where(Roadmap.profile_id == student.id, Roadmap.skill == skill))
    db.commit()


@router.put("/steps", status_code=status.HTTP_204_NO_CONTENT)
def mark_step(body: StepIn, student: Student, db: DbSession) -> None:
    if body.step not in topics_of(read_extras(db).roads()):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This step was not found.")
    if body.done:
        db.execute(
            insert(FinishedStep)
            .values(profile_id=student.id, step=body.step)
            .on_conflict_do_nothing()
        )
    else:
        db.execute(
            delete(FinishedStep).where(
                FinishedStep.profile_id == student.id, FinishedStep.step == body.step
            )
        )
    db.commit()


@trends_router.get("/me/trends")
def read_trends(student: Student, db: DbSession) -> TrendsOut:
    # figures["Python"][(2026, 2)] is the number of developers in that quarter.
    figures: dict[str, dict[tuple[int, int], int]] = {}
    quarters = set()
    for row in trend_rows(db):
        quarter = (row.year, row.quarter)
        quarters.add(quarter)
        figures.setdefault(row.skill, {})[quarter] = row.developers
    shown = sorted(quarters)[-QUARTERS:]

    # How many of the student's matched jobs name each skill.
    scores = latest_scores(db, student)
    jobs = matched_jobs(db, student, scores) if scores else []
    named: Counter[str] = Counter()
    for _, fit in jobs:
        for skill in fit.skills:
            named[skill.skill] += 1

    trends = []
    for skill, by_quarter in sorted(figures.items()):
        developers = [by_quarter.get(quarter) for quarter in shown]
        # A line with a gap could not be compared, so it is left out.
        if None not in developers:
            trends.append(
                TrendOut(
                    skill=skill,
                    developers=developers,
                    score=scores.get(skill, 0),
                    jobs=named[skill],
                )
            )
    return TrendsOut(
        quarters=[Quarter(year=year, quarter=quarter) for year, quarter in shown],
        trends=trends,
        matched_jobs=len(jobs),
        checked_at=db.scalar(select(SourceRun.finished_at).where(SourceRun.source == SOURCE)),
    )
