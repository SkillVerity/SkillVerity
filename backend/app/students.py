import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import Cv, Profile
from app.schemas import CvOut, StudentOut


def github_username(db: Session, account_id: uuid.UUID) -> str | None:
    """The GitHub account this person proved is theirs by signing in to it."""
    return db.scalar(
        text(
            "select identity_data->>'user_name' from auth.identities"
            " where user_id = :id and provider = 'github' limit 1"
        ),
        {"id": account_id},
    )


def student_details(db: Session, profile: Profile) -> StudentOut:
    github = github_username(db, profile.id)
    cv = db.get(Cv, profile.id)
    complete = bool(github and cv)
    return StudentOut(
        goal=profile.goal,
        github_username=github,
        leetcode_username=profile.leetcode_username,
        cv=CvOut.model_validate(cv) if cv else None,
        visible_to_companies=profile.visible_to_companies,
        # GitHub and a CV finish the profile. The evaluation also needs LeetCode.
        profile_complete=complete,
        ready_for_evaluation=complete and bool(profile.leetcode_username),
    )
