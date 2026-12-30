"""Collects a student's evidence in the background, and scores it once they have checked it."""

import logging
import uuid
from dataclasses import asdict, fields
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app import cv_files
from app.auth import Account
from app.cv_evidence import UnreadableCv, cv_evidence, read_text
from app.db import get_engine
from app.github_evidence import GitHubUnavailable, GitHubWork, ReadRepository, github_evidence
from app.models import (
    Cv,
    Evaluation,
    EvidenceItem,
    Profile,
    Quiz,
    SavedRepository,
    SkillScoreRow,
)
from app.quizzes import best_results, day_of
from app.schemas import (
    EvaluationsOut,
    EvidenceOut,
    PendingEvaluation,
    ScoredEvaluation,
    SkillOut,
)
from app.scoring import RULES, Evidence, overall_score, points, private_points, score_skills
from app.students import GITHUB_ID, GITHUB_USERNAME

log = logging.getLogger(__name__)

# Longer than the slowest collection. After this, a stopped server is the likely reason.
STALE_AFTER = timedelta(minutes=10)
STOPPED = "The check stopped before it finished. Please start it again."


def _saved_repositories(db: Session, profile_id: uuid.UUID) -> dict[int, ReadRepository]:
    """What we counted at the last check, so that only changed projects are read again."""
    rows = db.scalars(select(SavedRepository).where(SavedRepository.profile_id == profile_id))
    names = [field.name for field in fields(ReadRepository)]
    return {
        row.github_id: ReadRepository(**{name: getattr(row, name) for name in names})
        for row in rows
    }


def _save_repositories(db: Session, profile_id: uuid.UUID, found: list[ReadRepository]) -> None:
    db.execute(delete(SavedRepository).where(SavedRepository.profile_id == profile_id))
    for repository in found:
        db.add(SavedRepository(profile_id=profile_id, **asdict(repository)))


def _read_github(profile_id: uuid.UUID, github: str) -> GitHubWork:
    with Session(get_engine()) as db:
        known = _saved_repositories(db, profile_id)
        account_id, allowed_at = db.execute(
            select(GITHUB_ID, Profile.private_allowed_at).where(Profile.id == profile_id)
        ).one()
    # The database is closed while GitHub is read, because that can take minutes.
    return github_evidence(github, known, account_id or "", private_allowed=bool(allowed_at))


def collect(evaluation_id: uuid.UUID, account: Account, github: str, cv_path: str) -> None:
    """Runs after the answer is sent, and saves everything at the very end."""
    problem: str | None = None
    notes: list[str] = []
    evidence: list[Evidence] = []
    work = GitHubWork()
    try:
        work = _read_github(account.id, github)
        evidence, notes = list(work.evidence), list(work.notes)
        data = cv_files.load(account, cv_path)
        if data is None:
            problem = "We could not open your CV. Try again, or upload it again."
        else:
            evidence += cv_evidence(read_text(data))
    except GitHubUnavailable as error:
        problem = str(error)
    except UnreadableCv:
        notes.append(
            "We could not read any text in your CV, so it gives no points. A CV saved from Word"
            " or Google Docs works better than a scanned picture."
        )
    except Exception:
        log.exception("An evaluation failed")
        problem = "Something went wrong on our side. Please try again."

    with Session(get_engine()) as db:
        evaluation = db.get(Evaluation, evaluation_id, with_for_update=True)
        if evaluation is None or evaluation.status != "collecting":
            return
        allowed = db.scalar(select(Profile.private_allowed_at).where(Profile.id == account.id))
        if not allowed:
            # The student may have taken the permission back while we were reading.
            work.repositories = [item for item in work.repositories if not item.private]
            evidence = [item for item in evidence if not item.private]
        evaluation.status, evaluation.problem = ("failed", problem) if problem else ("review", None)
        evaluation.notes = notes
        evaluation.github_username, evaluation.activity = github, work.activity
        if work.repositories:
            _save_repositories(db, account.id, work.repositories)
        if not problem:
            db.add_all(
                EvidenceItem(
                    evaluation_id=evaluation_id,
                    skill=item.skill,
                    source=item.source,
                    title=item.title,
                    detail=item.detail,
                    depth=item.depth,
                    worked_at=item.worked_at,
                    private=item.private,
                )
                for item in evidence
            )
        db.commit()


