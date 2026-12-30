"""The company area. Every endpoint starts from the company of the signed-in person, so nobody
can reach the jobs or candidates of another company."""

import uuid
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from app import hiring
from app.auth import CurrentAccount, Employer
from app.db import DbSession
from app.matching import compare
from app.models import (
    Application,
    Company,
    Decision,
    Interview,
    Job,
    JobInvite,
    Profile,
    TeamMember,
    log_action,
)
from app.schemas import (
    CandidateDetail,
    CandidateOut,
    CompanyOut,
    CompanySettings,
    DecisionIn,
    HideNames,
    InterviewIn,
    InterviewOut,
    JobInviteIn,
    MissingSkill,
    OverviewOut,
    PeopleOut,
    PersonOut,
    ReportOut,
    SkillMatch,
    TeamEmail,
    TeamOut,
)
from app.skills import NAMES

router = APIRouter(prefix="/me/company", tags=["hiring"])

PAKISTAN = ZoneInfo("Asia/Karachi")
RECORD_LIMIT = 200
MAX_TEAM = 20
MAX_AHEAD = timedelta(days=90)


def _own_company(db: DbSession, employer: Profile) -> Company:
    company = hiring.approved_company(db, employer)
    if company.owner_id != employer.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the owner can change this.")
    return company


def _own_job(db: DbSession, company: Company, job_id: uuid.UUID) -> Job:
    job = db.scalar(select(Job).where(Job.id == job_id, Job.company_id == company.id))
    if job is None:
        raise hiring.not_found("job")
    return job


def _names(people: list[hiring.Candidate]) -> dict[uuid.UUID, str]:
    return {person.application.id: person.name for person in people}


def _this_monday(now: datetime) -> datetime:
    today = now.astimezone(PAKISTAN).date()
    return datetime.combine(today - timedelta(days=today.weekday()), time(), PAKISTAN)


@router.get("/overview")
def read_overview(employer: Employer, db: DbSession) -> OverviewOut:
    company = hiring.approved_company(db, employer)
    people = hiring.candidates(db, company, Application.stage != "withdrawn")
    by_id = {person.application.id: person for person in people}
    waiting = hiring.best_first([p for p in people if p.application.stage == "new"])

    now = datetime.now(UTC)
    monday = _this_monday(now)
    next_monday = monday + timedelta(days=7)
    coming = db.scalars(
        select(Interview)
        .where(
            Interview.company_id == company.id,
            Interview.status.in_(hiring.OPEN_INTERVIEW),
            Interview.starts_at >= monday,
        )
        .order_by(Interview.starts_at)
    ).all()
    this_week = [interview for interview in coming if interview.starts_at < next_monday]

    next_interview = None
    next_question = None
    for interview in coming:
        person = by_id.get(interview.application_id)
        # An interview still counts as next until its hour is over.
        if person and interview.starts_at > now - timedelta(hours=1):
            next_interview = hiring.interview_out(interview, person)
            next_question = hiring.question_for(person.fit)
            break

    return OverviewOut(
        waiting=waiting[:5],
        waiting_count=len(waiting),
        jobs=hiring.job_rows(db, company),
        interviews_this_week=len(this_week),
        next_interview=next_interview,
        next_question=next_question,
        decisions=hiring.decision_rows(db, company, _names(people), limit=4),
    )


@router.get("/candidates")
def read_candidates(
    employer: Employer, db: DbSession, job_id: uuid.UUID | None = None
) -> list[CandidateOut]:
    company = hiring.approved_company(db, employer)
    conditions = [Application.stage != "withdrawn"]
    if job_id:
        conditions.append(Job.id == job_id)
    return hiring.best_first(hiring.candidates(db, company, *conditions))


@router.get("/candidates/{application_id}")
def read_candidate(application_id: uuid.UUID, employer: Employer, db: DbSession) -> CandidateDetail:
    company = hiring.approved_company(db, employer)
    person = hiring.find_candidate(db, company, application_id)
    interview = hiring.latest_interview(db, application_id)
    who, hidden = person.profile, person.names_hidden
    invited = person.application.stage in hiring.KNOWN_STAGES
    return CandidateDetail(
        **person.summary().model_dump(),
        about="" if hidden else who.about,
        education="" if hidden else who.education,
        work=[] if hidden else who.experience,
        contact=[item for item in (who.contact_email, who.phone) if item] if invited else [],
        proof=hiring.proof(person),
        history=hiring.history(db, application_id),
        interview=hiring.interview_out(interview, person) if interview else None,
        question=hiring.question_for(person.fit),
    )


