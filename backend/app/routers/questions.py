"""The admin screen for quiz questions that AI wrote."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import ai, question_writer
from app.auth import Admin
from app.db import DbSession
from app.models import QuizQuestion, log_action
from app.schemas import (
    QuestionCount,
    QuestionsPage,
    QuestionsWritten,
    QuizStart,
    WaitingQuestion,
)
from app.skills import NAMES

router = APIRouter(prefix="/admin/questions", tags=["admin"])


@router.get("")
def read_questions(_: Admin, db: DbSession) -> QuestionsPage:
    """How many questions each quiz has, and the ones AI wrote that wait for an admin."""
    is_choice = QuizQuestion.kind == "choice"
    counts = db.execute(
        select(
            QuizQuestion.skill,
            func.count().filter(QuizQuestion.accepted),
            func.count().filter(QuizQuestion.accepted, QuizQuestion.by_ai),
            func.count().filter(~QuizQuestion.accepted),
        )
        .where(is_choice)
        .group_by(QuizQuestion.skill)
    )
    skills = [
        QuestionCount(skill=skill, ready=ready, by_ai=by_ai, waiting=waiting)
        for skill, ready, by_ai, waiting in counts
    ]
    # The shortest list comes first, because it needs new questions the most.
    skills.sort(key=lambda row: (row.ready + row.waiting, row.skill))
    rows = db.scalars(
        select(QuizQuestion).where(is_choice, ~QuizQuestion.accepted).order_by(QuizQuestion.id)
    )
    waiting = [WaitingQuestion(id=row.id, skill=row.skill, **row.body) for row in rows]
    return QuestionsPage(skills=skills, waiting=waiting, ai=ai.is_ready())


@router.post("")
def write_questions(body: QuizStart, admin: Admin, db: DbSession) -> QuestionsWritten:
    if body.skill not in NAMES:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "We do not know this skill.")
    try:
        ai.count_use(db, admin.id, "questions.written", a_day=20)
        added, thrown_away = question_writer.write_questions(db, body.skill)
    except ai.AiUnavailable as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    return QuestionsWritten(added=added, thrown_away=thrown_away)


def _waiting_question(db: Session, question_id: int) -> QuizQuestion:
    row = db.scalar(
        select(QuizQuestion).where(QuizQuestion.id == question_id, ~QuizQuestion.accepted)
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This question was already decided.")
    return row


@router.post("/{question_id}/accept", status_code=status.HTTP_204_NO_CONTENT)
def accept_question(question_id: int, admin: Admin, db: DbSession) -> None:
    row = _waiting_question(db, question_id)
    row.accepted = True
    log_action(db, admin.id, "question.accepted", skill=row.skill, note=row.body["text"])
    db.commit()


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def throw_question_away(question_id: int, admin: Admin, db: DbSession) -> None:
    row = _waiting_question(db, question_id)
    log_action(db, admin.id, "question.thrown_away", skill=row.skill, note=row.body["text"])
    db.delete(row)
    db.commit()
