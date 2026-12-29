import re
import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.scoring import GOALS


def _known_goal(value: str) -> str:
    if value not in GOALS:
        raise ValueError("Choose one of the goals.")
    return value


Goal = Annotated[str, AfterValidator(_known_goal)]
CompanyStatus = Literal["pending", "needs_correction", "approved", "rejected"]


def _text(max_length: int):
    return StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)


def _website_host(value: str) -> str:
    host = re.sub(r"^https?://", "", value.strip().lower())
    host = re.split(r"[/?#:]", host, maxsplit=1)[0].removeprefix("www.")
    if not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", host):
        raise ValueError("Enter your website, like company.com.")
    return host


class ProfileCreate(BaseModel):
    # Admin is left out on purpose: see make_admin.py.
    role: Literal["student", "employer"]
    full_name: Annotated[str, _text(120)]


class StudentUpdate(BaseModel):
    """Only the fields that are sent are changed."""

    goal: Goal | None = None
    leetcode_username: (
        Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9_-]{1,40}$")]
        | None
    ) = None
    visible_to_companies: bool = False


class CompanyDetails(BaseModel):
    name: Annotated[str, _text(160)]
    website: Annotated[str, StringConstraints(max_length=255), AfterValidator(_website_host)]
    secp_number: Annotated[str, _text(40)]
    city: Annotated[str, _text(80)]
    # The company really does use a different domain for email.
    different_domain: bool = False


class CompanyDecision(BaseModel):
    decision: Literal["approved", "needs_correction", "rejected"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class CvOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    filename: str
    size_bytes: int
    uploaded_at: datetime


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    website: str
    work_email: str
    secp_number: str
    city: str
    status: CompanyStatus
    review_note: str | None
    updated_at: datetime


class StudentOut(BaseModel):
    goal: Goal | None
    github_username: str | None
    leetcode_username: str | None
    cv: CvOut | None
    visible_to_companies: bool
    profile_complete: bool
    ready_for_evaluation: bool


class MeOut(BaseModel):
    email: str
    # None until the person has chosen how they will use SkillVerity.
    role: Literal["student", "employer", "admin"] | None
    full_name: str | None
    student: StudentOut | None = None
    company: CompanyOut | None = None


class EvidenceOut(BaseModel):
    source: Literal["github", "leetcode", "cv"]
    title: str
    detail: str
    worked_at: datetime | None
    points: float


class SkillOut(BaseModel):
    skill: str
    github: int
    leetcode: int
    cv: int
    total: int
    proven: bool
    evidence: list[EvidenceOut]


class PendingEvaluation(BaseModel):
    id: uuid.UUID
    status: Literal["collecting", "review", "failed"]
    problem: str | None
    notes: list[str]
    # Filled while the student checks what was found.
    skills: list[SkillOut]
    removed_skills: list[str]


class ScoredEvaluation(BaseModel):
    scored_at: datetime
    overall: int | None
    notes: list[str]
    skills: list[SkillOut]


class EvaluationsOut(BaseModel):
    """The latest scores stay visible while a newer evaluation is still open."""

    pending: PendingEvaluation | None
    scored: ScoredEvaluation | None


class EvaluationConfirm(BaseModel):
    evaluation_id: uuid.UUID
    removed_skills: Annotated[list[Annotated[str, _text(60)]], Field(max_length=100)] = []
