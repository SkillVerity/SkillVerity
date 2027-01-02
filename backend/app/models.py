import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    MetaData,
    String,
    cast,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from sqlalchemy.types import UserDefinedType

# Supabase's public data API only serves the "public" schema, so these tables
# can be reached through this backend and nowhere else.
SCHEMA = "app"


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA)
    type_annotation_map = {
        datetime: DateTime(timezone=True),
        dict[str, Any]: JSONB,
        list[str]: ARRAY(String),
    }


class Vector(UserDefinedType):
    """The list of numbers that pgvector saves, such as [0.1,-0.2]."""

    cache_ok = True

    def __init__(self, size: int) -> None:
        self.size = size

    def get_col_spec(self, **_: Any) -> str:
        return f"extensions.vector({self.size})"

    def bind_processor(self, dialect: Any):
        return lambda numbers: None if numbers is None else str(numbers)

    def bind_expression(self, value: Any):
        return cast(value, self)


class Profile(Base):
    __tablename__ = "profiles"

    # Same id as the Supabase account in auth.users.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    role: Mapped[str]
    full_name: Mapped[str]
    goal: Mapped[str | None]
    leetcode_username: Mapped[str | None]
    # What job matching compares besides skills. Empty until the student fills it in.
    city: Mapped[str | None]
    has_degree: Mapped[bool | None]
    years_experience: Mapped[int | None]
    contact_email: Mapped[str | None]
    phone: Mapped[str | None]
    about: Mapped[str] = mapped_column(server_default="")
    education: Mapped[str] = mapped_column(server_default="")
    # [{title, company, period, summary}], newest first.
    experience: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb")
    )
    visible_to_companies: Mapped[bool] = mapped_column(server_default=text("false"))
    updates_read_at: Mapped[datetime | None]
    # When the student allowed us to read the private repositories they pick on GitHub.
    private_allowed_at: Mapped[datetime | None]
    # An admin stopped this account. Nothing is deleted.
    paused_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class Cv(Base):
    __tablename__ = "cvs"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Profile.id, ondelete="CASCADE"), primary_key=True
    )
    storage_path: Mapped[str]
    filename: Mapped[str]
    size_bytes: Mapped[int]
    uploaded_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Profile.id, ondelete="CASCADE"), unique=True
    )
    work_email: Mapped[str]
    name: Mapped[str]
    website: Mapped[str]
    secp_number: Mapped[str]
    city: Mapped[str]
    status: Mapped[str]
    review_note: Mapped[str | None]
    about: Mapped[str] = mapped_column(server_default="")
    # Fair hiring: what new jobs start with, and whether a refusal needs a reason.
    hide_names: Mapped[bool] = mapped_column(server_default=text("false"))
    ask_reason: Mapped[bool] = mapped_column(server_default=text("true"))
    approved_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(Profile.id, ondelete="SET NULL"))
    action: Mapped[str]
    entity_id: Mapped[uuid.UUID | None]
    details: Mapped[dict[str, Any]] = mapped_column(server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


def log_action(
    db: Session,
    actor: uuid.UUID | None,
    action: str,
    entity: uuid.UUID | None = None,
    **details: Any,
) -> None:
    """Write down who did what. It is saved together with the change itself."""
    db.add(AuditLog(actor_id=actor, action=action, entity_id=entity, details=details))


class Evaluation(Base):
    """One look at a student's work: collecting, then review, then scored (or failed)."""

    __tablename__ = "evaluations"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Profile.id, ondelete="CASCADE"))
    status: Mapped[str]
    # Safe to show to the student.
    problem: Mapped[str | None]
    notes: Mapped[list[str]] = mapped_column(server_default=text("'{}'"))
    # Skills the student said they did not use themselves.
    removed_skills: Mapped[list[str]] = mapped_column(server_default=text("'{}'"))
    # The GitHub account that was read, and its commits: [{day, repository, commits}].
    github_username: Mapped[str | None]
    activity: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb")
    )
    # The rules at the time, so an old score can always be explained.
    rules: Mapped[dict[str, Any] | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    scored_at: Mapped[datetime | None]

    evidence: Mapped[list["EvidenceItem"]] = relationship(
        order_by="EvidenceItem.id", passive_deletes=True
    )
    scores: Mapped[list["SkillScoreRow"]] = relationship(passive_deletes=True)


class EvidenceItem(Base):
    __tablename__ = "evidence"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    evaluation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Evaluation.id, ondelete="CASCADE"))
    skill: Mapped[str]
    source: Mapped[str]
    title: Mapped[str]
    detail: Mapped[str]
    depth: Mapped[float]
    worked_at: Mapped[datetime | None]
    # Companies never see this line, only how many points private work gives.
    private: Mapped[bool] = mapped_column(server_default=text("false"))


