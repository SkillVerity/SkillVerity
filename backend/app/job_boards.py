"""More job sites that allow it:

- Employers with jobs in Pakistan: Greenhouse, Lever and SmartRecruiters publish each employer's
  own list for anyone to read. The apply link goes to the employer.
- RemoteJobs.org: credit it and keep its links. At most 200 requests an hour.
"""

import html
import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import httpx

from app.source_tools import get, make_job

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
