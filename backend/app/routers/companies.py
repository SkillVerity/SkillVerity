import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.auth import Admin, CurrentAccount, Employer
from app.db import DbSession
from app.hiring import company_of
from app.models import AuditLog, Company
from app.schemas import CompanyDecision, CompanyDetails, CompanyOut, CompanyStatus

router = APIRouter(tags=["companies"])


def website_matches_email(website: str, email: str) -> bool:
    domain = email.rsplit("@", 1)[-1].lower()
    return website == domain or website.endswith("." + domain)


@router.put("/me/company")
def submit_company(
    body: CompanyDetails, profile: Employer, account: CurrentAccount, db: DbSession
) -> CompanyOut:
    company = db.scalar(select(Company).where(Company.owner_id == profile.id).with_for_update())
    if company and company.status != "needs_correction":
        raise HTTPException(status.HTTP_409_CONFLICT, "Your company details were already sent.")
    if company is None and company_of(db, profile):
        raise HTTPException(status.HTTP_409_CONFLICT, "You already belong to a company.")
    if company is None:
        company = Company(owner_id=profile.id)
        db.add(company)

    for field in ("name", "website", "secp_number", "city"):
        setattr(company, field, getattr(body, field))
    company.work_email = account.email
    if website_matches_email(body.website, account.email) or body.different_domain:
        company.status, company.review_note = "pending", None
    else:
        company.status = "needs_correction"
        company.review_note = "We could not match your website to your work email."
    db.flush()
    db.add(
        AuditLog(
            actor_id=profile.id,
            action="company.submitted",
            entity_id=company.id,
            details={"status": company.status, "different_domain": body.different_domain},
        )
    )
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)


@router.get("/admin/companies")
def list_companies(_: Admin, db: DbSession, status: CompanyStatus = "pending") -> list[CompanyOut]:
    rows = db.scalars(
        select(Company).where(Company.status == status).order_by(Company.updated_at).limit(100)
    )
    return [CompanyOut.model_validate(row) for row in rows]


@router.post("/admin/companies/{company_id}/decision")
def decide_company(
    company_id: uuid.UUID, body: CompanyDecision, admin: Admin, db: DbSession
) -> CompanyOut:
    if body.decision != "approved" and not body.note:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Write a note so the company knows why."
        )
    company = db.scalar(select(Company).where(Company.id == company_id).with_for_update())
    if company is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This company was not found.")
    if company.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "This company was already decided.")
    company.status = body.decision
    company.review_note = body.note or None
    if body.decision == "approved":
        company.approved_at = datetime.now(UTC)
    db.add(
        AuditLog(
            actor_id=admin.id,
            action=f"company.{body.decision}",
            entity_id=company.id,
            details={"note": body.note},
        )
    )
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)
