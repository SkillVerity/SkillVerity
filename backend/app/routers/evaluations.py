from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import evaluation as service
from app.auth import CurrentAccount, Student
from app.db import DbSession
from app.models import AuditLog, Cv, Evaluation, Profile
from app.schemas import EvaluationConfirm, EvaluationsOut
from app.students import GITHUB_USERNAME

router = APIRouter(prefix="/me/evaluation", tags=["evaluation"])

# Enough for new work, without using up what GitHub allows for everyone.
MAX_PER_HOUR = 3


@router.get("")
def read_evaluation(profile: Student, db: DbSession) -> EvaluationsOut:
    return service.describe(db, profile.id, profile.goal)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def start_evaluation(
    profile: Student, account: CurrentAccount, db: DbSession, tasks: BackgroundTasks
) -> EvaluationsOut:
    github = db.scalar(select(GITHUB_USERNAME).select_from(Profile).where(Profile.id == profile.id))
    cv = db.get(Cv, profile.id)
    if not (github and cv and profile.leetcode_username):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Add GitHub, your CV and your LeetCode username first."
        )

    open_one = service.latest(db, profile.id, "collecting", "review")
    if open_one and open_one.status == "collecting" and not service.is_stale(open_one):
        return service.describe(db, profile.id, profile.goal)
    hour_ago = datetime.now(UTC) - timedelta(hours=1)
    recent = db.scalars(
        select(Evaluation.id).where(
            Evaluation.profile_id == profile.id,
            Evaluation.created_at > hour_ago,
            Evaluation.status != "failed",
        )
    ).all()
    if len(recent) >= MAX_PER_HOUR:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"You can check your work {MAX_PER_HOUR} times an hour. Try again later.",
        )
    if open_one:
        # Starting again replaces an unfinished check.
        open_one.status, open_one.problem = "failed", service.STOPPED
        db.flush()

    evaluation = Evaluation(profile_id=profile.id, status="collecting")
    db.add(evaluation)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # The button was pressed twice. The first press is already working.
    else:
        tasks.add_task(service.collect, evaluation.id, account, github, cv.storage_path)
    db.expire_all()
    return service.describe(db, account.id, profile.goal)


@router.post("/confirm")
def confirm_evaluation(body: EvaluationConfirm, profile: Student, db: DbSession) -> EvaluationsOut:
    evaluation = db.scalar(
        select(Evaluation)
        .where(Evaluation.id == body.evaluation_id, Evaluation.profile_id == profile.id)
        .with_for_update()
    )
    if evaluation is None or evaluation.status != "review":
        raise HTTPException(
            status.HTTP_409_CONFLICT, "These skills were already scored or replaced by a new check."
        )
    db.add_all(service.score(evaluation, body.removed_skills))
    db.add(
        AuditLog(
            actor_id=profile.id,
            action="evaluation.scored",
            entity_id=evaluation.id,
            details={"removed_skills": evaluation.removed_skills},
        )
    )
    db.commit()
    db.expire_all()
    return service.describe(db, profile.id, profile.goal)
