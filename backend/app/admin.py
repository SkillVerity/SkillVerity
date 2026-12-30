"""The work behind the admin screens: rules, other skill names, and what waits for a decision."""

import re
import uuid
from collections import Counter
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.job_sources import LINKS, SITES
from app.models import (
    AuditLog,
    Company,
    Job,
    Opportunity,
    Profile,
    RuleVersion,
    SkillAlias,
    SourceRun,
    TeamMember,
)
from app.schemas import ActivityRow, ChangeableRules, SourceOut
from app.scoring import RULES
from app.skills import NAMES, is_known, use_aliases
from app.trends import SOURCE as TRENDS

# Technologies that job ads often name, and that SkillVerity does not score yet.
WATCHED_WORDS = (
    "SQL", "AWS", "Azure", "GCP", "Kafka", "GraphQL", "Vue", "Angular", "Spring Boot", "Spring",
    ".NET", "Ruby", "Rails", "Rust", "Scala", "Swift", "Terraform", "Jenkins", "Selenium", "Spark",
    "Snowflake", "dbt", "Elasticsearch", "RabbitMQ", "Firebase", "WordPress", "Shopify", "Figma",
    "Tailwind", "NestJS", "Svelte", "Unity", "Excel", "Power BI", "Tableau", "LangChain",
    "Playwright", "Cypress", "Ansible", "CI/CD", "NumPy", "React Native",
)  # fmt: skip
# The names in scoring_rules.json for "older than a month", "half a year" and "a year".
_BANDS = {180: "after_month", 365: "after_half_year", None: "after_year"}


def is_shown():
    """A job that students can see now."""
    return Job.closed_at.is_(None) & (Job.expires_at > datetime.now(UTC))


# --- Scoring rules ---


def current_rules() -> ChangeableRules:
    """The rules in use, in the form that the Scoring screen shows."""
    match = RULES["match"]
    older = {}
    for band in RULES["recency"]:
        if band["up_to_days"] in _BANDS:
            older[_BANDS[band["up_to_days"]]] = round(band["share"] * 100)
    return ChangeableRules(
        required=match["required"],
        preferred=match["preferred"],
        experience=match["experience"],
        education=match["education"],
        location=match["location"],
        **older,
    )


def use_rules(rules: ChangeableRules) -> None:
    """From now on, every new score and match uses these rules.

    shortcut: only this server changes. With more than one server, restart the others.
    """
    for part in ("required", "preferred", "experience", "education", "location"):
        RULES["match"][part] = getattr(rules, part)
    for band in RULES["recency"]:
        if band["up_to_days"] in _BANDS:
            band["share"] = getattr(rules, _BANDS[band["up_to_days"]]) / 100


def why_not_allowed(rules: ChangeableRules) -> str | None:
    parts = (rules.required, rules.preferred, rules.experience, rules.education, rules.location)
    if sum(parts) != 100:
        return f"The five parts of a job match must add up to 100. They add up to {sum(parts)}."
    if not rules.after_month >= rules.after_half_year >= rules.after_year:
        return "Older work cannot count for more than newer work."
    return None


# --- Other names for skills ---


def load_aliases(db: Session) -> dict[str, str]:
    added = {row.alias: row.skill for row in db.scalars(select(SkillAlias))}
    use_aliases({alias: skill for alias, skill in added.items() if skill in NAMES})
    return added


def load_admin_settings(db: Session) -> None:
    """Runs when the API starts, so that what an admin saved is used again."""
    newest = db.scalar(select(RuleVersion).order_by(RuleVersion.id.desc()).limit(1))
    if newest:
        use_rules(ChangeableRules(**newest.rules))
    load_aliases(db)


def count_words(texts: list[str]) -> Counter[str]:
    """In how many texts each watched word is named."""
    counts: Counter[str] = Counter()
    for word in WATCHED_WORDS:
        if is_known(word):
            continue  # An admin already said which skill it belongs to.
        pattern = re.compile(rf"(?<![\w.]){re.escape(word)}(?![\w-])", re.IGNORECASE)
        for text in texts:
            if pattern.search(text):
                counts[word] += 1
    return counts


# --- Job sources ---


