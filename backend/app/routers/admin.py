"""The admin screens. Every address starts with a check that the person is an admin."""

import threading
import uuid
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import column, delete, func, or_, select, table
from sqlalchemy.dialects.postgresql import insert

from app import admin as service
from app.auth import Admin
from app.db import DbSession
from app.job_sources import SITES, collect
from app.make_admin import make_admin
from app.models import (
    Application,
    Company,
    Cv,
    Decision,
    Evaluation,
    Job,
    Opportunity,
    Profile,
    RuleVersion,
    SkillAlias,
    SkillScoreRow,
    SourceRun,
    log_action,
)
from app.schemas import (
    ActivityRow,
    AdminCompanyOut,
    AdminHome,
    AliasIn,
    CompanyDecision,
    CompanyOut,
    CompanyStatus,
    JobSummary,
    OpportunityIn,
    OpportunityOut,
    PauseIn,
    PeoplePage,
    PersonRow,
    RepeatIn,
    RepeatOut,
    RulesIn,
    RuleVersionOut,
    ScoringPage,
    SkillRowOut,
    SkillsPage,
    SourceOut,
    SourceSwitch,
    TeamEmail,
    WordOut,
)
from app.scoring import RULES
from app.skills import NAMES, is_known
from app.students import GITHUB_USERNAME

router = APIRouter(prefix="/admin", tags=["admin"])

PAKISTAN = ZoneInfo("Asia/Karachi")
PEOPLE_ON_A_PAGE = 20
# Supabase keeps the email addresses in its own table.
USERS = table("users", column("id"), column("email"), schema="auth")


def _wrong(message: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, message)


# --- Home ---


@router.get("/home")
def read_home(_: Admin, db: DbSession) -> AdminHome:
    waiting = db.scalars(
        select(Company).where(Company.status == "pending").order_by(Company.updated_at)
    ).all()
    sources = service.source_rows(db)

    def count_students(*steps) -> int:
        """How many students got this far."""
        return db.scalar(select(func.count()).where(Profile.role == "student", *steps))

    has_proof = select(Evaluation.profile_id).join(
        SkillScoreRow, SkillScoreRow.evaluation_id == Evaluation.id
    )
    applied = select(Application.profile_id)
    shortlisted = applied.join(Decision, Decision.application_id == Application.id)
    return AdminHome(
        companies_waiting=len(waiting),
        oldest_company=waiting[0].name if waiting else "",
        oldest_since=waiting[0].updated_at if waiting else None,
        repeats=len(service.possible_repeats(db)),
        problems=[source for source in sources if source.problem],
        students=count_students(),
        weeks=service.students_per_week(db),
        connected=count_students(GITHUB_USERNAME.is_not(None)),
        proved=count_students(
            Profile.id.in_(has_proof.where(SkillScoreRow.total >= RULES["proven_from"]))
        ),
        applied=count_students(Profile.id.in_(applied)),
        shortlisted=count_students(
            Profile.id.in_(shortlisted.where(Decision.decision == "shortlisted"))
        ),
        sources=sources,
        activity=service.activity_rows(db, limit=5),
    )


# --- Companies ---


@router.get("/companies")
def list_companies(
    _: Admin, db: DbSession, status: CompanyStatus | None = None
) -> list[AdminCompanyOut]:
    jobs = select(func.count()).where(Job.company_id == Company.id).scalar_subquery()
    query = (
        select(Company, Profile.full_name, jobs)
        .join(Profile, Profile.id == Company.owner_id)
        # The ones that wait come first, and the longest wait before the others.
        .order_by(Company.status != "pending", Company.updated_at)
        .limit(200)
    )
    if status:
        query = query.where(Company.status == status)
    rows = []
    for company, contact, number in db.execute(query):
        details = CompanyOut.model_validate(company).model_dump()
        rows.append(AdminCompanyOut(**details, contact_name=contact, jobs=number))
    return rows