class SavedRepository(Base):
    """What we counted in one repository, so that it is read again only after it changed.
    It holds numbers and fingerprints, never code or file names."""

    __tablename__ = "read_repositories"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Profile.id, ondelete="CASCADE"), primary_key=True
    )
    # The number GitHub gave the repository. It stays the same when the name changes.
    github_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str]
    private: Mapped[bool]
    pushed_at: Mapped[str]
    reader: Mapped[int]
    own_commits: Mapped[int]
    commit_days: Mapped[dict[str, int]] = mapped_column(JSONB)
    facts: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    read_at: Mapped[datetime] = mapped_column(server_default=func.now())


class QuizQuestion(Base):
    """One question of the quizzes. The right answer is in the body, so it never leaves the API."""

    __tablename__ = "quiz_questions"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    skill: Mapped[str]
    # choice, theory or code
    kind: Mapped[str]
    body: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # AI wrote it. Students get it only after an admin accepted it.
    by_ai: Mapped[bool] = mapped_column(server_default=text("false"))
    accepted: Mapped[bool] = mapped_column(server_default=text("true"))


class Quiz(Base):
    """One try of a student at the quiz of a skill."""

    __tablename__ = "quizzes"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Profile.id, ondelete="CASCADE"))
    skill: Mapped[str]
    # open, marking (the answers are in, the marks are not) or done
    status: Mapped[str] = mapped_column(server_default="open")
    # A copy, so that a quiz stays the same when the questions change.
    questions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    # {"0": "the chosen answer", "8": "some text"}
    answers: Mapped[dict[str, str]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    result: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB(none_as_null=True))
    percent: Mapped[int | None]
    started_at: Mapped[datetime] = mapped_column(server_default=func.now())
    ends_at: Mapped[datetime]
    finished_at: Mapped[datetime | None]


class SkillScoreRow(Base):
    __tablename__ = "skill_scores"

    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Evaluation.id, ondelete="CASCADE"), primary_key=True
    )
    skill: Mapped[str] = mapped_column(primary_key=True)
    github: Mapped[int]
    quiz: Mapped[int] = mapped_column(server_default="0")
    leetcode: Mapped[int]
    cv: Mapped[int]
    total: Mapped[int]


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    # "skillverity" when a company posted it here, or the site it came from.
    source: Mapped[str]
    external_id: Mapped[str]
    company_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(Company.id, ondelete="CASCADE"))
    # The same for one job on two sites, so it is only shown once.
    fingerprint: Mapped[str]
    title: Mapped[str]
    company_name: Mapped[str]
    place: Mapped[str]
    remote: Mapped[bool] = mapped_column(server_default=text("false"))
    employment_type: Mapped[str | None]
    # Long, and only one page shows it, so lists do not load it.
    description: Mapped[str] = mapped_column(deferred=True)
    # The meaning of the job as numbers, for "Similar jobs". See similar_jobs.py.
    embedding: Mapped[list[float] | None] = mapped_column(Vector(256), deferred=True)
    source_url: Mapped[str | None]
    # Empty for jobs posted here: students apply inside SkillVerity.
    apply_url: Mapped[str | None]
    required_skills: Mapped[list[str]]
    preferred_skills: Mapped[list[str]] = mapped_column(server_default=text("'{}'"))
    min_years: Mapped[int | None]
    needs_degree: Mapped[bool] = mapped_column(server_default=text("false"))
    hide_names: Mapped[bool] = mapped_column(server_default=text("false"))
    posted_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]
    closed_at: Mapped[datetime | None]
    seen_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Opportunity(Base):
    __tablename__ = "opportunities"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    # "admin" when someone at SkillVerity added it by hand.
    source: Mapped[str]
    external_id: Mapped[str]
    kind: Mapped[str]
    title: Mapped[str]
    organiser: Mapped[str]
    summary: Mapped[str] = mapped_column(server_default="")
    place: Mapped[str]
    url: Mapped[str]
    starts_at: Mapped[datetime | None]
    closes_at: Mapped[datetime | None]
    seen_at: Mapped[datetime] = mapped_column(server_default=func.now())


