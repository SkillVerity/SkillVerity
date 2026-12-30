"""What companies see and decide. A person always makes the decision: this code only sorts by
the fixed match rules and keeps the record."""

import uuid
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.evaluation import as_evidence, counted, points_from_private
from app.matching import match
from app.models import (
    Application,
    Company,
    Decision,
    Evaluation,
    Interview,
    Job,
    Profile,
    TeamMember,
)
from app.questions import first_question
from app.schemas import (
    CandidateOut,
    CompanyJobOut,
    DecisionOut,
    EvidenceOut,
    HistoryOut,
    InterviewOut,
    MatchOut,
    QuestionOut,
    SkillOut,
)
from app.scoring import RULES, points

DELETED = "Deleted account"
# From this stage on the company has asked to meet the person, so the name is shown.
KNOWN_STAGES = ("invited", "hired")
OPEN_INTERVIEW = ("waiting", "accepted")


def company_of(db: Session, employer: Profile) -> Company | None:
    """The company this person owns or decides for."""
    member_of = select(TeamMember.company_id).where(TeamMember.profile_id == employer.id)
    return db.scalar(
        select(Company).where(or_(Company.owner_id == employer.id, Company.id.in_(member_of)))
    )


def approved_company(db: Session, employer: Profile) -> Company:
    company = company_of(db, employer)
    if company is None or company.status != "approved":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "This opens once we have checked your company."
        )
    return company


def not_found(what: str) -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, f"This {what} was not found.")


def study(profile: Profile) -> str:
    if profile.has_degree is None:
        return "Study not given"
    return "Computing degree" if profile.has_degree else "No computing degree"


def experience(profile: Profile) -> str:
    years = profile.years_experience or 0
    return f"{years} {'year' if years == 1 else 'years'} of work" if years else "Fresh graduate"