@router.post("/companies/{company_id}/decision")
def decide_company(
    company_id: uuid.UUID, body: CompanyDecision, admin: Admin, db: DbSession
) -> CompanyOut:
    if body.decision != "approved" and not body.note:
        raise _wrong("Write a note so the company knows why.")
    company = db.scalar(select(Company).where(Company.id == company_id).with_for_update())
    if company is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This company was not found.")
    if company.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "This company was already decided.")
    company.status = body.decision
    company.review_note = body.note or None
    if body.decision == "approved":
        company.approved_at = datetime.now(UTC)
    log_action(
        db, admin.id, f"company.{body.decision}", company.id, name=company.name, note=body.note
    )
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)


# --- People ---


@router.get("/people")
def read_people(
    _: Admin,
    db: DbSession,
    role: Literal["student", "employer", "admin"] | None = None,
    q: Annotated[str, Query(max_length=80)] = "",
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> PeoplePage:
    counts = dict(db.execute(select(Profile.role, func.count()).group_by(Profile.role)).all())
    conditions = []
    if role:
        conditions.append(Profile.role == role)
    if q.strip():
        # autoescape: a % or _ in the search is only a letter, not a wildcard.
        word = q.strip()
        conditions.append(
            or_(
                Profile.full_name.icontains(word, autoescape=True),
                USERS.c.email.icontains(word, autoescape=True),
            )
        )
    people = select(Profile).join(USERS, USERS.c.id == Profile.id).where(*conditions)
    total = db.scalar(select(func.count()).select_from(people.subquery()))
    applied = select(Application.id).where(Application.profile_id == Profile.id).exists()
    rows = db.execute(
        people.add_columns(USERS.c.email, GITHUB_USERNAME, Cv.profile_id, applied)
        .outerjoin(Cv, Cv.profile_id == Profile.id)
        .order_by(Profile.created_at.desc())
        .limit(PEOPLE_ON_A_PAGE)
        .offset((page - 1) * PEOPLE_ON_A_PAGE)
    )
    found = []
    for profile, email, github, cv, has_applied in rows:
        found.append(
            PersonRow(
                id=profile.id,
                name=profile.full_name,
                email=email,
                role=profile.role,
                github=github is not None,
                leetcode=bool(profile.leetcode_username),
                cv=cv is not None,
                applied=has_applied,
                joined_at=profile.created_at,
                paused=profile.paused_at is not None,
            )
        )
    return PeoplePage(people=found, total=total, counts=counts)


@router.put("/people/{person_id}/pause", status_code=status.HTTP_204_NO_CONTENT)
def pause_account(person_id: uuid.UUID, body: PauseIn, admin: Admin, db: DbSession) -> None:
    """Stops an account, or opens it again. Nothing is deleted."""
    if person_id == admin.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "You cannot pause your own account.")
    if body.paused and not body.reason:
        raise _wrong("Write a reason, so other admins know why.")
    person = db.get(Profile, person_id)
    if person is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This person was not found.")
    person.paused_at = datetime.now(UTC) if body.paused else None
    action = "account.paused" if body.paused else "account.opened"
    log_action(db, admin.id, action, person.id, role=person.role, reason=body.reason)
    db.commit()


@router.post("/admins", status_code=status.HTTP_204_NO_CONTENT)
def add_admin(body: TeamEmail, admin: Admin, db: DbSession) -> None:
    """Gives an account that already exists the admin role."""
    if not make_admin(db, body.email, by=admin.id):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "No confirmed account uses this email. Ask them to sign up on the website first.",
        )


# --- Job sources ---


@router.get("/sources")
def read_sources(_: Admin, db: DbSession) -> list[SourceOut]:
    return service.source_rows(db)


@router.get("/jobs-by-day")
def read_jobs_by_day(_: Admin, db: DbSession) -> dict[date, int]:
    """The open jobs, by the day they were posted, for the last thirty days."""
    today = datetime.now(PAKISTAN).date()
    counts = {today - timedelta(days=ago): 0 for ago in range(29, -1, -1)}
    for posted_at in db.scalars(select(Job.posted_at).where(service.is_shown())):
        day = posted_at.astimezone(PAKISTAN).date()
        if day in counts:
            counts[day] += 1
    return counts


def _known_source(name: str) -> str:
    if name not in SITES:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This source was not found.")
    return name


