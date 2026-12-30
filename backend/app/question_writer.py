"""New multiple choice questions for the quizzes, written by AI in advance.

A question goes through three checks before a student can get it:
1. Our own rules: one right answer, three different wrong ones, and not a repeat.
2. AI answers the question again without knowing the right answer. When the two do not agree, or
   when more than one answer could be right, the question is thrown away.
3. An admin reads it and accepts it.
"""

import random
import re

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ai
from app.models import QuizQuestion

AT_ONCE = 6
LETTERS = "ABCD"
MAX_LENGTH = 300

WRITE = f"""You write {AT_ONCE} multiple choice questions for a quiz about one skill, for students
who look for their first job. Use plain, short English.
Each question has exactly one right answer and three wrong ones that a beginner could believe.
All four answers have about the same length. The question must be right for current versions, and
must not depend on an opinion. Ask about understanding and daily work, not about dates or names.
"code": a short piece of code the question is about, or empty.
The question and the code must not give the right answer away.
Never use "all of the above" or "none of the above".
You get the questions we have, with their answers. Ask about other topics, not the same thing in
other words."""

ANSWER = """You take a multiple choice quiz. For each question, work out the right answer yourself.
"letter": the letter of the best answer.
"only_one_right": false when another answer could also be right, when no answer is right, or when
the question is unclear. Be strict."""


class _Question(BaseModel):
    text: str
    code: str
    right: str
    wrong: list[str]


class _Written(BaseModel):
    questions: list[_Question]


class _Answer(BaseModel):
    number: int
    letter: str
    only_one_right: bool


class _Answers(BaseModel):
    answers: list[_Answer]


# Words that are in many questions and say nothing about the topic.
_COMMON = set(
    "a an and are as be by code do does for from how in is it of on or should that the this to use"
    " used what when where which why with you your".split()
)


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower())) - _COMMON


def _is_repeat(question: _Question, body: dict) -> bool:
    """The same question in other words: many shared words, or the same right answer."""
    if _words(question.right) == _words(body["right"]) != set():
        return True
    new, old = (_words(text) for text in (question.text, body["text"]))
    return len(new & old) >= 0.5 * max(min(len(new), len(old)), 1)


def _gives_away(question: _Question) -> bool:
    """The right answer can be read in the question or its code, and no wrong one can."""
    shown = f"{question.text}\n{question.code}".lower()
    # Short ones such as "3" are often in the code by chance.
    if len(question.right) < 4 or question.right.lower() not in shown:
        return False
    return not any(wrong.lower() in shown for wrong in question.wrong)


def _follows_rules(question: _Question, bodies: list[dict]) -> bool:
    options = [question.right, *question.wrong]
    texts = [question.text, *options]
    return (
        len(question.wrong) == 3
        and len({option.strip().lower() for option in options}) == 4
        and all(text.strip() and len(text) <= MAX_LENGTH for text in texts)
        and len(question.code) <= 1_000
        and not _gives_away(question)
        and not any(_is_repeat(question, body) for body in bodies)
    )


def _check_again(skill: str, questions: list[_Question]) -> list[_Question]:
    """Keeps the questions that AI answers the same way without knowing the right answer."""
    right_letters = {}
    parts = [f"Skill: {skill}"]
    for number, question in enumerate(questions):
        options = [question.right, *question.wrong]
        random.shuffle(options)
        right_letters[number] = LETTERS[options.index(question.right)]
        lines = [f"{letter}. {option}" for letter, option in zip(LETTERS, options, strict=True)]
        parts.append("\n".join([f"QUESTION {number}", question.text, question.code, *lines]))
    found = ai.ask(ANSWER, "\n\n".join(parts), _Answers)
    agreed = {
        answer.number
        for answer in found.answers
        if answer.only_one_right
        and answer.letter.strip()[:1].upper() == right_letters.get(answer.number)
    }
    return [question for number, question in enumerate(questions) if number in agreed]


def write_questions(db: Session, skill: str) -> tuple[int, int]:
    """Returns how many questions now wait for an admin, and how many were thrown away."""
    bodies = db.scalars(
        select(QuizQuestion.body).where(QuizQuestion.skill == skill, QuizQuestion.kind == "choice")
    ).all()
    earlier = "\n".join(f"- {body['text']} ({body['right']})" for body in bodies[-60:])
    written = ai.ask(WRITE, f"Skill: {skill}\n\nQuestions we have:\n{earlier}", _Written).questions
    good: list[_Question] = []
    for question in written:
        if _follows_rules(question, [*bodies, *(one.model_dump() for one in good)]):
            good.append(question)
    kept = _check_again(skill, good) if good else []
    for question in kept:
        db.add(
            QuizQuestion(
                skill=skill,
                kind="choice",
                body={**question.model_dump(), "code": question.code.strip("\n")},
                by_ai=True,
                accepted=False,
            )
        )
    db.commit()
    return len(kept), len(written) - len(kept)
