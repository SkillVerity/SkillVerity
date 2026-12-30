"""More job sites that allow it:

- Employers with jobs in Pakistan: Greenhouse, Lever and SmartRecruiters publish each employer's
  own list for anyone to read. The apply link goes to the employer.
- RemoteJobs.org: credit it and keep its links. At most 200 requests an hour.
- Jooble: credit it and keep its links. At most 100 requests a day. See jooble_ready in config.py.
"""

import html
import re
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import httpx

from app.config import get_settings
from app.source_tools import SourceProblem, get, make_job

# Checked by hand: each one has had jobs in Pakistan. The first part is the name at the service.
GREENHOUSE = {"gomotive": "Motive", "careem": "Careem"}
LEVER = {"educative": "Educative"}
SMARTRECRUITERS = {"deliveryhero": "foodpanda (Delivery Hero)", "nielseniq": "NielsenIQ"}
# Some employers leave an advert up for years. We cannot tell whether those jobs are still real.
TOO_OLD = timedelta(days=120)
# These lists are complete, so a job that is no longer in one goes away after this time.
SEEN_FOR = timedelta(days=2)
_IN_PAKISTAN = re.compile(r"\b(?:pakistan|lahore|karachi|islamabad|rawalpindi|peshawar)\b", re.I)


REMOTE_JOBS_SEARCHES = (
    {"q": "Pakistan"},
    {"type": "internship"},
    {"category": "programming"},
    {"category": "data-science"},
    {"category": "devops"},
    {"category": "ai-machine-learning"},
    {"category": "quality-assurance"},
)


def _is_recent(posted: datetime) -> bool:
    return datetime.now(UTC) - posted < TOO_OLD


def _local_job(**job) -> dict | None:
    """A job in Pakistan from the employer's own list."""
    if not _is_recent(job["posted"]):
        return None
    return make_job(
        source="employers",
        expires=datetime.now(UTC) + SEEN_FOR,
        remote="remote" in job["place"].lower(),
        apply_url=job["url"],
        **job,
    )


def _greenhouse(client: httpx.Client, board: str, company: str) -> Iterator[dict | None]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs"
    for item in get(client, url, params={"content": "true"}).json()["jobs"]:
        place = item["location"]["name"]
        if _IN_PAKISTAN.search(place):
            yield _local_job(
                external_id=f"greenhouse-{item['id']}",
                title=item["title"],
                company=company,
                place=place.replace("; ", ", "),
                kind=None,
                description=html.unescape(item["content"]),
                url=item["absolute_url"],
                posted=datetime.fromisoformat(item["first_published"]),
            )


def _lever(client: httpx.Client, board: str, company: str) -> Iterator[dict | None]:
    url = f"https://api.lever.co/v0/postings/{board}"
    for item in get(client, url, params={"mode": "json"}).json():
        if item.get("country") != "PK":
            continue
        lists = " ".join(f"<h3>{part['text']}</h3>{part['content']}" for part in item["lists"])
        yield _local_job(
            external_id=f"lever-{item['id']}",
            title=item["text"],
            company=company,
            place=", ".join([*item["categories"].get("allLocations", []), "Pakistan"]),
            kind=item["categories"].get("commitment"),
            description=f"{item['description']} {lists}",
            url=item["hostedUrl"],
            posted=datetime.fromtimestamp(item["createdAt"] / 1000, UTC),
        )


def _smart_recruiters(client: httpx.Client, board: str, company: str) -> Iterator[dict | None]:
    url = f"https://api.smartrecruiters.com/v1/companies/{board}/postings"
    for item in get(client, url, params={"country": "pk", "limit": 100}).json()["content"]:
        posted = datetime.fromisoformat(item["releasedDate"])
        # The full text takes one more request, so only ask for it when the job is recent.
        if not _is_recent(posted):
            continue
        details = get(client, f"{url}/{item['id']}").json()
        sections = details["jobAd"]["sections"].values()
        yield _local_job(
            external_id=f"smartrecruiters-{item['id']}",
            title=item["name"],
            company=company,
            place=f"{item['location']['city']}, Pakistan",
            kind=item["typeOfEmployment"].get("label"),
            description=" ".join(part.get("text") or "" for part in sections),
            url=details["postingUrl"],
            posted=posted,
        )