def source_rows(db: Session) -> list[SourceOut]:
    runs = {run.source: run for run in db.scalars(select(SourceRun))}
    shown = Counter()
    for source, number in db.execute(
        select(Job.source, func.count()).where(is_shown()).group_by(Job.source)
    ):
        shown[source] += number
    open_now = Opportunity.closes_at.is_(None) | (Opportunity.closes_at > datetime.now(UTC))
    for source, number in db.execute(
        select(Opportunity.source, func.count()).where(open_now).group_by(Opportunity.source)
    ):
        shown[source] += number

    rows = []
    for name in (*SITES, TRENDS, LINKS):
        run = runs.get(name)
        rows.append(
            SourceOut(
                source=name,
                ready=SITES[name].is_ready() if name in SITES else True,
                finished_at=run.finished_at if run else None,
                found=run.found if run else 0,
                problem=run.problem if run else None,
                paused=run.paused if run else False,
                shown=shown[name],
            )
        )
    return rows


def _words_of_title(title: str) -> set[str]:
    return set(re.findall(r"\w+", title.lower())) - {"remote", "the", "a", "and", "of"}


def possible_repeats(db: Session) -> list[tuple[Job, Job]]:
    """Two open jobs of one company with nearly the same title. A person decides about them."""
    jobs = db.scalars(select(Job).where(is_shown()).order_by(Job.posted_at)).all()
    by_company: dict[str, list[Job]] = {}
    for job in jobs:
        by_company.setdefault(job.company_name.lower(), []).append(job)
    decided = set()
    for details in db.scalars(select(AuditLog.details).where(AuditLog.action == "jobs.kept_apart")):
        decided.add(details.get("pair"))

    pairs = []
    for group in by_company.values():
        for number, first in enumerate(group):
            for second in group[number + 1 :]:
                one, two = _words_of_title(first.title), _words_of_title(second.title)
                same_words = len(one & two) / max(len(one | two), 1)
                if same_words >= 0.6 and pair_name(first.id, second.id) not in decided:
                    pairs.append((first, second))
    return pairs[:20]


def pair_name(first: uuid.UUID, second: uuid.UUID) -> str:
    """The same for both orders."""
    return " ".join(sorted((str(first), str(second))))


# --- Activity ---

GROUPS = {
    "admins": Profile.role == "admin",
    "companies": Profile.role == "employer",
    "students": Profile.role == "student",
}


def activity_rows(
    db: Session, group: str = "", before: int | None = None, limit: int = 50
) -> list[ActivityRow]:
    owned = select(Company.name).where(Company.owner_id == Profile.id)
    joined = (
        select(Company.name)
        .join(TeamMember, TeamMember.company_id == Company.id)
        .where(TeamMember.profile_id == Profile.id)
    )
    query = (
        select(
            AuditLog,
            Profile.full_name,
            Profile.role,
            func.coalesce(owned.scalar_subquery(), joined.scalar_subquery()),
        )
        .outerjoin(Profile, Profile.id == AuditLog.actor_id)
        .order_by(AuditLog.id.desc())
        .limit(limit)
    )
    if group in GROUPS:
        query = query.where(GROUPS[group])
    if before:
        query = query.where(AuditLog.id < before)
    rows = []
    for entry, name, role, company in db.execute(query):
        rows.append(
            ActivityRow(
                id=entry.id,
                at=entry.created_at,
                action=entry.action,
                details=entry.details,
                # What a student does is private, so an admin does not see who it was.
                by="A student" if role == "student" else name or "",
                role=role or "",
                company=company or "",
            )
        )
    return rows


def students_per_week(db: Session, weeks: int = 12) -> list[int]:
    """New students in each of the last weeks, oldest first. The last one ends now."""
    now = datetime.now(UTC)
    counts = [0] * weeks
    joined = db.scalars(
        select(Profile.created_at).where(
            Profile.role == "student", Profile.created_at > now - timedelta(weeks=weeks)
        )
    )
    for at in joined:
        weeks_ago = (now - at).days // 7
        if 0 <= weeks_ago < weeks:
            counts[weeks - 1 - weeks_ago] += 1
    return counts