@router.put("/sources/{name}", status_code=status.HTTP_204_NO_CONTENT)
def switch_source(name: str, body: SourceSwitch, admin: Admin, db: DbSession) -> None:
    db.execute(
        insert(SourceRun)
        .values(source=_known_source(name), paused=body.paused)
        .on_conflict_do_update(index_elements=[SourceRun.source], set_={"paused": body.paused})
    )
    log_action(db, admin.id, "source.stopped" if body.paused else "source.started", source=name)
    db.commit()


@router.post("/sources/{name}/read", status_code=status.HTTP_202_ACCEPTED)
def read_source_now(name: str, admin: Admin, db: DbSession) -> None:
    """Asks a site again before its time. Some sites allow this once an hour, so all of them do."""
    run = db.get(SourceRun, _known_source(name))
    if run and run.paused:
        raise HTTPException(status.HTTP_409_CONFLICT, "Turn this source on first.")
    if run and run.started_at and run.started_at > datetime.now(UTC) - timedelta(hours=1):
        raise HTTPException(status.HTTP_409_CONFLICT, "It was read in the last hour. Try later.")
    if run:
        run.started_at = None
    log_action(db, admin.id, "source.read", source=name)
    db.commit()
    # Reading can take minutes, so it runs beside this answer.
    threading.Thread(target=collect, args=(name,), daemon=True).start()


@router.get("/repeats")
def read_repeats(_: Admin, db: DbSession) -> list[RepeatOut]:
    pairs = []
    for first, second in service.possible_repeats(db):
        pairs.append(
            RepeatOut(
                first=JobSummary.model_validate(first), second=JobSummary.model_validate(second)
            )
        )
    return pairs


@router.post("/repeats", status_code=status.HTTP_204_NO_CONTENT)
def decide_repeat(body: RepeatIn, admin: Admin, db: DbSession) -> None:
    first, second = db.get(Job, body.first), db.get(Job, body.second)
    if first is None or second is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This job was not found.")
    if body.same:
        # A job that a company posted here stays, because students apply to it inside SkillVerity.
        extra = first if second.company_id else second
        extra.closed_at = datetime.now(UTC)
        log_action(db, admin.id, "jobs.same", extra.id, title=extra.title)
    else:
        pair = service.pair_name(first.id, second.id)
        log_action(db, admin.id, "jobs.kept_apart", first.id, title=first.title, pair=pair)
    db.commit()


# --- Skills ---


@router.get("/skills")
def read_skills(_: Admin, db: DbSession) -> SkillsPage:
    jobs = db.execute(
        select(Job.required_skills, Job.preferred_skills, Job.description).where(service.is_shown())
    ).all()
    added = service.load_aliases(db)
    rows = []
    for skill, names in NAMES.items():
        open_jobs = 0
        for required, preferred, _text in jobs:
            if skill in required or skill in preferred:
                open_jobs += 1
        rows.append(
            SkillRowOut(
                skill=skill,
                names=list(names),
                added=[alias for alias, name in added.items() if name == skill],
                open_jobs=open_jobs,
            )
        )
    rows.sort(key=lambda row: (-row.open_jobs, row.skill))
    words = service.count_words([text for _, _, text in jobs])
    return SkillsPage(
        skills=rows, words=[WordOut(word=word, jobs=n) for word, n in words.most_common(12)]
    )


@router.post("/skills/names", status_code=status.HTTP_204_NO_CONTENT)
def add_name(body: AliasIn, admin: Admin, db: DbSession) -> None:
    if body.skill not in NAMES:
        raise _wrong("Choose a skill from the list.")
    alias = body.alias.lower()
    if is_known(alias):
        raise HTTPException(status.HTTP_409_CONFLICT, "This name already belongs to a skill.")
    db.add(SkillAlias(alias=alias, skill=body.skill))
    log_action(db, admin.id, "skill.name_added", name=body.alias, skill=body.skill)
    db.commit()
    service.load_aliases(db)


@router.delete("/skills/names/{alias}", status_code=status.HTTP_204_NO_CONTENT)
def remove_name(alias: str, admin: Admin, db: DbSession) -> None:
    db.execute(delete(SkillAlias).where(SkillAlias.alias == alias))
    log_action(db, admin.id, "skill.name_removed", name=alias)
    db.commit()
    service.load_aliases(db)


# --- Scoring ---


