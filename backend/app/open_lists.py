"""The open jobs and opportunities, kept in memory for a minute.

They are the same for every student, so we do not ask the database again for each page.
"""

import time
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import event, or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Job, Opportunity, Trend

_kept: dict[str, tuple[float, Any]] = {}


def _keep(name: str, read) -> Any:
    saved = _kept.get(name)
    if saved and time.monotonic() - saved[0] < get_settings().keep_lists_seconds:
        return saved[1]
    value = read()
    _kept[name] = (time.monotonic(), value)
    return value


@event.listens_for(Session, "after_commit")
def forget(_session: Session | None = None) -> None:
    """After any change, the lists are read again. So a new job shows at once."""
    _kept.clear()


def open_jobs(db: Session) -> list[Job]:
    """The newest first. The long description is not in it."""

    def read() -> list[Job]:
        still_open = Job.closed_at.is_(None) & (Job.expires_at > datetime.now(UTC))
        return list(db.scalars(select(Job).where(still_open).order_by(Job.posted_at.desc())))

    now = datetime.now(UTC)
    return [job for job in _keep("jobs", read) if job.expires_at > now]


def open_opportunities(db: Session) -> list[Opportunity]:
    """The first to close comes first, and the ones without a date come last."""

    def read() -> list[Opportunity]:
        still_open = or_(Opportunity.closes_at.is_(None), Opportunity.closes_at > datetime.now(UTC))
        order = (Opportunity.closes_at.asc().nulls_last(), Opportunity.title)
        return list(db.scalars(select(Opportunity).where(still_open).order_by(*order)))

    now = datetime.now(UTC)
    rows = _keep("opportunities", read)
    return [row for row in rows if row.closes_at is None or row.closes_at > now]


def trend_rows(db: Session) -> list[Trend]:
    """The public numbers behind the Trends page. They change four times a year."""
    return _keep("trends", lambda: list(db.scalars(select(Trend))))