class SourceRun(Base):
    __tablename__ = "source_runs"

    source: Mapped[str] = mapped_column(primary_key=True)
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]
    found: Mapped[int] = mapped_column(server_default=text("0"))
    problem: Mapped[str | None]
    paused: Mapped[bool] = mapped_column(server_default=text("false"))


class TeamMember(Base):
    """Someone who decides together with the owner. No profile yet means not accepted."""

    __tablename__ = "team_members"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Company.id, ondelete="CASCADE"))
    email: Mapped[str]
    profile_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(Profile.id, ondelete="CASCADE"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Job.id, ondelete="CASCADE"))
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Profile.id, ondelete="CASCADE"))
    number: Mapped[int]
    stage: Mapped[str] = mapped_column(server_default="new")
    applied_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Decision(Base):
    """The record of who decided what. The database refuses to change a saved decision."""

    __tablename__ = "decisions"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Company.id, ondelete="CASCADE"))
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(Job.id, ondelete="SET NULL"))
    application_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(Application.id, ondelete="SET NULL")
    )
    job_title: Mapped[str]
    decision: Mapped[str]
    decided_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(Profile.id, ondelete="SET NULL")
    )
    decided_by_name: Mapped[str]
    names_hidden: Mapped[bool]
    reason: Mapped[str] = mapped_column(server_default="")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Company.id, ondelete="CASCADE"))
    application_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Application.id, ondelete="CASCADE")
    )
    starts_at: Mapped[datetime]
    place: Mapped[str]
    details: Mapped[str] = mapped_column(server_default="")
    status: Mapped[str] = mapped_column(server_default="waiting")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class JobInvite(Base):
    """A company asked a student who can be found to look at a job."""

    __tablename__ = "job_invites"

    job_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Job.id, ondelete="CASCADE"), primary_key=True
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Profile.id, ondelete="CASCADE"), primary_key=True
    )
    dismissed: Mapped[bool] = mapped_column(server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Roadmap(Base):
    __tablename__ = "roadmaps"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Profile.id, ondelete="CASCADE"), primary_key=True
    )
    skill: Mapped[str] = mapped_column(primary_key=True)
    # The student chose it, instead of a job that asks for it.
    for_myself: Mapped[bool] = mapped_column(server_default=text("false"))
    # Only for the estimate of how long it takes.
    hours_a_day: Mapped[int] = mapped_column(server_default=text("2"))
    # Where the student chose to start. Empty: follow the score.
    level: Mapped[str | None]
    # What AI wrote for this student, after they asked for it.
    advice: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class AiRoadmap(Base):
    """A roadmap for a skill that our own files do not have. Everyone can use it once it is made."""

    __tablename__ = "ai_roadmaps"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    # What the student typed, in small letters.
    asked: Mapped[str]
    asked_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(Profile.id, ondelete="SET NULL"))
    for_myself: Mapped[bool]
    level: Mapped[str | None]
    # writing, linking (it can be used, the links are still coming), ready or failed
    status: Mapped[str] = mapped_column(server_default=text("'writing'"))
    problem: Mapped[str | None]
    skill: Mapped[str | None] = mapped_column(unique=True)
    # In the form of the files in roadmap_files.
    content: Mapped[str] = mapped_column(server_default=text("''"))
    # An admin checked it.
    accepted: Mapped[bool] = mapped_column(server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class LinkFact(Base):
    """What we know about a link in a roadmap. The figures come from YouTube."""

    __tablename__ = "link_facts"

    url: Mapped[str] = mapped_column(primary_key=True)
    gone: Mapped[bool] = mapped_column(server_default=text("false"))
    views: Mapped[int | None] = mapped_column(BigInteger)
    likes: Mapped[int | None] = mapped_column(BigInteger)
    checked_at: Mapped[datetime] = mapped_column(server_default=func.now())


class FoundLink(Base):
    """A link that was found later: a new video, or a page that replaces a broken one."""

    __tablename__ = "found_links"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    step: Mapped[str]
    kind: Mapped[str]
    title: Mapped[str]
    source: Mapped[str]
    url: Mapped[str]
    instead_of: Mapped[str | None]
    found_at: Mapped[datetime] = mapped_column(server_default=func.now())


class TopicNote(Base):
    """AI explains the subtopics of one topic. It is written once, for everyone."""

    __tablename__ = "topic_notes"

    step: Mapped[str] = mapped_column(primary_key=True)
    body: Mapped[dict[str, Any]] = mapped_column(JSONB)
    made_at: Mapped[datetime] = mapped_column(server_default=func.now())


class FinishedStep(Base):
    __tablename__ = "finished_steps"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Profile.id, ondelete="CASCADE"), primary_key=True
    )
    # The id of a topic or project, such as "docker/basic/keep-the-data".
    step: Mapped[str] = mapped_column(primary_key=True)
    finished_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Trend(Base):
    """How many developers in Pakistan pushed code in a technology in one quarter."""

    __tablename__ = "trends"

    skill: Mapped[str] = mapped_column(primary_key=True)
    year: Mapped[int] = mapped_column(primary_key=True)
    quarter: Mapped[int] = mapped_column(primary_key=True)
    developers: Mapped[int]


