from sqlalchemy import column, desc, select, table
from sqlalchemy.dialects.postgresql import JSONB

from app import github_app
from app.models import Cv, Profile
from app.schemas import CvOut, StudentOut

_identities = table(
    "identities",
    column("user_id"),
    column("provider"),
    column("identity_data", JSONB),
    column("created_at"),
    schema="auth",
)

# The GitHub account this person proved is theirs by signing in to it. When they have
# connected more than one, the newest is the one they want to use.
GITHUB_USERNAME = (
    select(_identities.c.identity_data["user_name"].astext)
    .where(_identities.c.user_id == Profile.id, _identities.c.provider == "github")
    .order_by(desc(_identities.c.created_at))
    .limit(1)
    .correlate(Profile)
    .scalar_subquery()
)


# The number of that same account. A name on GitHub can move to another person, a number cannot.
GITHUB_ID = (
    select(_identities.c.identity_data["provider_id"].astext)
    .where(_identities.c.user_id == Profile.id, _identities.c.provider == "github")
    .order_by(desc(_identities.c.created_at))
    .limit(1)
    .correlate(Profile)
    .scalar_subquery()
)


def _private_projects(profile: Profile) -> str:
    if not github_app.is_ready():
        return "not_ready"
    return "on" if profile.private_allowed_at else "off"


def student_details(
    profile: Profile, cv: Cv | None, github: str | None, new_updates: int
) -> StudentOut:
    complete = bool(github and cv)
    return StudentOut(
        goal=profile.goal,
        github_username=github,
        leetcode_username=profile.leetcode_username,
        cv=CvOut.model_validate(cv) if cv else None,
        visible_to_companies=profile.visible_to_companies,
        city=profile.city,
        has_degree=profile.has_degree,
        years_experience=profile.years_experience,
        contact_email=profile.contact_email,
        phone=profile.phone,
        about=profile.about,
        education=profile.education,
        experience=profile.experience,
        # GitHub and a CV finish the profile. The evaluation also needs LeetCode.
        profile_complete=complete,
        ready_for_evaluation=complete and bool(profile.leetcode_username),
        new_updates=new_updates,
        private_projects=_private_projects(profile),
    )
