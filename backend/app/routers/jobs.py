import re
import uuid
from datetime import UTC, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.adzuna import find_jobs
from app.auth import Admin, Employer, Student
from app.db import DbSession
from app.hiring import approved_company, job_rows, not_found
from app.job_ads import fingerprint, read_asks
from app.job_sources import LINKS, SITES
from app.matching import match
from app.models import (
    Application,
    AuditLog,
    Company,
    Evaluation,
    Job,
    Opportunity,
    Profile,
    SkillScoreRow,
    SourceRun,
)
from app.schemas import (
    AdzunaOut,
    CompanyJobOut,
    FoundSkills,
    JobAd,
    JobDetail,
    JobOut,
    JobPost,
    JobsOut,
    MatchOut,
    OpportunityIn,
    OpportunityOut,
    SourceOut,
)
from app.trends import SOURCE as TRENDS

router = APIRouter(tags=["jobs"])

SHOWN = 60
INTERNSHIP = re.compile(r"\b(?:intern|interns|internship|internships|trainee)\b", re.I)
OPEN_FOR = timedelta(days=30)
MAX_OPEN_JOBS = 20
PAKISTAN = ZoneInfo("Asia/Karachi")


def is_open():
    return Job.closed_at.is_(None) & (Job.expires_at > datetime.now(UTC))


def latest_scores(db: Session, student: Profile) -> dict[str, int]:
    newest = (
        select(Evaluation.id)
        .where(Evaluation.profile_id == student.id, Evaluation.status == "scored")
        .order_by(Evaluation.created_at.desc())
        .limit(1)
        .scalar_subquery()
    )
    rows = db.execute(
        select(SkillScoreRow.skill, SkillScoreRow.total).where(
            SkillScoreRow.evaluation_id == newest
        )
    )
    return {skill: total for skill, total in rows}


def job_summary(job: Job, fit: MatchOut) -> dict:
    return {
        "id": job.id,
        "source": job.source,
        "title": job.title,
        "company_name": job.company_name,
        "place": job.place,
        "employment_type": job.employment_type,
        "posted_at": job.posted_at,
        "internship": bool(INTERNSHIP.search(f"{job.title} {job.employment_type}")),
        "match": fit,
    }


def matched_jobs(
    db: Session, student: Profile, scores: dict[str, int]
) -> list[tuple[Job, MatchOut]]:
    """Open jobs that ask for something the student has shown, best match first."""
    known = list(scores)
    jobs = db.scalars(
        select(Job)
        .where(
            is_open(),
            or_(Job.required_skills.overlap(known), Job.preferred_skills.overlap(known)),
        )
        .order_by(Job.posted_at.desc())
        .limit(500)
    )
    found = [(job, match(job, student, scores)) for job in jobs]
    found.sort(
        key=lambda pair: (
            -pair[1].percent,
            # For equal matches, the job where the student has shown the most comes first.
            -sum(skill.score for skill in pair[1].skills) / len(pair[1].skills),
            -pair[0].posted_at.timestamp(),
        )
    )
    # Internships are few, so none of them is cut off.
    rest = [pair for pair in found[SHOWN:] if INTERNSHIP.search(pair[0].title)]
    return found[:SHOWN] + rest


@router.get("/me/jobs")
def read_jobs(student: Student, db: DbSession) -> JobsOut:
    scores = latest_scores(db, student)
    if not scores:
        return JobsOut(has_scores=False, jobs=[])
    found = matched_jobs(db, student, scores)
    return JobsOut(has_scores=True, jobs=[JobOut(**job_summary(job, fit)) for job, fit in found])


@router.get("/adzuna")
def read_adzuna(
    country: Literal["gb", "us", "ca", "au", "de", "sg"] = "gb",
    field: Literal["software", "web", "mobile", "data", "internship"] = "software",
    remote: bool = True,
) -> AdzunaOut:
    """No sign-in, because Adzuna allows its jobs only on a public page."""
    return find_jobs(country, field, remote)


@router.get("/me/jobs/{job_id}")
def read_job(job_id: uuid.UUID, student: Student, db: DbSession) -> JobDetail:
    row = db.execute(
        select(Job, Company.about, Application.stage)
        .outerjoin(Company, Company.id == Job.company_id)
        .outerjoin(
            Application, (Application.job_id == Job.id) & (Application.profile_id == student.id)
        )
        .where(Job.id == job_id)
    ).one_or_none()
    if row is None:
        raise not_found("job")
    job, about, stage = row
    scores = latest_scores(db, student)
    closed = job.closed_at is not None or job.expires_at <= datetime.now(UTC)
    return JobDetail(
        **job_summary(job, match(job, student, scores)),
        description=job.description,
        source_url=job.source_url,
        apply_url=job.apply_url,
        about_company=about or "",
        closed=closed,
        can_apply=bool(job.company_id and scores and not closed and stage in (None, "withdrawn")),
        stage=stage,
    )


@router.post("/me/job-ad")
def check_job_ad(body: JobAd, student: Student, db: DbSession) -> MatchOut:
    """Compare a pasted ad with the student's skills. The ad is not saved."""
    asks = read_asks(body.text)
    if not asks.required and not asks.preferred:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "We found no skills we know in this ad. Paste the part that says what the job needs.",
        )
    ad = Job(
        required_skills=asks.required,
        preferred_skills=asks.preferred,
        min_years=asks.min_years,
        needs_degree=asks.needs_degree,
        remote="remote" in body.text.lower(),
        place=student.city
        if student.city and student.city.lower() in body.text.lower()
        else "another place",
    )
    return match(ad, student, latest_scores(db, student))


