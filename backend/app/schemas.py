import re
import uuid
from datetime import UTC, date, datetime
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    computed_field,
)

from app.scoring import GOALS
from app.skills import NAMES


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


class NameUpdate(BaseModel):
    full_name: Annotated[str, _text(120)]


class WorkEntry(BaseModel):
    title: Annotated[str, _text(120)]
    company: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""
    period: Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)] = ""
    summary: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""


class CvDraft(BaseModel):
    """What we read from a CV. The student checks it before anything is saved."""

    full_name: str
    contact_email: str
    phone: str
    city: str
    goal: str | None
    has_degree: bool | None
    education: str
    years_experience: int | None
    about: str
    experience: list[WorkEntry]
    skills: list[str]
    by_ai: bool


class CvRead(BaseModel):
    use_ai: bool = False


class AiOut(BaseModel):
    ready: bool
    # Who receives the text.
    service: str


class StudentUpdate(BaseModel):
    """Only the fields that are sent are changed."""

    goal: Goal | None = None
    leetcode_username: (
        Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9_-]{1,40}$")]
        | None
    ) = None
    visible_to_companies: bool = False
    city: Annotated[str, _text(80)] | None = None
    has_degree: bool | None = None
    years_experience: Annotated[int, Field(ge=0, le=50)] | None = None
    contact_email: (
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
            ),
        ]
        | None
    ) = None
    phone: (
        Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[\d\s()-]{7,25}$")]
        | None
    ) = None
    about: Annotated[str, StringConstraints(strip_whitespace=True, max_length=600)] = ""
    education: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""
    experience: Annotated[list[WorkEntry], Field(max_length=8)] = []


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
    about: str
    hide_names: bool
    ask_reason: bool
    approved_at: datetime | None


class StudentOut(BaseModel):
    goal: Goal | None
    github_username: str | None
    leetcode_username: str | None
    cv: CvOut | None
    visible_to_companies: bool
    city: str | None
    has_degree: bool | None
    years_experience: int | None
    contact_email: str | None
    phone: str | None
    about: str
    education: str
    experience: list[WorkEntry]
    profile_complete: bool
    ready_for_evaluation: bool
    new_updates: int
    # "not_ready" until SkillVerity has its GitHub App.
    private_projects: Literal["not_ready", "off", "on"]


class GitHubLink(BaseModel):
    url: str


class MeOut(BaseModel):
    email: str
    # None until the person has chosen how they will use SkillVerity.
    role: Literal["student", "employer", "admin"] | None
    full_name: str | None
    student: StudentOut | None = None
    company: CompanyOut | None = None
    # False for a teammate, who can decide but not change the company.
    owns_company: bool = False
    # The company that asked this person to join its team, if any.
    team_invite: str | None = None
    # An admin paused this account, so every page is closed.
    paused: bool = False


class EvidenceOut(BaseModel):
    source: Literal["github", "quiz", "leetcode", "cv"]
    title: str
    detail: str
    worked_at: datetime | None
    points: float
    # Only the student sees these lines.
    private: bool = False


class SkillOut(BaseModel):
    skill: str
    github: int
    quiz: int
    leetcode: int
    cv: int
    total: int
    proven: bool
    # How many of the GitHub points come from private projects only.
    private_points: int = 0
    evidence: list[EvidenceOut]


class QuestionCount(BaseModel):
    skill: str
    # Multiple choice questions that students can get.
    ready: int
    by_ai: int
    waiting: int


class WaitingQuestion(BaseModel):
    """For an admin, so with the right answer."""

    id: int
    skill: str
    text: str
    code: str
    right: str
    wrong: list[str]


class QuestionsPage(BaseModel):
    skills: list[QuestionCount]
    waiting: list[WaitingQuestion]
    ai: bool


class QuestionsWritten(BaseModel):
    added: int
    thrown_away: int