def as_evidence(item: EvidenceItem) -> Evidence:
    return Evidence(
        item.skill,
        item.source,
        item.title,
        item.detail,
        item.depth,
        item.worked_at,
        item.private,
    )


def points_from_private(evaluation: Evaluation, skill: str, github: int, now: datetime) -> int:
    """How many of the GitHub points of a skill come from private projects only."""
    items = [as_evidence(item) for item in counted(evaluation) if item.skill == skill]
    return private_points(items, github, now, evaluation.rules or RULES)


def counted(evaluation: Evaluation) -> list[EvidenceItem]:
    """The evidence behind the scores. A quiz counts even for a skill the student removed,
    because the student answered it."""
    removed = evaluation.removed_skills
    return [
        item for item in evaluation.evidence if item.source == "quiz" or item.skill not in removed
    ]


def _quiz_evidence(quiz: Quiz) -> EvidenceItem:
    detail = f"{quiz.percent}% on {day_of(quiz.finished_at)}"
    return EvidenceItem(
        skill=quiz.skill,
        source="quiz",
        title="Best result",
        detail=detail,
        depth=quiz.percent / 100,
    )


def _score_rows(evaluation: Evaluation, items: list[EvidenceItem]) -> list[SkillScoreRow]:
    rows = score_skills(map(as_evidence, items), evaluation.scored_at, evaluation.rules)
    return [
        SkillScoreRow(
            evaluation_id=evaluation.id,
            skill=row.skill,
            github=row.github,
            quiz=row.quiz,
            leetcode=row.leetcode,
            cv=row.cv,
            total=row.total,
        )
        for row in rows
    ]


def score(db: Session, evaluation: Evaluation, removed: list[str]) -> None:
    """Scores what was found, together with the best quiz for each skill."""
    found = {item.skill for item in evaluation.evidence}
    evaluation.removed_skills = sorted(found & set(removed))
    evaluation.rules = RULES
    evaluation.status, evaluation.scored_at = "scored", datetime.now(UTC)
    for quiz in best_results(db, evaluation.profile_id).values():
        evaluation.evidence.append(_quiz_evidence(quiz))
    db.add_all(_score_rows(evaluation, counted(evaluation)))


def add_quiz(db: Session, profile_id: uuid.UUID, skill: str) -> None:
    """Puts the best quiz result of a skill into the scores that the student has now."""
    scored = latest(db, profile_id, "scored")
    quiz = best_results(db, profile_id).get(skill)
    # Without scores, or with scores from before the quizzes, the next check counts it.
    if quiz is None or scored is None or "quiz" not in (scored.rules or RULES)["source_points"]:
        return
    scored.rules = scored.rules or RULES
    db.execute(
        delete(EvidenceItem).where(
            EvidenceItem.evaluation_id == scored.id,
            EvidenceItem.skill == skill,
            EvidenceItem.source == "quiz",
        )
    )
    db.execute(
        delete(SkillScoreRow).where(
            SkillScoreRow.evaluation_id == scored.id, SkillScoreRow.skill == skill
        )
    )
    item = _quiz_evidence(quiz)
    item.evaluation_id = scored.id
    others = [old for old in counted(scored) if old.skill == skill and old.source != "quiz"]
    rows = _score_rows(scored, [*others, item])
    db.expunge_all()  # The old lines are gone from the database, so forget them here too.
    db.add(item)
    db.add_all(rows)


def _skills(evaluation: Evaluation, scores, now: datetime) -> list[SkillOut]:
    rules = evaluation.rules or RULES
    return [
        SkillOut(
            skill=row.skill,
            github=row.github,
            quiz=row.quiz,
            leetcode=row.leetcode,
            cv=row.cv,
            total=row.total,
            proven=row.total >= rules["proven_from"],
            private_points=points_from_private(evaluation, row.skill, row.github, now),
            evidence=[
                EvidenceOut(
                    source=item.source,
                    title=item.title,
                    detail=item.detail,
                    worked_at=item.worked_at,
                    points=round(points(as_evidence(item), now, rules), 1),
                    private=item.private,
                )
                for item in counted(evaluation)
                if item.skill == row.skill
            ],
        )
        for row in scores
    ]


