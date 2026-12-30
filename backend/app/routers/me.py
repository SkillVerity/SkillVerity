import logging
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from sqlalchemy import delete, func, or_, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app import ai, cv_details, cv_files, github_app
from app.auth import Account, CurrentAccount, CurrentProfile, Student
from app.cv_evidence import UnreadableCv, read_text
from app.db import DbSession
from app.models import Company, Cv, Profile, SavedRepository, TeamMember, log_action
from app.schemas import (
    AiOut,
    CompanyOut,
    CvDraft,
    CvRead,
    GitHubLink,
    MeOut,
    NameUpdate,
    ProfileCreate,
    StudentUpdate,
)
from app.students import GITHUB_USERNAME, student_details
from app.updates import NEW_UPDATES

log = logging.getLogger(__name__)
router = APIRouter(prefix="/me", tags=["me"])


def describe(db: Session, account: Account) -> MeOut:
    # One query, because this runs for every page and the database may be far away.
    member = aliased(TeamMember)
    row = db.execute(
        select(Profile, Cv, Company, GITHUB_USERNAME, NEW_UPDATES)
        .outerjoin(Cv, Cv.profile_id == Profile.id)
        .outerjoin(member, member.profile_id == Profile.id)
        .outerjoin(Company, or_(Company.owner_id == Profile.id, Company.id == member.company_id))
        .where(Profile.id == account.id)
    ).first()
    if row is None:
        return MeOut(email=account.email, role=None, full_name=None)
    profile, cv, company, github, new_updates = row
    me = MeOut(email=account.email, role=profile.role, full_name=profile.full_name)
    if profile.paused_at:
        me.paused = True
        return me
    if profile.role == "student":
        me.student = student_details(profile, cv, github, new_updates)
    elif company:
        me.company = CompanyOut.model_validate(company)
        me.owns_company = company.owner_id == profile.id
    elif profile.role == "employer":
        me.team_invite = db.scalar(
            select(Company.name)
            .join(TeamMember, TeamMember.company_id == Company.id)
            .where(
                TeamMember.email == account.email,
                TeamMember.profile_id.is_(None),
                Company.status == "approved",
            )
            .limit(1)
        )
    return me


@router.get("")
def read_me(account: CurrentAccount, db: DbSession) -> MeOut:
    return describe(db, account)


@router.post("")
def create_me(body: ProfileCreate, account: CurrentAccount, db: DbSession) -> MeOut:
    """Create the profile. Safe to repeat, but a role cannot be switched later."""
    try:
        created = db.scalar(
            insert(Profile)
            .values(id=account.id, role=body.role, full_name=body.full_name)
            .on_conflict_do_nothing()
            .returning(Profile.id)
        )
    except IntegrityError as error:  # The account was deleted, but its sign-in is still fresh.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in to continue.") from error
    if created:
        log_action(db, account.id, "profile.created", account.id, role=body.role)
        db.commit()
    me = describe(db, account)
    if me.role != body.role:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"This email already has a {me.role} account."
        )
    return me


@router.patch("")
def rename_me(
    body: NameUpdate, profile: CurrentProfile, account: CurrentAccount, db: DbSession
) -> MeOut:
    profile.full_name = body.full_name
    db.commit()
    return describe(db, account)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(profile: CurrentProfile, account: CurrentAccount, db: DbSession) -> None:
    """Deletes the account and everything in it. Decisions in the audit log stay, without a name."""
    if profile.role == "admin":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "An admin account can only be removed on the server."
        )
    cv = db.get(Cv, profile.id)
    # The file goes first, because nobody could remove it once the account is gone.
    if cv and not cv_files.delete(account, cv.storage_path):
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "Your CV could not be removed, so we kept your account. Try again in a moment.",
        )
    log_action(db, None, "account.deleted", role=profile.role)
    db.execute(text("delete from auth.users where id = :id"), {"id": account.id})
    db.commit()


@router.patch("/student")
def update_student(
    body: StudentUpdate, profile: Student, account: CurrentAccount, db: DbSession
) -> MeOut:
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    return describe(db, account)


@router.put("/cv")
def upload_cv(
    profile: Student, account: CurrentAccount, db: DbSession, file: Annotated[UploadFile, File()]
) -> MeOut:
    data = file.file.read(cv_files.MAX_BYTES + 1)
    if len(data) > cv_files.MAX_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, "Your CV is over 5 MB. Choose a smaller file."
        )
    content_type = cv_files.detect_type(data)
    if content_type is None:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Choose a PDF or Word (.docx) file."
        )

    path = cv_files.save(account, data, content_type)
    try:
        # Lock the profile so two uploads at once cannot lose track of a file.
        db.scalar(select(Profile.id).where(Profile.id == profile.id).with_for_update())
        cv = db.get(Cv, profile.id, populate_existing=True)
        old_path = cv.storage_path if cv else None
        if cv:
            db.delete(cv)
            db.flush()
        db.add(
            Cv(
                profile_id=profile.id,
                storage_path=path,
                filename=cv_files.clean_filename(file.filename),
                size_bytes=len(data),
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        cv_files.delete(account, path)
        raise
    if old_path and not cv_files.delete(account, old_path):
        log.warning("An old CV file could not be removed from storage: %s", old_path)
    return describe(db, account)


@router.put("/private-projects")
def allow_private_projects(profile: Student, db: DbSession) -> GitHubLink:
    """The student allows us to read private projects, and then picks them on GitHub."""
    if not github_app.is_ready():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Private projects are not available yet."
        )
    profile.private_allowed_at = func.now()
    log_action(db, profile.id, "github.private_allowed")
    db.commit()
    return GitHubLink(url=github_app.install_link())


@router.delete("/private-projects", status_code=status.HTTP_204_NO_CONTENT)
def stop_private_projects(profile: Student, db: DbSession) -> None:
    """Forgets what we counted in private projects. The next check leaves them out."""
    profile.private_allowed_at = None
    db.execute(
        delete(SavedRepository).where(
            SavedRepository.profile_id == profile.id, SavedRepository.private
        )
    )
    log_action(db, profile.id, "github.private_stopped")
    db.commit()


@router.get("/ai")
def read_ai(_: Student) -> AiOut:
    return AiOut(ready=ai.is_ready(), service=ai.service_name())


@router.post("/cv/read")
def read_cv(body: CvRead, profile: Student, account: CurrentAccount, db: DbSession) -> CvDraft:
    """Suggest profile details from the saved CV. The text only goes to the AI service when the
    student asked for that."""
    cv = db.get(Cv, profile.id)
    if cv is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Upload your CV first.")
    data = cv_files.load(account, cv.storage_path)
    if data is None:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "We could not open your CV. Try again in a moment."
        )
    try:
        text = read_text(data)
    except UnreadableCv as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "We could not read any text in your CV. It may be a scanned picture, so please fill in"
            " the form yourself.",
        ) from error
    if not body.use_ai:
        return cv_details.by_rules(text)
    try:
        ai.count_use(db, profile.id, "cv.read_by_ai", a_day=5)
        return cv_details.by_ai(text)
    except ai.AiUnavailable as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error


@router.delete("/cv")
def remove_cv(profile: Student, account: CurrentAccount, db: DbSession) -> MeOut:
    cv = db.get(Cv, profile.id)
    if cv:
        # The file goes first: if that fails, the person still sees it and can try again.
        if not cv_files.delete(account, cv.storage_path):
            raise HTTPException(
                status.HTTP_502_BAD_GATEWAY, "Your CV could not be removed. Try again in a moment."
            )
        db.delete(cv)
        db.commit()
    return describe(db, account)