class QuizSkill(BaseModel):
    """One skill in the list of quizzes."""

    skill: str
    questions: int
    # What GitHub, the CV and an earlier quiz give now.
    total: int
    proven: bool
    in_goal: bool
    best: int | None
    best_on: datetime | None
    # When the same quiz can be taken again. Empty when it can be taken now.
    again_at: datetime | None


class QuizList(BaseModel):
    skills: list[QuizSkill]
    # The quiz that is still running, if there is one.
    open_id: uuid.UUID | None
    left_today: int
    ai: bool
    ai_service: str


class QuizStart(BaseModel):
    skill: Annotated[str, _text(60)]


class CodeExample(BaseModel):
    given: str
    result: str


class QuizQuestionOut(BaseModel):
    """What the student may see. The right answer is never in it."""

    kind: Literal["choice", "theory", "code"]
    text: str
    code: str = ""
    options: list[str] = []
    # For code: python, javascript, sql, or empty when it is not run.
    language: str = ""
    # The first line of the function to write.
    start: str = ""
    examples: list[CodeExample] = []
    setup: str = ""


class QuizMark(BaseModel):
    kind: Literal["choice", "theory", "code"]
    mark: float | None
    note: str
    missed: list[str] = []


class QuizOut(BaseModel):
    id: uuid.UUID
    skill: str
    status: Literal["open", "marking", "done"]
    # From the clock of the server, because the clock of a phone can be wrong.
    seconds_left: int
    questions: list[QuizQuestionOut]
    answers: dict[str, str]
    percent: int | None
    marks: list[QuizMark]
    # Why the marks are not there yet.
    problem: str = ""


AnswerText = Annotated[str, StringConstraints(max_length=8_000)]


class QuizAnswers(BaseModel):
    answers: Annotated[
        dict[Annotated[str, StringConstraints(pattern=r"^\d{1,2}$")], AnswerText],
        Field(max_length=20),
    ]


class CodeIn(BaseModel):
    question: Annotated[int, Field(ge=0, le=20)]
    code: AnswerText


class CodeCheck(BaseModel):
    passed: bool
    given: str
    expected: str
    got: str


class CodeResult(BaseModel):
    checks: list[CodeCheck]
    printed: str


class PendingEvaluation(BaseModel):
    id: uuid.UUID
    status: Literal["collecting", "review", "failed"]
    problem: str | None
    notes: list[str]
    # Filled while the student checks what was found.
    skills: list[SkillOut]
    removed_skills: list[str]


class ActivityOut(BaseModel):
    day: date
    repository: str
    commits: int


class ScoredEvaluation(BaseModel):
    scored_at: datetime
    overall: int | None
    notes: list[str]
    # What the student changed since, so the scores are out of date.
    # "old" means that the check is from before we could read everything.
    changed: Literal["github", "cv", "old", "private_on", "private_off"] | None
    activity: list[ActivityOut]
    skills: list[SkillOut]
    # The most each source could give at the time of the check.
    source_points: dict[str, int]


class EvaluationsOut(BaseModel):
    """The latest scores stay visible while a newer evaluation is still open."""

    pending: PendingEvaluation | None
    scored: ScoredEvaluation | None


class EvaluationConfirm(BaseModel):
    evaluation_id: uuid.UUID
    removed_skills: Annotated[list[Annotated[str, _text(60)]], Field(max_length=100)] = []


def _skills(values: list[str]) -> list[str]:
    if unknown := [value for value in values if value not in NAMES]:
        raise ValueError(f"We do not know this skill: {unknown[0]}")
    return list(dict.fromkeys(values))


SkillList = Annotated[list[str], Field(max_length=30), AfterValidator(_skills)]


class JobAd(BaseModel):
    text: Annotated[str, _text(20_000)]


class FoundSkills(BaseModel):
    required: list[str]
    preferred: list[str]
    min_years: int | None
    needs_degree: bool


