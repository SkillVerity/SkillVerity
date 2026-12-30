"""Updates for the student, and the one page with scores that a student can share."""

import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.auth import Student
from app.db import DbSession
from app.evaluation import counted, points_from_private
from app.hiring import latest_evaluations, study
from app.models import Evaluation, Profile, SharedPage, log_action
from app.schemas import ShareIn, ShareOut, SheetOut, SheetSkill, UpdateOut
from app.scoring import PROVEN_FROM, RULES, overall_score
from app.updates import read_updates

router = APIRouter(tags=["sharing"])

EVERYTHING = ShareIn(
    show_city=True, show_unproven=True, show_other_skills=True, show_links=True, days=30
)
GONE = "This page is not shared any more."


@router.get("/me/updates")
def read_my_updates(student: Student, db: DbSession) -> list[UpdateOut]:
    return read_updates(db, student)


@router.post("/me/updates/read", status_code=status.HTTP_204_NO_CONTENT)
def mark_updates_read(student: Student, db: DbSession) -> None:
    student.updates_read_at = func.now()
    db.commit()


def _is_shown(show: ShareIn | SharedPage, in_goal: bool, proven: bool) -> bool:
    """Whether the student chose to show a skill like this one."""
    if not in_goal and not show.show_other_skills:
        return False
    return proven or show.show_unproven


def _sheet_skill(
    check: Evaluation, skill: str, total: int, in_goal: bool, proven: bool
) -> SheetSkill:
    """One line of the page. Lines from the CV are counted, never quoted, and a private project
    shows only as points."""
    repositories = set()
    cv_lines = 0
    for item in counted(check):
        if item.skill != skill:
            continue
        if item.source == "github" and not item.private:
            repositories.add(item.title)
        elif item.source == "cv":
            cv_lines += 1
    github = {row.skill: row.github for row in check.scores}.get(skill, 0)
    return SheetSkill(
        skill=skill,
        total=total,
        proven=proven,
        in_goal=in_goal,
        repositories=len(repositories),
        private_points=points_from_private(check, skill, github, check.scored_at),
        cv_lines=cv_lines,
    )


def _sheet(db: Session, student: Profile, show: ShareIn | SharedPage) -> SheetOut | None:
    """The page with scores. It holds only what the student chose to show."""
    check = latest_evaluations(db, [student.id]).get(student.id)
    if check is None:
        return None
    totals = {row.skill: row.total for row in check.scores}
    needed = RULES["goals"].get(student.goal, [])
    # A skill the goal needs is listed too when nothing was found for it, with 0 points.
    for skill in needed:
        totals.setdefault(skill, 0)

    skills = []
    # The highest score first, and the same scores in alphabetical order.
    for skill, total in sorted(totals.items(), key=lambda pair: (-pair[1], pair[0])):
        # Without a goal, every skill belongs to the page.
        in_goal = skill in needed or not needed
        proven = total >= PROVEN_FROM
        if _is_shown(show, in_goal, proven):
            skills.append(_sheet_skill(check, skill, total, in_goal, proven))

    links = []
    if show.show_links and check.github_username:
        repositories = {
            item.title for item in check.evidence if item.source == "github" and not item.private
        }
        for name in sorted(repositories):
            links.append(f"https://github.com/{check.github_username}/{name}")

    return SheetOut(
        name=student.full_name,
        goal=student.goal,
        city=student.city if show.show_city else None,
        study=study(student) if student.has_degree else "",
        overall=overall_score(student.goal, totals),
        skills=skills,
        links=links,
        scored_at=check.scored_at,
    )


def _works(page: SharedPage) -> bool:
    return page.expires_at is None or page.expires_at > datetime.now(UTC)


@router.get("/me/share")
def read_share(student: Student, db: DbSession) -> ShareOut:
    page = db.get(SharedPage, student.id)
    works = bool(page and _works(page))
    return ShareOut(
        sheet=_sheet(db, student, EVERYTHING),
        token=page.token if works else None,
        expires_at=page.expires_at if works else None,
        chosen=ShareIn.model_validate(page, from_attributes=True) if page else None,
    )


@router.put("/me/share")
def share(body: ShareIn, student: Student, db: DbSession) -> ShareOut:
    if not latest_evaluations(db, [student.id]):
        raise HTTPException(status.HTTP_409_CONFLICT, "Get your scores first, then share them.")
    page = db.get(SharedPage, student.id)
    if page is None or not _works(page):
        # A link that ended never starts to work again.
        db.execute(delete(SharedPage).where(SharedPage.profile_id == student.id))
        db.expire_all()
        page = SharedPage(profile_id=student.id, token=secrets.token_urlsafe(24))
        db.add(page)
        log_action(db, student.id, "profile.shared")
    for name, value in body.model_dump().items():
        setattr(page, name, value)
    page.expires_at = datetime.now(UTC) + timedelta(days=body.days) if body.days else None
    db.commit()
    return read_share(student, db)


@router.delete("/me/share", status_code=status.HTTP_204_NO_CONTENT)
def stop_sharing(student: Student, db: DbSession) -> None:
    db.execute(delete(SharedPage).where(SharedPage.profile_id == student.id))
    log_action(db, student.id, "profile.share_stopped")
    db.commit()


@router.get("/shared/{token}")
def read_shared(token: Annotated[str, Path(max_length=64)], db: DbSession) -> SheetOut:
    """For anyone who has the link. This is the only page about a student without sign-in."""
    row = db.execute(
        select(SharedPage, Profile)
        .join(Profile, Profile.id == SharedPage.profile_id)
        .where(
            SharedPage.token == token,
            Profile.paused_at.is_(None),
            or_(SharedPage.expires_at.is_(None), SharedPage.expires_at > func.now()),
        )
    ).first()
    sheet = _sheet(db, row[1], row[0]) if row else None
    if sheet is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, GONE)
    return sheet