ALLOWED_FROM = {
    "shortlisted": ("new", "not_selected"),
    "hired": ("invited",),
    "not_selected": ("new", "shortlisted", "invited"),
}


@router.post("/candidates/{application_id}/decision")
def decide(
    application_id: uuid.UUID, body: DecisionIn, employer: Employer, db: DbSession
) -> CandidateDetail:
    company = hiring.approved_company(db, employer)
    db.scalar(select(Application.id).where(Application.id == application_id).with_for_update())
    person = hiring.find_candidate(db, company, application_id)
    if person.application.stage not in ALLOWED_FROM[body.decision]:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Someone already decided this. Look at the page again."
        )
    if body.decision == "not_selected" and company.ask_reason and not body.reason:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Write a reason for the record first."
        )
    person.application.stage = body.decision
    hiring.record(db, company, person, employer, body.decision, body.reason)
    if body.decision == "not_selected":
        db.execute(
            update(Interview)
            .where(
                Interview.application_id == application_id,
                Interview.status.in_(hiring.OPEN_INTERVIEW),
            )
            .values(status="cancelled")
        )
    db.commit()
    return read_candidate(application_id, employer, db)


@router.put("/jobs/{job_id}/hide-names")
def set_hide_names(
    job_id: uuid.UUID, body: HideNames, employer: Employer, db: DbSession
) -> HideNames:
    company = hiring.approved_company(db, employer)
    job = _own_job(db, company, job_id)
    if job.hide_names != body.hide:
        job.hide_names = body.hide
        log_action(db, employer.id, "job.names_hidden" if body.hide else "job.names_shown", job.id)
        db.commit()
    return body


def _people_we_may_show(db: DbSession, company: Company) -> list[Profile]:
    """Only students who chose to be seen by checked companies."""
    visible = db.scalars(
        select(Profile)
        .where(Profile.role == "student", Profile.visible_to_companies, Profile.paused_at.is_(None))
        .limit(2000)
    ).all()
    # Some of them applied for a job with hidden names. Seeing them here, with the same scores,
    # would give the name away.
    hidden = set()
    for person in hiring.candidates(db, company, Job.hide_names):
        if person.names_hidden:
            hidden.add(person.profile.id)
    return [profile for profile in visible if profile.id not in hidden]


def _states_for_job(db: DbSession, job: Job) -> dict[uuid.UUID, str]:
    """Who was already invited to this job, and who applied."""
    states = {}
    for person in db.scalars(select(JobInvite.profile_id).where(JobInvite.job_id == job.id)):
        states[person] = "invited"
    applied = select(Application.profile_id).where(
        Application.job_id == job.id, Application.stage != "withdrawn"
    )
    for person in db.scalars(applied):
        states[person] = "applied"
    return states


def _is_close(skills: list[SkillMatch]) -> bool:
    """Every skill is proven, or only one is not and something was found for it."""
    missing = [skill for skill in skills if not skill.proven]
    if not missing:
        return True
    return len(missing) == 1 and missing[0].score > 0


@router.get("/people")
def find_people(
    employer: Employer,
    db: DbSession,
    skill: Annotated[list[str], Query(max_length=6)] = [],  # noqa: B006
    city: Annotated[str, Query(max_length=80)] = "",
    job_id: uuid.UUID | None = None,
) -> PeopleOut:
    company = hiring.approved_company(db, employer)
    # dict.fromkeys removes repeated skills and keeps their order.
    wanted = [name for name in dict.fromkeys(skill) if name in NAMES]
    wanted_city = city.strip().lower()
    profiles = _people_we_may_show(db, company)
    evaluations = hiring.latest_evaluations(db, [profile.id for profile in profiles])
    states = _states_for_job(db, _own_job(db, company, job_id)) if job_id else {}

    people = []
    cities = set()
    for profile in profiles:
        evaluation = evaluations.get(profile.id)
        if evaluation is None:
            continue
        own_city = (profile.city or "").strip()
        if own_city:
            cities.add(own_city.title())
        if not wanted or (wanted_city and own_city.lower() != wanted_city):
            continue
        scores = {row.skill: row.total for row in evaluation.scores}
        skills = compare(wanted, scores, required=True)
        if not _is_close(skills):
            continue
        average = sum(item.score for item in skills) / len(skills)
        people.append(
            PersonOut(
                id=profile.id,
                name=profile.full_name,
                study=hiring.study(profile),
                city=profile.city or "City not given",
                average=int(average + 0.5),
                skills=skills,
                state=states.get(profile.id),
            )
        )

    def order(person: PersonOut) -> tuple:
        """Fewest missing skills first, then the highest average, then by name."""
        missing = [item for item in person.skills if not item.proven]
        return len(missing), -person.average, person.name.lower()

    people.sort(key=order)
    return PeopleOut(people=people[:100], cities=sorted(cities))


