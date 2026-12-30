from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.auth import CurrentAccount, Employer
from app.db import DbSession
from app.hiring import company_of
from app.models import Company, log_action
from app.schemas import CompanyDetails, CompanyOut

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
    log_action(
        db,
        profile.id,
        "company.submitted",
        company.id,
        status=company.status,
        different_domain=body.different_domain,
    )
    db.commit()
    db.refresh(company)
    return CompanyOut.model_validate(company)
