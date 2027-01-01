"""Roadmaps: what to learn for a skill, starting from what the student has proven already."""

from collections import Counter

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.auth import Student
from app.db import DbSession
from app.job_sources import LINKS
from app.models import Evaluation, FinishedStep, Profile, Roadmap, SkillScoreRow, SourceRun
from app.open_lists import trend_rows
from app.roadmap_plan import About, make_roadmap
from app.roadmaps import ROADS, TOPICS
from app.routers.jobs import latest_scores, matched_jobs
from app.schemas import (
    Quarter,
    RoadmapIn,
    RoadmapsOut,
    StepIn,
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
) -> tuple[list[WantedSkill], Counter[str]]:
    """The skills the student's best jobs ask for most often, then those of the goal. Also how
    many jobs ask for each skill."""
    count: Counter[str] = Counter()
    missing: Counter[str] = Counter()
    best: dict[str, str] = {}
    for job, fit in matched_jobs(db, student, scores) if scores else []:
        for skill in fit.skills:
            count[skill.skill] += 1
            if not skill.proven:
                missing[skill.skill] += 1
                best.setdefault(skill.skill, f"{job.title} at {job.company_name}")
    if missing:
        names = [name for name, _ in missing.most_common(WANTED)]
        return [WantedSkill(skill=name, job=best[name]) for name in names], count
    goal = RULES["goals"].get(student.goal, [])
    wanted = [WantedSkill(skill=name, job="") for name in goal if scores.get(name, 0) < PROVEN_FROM]
    return wanted, count


@router.get("")
def read_roadmaps(student: Student, db: DbSession) -> RoadmapsOut:
    wanted, jobs = _wanted(db, student, latest_scores(db, student))
    about = _about(db, student, jobs)
    rows = db.scalars(
        select(Roadmap).where(Roadmap.profile_id == student.id).order_by(Roadmap.created_at)
    )
    names = {item.skill for item in wanted}
    return RoadmapsOut(
        wanted=wanted,
        others=[name for name in ROADS if name not in names],
        roadmaps=[
            make_roadmap(row.skill, about, row.level, row.for_myself, row.hours_a_week)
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
            "We have no roadmap for this skill yet. Choose one from the list.",
        )
    row = insert(Roadmap).values(profile_id=student.id, **body.model_dump())
    db.execute(
        row.on_conflict_do_update(
            index_elements=[Roadmap.profile_id, Roadmap.skill],
            set_={"hours_a_week": row.excluded.hours_a_week, "level": row.excluded.level},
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
    if body.step not in TOPICS:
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