class JobPost(BaseModel):
    title: Annotated[str, _text(160)]
    city: Annotated[str, _text(80)]
    remote: bool = False
    description: Annotated[str, _text(20_000)]
    required_skills: Annotated[SkillList, Field(min_length=1)]
    preferred_skills: SkillList = []
    min_years: Annotated[int, Field(ge=0, le=20)] = 0
    needs_degree: bool = False


class CompanyJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    place: str
    required_skills: list[str]
    preferred_skills: list[str]
    posted_at: datetime
    expires_at: datetime
    closed_at: datetime | None
    hide_names: bool
    counts: dict[str, int] = {}

    @computed_field
    @property
    def open(self) -> bool:
        return self.closed_at is None and self.expires_at > datetime.now(UTC)


class SkillMatch(BaseModel):
    skill: str
    required: bool
    score: int
    proven: bool


class MatchPart(BaseModel):
    name: str
    reason: str
    points: int
    max: int


class MatchOut(BaseModel):
    percent: int
    skills: list[SkillMatch]
    parts: list[MatchPart]


class JobOut(BaseModel):
    id: uuid.UUID
    source: str
    title: str
    company_name: str
    place: str
    employment_type: str | None
    posted_at: datetime
    internship: bool
    match: MatchOut


Stage = Literal["new", "shortlisted", "invited", "hired", "not_selected", "withdrawn"]


class JobDetail(JobOut):
    description: str
    source_url: str | None
    # Empty for jobs posted here, where the student applies inside SkillVerity.
    apply_url: str | None
    about_company: str
    closed: bool
    can_apply: bool
    stage: Stage | None


class JobsOut(BaseModel):
    # False until the student has scores to compare with.
    has_scores: bool
    jobs: list[JobOut]


OpportunityKind = Literal[
    "hackathon", "competition", "internship", "scholarship", "programme", "workshop", "event"
]


class OpportunityIn(BaseModel):
    kind: OpportunityKind
    title: Annotated[str, _text(200)]
    organiser: Annotated[str, _text(160)]
    summary: Annotated[str, StringConstraints(strip_whitespace=True, max_length=600)] = ""
    place: Annotated[str, _text(120)]
    url: Annotated[
        str,
        StringConstraints(max_length=500, pattern=r"^https?://[^\s/@]+\.[^\s/@]+(?:[/?#]\S*)?$"),
    ]
    closes_on: date


class OpportunityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    source: str
    kind: OpportunityKind
    title: str
    organiser: str
    summary: str
    place: str
    url: str
    starts_at: datetime | None
    closes_at: datetime | None


class SourceOut(BaseModel):
    source: str
    ready: bool
    finished_at: datetime | None
    found: int
    problem: str | None
    paused: bool = False
    # Jobs or opportunities from this source that students can see now.
    shown: int = 0


class CompanySettings(BaseModel):
    """Only the fields that are sent are changed."""

    about: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    hide_names: bool = False
    ask_reason: bool = True


class TeamEmail(BaseModel):
    email: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            to_lower=True,
            max_length=254,
            pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
        ),
    ]


class TeamOut(BaseModel):
    # None for the owner, who cannot be removed.
    id: uuid.UUID | None
    name: str | None
    email: str
    owner: bool
    joined: bool


class HideNames(BaseModel):
    hide: bool


