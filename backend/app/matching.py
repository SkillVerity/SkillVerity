"""How well a student fits a job. Fixed rules only, from the "match" part of
scoring_rules.json: the same for every student and every job."""

from app.models import Job, Profile
from app.schemas import MatchOut, MatchPart, SkillMatch
from app.scoring import PROVEN_FROM, RULES

WEIGHTS = RULES["match"]


def _part(name: str, key: str, share: float, reason: str) -> MatchPart:
    limit = WEIGHTS[key]
    return MatchPart(name=name, reason=reason, points=int(limit * share + 0.5), max=limit)


def _skills_part(name: str, key: str, skills: list[SkillMatch]) -> MatchPart:
    if not skills:
        return _part(name, key, 1, "None listed")
    proven = sum(skill.proven for skill in skills)
    return _part(name, key, proven / len(skills), f"{proven} of {len(skills)} proven")


def _experience(job: Job, student: Profile) -> MatchPart:
    name = "Experience"
    if job.min_years is None:
        return _part(name, "experience", 1, "The ad does not say")
    if job.min_years == 0:
        return _part(name, "experience", 1, "Open to fresh graduates")
    enough = (student.years_experience or 0) >= job.min_years
    years = f"{job.min_years} {'year' if job.min_years == 1 else 'years'}"
    return _part(
        name,
        "experience",
        1 if enough else WEIGHTS["short_of_experience_share"],
        f"Asks for {years}",
    )


def _education(job: Job, student: Profile) -> MatchPart:
    name = "Education"
    if not job.needs_degree:
        return _part(name, "education", 1, "No degree asked for")
    if student.has_degree is None:
        return _part(name, "education", 0, "Asks for a degree. Add yours to your profile")
    return _part(name, "education", 1 if student.has_degree else 0, "Asks for a degree")


def _location(job: Job, student: Profile) -> MatchPart:
    name = "Location"
    if job.remote:
        return _part(name, "location", 1, "Remote")
    city = (student.city or "").strip().lower()
    if city and city in job.place.lower():
        return _part(name, "location", 1, "Same city")
    reason = f"In {job.place}" if city else f"In {job.place}. Add your city to your profile"
    return _part(name, "location", WEIGHTS["other_city_share"], reason)


def compare(names: list[str], scores: dict[str, int], *, required: bool) -> list[SkillMatch]:
    return [
        SkillMatch(
            skill=name,
            required=required,
            score=scores.get(name, 0),
            proven=scores.get(name, 0) >= PROVEN_FROM,
        )
        for name in names
    ]


def match(job: Job, student: Profile, scores: dict[str, int]) -> MatchOut:
    required = compare(job.required_skills, scores, required=True)
    preferred = compare(job.preferred_skills, scores, required=False)
    parts = [
        _skills_part("Required skills", "required", required),
        _skills_part("Preferred skills", "preferred", preferred),
        _experience(job, student),
        _education(job, student),
        _location(job, student),
    ]
    return MatchOut(
        percent=sum(part.points for part in parts), skills=required + preferred, parts=parts
    )
