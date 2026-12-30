"""Puts the quiz questions from the folder quiz-questions into the database.

    .venv\\Scripts\\python -m app.load_quiz

The README in that folder explains how a question is written. The old questions are replaced.
Questions that AI wrote and an admin accepted stay.
A quiz that has started keeps its own copy.
"""

import json
import sys
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import ROOT
from app.db import get_engine
from app.models import QuizQuestion
from app.skills import NAMES

FOLDER = ROOT / "quiz-questions"


class WrongQuestion(Exception):
    """Says what is wrong, and where."""


def file_name(skill: str) -> str:
    """Such as "rest-apis.txt" for "REST APIs"."""
    name = skill.lower().replace("#", "sharp").replace("+", "p")
    return name.replace(" ", "-").replace(".", "-") + ".txt"


def _split(text: str) -> list[list[str]]:
    """The lines of each question. A new one starts with "? ", "T " or "C "."""
    blocks: list[list[str]] = []
    for line in text.splitlines():
        if line.startswith(("? ", "T ", "C ")):
            blocks.append([line])
        elif line.strip() and blocks:
            blocks[-1].append(line)
    return blocks


def _marked(lines: list[str], mark: str) -> list[str]:
    return [line[2:].strip() for line in lines if line.startswith(f"{mark} ")]


def _choice(lines: list[str]) -> dict:
    code = [line[2:] if line[1:2] == " " else line[1:] for line in lines if line.startswith("|")]
    right, wrong = _marked(lines, "+"), _marked(lines, "-")
    if len(right) != 1 or len(set(wrong)) != 3 or right[0] in wrong:
        raise WrongQuestion("needs one right answer and three different wrong ones")
    return {"text": lines[0][2:], "code": "\n".join(code), "right": right[0], "wrong": wrong}


def _covers(lines: list[str]) -> list[str]:
    covers = _marked(lines, "*")
    if len(covers) < 3:
        raise WrongQuestion("needs at least three points")
    return covers


def _test(line: str) -> dict:
    given, result = line.split(" -> ")
    return {"given": json.loads(given), "result": json.loads(result)}


def _code(lines: list[str]) -> dict:
    words = lines[0].split()
    text = " ".join(line for line in lines[1:] if line[:2] not in ("* ", "= ", "~ ", "& ", "> "))
    if words[1] == "review":
        return {"mode": "review", "text": text, "covers": _covers(lines)}
    if words[1] == "sql":
        return {
            "mode": "sql",
            "text": text,
            "setup": "\n".join(_marked(lines, "&")),
            "hidden_setup": "\n".join(_marked(lines, "~")),
            "answer": _marked(lines, ">")[0],
        }
    return {
        "mode": "run",
        "text": text,
        "language": words[1],
        "name": words[2],
        "examples": [_test(line) for line in _marked(lines, "=")],
        "hidden": [_test(line) for line in _marked(lines, "~")],
    }


def read_questions(skill: str, text: str) -> list[QuizQuestion]:
    questions = []
    for lines in _split(text):
        try:
            if lines[0].startswith("? "):
                kind, body = "choice", _choice(lines)
            elif lines[0].startswith("T "):
                kind, body = "theory", {"text": lines[0][2:], "covers": _covers(lines)}
            else:
                kind, body = "code", _code(lines)
        except (WrongQuestion, ValueError, IndexError) as error:
            raise WrongQuestion(f"{skill}: {' '.join(lines[:2])[:90]}: {error}") from error
        questions.append(QuizQuestion(skill=skill, kind=kind, body=body))
    return questions


def load(db: Session, folder: Path = FOLDER) -> int:
    """Replaces all questions at once, so a mistake in one file changes nothing."""
    questions = []
    for skill in NAMES:
        path = folder / file_name(skill)
        if path.exists():
            questions += read_questions(skill, path.read_text(encoding="utf-8"))
    db.execute(delete(QuizQuestion).where(~QuizQuestion.by_ai))
    db.add_all(questions)
    db.commit()
    return len(questions)


if __name__ == "__main__":
    if not FOLDER.exists():
        sys.exit(f"There is no folder {FOLDER}.")
    with Session(get_engine()) as session:
        try:
            print(f"Done. {load(session)} questions are in the database.")
        except WrongQuestion as error:
            sys.exit(f"Nothing was changed. {error}")