class CandidateOut(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    job_title: str
    # "Candidate A" while names are hidden.
    name: str
    names_hidden: bool
    study: str
    experience: str
    city: str
    stage: Stage
    applied_at: datetime
    match: MatchOut


class HistoryOut(BaseModel):
    decision: str
    by: str
    reason: str
    at: datetime


class InterviewOut(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    name: str
    job_title: str
    starts_at: datetime
    place: Literal["online", "office"]
    details: str
    status: Literal["waiting", "accepted", "declined", "another_time", "cancelled"]


class QuestionOut(BaseModel):
    skill: str
    text: str
    covers: list[str]


class CandidateDetail(CandidateOut):
    # Left out while names are hidden, because these can give the person away.
    about: str
    education: str
    work: list[WorkEntry]
    # Only after the company has invited the person.
    contact: list[str]
    proof: list[SkillOut]
    history: list[HistoryOut]
    interview: InterviewOut | None
    question: QuestionOut | None


class DecisionIn(BaseModel):
    decision: Literal["shortlisted", "hired", "not_selected"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class InterviewIn(BaseModel):
    application_id: uuid.UUID
    starts_at: AwareDatetime
    place: Literal["online", "office"]
    details: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class PersonOut(BaseModel):
    id: uuid.UUID
    name: str
    study: str
    city: str
    average: int
    skills: list[SkillMatch]
    state: Literal["invited", "applied"] | None


class PeopleOut(BaseModel):
    people: list[PersonOut]
    cities: list[str]


class JobInviteIn(BaseModel):
    job_id: uuid.UUID
    person_id: uuid.UUID


class DecisionOut(BaseModel):
    at: datetime
    name: str
    job_title: str
    decision: str
    by: str
    names_hidden: bool
    reason: str


class MissingSkill(BaseModel):
    skill: str
    missing: int
    people: int


class ReportOut(BaseModel):
    applied: int
    shortlisted: int
    invited: int
    hired: int
    missing: list[MissingSkill]
    decisions: list[DecisionOut]


class OverviewOut(BaseModel):
    waiting: list[CandidateOut]
    waiting_count: int
    jobs: list[CompanyJobOut]
    interviews_this_week: int
    next_interview: InterviewOut | None
    next_question: QuestionOut | None
    decisions: list[DecisionOut]


class ApplicationOut(BaseModel):
    id: uuid.UUID
    job: JobOut
    stage: Stage
    applied_at: datetime
    history: list[HistoryOut]
    interview: InterviewOut | None


class InviteOut(BaseModel):
    job: JobOut
    invited_at: datetime


class ApplicationsOut(BaseModel):
    applications: list[ApplicationOut]
    invites: list[InviteOut]


class InterviewAnswer(BaseModel):
    answer: Literal["accepted", "declined", "another_time"]


RoadLevel = Literal["basic", "medium", "advanced"]


class RoadmapIn(BaseModel):
    skill: str
    for_myself: bool = False
    # Where to start. Empty: let the score decide.
    level: RoadLevel | None = None


class AskRoadmapIn(BaseModel):
    """A skill that we have no roadmap for."""

    skill: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    for_myself: bool = True
    level: RoadLevel | None = None


class PaceIn(BaseModel):
    skill: str
    hours_a_day: int = Field(ge=1, le=8)


class SkillIn(BaseModel):
    skill: str


class TopicIn(BaseModel):
    step: str = Field(max_length=120)


class StepIn(BaseModel):
    step: str = Field(max_length=120)
    done: bool


class LinkOut(BaseModel):
    kind: Literal["doc", "read", "do", "watch"]
    title: str
    source: str
    url: str
    # Only for videos, and only when they come from YouTube itself.
    views: int | None = None
    likes: int | None = None
    # AI found it in a web search.
    by_ai: bool = False


class NotePart(BaseModel):
    title: str
    text: str
    example: str


class NoteOut(BaseModel):
    """What AI explained about a topic."""

    purpose: str
    # One for each subtopic, and some more subtopics.
    parts: list[NotePart]
    more: list[NotePart]
    mistake: str


class FocusOut(BaseModel):
    step: str
    title: str
    why: str


class AdviceOut(BaseModel):
    """What AI wrote for this student. With a problem, the rest is empty."""

    # AI is still writing.
    making: bool = False
    problem: str = ""
    summary: str = ""
    focus: list[FocusOut] = []
    project_title: str = ""
    project: str = ""
    made_at: datetime


class TopicOut(BaseModel):
    id: str
    title: str
    is_project: bool
    goal: str
    # Why this student can skip it, go faster, or what is new. Empty when there is nothing to say.
    why: str
    hours: int
    done: bool
    # For a project: what it must be able to do.
    subtopics: list[str]
    links: list[LinkOut]
    note: NoteOut | None


class RoadLevelOut(BaseModel):
    name: RoadLevel
    # The student starts after this level, but can still open it.
    before_start: bool
    topics: list[TopicOut]


class NeedOut(BaseModel):
    """Another skill that this one is built on."""

    skill: str
    level: RoadLevel
    score: int
    ready: bool


class RoadmapOut(BaseModel):
    skill: str
    score: int
    for_myself: bool
    hours_a_day: int
    # AI made this roadmap, and an admin checked it or not.
    by_ai: bool
    checked: bool
    # AI is still looking for the links.
    links_coming: bool
    # We have a quiz and a score for this skill.
    measured: bool
    advice: AdviceOut | None
    paid: list[LinkOut]
    start: RoadLevel
    suggested: RoadLevel
    # Why it starts there, and why the skill is worth learning.
    why: list[str]
    needs: list[NeedOut]
    levels: list[RoadLevelOut]


class WantedSkill(BaseModel):
    skill: str
    # The best matching job that asks for it. Empty when it comes from the student's goal.
    job: str


class AskedRoadmap(BaseModel):
    """A roadmap that AI is making for this student, or could not make."""

    asked: str
    # The name of the skill, once the roadmap can be read.
    skill: str | None
    problem: str | None


class RoadmapsOut(BaseModel):
    wanted: list[WantedSkill]
    # Every other skill that is still to prove.
    others: list[str]
    roadmaps: list[RoadmapOut]
    asked: list[AskedRoadmap]
    # Who gets the text when AI is used. Empty: there is no AI.
    ai: str
    links_checked_at: datetime | None


class Quarter(BaseModel):
    year: int
    quarter: int


class TrendOut(BaseModel):
    skill: str
    # One number for every quarter of the page.
    developers: list[int]
    score: int
    # How many of the student's matched jobs name it.
    jobs: int


class TrendsOut(BaseModel):
    quarters: list[Quarter]
    trends: list[TrendOut]
    matched_jobs: int
    checked_at: datetime | None


class PracticeIn(BaseModel):
    skill: str = Field(default="", max_length=40)
    question: int = Field(default=0, ge=0)
    # Answer the follow-up question of an earlier answer instead.
    follow_up_of: uuid.UUID | None = None
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=4000)]
    by_voice: bool = False


class CoveredIn(BaseModel):
    covered: list[str]


class PracticeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    skill: str
    question: str
    by_voice: bool
    by_ai: bool
    covered: list[str]
    missed: list[str]
    follow_up: str
    created_at: datetime


class PracticeSkill(BaseModel):
    skill: str
    questions: list[str]


class PracticePage(BaseModel):
    skills: list[PracticeSkill]
    past: list[PracticeOut]
    ai: bool
    ai_service: str


class ScoreChange(BaseModel):
    skill: str
    before: int
    now: int


class UpdateOut(BaseModel):
    kind: Literal["decision", "invite", "scores"]
    at: datetime
    new: bool = False
    decision: Stage | None = None
    company: str = ""
    job_title: str = ""
    place: str = ""
    job_id: uuid.UUID | None = None
    # The biggest change first. For the first check, every skill starts from 0.
    first: bool = False
    changes: list[ScoreChange] = []


class ShareIn(BaseModel):
    show_city: bool
    show_unproven: bool
    show_other_skills: bool
    show_links: bool
    # Empty: until the student stops it.
    days: Literal[7, 30] | None


class SheetSkill(BaseModel):
    skill: str
    total: int
    proven: bool
    in_goal: bool
    # Public ones only.
    repositories: int
    private_points: int
    cv_lines: int


class SheetOut(BaseModel):
    name: str
    goal: str | None
    city: str | None
    study: str
    overall: int | None
    skills: list[SheetSkill]
    links: list[str]
    scored_at: datetime


class ShareOut(BaseModel):
    # Everything that can be shown. Empty until there are scores.
    sheet: SheetOut | None
    token: str | None
    expires_at: datetime | None
    chosen: ShareIn | None


class AdzunaJob(BaseModel):
    id: str
    title: str
    company: str
    place: str
    summary: str
    url: str
    posted_at: datetime


class AdzunaOut(BaseModel):
    # False until ADZUNA_LIVE is on and the key is in the .env file.
    ready: bool
    jobs: list[AdzunaJob]
    problem: bool = False


class AdminCompanyOut(CompanyOut):
    contact_name: str
    jobs: int


class PersonRow(BaseModel):
    """What an admin sees about an account. Never a CV, a phone number or an answer."""

    id: uuid.UUID
    name: str
    email: str
    role: Literal["student", "employer", "admin"]
    github: bool
    leetcode: bool
    cv: bool
    applied: bool
    joined_at: datetime
    paused: bool


class PeoplePage(BaseModel):
    people: list[PersonRow]
    total: int
    # How many accounts each role has.
    counts: dict[str, int]


class PauseIn(BaseModel):
    paused: bool
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""


class SourceSwitch(BaseModel):
    paused: bool


class JobSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    source: str
    title: str
    company_name: str
    place: str
    required_skills: list[str]
    posted_at: datetime


class RepeatOut(BaseModel):
    first: JobSummary
    second: JobSummary


class RepeatIn(BaseModel):
    first: uuid.UUID
    second: uuid.UUID
    same: bool


class SkillRowOut(BaseModel):
    skill: str
    names: list[str]
    # Added by an admin, so they can be removed again.
    added: list[str]
    open_jobs: int


class WordOut(BaseModel):
    word: str
    jobs: int


class SkillsPage(BaseModel):
    skills: list[SkillRowOut]
    # Technologies that job ads name, and that we do not score.
    words: list[WordOut]


class AliasIn(BaseModel):
    alias: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40)]
    skill: str


