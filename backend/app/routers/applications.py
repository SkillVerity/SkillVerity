"""The student's side of hiring: apply, follow what happens, and answer invitations."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select, update

from app import hiring
from app.auth import Student
from app.db import DbSession
from app.matching import match
from app.models import Application, Decision, Interview, Job, JobInvite, log_action
from app.routers.jobs import job_summary, latest_scores
from app.schemas import (
    ApplicationOut,
    ApplicationsOut,
    HistoryOut,
    InterviewAnswer,
    InterviewOut,
    InviteOut,
    JobOut,
)

router = APIRouter(prefix="/me", tags=["applications"])


@router.get("/applications")
def read_applications(student: Student, db: DbSession) -> ApplicationsOut:
    scores = latest_scores(db, student)
    rows = db.execute(
        select(Application, Job)
        .join(Job, Job.id == Application.job_id)
        .where(Application.profile_id == student.id)
        .order_by(Application.applied_at.desc())
    ).all()
    ids = [application.id for application, _ in rows]
    history: dict[uuid.UUID, list[HistoryOut]] = {}
    for item in db.scalars(
        select(Decision).where(Decision.application_id.in_(ids)).order_by(Decision.id.desc())
    ):
        # The reasons and names are the company's own record, so they stay there.
        history.setdefault(item.application_id, []).append(
            HistoryOut(decision=item.decision, by="", reason="", at=item.created_at)
        )
    # Oldest first, so the newest one is what stays.
    interviews = {
        item.application_id: item
        for item in db.scalars(
            select(Interview)
            .where(Interview.application_id.in_(ids), Interview.status != "cancelled")
            .order_by(Interview.created_at)
        )
    }
    applications = []
    for application, job in rows:
        interview = interviews.get(application.id)
        applications.append(
            ApplicationOut(
                id=application.id,
                job=JobOut(**job_summary(job, match(job, student, scores))),
                stage=application.stage,
                applied_at=application.applied_at,
                history=history.get(application.id, []),
                interview=InterviewOut(
                    id=interview.id,
                    application_id=application.id,
                    name=student.full_name,
                    job_title=job.title,
                    starts_at=interview.starts_at,
                    place=interview.place,
                    details=interview.details,
                    status=interview.status,
                )
                if interview
                else None,
            )
        )
    invites = db.execute(
        select(JobInvite, Job)
        .join(Job, Job.id == JobInvite.job_id)
        .where(
            JobInvite.profile_id == student.id,
            ~JobInvite.dismissed,
            Job.closed_at.is_(None),
            Job.expires_at > datetime.now(UTC),
            Job.id.not_in([job.id for _, job in rows]),
        )
        .order_by(JobInvite.created_at.desc())
    ).all()
    return ApplicationsOut(
        applications=applications,
        invites=[
            InviteOut(
                job=JobOut(**job_summary(job, match(job, student, scores))),
                invited_at=invite.created_at,
            )
            for invite, job in invites
        ],
    )


@router.post("/jobs/{job_id}/apply", status_code=status.HTTP_204_NO_CONTENT)
def apply(job_id: uuid.UUID, student: Student, db: DbSession) -> None:
    # Locked, so two people who apply at once cannot get the same number.
    job = db.scalar(select(Job).where(Job.id == job_id).with_for_update())
    if job is None or job.company_id is None:
        raise hiring.not_found("job")
    if job.closed_at or job.expires_at <= datetime.now(UTC):
        raise HTTPException(status.HTTP_409_CONFLICT, "This job is closed.")
    if not latest_scores(db, student):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Get your scores first. Companies compare them."
        )
    known = db.scalar(
        select(Application).where(
            Application.job_id == job.id, Application.profile_id == student.id
        )
    )
    if known and known.stage != "withdrawn":
        return
    if known:
        known.stage, known.applied_at = "new", datetime.now(UTC)
    else:
        last = db.scalar(
            select(func.coalesce(func.max(Application.number), 0)).where(
                Application.job_id == job.id
            )
        )
        db.add(Application(job_id=job.id, profile_id=student.id, number=last + 1))
    log_action(db, student.id, "job.applied", job.id)
    db.commit()


@router.post("/jobs/{job_id}/dismiss-invite", status_code=status.HTTP_204_NO_CONTENT)
def dismiss_invite(job_id: uuid.UUID, student: Student, db: DbSession) -> None:
    db.execute(
        update(JobInvite)
        .where(JobInvite.job_id == job_id, JobInvite.profile_id == student.id)
        .values(dismissed=True)
    )
    db.commit()


def _own_application(db: DbSession, student: Student, application_id: uuid.UUID) -> Application:
    application = db.scalar(
        select(Application)
        .where(Application.id == application_id, Application.profile_id == student.id)
        .with_for_update()
    )
    if application is None:
        raise hiring.not_found("application")
    return application


@router.post("/applications/{application_id}/withdraw", status_code=status.HTTP_204_NO_CONTENT)
def withdraw(application_id: uuid.UUID, student: Student, db: DbSession) -> None:
    application = _own_application(db, student, application_id)
    if application.stage in ("hired", "not_selected"):
        raise HTTPException(status.HTTP_409_CONFLICT, "The company already decided this.")
    application.stage = "withdrawn"
    db.execute(
        update(Interview)
        .where(
            Interview.application_id == application.id,
            Interview.status.in_(hiring.OPEN_INTERVIEW),
        )
        .values(status="cancelled")
    )
    log_action(db, student.id, "job.withdrawn", application.job_id)
    db.commit()


@router.post("/interviews/{interview_id}/answer", status_code=status.HTTP_204_NO_CONTENT)
def answer_interview(
    interview_id: uuid.UUID, body: InterviewAnswer, student: Student, db: DbSession
) -> None:
    interview = db.scalar(
        select(Interview)
        .join(Application, Application.id == Interview.application_id)
        .where(Interview.id == interview_id, Application.profile_id == student.id)
        .with_for_update(of=Interview)
    )
    if interview is None:
        raise hiring.not_found("interview")
    if (
        interview.status not in hiring.OPEN_INTERVIEW
        or interview.starts_at <= datetime.now(UTC)
        or (interview.status == "accepted" and body.answer == "accepted")
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, "This invitation can no longer be answered.")
    interview.status = body.answer
    db.commit()
