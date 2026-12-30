"""What every source of jobs and opportunities needs: asking a site, and turning its answer
into a job that suits our students."""

import html
import re
from datetime import timedelta

import httpx

from app.job_ads import fingerprint, plain_text, read_asks

MAX_DESCRIPTION = 12_000
KEEP_WITHOUT_EXPIRY = timedelta(days=30)
# Students and fresh graduates are not looking for these.
TOO_SENIOR = {"senior", "manager", "director", "executive", "lead", "principal", "staff"}
_SENIOR_TITLE = re.compile(
    r"\b(?:senior|sr\.?|lead|principal|staff|head|director|manager|architect|vp|chief)\b", re.I
)


class SourceProblem(Exception):
    """A site could not be read. The message is shown to admins."""


def open_client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": "SkillVerity"}, timeout=30, follow_redirects=True)


def get(client: httpx.Client, url: str, **options) -> httpx.Response:
    try:
        response = client.get(url, **options)
    except httpx.HTTPError as error:
        raise SourceProblem("The site did not answer.") from error
    if response.is_error:
        raise SourceProblem(f"The site answered with error {response.status_code}.")
    return response


def web_link(value: object) -> str | None:
    return value if isinstance(value, str) and re.match(r"https?://[^\s/]+", value) else None


def make_job(
    *,
    source,
    external_id,
    title,
    company,
    place,
    kind,
    description,
    url,
    apply_url,
    posted,
    expires,
    remote=True,
) -> dict | None:
    """One job ready to save, or None when it does not suit our students."""
    title, company = html.unescape(title).strip(), html.unescape(company).strip()
    if _SENIOR_TITLE.search(title) or not (web_link(url) and web_link(apply_url)):
        return None
    text = plain_text(description)
    asks = read_asks(f"{title}.\n{text}")
    required, preferred = asks.required, asks.preferred
    if not required:
        required, preferred = preferred, []
    if not required:
        return None
    return {
        "source": source,
        "external_id": external_id,
        "fingerprint": fingerprint(title, company),
        "title": title[:200],
        "company_name": company[:200],
        "place": place[:200],
        "remote": remote,
        "employment_type": kind,
        "description": text[:MAX_DESCRIPTION],
        "source_url": url,
        "apply_url": apply_url,
        "required_skills": required,
        "preferred_skills": preferred,
        "min_years": asks.min_years,
        "needs_degree": asks.needs_degree,
        "posted_at": posted,
        "expires_at": expires or posted + KEEP_WITHOUT_EXPIRY,
    }