def candidate_letter(number: int) -> str:
    """1 is A, 26 is Z, 27 is AA."""
    letters = ""
    while number:
        number, rest = divmod(number - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def latest_evaluations(db: Session, people: Iterable[uuid.UUID]) -> dict[uuid.UUID, Evaluation]:
    """Each person's newest scores, with the evidence behind them."""
    rows = db.scalars(
        select(Evaluation)
        .distinct(Evaluation.profile_id)
        .where(Evaluation.profile_id.in_(set(people)), Evaluation.status == "scored")
        .order_by(Evaluation.profile_id, Evaluation.created_at.desc())
        .options(selectinload(Evaluation.scores), selectinload(Evaluation.evidence))
    )
    return {row.profile_id: row for row in rows}


@dataclass(frozen=True)
class Candidate:
    application: Application
    job: Job
    profile: Profile
    evaluation: Evaluation | None
    names_hidden: bool

    @property
    def name(self) -> str:
        if self.names_hidden:
            return f"Candidate {candidate_letter(self.application.number)}"
        return self.profile.full_name

    @property
    def fit(self) -> MatchOut:
        scores = {row.skill: row.total for row in self.evaluation.scores} if self.evaluation else {}
        return match(self.job, self.profile, scores)

    def summary(self) -> CandidateOut:
        return CandidateOut(
            id=self.application.id,
            job_id=self.job.id,
            job_title=self.job.title,
            name=self.name,
            names_hidden=self.names_hidden,
            study=study(self.profile),
            experience=experience(self.profile),
            city=self.profile.city or "City not given",
            stage=self.application.stage,
            applied_at=self.application.applied_at,
            match=self.fit,
        )


def candidates(db: Session, company: Company, *conditions) -> list[Candidate]:
    rows = db.execute(
        select(Application, Job, Profile)
        .join(Job, Job.id == Application.job_id)
        .join(Profile, Profile.id == Application.profile_id)
        .where(Job.company_id == company.id, Profile.paused_at.is_(None), *conditions)
    ).all()
    met = set(
        db.scalars(select(Interview.application_id).where(Interview.company_id == company.id))
    )
    evaluations = latest_evaluations(db, (profile.id for _, _, profile in rows))
    return [
        Candidate(
            application,
            job,
            profile,
            evaluations.get(profile.id),
            names_hidden=job.hide_names
            and application.stage not in KNOWN_STAGES
            and application.id not in met,
        )
        for application, job, profile in rows
    ]


def best_first(people: list[Candidate]) -> list[CandidateOut]:
    """The same order for everyone: the match, then the average score, then who applied first."""

    def average(person: CandidateOut) -> float:
        return sum(skill.score for skill in person.match.skills) / len(person.match.skills)

    return sorted(
        (person.summary() for person in people),
        key=lambda person: (-person.match.percent, -average(person), person.applied_at),
    )


def find_candidate(db: Session, company: Company, application_id: uuid.UUID) -> Candidate:
    found = candidates(db, company, Application.id == application_id)
    if not found or found[0].application.stage == "withdrawn":
        raise not_found("candidate")
    return found[0]


def proof(person: Candidate) -> list[SkillOut]:
    """The evidence for each skill the job asks for. While names are hidden, project names and
    CV lines are left out too, because they can give the person away.

    A private project is never sent, only how many points private work gives."""
    evaluation = person.evaluation
    if evaluation is None:
        scores, evidence, rules = {}, [], RULES
    else:
        # The rules of that time, so that the points still add up.
        rules = evaluation.rules or RULES
        scores = {row.skill: row for row in evaluation.scores}
        evidence = counted(evaluation)

    # Collect the evidence of each skill.
    shown: dict[str, list[EvidenceOut]] = defaultdict(list)
    other_names: dict[str, str] = {}
    for item in evidence:
        if item.private:
            continue
        title = item.title
        if person.names_hidden and item.source == "cv":
            title = "A line in the CV"
        elif person.names_hidden:
            # The same project gets the same new name every time: "Project 1", "Project 2".
            if title not in other_names:
                other_names[title] = f"Project {len(other_names) + 1}"
            title = other_names[title]
        shown[item.skill].append(
            EvidenceOut(
                source=item.source,
                title=title,
                detail=item.detail,
                worked_at=item.worked_at,
                points=round(points(as_evidence(item), evaluation.scored_at, rules), 1),
            )
        )

    # Put it beside the skills the job asks for.
    result = []
    for skill in person.fit.skills:
        row = scores.get(skill.skill)
        private = 0
        if row:
            private = points_from_private(evaluation, skill.skill, row.github, evaluation.scored_at)
        result.append(
            SkillOut(
                skill=skill.skill,
                github=row.github if row else 0,
                quiz=row.quiz if row else 0,
                leetcode=row.leetcode if row else 0,
                cv=row.cv if row else 0,
                total=skill.score,
                proven=skill.proven,
                private_points=private,
                evidence=shown[skill.skill] if row else [],
            )
        )
    return result


def question_for(fit: MatchOut) -> QuestionOut | None:
    """A question about the weakest skill the job needs, where talking helps the most."""
    needed = [skill for skill in fit.skills if skill.required]
    if not needed:
        return None
    weakest = min(needed, key=lambda skill: skill.score).skill
    question = first_question(weakest)
    return QuestionOut(skill=weakest, text=question.text, covers=list(question.covers))


def record(
    db: Session, company: Company, person: Candidate, by: Profile, decision: str, reason: str
) -> None:
    db.add(
        Decision(
            company_id=company.id,
            job_id=person.job.id,
            application_id=person.application.id,
            job_title=person.job.title,
            decision=decision,
            decided_by=by.id,
            decided_by_name=by.full_name,
            names_hidden=person.names_hidden,
            reason=reason,
        )
    )


def history(db: Session, application_id: uuid.UUID) -> list[HistoryOut]:
    rows = db.scalars(
        select(Decision)
        .where(Decision.application_id == application_id)
        .order_by(Decision.id.desc())
    )
    return [
        HistoryOut(
            decision=row.decision, by=row.decided_by_name, reason=row.reason, at=row.created_at
        )
        for row in rows
    ]


def decision_rows(
    db: Session, company: Company, people: dict[uuid.UUID, str], *conditions, limit: int
) -> list[DecisionOut]:
    rows = db.scalars(
        select(Decision)
        .where(Decision.company_id == company.id, *conditions)
        .order_by(Decision.id.desc())
        .limit(limit)
    )
    return [
        DecisionOut(
            at=row.created_at,
            name=people.get(row.application_id, DELETED),
            job_title=row.job_title,
            decision=row.decision,
            by=row.decided_by_name,
            names_hidden=row.names_hidden,
            reason=row.reason,
        )
        for row in rows
    ]


def job_rows(db: Session, company: Company) -> list[CompanyJobOut]:
    counts: dict[uuid.UUID, Counter[str]] = defaultdict(Counter)
    for job_id, stage, number in db.execute(
        select(Application.job_id, Application.stage, func.count())
        .join(Job, Job.id == Application.job_id)
        .where(Job.company_id == company.id)
        .group_by(Application.job_id, Application.stage)
    ):
        counts[job_id][stage] = number
    jobs = db.scalars(
        select(Job).where(Job.company_id == company.id).order_by(Job.posted_at.desc()).limit(200)
    )
    return [
        CompanyJobOut.model_validate(job).model_copy(update={"counts": dict(counts[job.id])})
        for job in jobs
    ]


def interview_out(interview: Interview, person: Candidate) -> InterviewOut:
    return InterviewOut(
        id=interview.id,
        application_id=interview.application_id,
        name=person.name,
        job_title=person.job.title,
        starts_at=interview.starts_at,
        place=interview.place,
        details=interview.details,
        status=interview.status,
    )


def latest_interview(db: Session, application_id: uuid.UUID) -> Interview | None:
    return db.scalar(
        select(Interview)
        .where(Interview.application_id == application_id, Interview.status != "cancelled")
        .order_by(Interview.created_at.desc())
        .limit(1)
    )