def is_stale(evaluation: Evaluation) -> bool:
    return (
        evaluation.status == "collecting"
        and datetime.now(UTC) - evaluation.created_at > STALE_AFTER
    )


def latest(db: Session, profile_id: uuid.UUID, *statuses: str) -> Evaluation | None:
    query = (
        select(Evaluation)
        .where(Evaluation.profile_id == profile_id)
        .options(selectinload(Evaluation.evidence), joinedload(Evaluation.scores))
        .order_by(Evaluation.created_at.desc())
        .limit(1)
    )
    if statuses:
        query = query.where(Evaluation.status.in_(statuses))
    return db.scalars(query).unique().first()


def _what_changed(db: Session, scored: Evaluation) -> str | None:
    """Why the scores no longer describe the student's profile, if they do not."""
    github, cv_at, private_at = db.execute(
        select(GITHUB_USERNAME, Cv.uploaded_at, Profile.private_allowed_at)
        .select_from(Profile)
        .outerjoin(Cv, Cv.profile_id == Profile.id)
        .where(Profile.id == scored.profile_id)
    ).one()
    if github and scored.github_username is None:
        return "old"  # This check is from before we read the activity on GitHub.
    if github and github != scored.github_username:
        return "github"
    if scored.rules and "quiz" not in scored.rules["source_points"]:
        return "old"  # From before the quizzes, when the points were different.
    if private_at and private_at > scored.created_at:
        return "private_on"
    if not private_at and any(item.private for item in scored.evidence):
        return "private_off"
    # An unfinished check may have started before a new CV, so compare with its start.
    return "cv" if cv_at and cv_at > scored.created_at else None


def _describe_pending(newest: Evaluation, scored: Evaluation | None) -> PendingEvaluation:
    """A check that is not finished yet. The scores in it are only a preview."""
    now = datetime.now(UTC)
    preview = score_skills([as_evidence(item) for item in newest.evidence], now)
    # Start from last time's answer, so nobody has to remove the same skill twice.
    removed_before = scored.removed_skills if scored else []
    removed_skills = [row.skill for row in preview if row.skill in removed_before]
    stale = is_stale(newest)
    return PendingEvaluation(
        id=newest.id,
        status="failed" if stale else newest.status,
        problem=STOPPED if stale else newest.problem,
        notes=newest.notes,
        skills=_skills(newest, preview, now),
        removed_skills=removed_skills,
    )


def _describe_scored(db: Session, scored: Evaluation, goal: str | None) -> ScoredEvaluation:
    # The highest score first, and the same scores in alphabetical order.
    rows = sorted(scored.scores, key=lambda row: (-row.total, row.skill))
    totals = {row.skill: row.total for row in rows}
    return ScoredEvaluation(
        scored_at=scored.scored_at,
        overall=overall_score(goal, totals),
        notes=scored.notes,
        changed=_what_changed(db, scored),
        activity=scored.activity,
        skills=_skills(scored, rows, scored.scored_at),
        source_points=(scored.rules or RULES)["source_points"],
    )


def describe(db: Session, profile_id: uuid.UUID, goal: str | None) -> EvaluationsOut:
    """The latest scores, and the check that is still open, if there is one."""
    newest = latest(db, profile_id)
    if newest is None:
        return EvaluationsOut(pending=None, scored=None)
    if newest.status == "scored":
        return EvaluationsOut(pending=None, scored=_describe_scored(db, newest, goal))
    # The old scores stay until the student has confirmed the new ones.
    scored = latest(db, profile_id, "scored")
    return EvaluationsOut(
        pending=_describe_pending(newest, scored),
        scored=_describe_scored(db, scored, goal) if scored else None,
    )
