"""What happened for a student: decisions of companies, invitations to apply, and new scores.

Nothing is stored twice. The updates are read from the records themselves.
"""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Application, Company, Decision, Evaluation, Job, JobInvite, Profile
from app.schemas import ScoreChange, UpdateOut

SHOWN_FOR = timedelta(days=60)
MOST = 50
TOLD = ("shortlisted", "invited", "hired", "not_selected")


def _unread(happened):
    return or_(Profile.updates_read_at.is_(None), happened > Profile.updates_read_at) & (
        happened > func.now() - SHOWN_FOR
    )


# Used inside the query that every page starts with. Own checks are never "new".
NEW_UPDATES = (
    select(func.count())
    .select_from(Decision)
    .join(Application, Application.id == Decision.application_id)
    .where(
        Application.profile_id == Profile.id,
        Decision.decision.in_(TOLD),
        _unread(Decision.created_at),
    )
    .correlate(Profile)
    .scalar_subquery()
    + select(func.count())
    .select_from(JobInvite)
    .where(JobInvite.profile_id == Profile.id, ~JobInvite.dismissed, _unread(JobInvite.created_at))
    .correlate(Profile)
    .scalar_subquery()
)


def _changes(before: dict[str, int], now: dict[str, int]) -> list[ScoreChange]:
    """The skills whose score is different now, with the biggest change first."""
    changes = []
    for skill in sorted(set(before) | set(now)):
        old, new = before.get(skill, 0), now.get(skill, 0)
        if old != new:
            changes.append(ScoreChange(skill=skill, before=old, now=new))
    changes.sort(key=lambda change: -abs(change.now - change.before))
    return changes


def _score_updates(db: Session, student: uuid.UUID, since: datetime) -> list[UpdateOut]:
    """Compares each check of the student's work with the one before it."""
    checks = db.scalars(
        select(Evaluation)
        .where(Evaluation.profile_id == student, Evaluation.status == "scored")
        .order_by(Evaluation.scored_at)
        .options(selectinload(Evaluation.scores))
    ).all()
    updates = []
    before: dict[str, int] = {}
    for number, check in enumerate(checks):
        now = {row.skill: row.total for row in check.scores}
        if check.scored_at > since:
            updates.append(
                UpdateOut(
                    kind="scores",
                    at=check.scored_at,
                    first=number == 0,
                    changes=_changes(before, now),
                )
            )
        before = now
    return updates


def read_updates(db: Session, student: Profile) -> list[UpdateOut]:
    since = datetime.now(UTC) - SHOWN_FOR
    read_at = student.updates_read_at
    decisions = db.execute(
        select(Decision, Company.name, Job.place)
        .join(Application, Application.id == Decision.application_id)
        .join(Company, Company.id == Decision.company_id)
        .outerjoin(Job, Job.id == Decision.job_id)
        .where(
            Application.profile_id == student.id,
            Decision.decision.in_(TOLD),
            Decision.created_at > since,
        )
    )
    # The reason a company wrote is its own record, so it is not part of an update.
    updates = [
        UpdateOut(
            kind="decision",
            at=row.created_at,
            new=read_at is None or row.created_at > read_at,
            decision=row.decision,
            company=company,
            job_title=row.job_title,
            place=place or "",
        )
        for row, company, place in decisions
    ]
    invites = db.execute(
        select(JobInvite.created_at, Job)
        .join(Job, Job.id == JobInvite.job_id)
        .where(
            JobInvite.profile_id == student.id, ~JobInvite.dismissed, JobInvite.created_at > since
        )
    )
    updates += [
        UpdateOut(
            kind="invite",
            at=at,
            new=read_at is None or at > read_at,
            company=job.company_name,
            job_title=job.title,
            place=job.place,
            job_id=job.id,
        )
        for at, job in invites
    ]
    updates += _score_updates(db, student.id, since)
    return sorted(updates, key=lambda update: update.at, reverse=True)[:MOST]