@router.get("/me/opportunities")
def read_opportunities(_: Student, db: DbSession) -> list[OpportunityOut]:
    rows = db.scalars(
        select(Opportunity)
        .where(or_(Opportunity.closes_at.is_(None), Opportunity.closes_at > datetime.now(UTC)))
        .order_by(
            # Events are many and need no preparation, so they come after everything else.
            Opportunity.kind == "event",
            Opportunity.closes_at.asc().nulls_last(),
            Opportunity.title,
        )
        .limit(200)
    )
    return [OpportunityOut.model_validate(row) for row in rows]


@router.get("/me/company/jobs")
def read_company_jobs(employer: Employer, db: DbSession) -> list[CompanyJobOut]:
    return job_rows(db, approved_company(db, employer))


@router.post("/me/company/jobs/skills")
def find_ad_skills(body: JobAd, _: Employer) -> FoundSkills:
    asks = read_asks(body.text)
    return FoundSkills(
        required=asks.required,
        preferred=asks.preferred,
        min_years=asks.min_years,
        needs_degree=asks.needs_degree,
    )


@router.post("/me/company/jobs", status_code=status.HTTP_201_CREATED)
def post_job(body: JobPost, employer: Employer, db: DbSession) -> CompanyJobOut:
    company = approved_company(db, employer)
    # Lock the company, so two posts at once cannot pass the limit or make a copy.
    db.scalar(select(Company.id).where(Company.id == company.id).with_for_update())
    mark = fingerprint(body.title, company.name)
    open_jobs = db.execute(
        select(Job.fingerprint, Job.place).where(Job.company_id == company.id, is_open())
    ).all()
    place = f"{body.city}, or remote" if body.remote else body.city
    if (mark, place) in [tuple(row) for row in open_jobs]:
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have this job open.")
    if len(open_jobs) >= MAX_OPEN_JOBS:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"You can have {MAX_OPEN_JOBS} open jobs. Close one first."
        )
    job = Job(
        source="skillverity",
        external_id=str(uuid.uuid4()),
        company_id=company.id,
        fingerprint=mark,
        title=body.title,
        company_name=company.name,
        place=place,
        remote=body.remote,
        description=body.description,
        required_skills=body.required_skills,
        preferred_skills=[s for s in body.preferred_skills if s not in body.required_skills],
        min_years=body.min_years,
        needs_degree=body.needs_degree,
        hide_names=company.hide_names,
        expires_at=datetime.now(UTC) + OPEN_FOR,
    )
    db.add(job)
    db.flush()
    db.add(AuditLog(actor_id=employer.id, action="job.posted", entity_id=job.id, details={}))
    db.commit()
    db.refresh(job)
    return CompanyJobOut.model_validate(job)


@router.post("/me/company/jobs/{job_id}/close")
def close_job(job_id: uuid.UUID, employer: Employer, db: DbSession) -> CompanyJobOut:
    company = approved_company(db, employer)
    job = db.scalar(select(Job).where(Job.id == job_id, Job.company_id == company.id))
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This job was not found.")
    if job.closed_at is None:
        job.closed_at = datetime.now(UTC)
        db.add(AuditLog(actor_id=employer.id, action="job.closed", entity_id=job.id, details={}))
        db.commit()
    return CompanyJobOut.model_validate(job)


@router.get("/admin/sources")
def read_sources(_: Admin, db: DbSession) -> list[SourceOut]:
    runs = {run.source: run for run in db.scalars(select(SourceRun))}
    ready = {name: site.is_ready() for name, site in SITES.items()} | {TRENDS: True, LINKS: True}
    return [
        SourceOut(
            source=name,
            ready=is_ready,
            finished_at=runs[name].finished_at if name in runs else None,
            found=runs[name].found if name in runs else 0,
            problem=runs[name].problem if name in runs else None,
        )
        for name, is_ready in ready.items()
    ]


@router.get("/admin/opportunities")
def read_added_opportunities(_: Admin, db: DbSession) -> list[OpportunityOut]:
    rows = db.scalars(
        select(Opportunity).where(Opportunity.source == "admin").order_by(Opportunity.closes_at)
    )
    return [OpportunityOut.model_validate(row) for row in rows]


@router.post("/admin/opportunities", status_code=status.HTTP_201_CREATED)
def add_opportunity(body: OpportunityIn, admin: Admin, db: DbSession) -> OpportunityOut:
    # Open until the end of that day in Pakistan.
    closes_at = datetime.combine(body.closes_on, time(23, 59), PAKISTAN)
    if closes_at < datetime.now(UTC):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose a closing date that has not passed."
        )
    row = Opportunity(
        source="admin",
        external_id=str(uuid.uuid4()),
        closes_at=closes_at,
        **body.model_dump(exclude={"closes_on"}),
    )
    db.add(row)
    db.flush()
    db.add(AuditLog(actor_id=admin.id, action="opportunity.added", entity_id=row.id, details={}))
    db.commit()
    db.refresh(row)
    return OpportunityOut.model_validate(row)


@router.delete("/admin/opportunities/{opportunity_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_opportunity(opportunity_id: uuid.UUID, admin: Admin, db: DbSession) -> None:
    row = db.get(Opportunity, opportunity_id)
    if row is None or row.source != "admin":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This opportunity was not found.")
    db.add(
        AuditLog(
            actor_id=admin.id,
            action="opportunity.removed",
            entity_id=row.id,
            details={"title": row.title},
        )
    )
    db.delete(row)
    db.commit()
