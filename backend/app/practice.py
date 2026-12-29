"""Practice interviews. AI compares an answer with the points a good answer covers.

The questions and the points are our own, from questions.py. Practice never changes a score.
"""

from pydantic import BaseModel

from app import ai

INSTRUCTIONS = """You give a student feedback on one practice interview answer.
You get the question, a numbered list of points a good answer covers, and the student's answer.
"covered": the numbers of the points the answer really explains, in any words. A point that is only
hinted at, or is explained wrongly, is not covered. Do not be generous.
"follow_up": one short interview question in plain English about the most important missing point,
without giving its answer away. Leave it empty when every point is covered."""


class AiFeedback(BaseModel):
    covered: list[int]
    follow_up: str


def compare(question: str, covers: list[str], answer: str) -> tuple[list[int], str]:
    """The points that were covered, counted from 0, and a follow-up question."""
    points = "\n".join(f"{number}. {point}" for number, point in enumerate(covers, 1))
    found = ai.ask(
        INSTRUCTIONS,
        f"Question:\n{question}\n\nPoints:\n{points}\n\nStudent's answer:\n{answer}",
        AiFeedback,
    )
    covered = sorted({number - 1 for number in found.covered if 1 <= number <= len(covers)})
    return covered, "" if len(covered) == len(covers) else found.follow_up.strip()[:300]
