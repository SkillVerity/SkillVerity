"""Suggests profile details from a CV. Fixed rules find what they can. AI can fill in the rest
when the student asks for it. Nothing is saved until the student has checked it."""

import re

from pydantic import BaseModel, Field

from app import ai
from app.job_ads import mentions_degree
from app.schemas import CvDraft, WorkEntry
from app.scoring import GOALS
from app.skills import find_skills

CITIES = (
    "Karachi", "Lahore", "Faisalabad", "Rawalpindi", "Islamabad", "Gujranwala", "Peshawar",
    "Multan", "Hyderabad", "Quetta", "Bahawalpur", "Sargodha", "Sialkot", "Sukkur", "Abbottabad",
    "Mardan", "Gujrat", "Sahiwal", "Jhelum", "Wah Cantt", "Okara", "Mirpur", "Muzaffarabad",
)  # fmt: skip
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<!\d)(?:\+?92|0)[\s-]?\(?\d{2,3}\)?(?:[\s-]?\d){7,8}(?!\d)")
_NOT_A_NAME = re.compile(r"curriculum|vitae|resume|résumé|profile|\bcv\b", re.IGNORECASE)
_ABOUT = re.compile(
    r"^(?:professional |career |personal )?(?:summary|profile|objective|about(?: me)?)\s*:?$", re.I
)
_HEADING = re.compile(r"^[A-Z][A-Za-z &/]{2,40}:?$")
_ROLE_WORDS = {
    "Full stack developer": ("full stack", "full-stack", "fullstack", "mern", "web developer"),
    "Data engineer": ("data engineer", "data analyst", "data science", "etl"),
    "Backend developer": ("backend", "back-end", "back end"),
}


def _name(lines: list[str]) -> str:
    for line in lines[:5]:
        words = line.split()
        plain = all(word.replace(".", "").replace("'", "").isalpha() for word in words)
        if 2 <= len(words) <= 4 and plain and not _NOT_A_NAME.search(line):
            return line.title() if line.isupper() else line
    return ""


def _about(lines: list[str]) -> str:
    for number, line in enumerate(lines):
        if _ABOUT.match(line):
            body: list[str] = []
            for following in lines[number + 1 : number + 9]:
                if _HEADING.match(following) and len(following.split()) <= 4:
                    break
                body.append(following)
            return " ".join(body)[:600]
    return ""


def _goal(text: str, skills: set[str]) -> str | None:
    lower = text.lower()
    for goal, words in _ROLE_WORDS.items():
        if any(word in lower for word in words):
            return goal
    share = {goal: len(skills & set(needed)) / len(needed) for goal, needed in GOALS.items()}
    best = max(share, key=share.get)
    return best if share[best] >= 0.5 else None


def by_rules(text: str) -> CvDraft:
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    top = " ".join(lines[:15]).lower()
    skills = find_skills(text)
    email, phone = _EMAIL.search(text), _PHONE.search(text)
    education = next((line for line in lines if mentions_degree(line)), "")
    return CvDraft(
        full_name=_name(lines),
        contact_email=email.group() if email else "",
        phone=" ".join(phone.group().split()) if phone else "",
        city=next((c for c in CITIES if re.search(rf"\b{c.lower()}\b", top)), ""),
        goal=_goal(text, skills),
        has_degree=True if education else None,
        education=education[:200],
        years_experience=None,
        about=_about(lines),
        experience=[],
        skills=sorted(skills),
        by_ai=False,
    )


class AiWork(BaseModel):
    title: str
    company: str
    period: str
    summary: str


class AiCv(BaseModel):
    full_name: str
    contact_email: str
    phone: str
    city: str
    goal: str = Field(description=f"One of: {', '.join(GOALS)}. Empty when none fits.")
    computing_degree: bool = Field(description="Finished or in progress")
    education: str = Field(description="Newest degree, university and year in one line")
    years_of_paid_work: int = Field(description="Full years of paid work. Student projects are 0")
    about: str = Field(description="Two or three plain sentences in the first person")
    experience: list[AiWork] = Field(description="Paid work and internships only, newest first")


INSTRUCTIONS = """You read a CV and fill in a profile form for the person who wrote it.
Copy facts only from the CV. Never guess, improve or add anything. Leave a field empty when the
CV does not say it. Use short, plain English. Keep each work summary to one sentence."""


def by_ai(text: str) -> CvDraft:
    rules = by_rules(text)
    found = ai.ask(INSTRUCTIONS, text[:20_000], AiCv)
    lower = text.lower()

    def in_cv(value: str) -> str:
        """Keep a fact only when the CV really holds it, so nothing invented gets through."""
        return value.strip() if value.strip() and value.strip().lower() in lower else ""

    return CvDraft(
        full_name=(in_cv(found.full_name) or rules.full_name)[:120],
        contact_email=rules.contact_email or in_cv(found.contact_email)[:254],
        phone=(rules.phone or in_cv(found.phone))[:30],
        city=(in_cv(found.city) or rules.city)[:80],
        goal=found.goal if found.goal in GOALS else rules.goal,
        has_degree=found.computing_degree or rules.has_degree,
        education=(found.education.strip() or rules.education)[:200],
        years_experience=min(max(found.years_of_paid_work, 0), 50),
        about=(found.about.strip() or rules.about)[:600],
        experience=[
            WorkEntry(
                title=work.title.strip()[:120],
                company=work.company.strip()[:120],
                period=work.period.strip()[:60],
                summary=work.summary.strip()[:300],
            )
            for work in found.experience[:8]
            if in_cv(work.title) or in_cv(work.company)
        ],
        skills=rules.skills,
        by_ai=True,
    )
