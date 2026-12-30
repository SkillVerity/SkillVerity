"""Take a quiz: start it, save answers, try the code, and hand it in."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import ai
from app import quizzes as service
from app.auth import Student
from app.code_runner import RunnerBusy, run_code, show
from app.db import DbSession
from app.evaluation import add_quiz
from app.models import Profile, Quiz, QuizQuestion, log_action
from app.routers.jobs import latest_scores
from app.schemas import (
    CodeCheck,
    CodeExample,
    CodeIn,
    CodeResult,
    QuizAnswers,
    QuizList,
    QuizMark,
    QuizOut,
    QuizQuestionOut,
    QuizSkill,
    QuizStart,
)
from app.scoring import GOALS, PROVEN_FROM

router = APIRouter(prefix="/me/quizzes", tags=["quizzes"])

_START = {"python": "def {name}({names}):\n    ", "javascript": "function {name}({names}) {{\n\n}}"}


def _refuse(message: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, message)


def _question_out(question: dict) -> QuizQuestionOut:
    """Names every field that may leave the server, so that the right answer never does."""
    shown = QuizQuestionOut(kind=question["kind"], text=question["text"])
    if question["kind"] == "choice":
        shown.code, shown.options = question["code"], question["options"]
    elif question.get("mode") == "sql":
        shown.language, shown.setup = "sql", question["setup"]
    elif question.get("mode") == "run":
        shown.language = question["language"]
        name = question["name"]
        # "count_words(text)" in the task has the names of the arguments.
        names = question["text"].split(f"{name}(", 1)[-1].split(")")[0]
        shown.start = _START[shown.language].format(name=name, names=names)
        shown.examples = [
            CodeExample(
                given=f"{name}({', '.join(map(show, test['given']))})",
                result=show(test["result"]),
            )
            for test in question["examples"]
        ]
    return shown


def _quiz_out(quiz: Quiz, problem: str = "") -> QuizOut:
    left = (quiz.ends_at - datetime.now(UTC)).total_seconds()
    is_open = quiz.status == "open"
    return QuizOut(
        id=quiz.id,
        skill=quiz.skill,
        status=quiz.status,
        seconds_left=max(0, int(left)) if is_open else 0,
        questions=[_question_out(question) for question in quiz.questions],
        answers=quiz.answers,
        percent=quiz.percent,
        marks=[QuizMark(**mark) for mark in quiz.result or []],
        problem=problem,
    )


def _find(db: Session, student: Profile, quiz_id: uuid.UUID) -> Quiz:
    quiz = db.scalar(
        select(Quiz).where(Quiz.id == quiz_id, Quiz.profile_id == student.id).with_for_update()
    )
    if quiz is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This quiz was not found.")
    return quiz


def _hand_in(db: Session, quiz: Quiz) -> QuizOut:
    """Closes the quiz and marks it. The answers are safe even when the marking fails."""
    if quiz.status == "open":
        quiz.status, quiz.finished_at = "marking", min(datetime.now(UTC), quiz.ends_at)
        db.commit()
    if quiz.status == "marking":
        try:
            percent, marks = service.mark(quiz)
        except (ai.AiUnavailable, RunnerBusy) as error:
            return _quiz_out(quiz, str(error))
        # Someone may have pressed the button twice. The first result counts.
        quiz = db.scalar(select(Quiz).where(Quiz.id == quiz.id).with_for_update())
        db.refresh(quiz)
        if quiz.status == "marking":
            quiz.percent, quiz.result, quiz.status = percent, marks, "done"
            log_action(db, quiz.profile_id, "quiz.done", quiz.id, skill=quiz.skill, percent=percent)
            answer = _quiz_out(quiz)
            db.flush()
            add_quiz(db, quiz.profile_id, quiz.skill)
            db.commit()
            return answer
    return _quiz_out(quiz)


@router.get("")
def read_quizzes(student: Student, db: DbSession) -> QuizList:
    now = datetime.now(UTC)
    numbers = dict(
        db.execute(select(QuizQuestion.skill, func.count()).group_by(QuizQuestion.skill)).all()
    )
    mine = db.execute(
        select(Quiz.id, Quiz.skill, Quiz.status, Quiz.percent, Quiz.started_at, Quiz.finished_at)
        .where(Quiz.profile_id == student.id)
        .order_by(Quiz.started_at)
    ).all()
    scores = latest_scores(db, student)
    goal = GOALS.get(student.goal, [])
    skills = []
    for skill in numbers:
        tries = [quiz for quiz in mine if quiz.skill == skill and quiz.finished_at]
        done = [quiz for quiz in tries if quiz.status == "done"]
        best = max(done, key=lambda quiz: (quiz.percent, quiz.finished_at), default=None)
        again_at = tries[-1].finished_at + service.WAIT if tries else None
        skills.append(
            QuizSkill(
                skill=skill,
                questions=sum(service.NUMBER.values()),
                total=scores.get(skill, 0),
                proven=scores.get(skill, 0) >= PROVEN_FROM,
                in_goal=skill in goal,
                best=best.percent if best else None,
                best_on=best.finished_at if best else None,
                again_at=again_at if again_at and again_at > now else None,
            )
        )
    # First what the goal needs, then what the student has shown the most.
    skills.sort(key=lambda row: (not row.in_goal, -row.total, row.skill))
    started = sum(quiz.started_at > now - timedelta(days=1) for quiz in mine)
    waiting = [quiz.id for quiz in mine if quiz.status != "done"]
    return QuizList(
        skills=skills,
        open_id=waiting[-1] if waiting else None,
        left_today=max(0, service.A_DAY - started),
        ai=ai.is_ready(),
        ai_service=ai.service_name(),
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def start_quiz(body: QuizStart, student: Student, db: DbSession) -> QuizOut:
    listed = read_quizzes(student, db)
    if listed.open_id:
        raise _refuse("Finish the quiz that you started first.")
    skill = next((row for row in listed.skills if row.skill == body.skill), None)
    if skill is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "There is no quiz for this skill yet.")
    if skill.again_at:
        raise _refuse(f"You can take this quiz again on {service.day_of(skill.again_at)}.")
    if not listed.left_today:
        raise _refuse(f"You can take {service.A_DAY} quizzes a day. Come back tomorrow.")
    quiz = Quiz(
        profile_id=student.id,
        skill=body.skill,
        questions=service.pick_questions(db, body.skill),
        ends_at=datetime.now(UTC) + service.LENGTH,
    )
    db.add(quiz)
    try:
        db.commit()
    except IntegrityError as error:
        raise _refuse("Finish the quiz that you started first.") from error
    db.refresh(quiz)
    return _quiz_out(quiz)


@router.get("/{quiz_id}")
def read_quiz(quiz_id: uuid.UUID, student: Student, db: DbSession) -> QuizOut:
    quiz = db.scalar(select(Quiz).where(Quiz.id == quiz_id, Quiz.profile_id == student.id))
    if quiz is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This quiz was not found.")
    return _quiz_out(quiz)


@router.put("/{quiz_id}/answers", status_code=status.HTTP_204_NO_CONTENT)
def save_answers(quiz_id: uuid.UUID, body: QuizAnswers, student: Student, db: DbSession) -> None:
    """The page saves by itself, so nothing is lost when the connection breaks."""
    quiz = _find(db, student, quiz_id)
    if quiz.status != "open" or service.is_over(quiz):
        raise _refuse("The time is over. Your last saved answers count.")
    quiz.answers = body.answers
    db.commit()


@router.post("/{quiz_id}/run")
def try_code(quiz_id: uuid.UUID, body: CodeIn, student: Student, db: DbSession) -> CodeResult:
    """Runs the code on the examples. The hidden tests run only at the end."""
    quiz = _find(db, student, quiz_id)
    db.commit()  # Lets go of the row, because the code can take seconds.
    if quiz.status != "open" or service.is_over(quiz):
        raise _refuse("The time is over. Your last saved answers count.")
    if body.question >= len(quiz.questions):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This question was not found.")
    question = quiz.questions[body.question]
    if question.get("mode") not in ("run", "sql"):
        raise _refuse("This code cannot run here. It is checked after you hand in the quiz.")
    try:
        checks, printed = run_code(question, body.code, with_hidden=False)
    except RunnerBusy as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    return CodeResult(
        checks=[
            CodeCheck(
                passed=check.passed, given=check.given, expected=check.expected, got=check.got
            )
            for check in checks
        ],
        printed=printed,
    )


@router.post("/{quiz_id}/finish")
def finish_quiz(quiz_id: uuid.UUID, student: Student, db: DbSession) -> QuizOut:
    """Hands in the quiz. Also marks one again when the AI service did not answer before."""
    return _hand_in(db, _find(db, student, quiz_id))