class PracticeAnswer(Base):
    __tablename__ = "practice_answers"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Profile.id, ondelete="CASCADE"))
    skill: Mapped[str]
    question: Mapped[str]
    answer: Mapped[str]
    by_voice: Mapped[bool] = mapped_column(server_default=text("false"))
    # False when the student compared the answer with the points.
    by_ai: Mapped[bool]
    covered: Mapped[list[str]]
    missed: Mapped[list[str]]
    follow_up: Mapped[str] = mapped_column(server_default="")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class SharedPage(Base):
    """The page with scores that a student shares. Whoever has the link can read it."""

    __tablename__ = "shared_pages"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Profile.id, ondelete="CASCADE"), primary_key=True
    )
    token: Mapped[str] = mapped_column(unique=True)
    show_city: Mapped[bool]
    show_unproven: Mapped[bool]
    show_other_skills: Mapped[bool]
    show_links: Mapped[bool]
    days: Mapped[int | None]
    expires_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class RuleVersion(Base):
    """Scoring rules that an admin saved. The newest one is in use."""

    __tablename__ = "rule_versions"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    # {"match": {...}, "recency": [...]}
    rules: Mapped[dict[str, Any]]
    note: Mapped[str]
    created_by_name: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class SkillAlias(Base):
    """Another way to write a skill, added by an admin."""

    __tablename__ = "skill_aliases"

    alias: Mapped[str] = mapped_column(primary_key=True)
    skill: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