def employers(client: httpx.Client) -> Iterator[dict]:
    services = ((_greenhouse, GREENHOUSE), (_lever, LEVER), (_smart_recruiters, SMARTRECRUITERS))
    for read, boards in services:
        for board, company in boards.items():
            yield from filter(None, read(client, board, company))


def remote_jobs_org(client: httpx.Client) -> Iterator[dict]:
    """Only jobs whose advert names Pakistan. This site writes "Anywhere in the World" on many
    jobs that are really for one country, so that label is not enough."""
    for search in REMOTE_JOBS_SEARCHES:
        for page in range(4):
            params = search | {"country": "PK", "limit": 50, "offset": page * 50}
            answer = get(client, "https://remotejobs.org/api/v1/jobs", params=params).json()
            for item in answer["data"]:
                if not _IN_PAKISTAN.search(item.get("location") or ""):
                    continue
                job = make_job(
                    source="remotejobs",
                    external_id=item["id"],
                    title=item["title"],
                    company=item["company"]["name"],
                    place="Remote, open to Pakistan",
                    kind=(item.get("type") or "").replace("-", " ").capitalize() or None,
                    description=item["description"] or "",
                    url=item["url"],
                    apply_url=item["apply_url"],
                    posted=datetime.fromisoformat(item["posted_at"]),
                    expires=datetime.now(UTC) + SEEN_FOR,
                )
                if job:
                    yield job
            if not answer["pagination"]["has_more"]:
                break


# One request each. Twice a day this is less than half of the 100 that Jooble allows.
JOOBLE_SEARCHES = (
    "internship software", "junior developer", "python developer", "javascript developer",
    "react developer", "node js developer", "java developer", "php laravel developer",
    "dot net developer", "flutter developer", "android developer", "full stack developer",
    "backend developer", "data engineer", "data analyst sql", "machine learning",
    "devops engineer", "qa engineer", "wordpress php", "trainee software engineer",
)  # fmt: skip


def _ask_jooble(client: httpx.Client, keywords: str) -> list[dict]:
    # The key is part of the address, so the address must never be in a message or a log.
    address = f"https://pk.jooble.org/api/{get_settings().jooble_api_key}"
    question = {"keywords": keywords, "location": "Pakistan", "ResultOnPage": 50}
    try:
        answer = client.post(address, json=question)
    except httpx.HTTPError:
        raise SourceProblem("Jooble did not answer.") from None
    if answer.status_code == 403:
        raise SourceProblem("Jooble did not accept the key in the .env file.")
    if answer.status_code == 429:
        raise SourceProblem("The 100 requests of today are used. Jooble works again tomorrow.")
    if answer.is_error:
        raise SourceProblem(f"Jooble answered with error {answer.status_code}.")
    return answer.json().get("jobs") or []


def _jooble_job(item: dict) -> dict | None:
    posted = datetime.fromisoformat(item["updated"][:19]).replace(tzinfo=UTC)
    if not _is_recent(posted):
        return None
    place = (item.get("location") or "").strip()
    remote = "work from home" in place.lower() or "remote" in f"{item['title']} {place}".lower()
    if remote:
        place = "Remote, open to Pakistan"
    elif "pakistan" not in place.lower():
        place = f"{place}, Pakistan" if place else "Pakistan"
    # Jooble gives only the first lines of an advert, so fewer skills are found in it.
    text = item.get("snippet") or ""
    return make_job(
        source="jooble",
        external_id=str(item["id"]),
        title=item["title"],
        company=(item.get("company") or "").strip() or "Company named on Jooble",
        place=place,
        kind=item.get("type") or None,
        description=f"{text}<p>This is only the start. Read the full advert on Jooble.</p>",
        url=item["link"],
        apply_url=item["link"],
        posted=posted,
        expires=datetime.now(UTC) + SEEN_FOR,
        remote=remote,
    )


def jooble(client: httpx.Client) -> Iterator[dict]:
    for number, keywords in enumerate(JOOBLE_SEARCHES):
        if number:
            time.sleep(1)
        try:
            found = _ask_jooble(client, keywords)
        except SourceProblem:
            if number:  # Keep what the earlier searches found.
                return
            raise
        yield from filter(None, map(_jooble_job, found))