@router.get("/scoring")
def read_scoring(_: Admin, db: DbSession) -> ScoringPage:
    versions = db.scalars(select(RuleVersion).order_by(RuleVersion.id.desc()).limit(20))
    return ScoringPage(
        current=service.current_rules(),
        source_points=RULES["source_points"],
        proven_from=RULES["proven_from"],
        versions=[
            RuleVersionOut(
                id=row.id,
                note=row.note,
                by=row.created_by_name,
                at=row.created_at,
                rules=row.rules,
            )
            for row in versions
        ],
    )


@router.post("/scoring", status_code=status.HTTP_204_NO_CONTENT)
def save_scoring(body: RulesIn, admin: Admin, db: DbSession) -> None:
    """The same rules for every student. Scores that were already given stay as they are."""
    problem = service.why_not_allowed(body)
    if problem:
        raise _wrong(problem)
    rules = body.model_dump(exclude={"note"})
    if db.scalar(select(func.count()).select_from(RuleVersion)) == 0:
        # Keep the rules from before the first change, so an admin can go back to them.
        first = service.current_rules().model_dump()
        db.add(RuleVersion(rules=first, note="First rules", created_by_name="SkillVerity"))
        db.flush()
    db.add(RuleVersion(rules=rules, note=body.note, created_by_name=admin.full_name))
    log_action(db, admin.id, "rules.changed", note=body.note)
    db.commit()
    service.use_rules(body)


# --- Opportunities ---


@router.get("/opportunities")
def read_opportunities(_: Admin, db: DbSession) -> list[OpportunityOut]:
    """Everything that students can see, with what an admin added first."""
    rows = db.scalars(
        select(Opportunity)
        .where(or_(Opportunity.closes_at.is_(None), Opportunity.closes_at > datetime.now(UTC)))
        .order_by(Opportunity.source != "admin", Opportunity.closes_at.asc().nulls_last())
        .limit(300)
    )
    return [OpportunityOut.model_validate(row) for row in rows]


def _closing_moment(day: date) -> datetime:
    """Open until the end of that day in Pakistan."""
    closes_at = datetime.combine(day, time(23, 59), PAKISTAN)
    if closes_at < datetime.now(UTC):
        raise _wrong("Choose a closing date that has not passed.")
    return closes_at


def _added_by_hand(db: DbSession, opportunity_id: uuid.UUID) -> Opportunity:
    """Only these can be changed. The others would come back from their source."""
    row = db.get(Opportunity, opportunity_id)
    if row is None or row.source != "admin":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This opportunity was not found.")
    return row


@router.post("/opportunities", status_code=status.HTTP_201_CREATED)
def add_opportunity(body: OpportunityIn, admin: Admin, db: DbSession) -> OpportunityOut:
    row = Opportunity(
        source="admin",
        external_id=str(uuid.uuid4()),
        closes_at=_closing_moment(body.closes_on),
        **body.model_dump(exclude={"closes_on"}),
    )
    db.add(row)
    db.flush()
    log_action(db, admin.id, "opportunity.added", row.id, title=row.title)
    db.commit()
    db.refresh(row)
    return OpportunityOut.model_validate(row)


@router.put("/opportunities/{opportunity_id}")
def change_opportunity(
    opportunity_id: uuid.UUID, body: OpportunityIn, admin: Admin, db: DbSession
) -> OpportunityOut:
    row = _added_by_hand(db, opportunity_id)
    for name, value in body.model_dump(exclude={"closes_on"}).items():
        setattr(row, name, value)
    row.closes_at = _closing_moment(body.closes_on)
    log_action(db, admin.id, "opportunity.changed", row.id, title=row.title)
    db.commit()
    db.refresh(row)
    return OpportunityOut.model_validate(row)


@router.delete("/opportunities/{opportunity_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_opportunity(opportunity_id: uuid.UUID, admin: Admin, db: DbSession) -> None:
    row = _added_by_hand(db, opportunity_id)
    log_action(db, admin.id, "opportunity.removed", row.id, title=row.title)
    db.delete(row)
    db.commit()


# --- Activity ---


@router.get("/activity")
def read_activity(
    _: Admin,
    db: DbSession,
    group: Literal["", "admins", "companies", "students"] = "",
    before: int | None = None,
) -> list[ActivityRow]:
    return service.activity_rows(db, group, before)