@router.post("/invites", status_code=status.HTTP_204_NO_CONTENT)
def invite_to_apply(body: JobInviteIn, employer: Employer, db: DbSession) -> None:
    company = hiring.approved_company(db, employer)
    job = _own_job(db, company, body.job_id)
    if job.closed_at or job.expires_at <= datetime.now(UTC):
        raise HTTPException(status.HTTP_409_CONFLICT, "This job is closed.")
    person = db.scalar(
        select(Profile).where(
            Profile.id == body.person_id,
            Profile.role == "student",
            Profile.visible_to_companies,
            Profile.paused_at.is_(None),
        )
    )
    if person is None:
        raise hiring.not_found("person")
    if db.get(JobInvite, (job.id, person.id)) is None:
        db.add(JobInvite(job_id=job.id, profile_id=person.id))
        log_action(db, employer.id, "job.invited", job.id, person=str(person.id))
        db.commit()


@router.get("/interviews")
def read_interviews(employer: Employer, db: DbSession, week: date) -> list[InterviewOut]:
    """The seven days that start on the given date."""
    company = hiring.approved_company(db, employer)
    start = datetime.combine(week, time(), PAKISTAN)
    rows = db.scalars(
        select(Interview)
        .where(
            Interview.company_id == company.id,
            Interview.status.in_(hiring.OPEN_INTERVIEW),
            Interview.starts_at >= start,
            Interview.starts_at < start + timedelta(days=7),
        )
        .order_by(Interview.starts_at)
    ).all()
    people = hiring.candidates(
        db, company, Application.id.in_([row.application_id for row in rows])
    )
    by_id = {person.application.id: person for person in people}
    return [
        hiring.interview_out(row, by_id[row.application_id])
        for row in rows
        if row.application_id in by_id
    ]


@router.post("/interviews", status_code=status.HTTP_201_CREATED)
def invite_to_interview(body: InterviewIn, employer: Employer, db: DbSession) -> InterviewOut:
    company = hiring.approved_company(db, employer)
    now = datetime.now(UTC)
    if not now < body.starts_at < now + MAX_AHEAD:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose a time in the next 90 days."
        )
    local = body.starts_at.astimezone(PAKISTAN)
    if (local.minute, local.second, local.microsecond) != (0, 0, 0):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Interviews start on the hour.")
    db.scalar(select(Application.id).where(Application.id == body.application_id).with_for_update())
    person = hiring.find_candidate(db, company, body.application_id)
    if person.application.stage not in ("shortlisted", "invited"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Put this person on your shortlist first.")
    interview = Interview(
        company_id=company.id,
        application_id=person.application.id,
        starts_at=body.starts_at,
        place=body.place,
        details=body.details,
    )
    db.add(interview)
    hiring.record(db, company, person, employer, "invited", body.reason)
    person.application.stage = "invited"
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        taken = "interviews_one_at_a_time" in str(error.orig)
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "You already have an interview at that time. Choose another one."
            if taken
            else "This person already has an open invitation.",
        ) from error
    return hiring.interview_out(
        interview, hiring.find_candidate(db, company, interview.application_id)
    )


