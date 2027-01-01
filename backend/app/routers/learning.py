"""Roadmaps: what to learn for a skill, starting from what the student has proven already."""

import math
from collections import Counter
from collections.abc import Iterable

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth import Student
from app.db import DbSession
from app.job_sources import LINKS
from app.learning_links import COURSES, EXTRA, Link
from app.models import FinishedStep, Profile, Roadmap, SourceRun
from app.open_lists import trend_rows
from app.roadmaps import README_GUIDE, ROADS, TOPICS, Topic
from app.routers.jobs import latest_scores, matched_jobs
from app.schemas import (
    LinkOut,
    Quarter,
    RoadmapIn,
    RoadmapOut,
    RoadmapsOut,
    StepIn,
    StepOut,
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


def _links(links: Iterable[Link]) -> list[LinkOut]:
    return [LinkOut(**vars(link)) for link in links]


def _topic_step(topic: Topic, stage: str, done: set[str], has: int = 0, skill: str = "") -> StepOut:
    hours, why = topic.hours, topic.why if stage == "first" else ""
    if stage == "first" and has:
        hours = math.ceil(hours / 2)
        why = f"You have {has} of the {PROVEN_FROM} points for {skill}, so this is a short review."
    return StepOut(
        id=topic.id,
        stage=stage,
        title=topic.title,
        goal=topic.goal,
        why=why,
        hours=hours,
        done=topic.id in done,
        links=_links(topic.links),
        more=_links(EXTRA[topic.id]),
    )


def _steps(skill: str, scores: dict[str, int], done: set[str]) -> list[StepOut]:
    road = ROADS[skill]
    first = [
        _topic_step(TOPICS[topic], "first", done, scores.get(needed, 0), needed)
        for needed, topic in road.first
        if scores.get(needed, 0) < PROVEN_FROM
    ]
    own = [_topic_step(TOPICS[topic], "own", done) for topic in road.own]
    project, practice = f"{skill}/project", f"{skill}/practice"
    prove = [
        StepOut(
            id=project,
            stage="prove",
            title="Put a project on GitHub",
            goal=f"Publish something you built with {skill}, with clear steps to run it",
            why="",
            hours=2,
            done=project in done,
            links=_links([README_GUIDE]),
        ),
        StepOut(
            id=practice,
            stage="prove",
            title="Practise interview questions",
            goal="Explain what you built in your own words",
            why="",
            hours=1,
            done=practice in done,
            links=[],
        ),
    ]
    return [*first, *own, *prove]


def _wanted(db: Session, student: Profile, scores: dict[str, int]) -> list[WantedSkill]:
    """The skills the student's best jobs ask for most often, then those of the goal."""
    count: Counter[str] = Counter()
    best: dict[str, str] = {}
    for job, fit in matched_jobs(db, student, scores) if scores else []:
        for skill in fit.skills:
            if not skill.proven and skill.skill in ROADS:
                count[skill.skill] += 1
                best.setdefault(skill.skill, f"{job.title} at {job.company_name}")
    if count:
        return [WantedSkill(skill=name, job=best[name]) for name, _ in count.most_common(WANTED)]
    goal = RULES["goals"].get(student.goal, [])
    return [WantedSkill(skill=name, job="") for name in goal if scores.get(name, 0) < PROVEN_FROM]


@router.get("")
def read_roadmaps(student: Student, db: DbSession) -> RoadmapsOut:
    scores = latest_scores(db, student)
    done = set(db.scalars(select(FinishedStep.step).where(FinishedStep.profile_id == student.id)))
    rows = db.scalars(
        select(Roadmap).where(Roadmap.profile_id == student.id).order_by(Roadmap.created_at)
    )
    wanted = _wanted(db, student, scores)
    names = {item.skill for item in wanted}
    return RoadmapsOut(
        wanted=wanted,
        others=[name for name in ROADS if name not in names and scores.get(name, 0) < PROVEN_FROM],
        roadmaps=[
            RoadmapOut(
                skill=row.skill,
                score=scores.get(row.skill, 0),
                for_myself=row.for_myself,
                hours_a_week=row.hours_a_week,
                known=[
                    name
                    for name in dict.fromkeys(needed for needed, _ in ROADS[row.skill].first)
                    if scores.get(name, 0) >= PROVEN_FROM
                ],
                steps=_steps(row.skill, scores, done),
                courses=_links(COURSES[row.skill]),
            )
            for row in rows
            if row.skill in ROADS
        ],
        links_checked_at=db.scalar(select(SourceRun.finished_at).where(SourceRun.source == LINKS)),
    )


@router.post("", status_code=status.HTTP_204_NO_CONTENT)
def open_roadmap(body: RoadmapIn, student: Student, db: DbSession) -> None:
    if body.skill not in ROADS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "We have no checked learning links for this skill yet. Choose one from the list.",
        )
    score = latest_scores(db, student).get(body.skill, 0)
    if score >= PROVEN_FROM:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"You have already proven {body.skill}, with a score of {score}."
            " Choose a skill you still need.",
        )
    row = insert(Roadmap).values(profile_id=student.id, **body.model_dump())
    db.execute(
        row.on_conflict_do_update(
            index_elements=[Roadmap.profile_id, Roadmap.skill],
            set_={"hours_a_week": row.excluded.hours_a_week},
        )
    )
    db.commit()


@router.delete("/{skill}", status_code=status.HTTP_204_NO_CONTENT)
def remove_roadmap(skill: str, student: Student, db: DbSession) -> None:
    """The finished steps stay, because other roadmaps use them too."""
    db.execute(delete(Roadmap).where(Roadmap.profile_id == student.id, Roadmap.skill == skill))
    db.commit()


@router.put("/steps", status_code=status.HTTP_204_NO_CONTENT)
def mark_step(body: StepIn, student: Student, db: DbSession) -> None:
    skill, _, part = body.step.partition("/")
    if body.step not in TOPICS and not (skill in ROADS and part in ("project", "practice")):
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
