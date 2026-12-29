import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app import ai
from app.auth import Student
from app.db import DbSession
from app.models import PracticeAnswer
from app.practice import compare
from app.questions import QUESTIONS
from app.routers.jobs import latest_scores
from app.schemas import CoveredIn, PracticeIn, PracticeOut, PracticePage, PracticeSkill
from app.scoring import PROVEN_FROM

router = APIRouter(prefix="/me/practice", tags=["practice"])

A_DAY = 30
SHOWN = 20


@router.get("")
def read_practice(student: Student, db: DbSession) -> PracticePage:
    scores = latest_scores(db, student)
    past = db.scalars(
        select(PracticeAnswer)
        .where(PracticeAnswer.profile_id == student.id)
        .order_by(PracticeAnswer.created_at.desc())
        .limit(SHOWN)
    )
    # What the student has started but not proven comes first: that is what interviews ask about.
    names = sorted(
        QUESTIONS, key=lambda name: (name not in scores, scores.get(name, 0) >= PROVEN_FROM)
    )
    return PracticePage(
        skills=[
            PracticeSkill(skill=name, questions=[item.text for item in QUESTIONS[name]])
            for name in names
        ],
        past=[PracticeOut.model_validate(row) for row in past],
        ai=ai.is_ready(),
        ai_service=ai.service_name(),
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def answer_question(body: PracticeIn, student: Student, db: DbSession) -> PracticeOut:
    if body.follow_up_of:
        before = db.scalar(
            select(PracticeAnswer).where(
                PracticeAnswer.id == body.follow_up_of,
                PracticeAnswer.profile_id == student.id,
                PracticeAnswer.follow_up != "",
            )
        )
        if before is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "This question was not found.")
        skill, question, covers = before.skill, before.follow_up, before.missed
    else:
        questions = QUESTIONS.get(body.skill, ())
        if body.question >= len(questions):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "This question was not found.")
        chosen = questions[body.question]
        skill, question, covers = body.skill, chosen.text, list(chosen.covers)

    follow_up = ""
    by_ai = ai.is_ready()
    if by_ai:
        try:
            ai.count_use(db, student.id, "practice.checked", a_day=A_DAY)
            covered, follow_up = compare(question, covers, body.answer)
        except ai.AiUnavailable as error:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    else:
        # Without an AI service the student compares the answer with the points.
        covered = []
    row = PracticeAnswer(
        profile_id=student.id,
        skill=skill,
        question=question,
        answer=body.answer,
        by_voice=body.by_voice,
        by_ai=by_ai,
        covered=[point for number, point in enumerate(covers) if number in covered],
        missed=[point for number, point in enumerate(covers) if number not in covered],
        follow_up=follow_up,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return PracticeOut.model_validate(row)


@router.put("/{answer_id}/covered")
def mark_covered(
    answer_id: uuid.UUID, body: CoveredIn, student: Student, db: DbSession
) -> PracticeOut:
    """The student says which points the answer covered. Only when no AI compared it."""
    row = db.scalar(
        select(PracticeAnswer).where(
            PracticeAnswer.id == answer_id,
            PracticeAnswer.profile_id == student.id,
            PracticeAnswer.by_ai.is_(False),
        )
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This answer was not found.")
    points = [*row.covered, *row.missed]
    row.covered = [point for point in points if point in body.covered]
    row.missed = [point for point in points if point not in body.covered]
    db.commit()
    return PracticeOut.model_validate(row)