@router.post("/interviews/{interview_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel_interview(interview_id: uuid.UUID, employer: Employer, db: DbSession) -> None:
    company = hiring.approved_company(db, employer)
    interview = db.scalar(
        select(Interview)
        .where(Interview.id == interview_id, Interview.company_id == company.id)
        .with_for_update()
    )
    if interview is None:
        raise hiring.not_found("interview")
    if interview.status in hiring.OPEN_INTERVIEW:
        interview.status = "cancelled"
        log_action(db, employer.id, "interview.cancelled", interview.application_id)
        db.commit()


def _missing_skills(people: list[hiring.Candidate]) -> list[MissingSkill]:
    """The required skills that applicants most often have not proven."""
    asked: Counter[str] = Counter()
    not_proven: Counter[str] = Counter()
    for person in people:
        for skill in person.fit.skills:
            if skill.required:
                asked[skill.skill] += 1
                if not skill.proven:
                    not_proven[skill.skill] += 1

    missing = []
    for name, number in not_proven.items():
        missing.append(MissingSkill(skill=name, missing=number, people=asked[name]))
    # The largest share first, then the largest number, then by name.
    missing.sort(key=lambda item: (-item.missing / item.people, -item.missing, item.skill))
    return missing[:6]


@router.get("/reports")
def read_reports(employer: Employer, db: DbSession, job_id: uuid.UUID | None = None) -> ReportOut:
    company = hiring.approved_company(db, employer)
    # Without a job, the report covers every job of the company.
    only_job, only_decisions = [], []
    if job_id:
        _own_job(db, company, job_id)
        only_job = [Job.id == job_id]
        only_decisions = [Decision.job_id == job_id]
    people = hiring.candidates(db, company, *only_job)

    def reached(decision: str) -> int:
        """People who got this far, also when they were not selected later."""
        return db.scalar(
            select(func.count(Decision.application_id.distinct())).where(
                Decision.company_id == company.id, Decision.decision == decision, *only_decisions
            )
        )

    hired = [person for person in people if person.application.stage == "hired"]
    return ReportOut(
        applied=len(people),
        shortlisted=reached("shortlisted"),
        invited=reached("invited"),
        hired=len(hired),
        missing=_missing_skills(people),
        decisions=hiring.decision_rows(
            db, company, _names(people), *only_decisions, limit=RECORD_LIMIT
        ),
    )


@router.patch("")
def update_company(body: CompanySettings, employer: Employer, db: DbSession) -> CompanyOut:
    company = _own_company(db, employer)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(company, field, value)
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)


@router.get("/team")
def read_team(employer: Employer, db: DbSession) -> list[TeamOut]:
    company = hiring.approved_company(db, employer)
    owner = db.get(Profile, company.owner_id)
    members = db.execute(
        select(TeamMember, Profile.full_name)
        .outerjoin(Profile, Profile.id == TeamMember.profile_id)
        .where(TeamMember.company_id == company.id)
        .order_by(TeamMember.created_at)
    ).all()
    return [
        TeamOut(id=None, name=owner.full_name, email=company.work_email, owner=True, joined=True),
        *(
            TeamOut(
                id=member.id,
                name=name,
                email=member.email,
                owner=False,
                joined=member.profile_id is not None,
            )
            for member, name in members
        ),
    ]


@router.post("/team", status_code=status.HTTP_204_NO_CONTENT)
def add_to_team(body: TeamEmail, employer: Employer, db: DbSession) -> None:
    company = _own_company(db, employer)
    domain = company.work_email.rsplit("@", 1)[-1]
    if body.email.rsplit("@", 1)[-1] != domain:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Use an email that ends in @{domain}."
        )
    known = db.scalars(select(TeamMember.email).where(TeamMember.company_id == company.id)).all()
    if body.email in (company.work_email, *known):
        raise HTTPException(status.HTTP_409_CONFLICT, "This person is already on your team.")
    if len(known) >= MAX_TEAM:
        raise HTTPException(status.HTTP_409_CONFLICT, f"A team can have {MAX_TEAM} people.")
    db.add(TeamMember(company_id=company.id, email=body.email))
    log_action(db, employer.id, "team.invited", company.id)
    db.commit()


@router.delete("/team/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_team(member_id: uuid.UUID, employer: Employer, db: DbSession) -> None:
    company = _own_company(db, employer)
    member = db.scalar(
        select(TeamMember).where(TeamMember.id == member_id, TeamMember.company_id == company.id)
    )
    if member is None:
        raise hiring.not_found("person")
    db.delete(member)
    log_action(db, employer.id, "team.removed", company.id)
    db.commit()


@router.post("/join", status_code=status.HTTP_204_NO_CONTENT)
def join_team(employer: Employer, account: CurrentAccount, db: DbSession) -> None:
    """Accept an invitation that was sent to this person's own email address."""
    if hiring.company_of(db, employer):
        raise HTTPException(status.HTTP_409_CONFLICT, "You already belong to a company.")
    member = db.scalar(
        select(TeamMember)
        .join(Company, Company.id == TeamMember.company_id)
        .where(
            TeamMember.email == account.email,
            TeamMember.profile_id.is_(None),
            Company.status == "approved",
        )
        .order_by(TeamMember.created_at)
        .limit(1)
        .with_for_update(of=TeamMember)
    )
    if member is None:
        raise hiring.not_found("invitation")
    member.profile_id = employer.id
    log_action(db, employer.id, "team.joined", member.company_id)
    db.commit()
