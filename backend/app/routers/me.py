import logging
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import cv_files
from app.auth import Account, CurrentAccount, Student
from app.db import DbSession
from app.models import AuditLog, Company, Cv, Profile
from app.schemas import CompanyOut, MeOut, ProfileCreate, StudentUpdate
from app.students import GITHUB_USERNAME, student_details

log = logging.getLogger(__name__)
router = APIRouter(prefix="/me", tags=["me"])


def describe(db: Session, account: Account) -> MeOut:
    # One query, because this runs for every page and the database may be far away.
    row = db.execute(
        select(Profile, Cv, Company, GITHUB_USERNAME)
        .outerjoin(Cv, Cv.profile_id == Profile.id)
        .outerjoin(Company, Company.owner_id == Profile.id)
        .where(Profile.id == account.id)
    ).one_or_none()
    if row is None:
        return MeOut(email=account.email, role=None, full_name=None)
    profile, cv, company, github = row
    me = MeOut(email=account.email, role=profile.role, full_name=profile.full_name)
    if profile.role == "student":
        me.student = student_details(profile, cv, github)
    elif company:
        me.company = CompanyOut.model_validate(company)
    return me


@router.get("")
def read_me(account: CurrentAccount, db: DbSession) -> MeOut:
    return describe(db, account)


@router.post("")
def create_me(body: ProfileCreate, account: CurrentAccount, db: DbSession) -> MeOut:
    """Create the profile. Safe to repeat, but a role cannot be switched later."""
    created = db.scalar(
        insert(Profile)
        .values(id=account.id, role=body.role, full_name=body.full_name)
        .on_conflict_do_nothing()
        .returning(Profile.id)
    )
    if created:
        db.add(
            AuditLog(
                actor_id=account.id,
                action="profile.created",
                entity_id=account.id,
                details={"role": body.role},
            )
        )
        db.commit()
    me = describe(db, account)
    if me.role != body.role:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"This email already has a {me.role} account."
        )
    return me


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