class ChangeableRules(BaseModel):
    """The part of the rules that an admin can change."""

    required: int = Field(ge=0, le=100)
    preferred: int = Field(ge=0, le=100)
    experience: int = Field(ge=0, le=100)
    education: int = Field(ge=0, le=100)
    location: int = Field(ge=0, le=100)
    # The share of its points, in percent, that older work keeps.
    after_month: int = Field(ge=0, le=100)
    after_half_year: int = Field(ge=0, le=100)
    after_year: int = Field(ge=0, le=100)


class RulesIn(ChangeableRules):
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]


class RuleVersionOut(BaseModel):
    id: int
    note: str
    by: str
    at: datetime
    rules: ChangeableRules


class ScoringPage(BaseModel):
    current: ChangeableRules
    source_points: dict[str, int]
    proven_from: int
    versions: list[RuleVersionOut]


class ActivityRow(BaseModel):
    id: int
    at: datetime
    action: str
    details: dict[str, Any]
    # Empty for something that was done on the server.
    by: str
    role: str
    company: str


class AdminHome(BaseModel):
    companies_waiting: int
    oldest_company: str
    oldest_since: datetime | None
    repeats: int
    problems: list[SourceOut]
    students: int
    # New students in each of the last twelve weeks, oldest first.
    weeks: list[int]
    connected: int
    proved: int
    applied: int
    shortlisted: int
    sources: list[SourceOut]
    activity: list[ActivityRow]


# --- Roadmaps that AI made, for admins ---


class AiRoadmapRow(BaseModel):
    id: int
    name: str
    status: Literal["writing", "linking", "ready", "failed"]
    problem: str | None
    accepted: bool
    content: str
    created_at: datetime


class ReplacedLink(BaseModel):
    id: int
    topic: str
    old: str
    title: str
    url: str


class AiRoadmapsPage(BaseModel):
    ai: bool
    youtube: bool
    roadmaps: list[AiRoadmapRow]
    replaced: list[ReplacedLink]
    # Pages that are gone and have no replacement yet.
    gone: list[str]
    explained: int
    topics: int


class RoadmapText(BaseModel):
    content: str = Field(max_length=40_000)
