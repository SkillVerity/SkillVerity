"""Collects jobs and opportunities from sites that allow it, and keeps to their rules:

- Himalayas: credit it, use its apply link unchanged, remove expired jobs, no resharing.
- Jobicy: credit it, keep its job link, check at most once an hour.
- Erasmus Mundus catalogue: reusable with credit to the European Union.
- CLIST: credit it. For personal, educational and community projects.

Nothing about a student is ever sent to these sites.
"""

import html
import logging
import re
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from xml.etree import ElementTree

import httpx
from sqlalchemy import delete, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_engine
from app.job_ads import fingerprint, plain_text, read_asks
from app.models import Job, Opportunity, SourceRun
from app.roadmaps import all_links

log = logging.getLogger(__name__)

LINKS = "links"

MAX_DESCRIPTION = 12_000
KEEP_WITHOUT_EXPIRY = timedelta(days=30)
# Students and fresh graduates are not looking for these.
TOO_SENIOR = {"senior", "manager", "director", "executive", "lead", "principal", "staff"}
_SENIOR_TITLE = re.compile(
    r"\b(?:senior|sr\.?|lead|principal|staff|head|director|manager|architect|vp|chief)\b", re.I
)
HIMALAYAS_SEARCHES = (
    "python", "javascript", "react", "node.js", "java developer", "php", "flutter",
    "data engineer", "data analyst", "devops", "full stack", "software engineer intern",
)  # fmt: skip
JOBICY_CATEGORIES = "engineering,data-science,admin,qa-testing"
COMPUTING_STUDIES = {
    "Information Technology (IT)",
    "Mathematics (MAT)",
    "AI",
    "QUANTIC",
}
CONTEST_SITES = (
    "codeforces.com", "codechef.com", "atcoder.jp", "leetcode.com", "topcoder.com", "kaggle.com",
)  # fmt: skip


class SourceProblem(Exception):
    """A site could not be read. The message is shown to admins."""


def open_client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": "SkillVerity"}, timeout=30, follow_redirects=True)


def _get(client: httpx.Client, url: str, **options) -> httpx.Response:
    try:
        response = client.get(url, **options)
    except httpx.HTTPError as error:
        raise SourceProblem("The site did not answer.") from error
    if response.is_error:
        raise SourceProblem(f"The site answered with error {response.status_code}.")
    return response


def _web_link(value: object) -> str | None:
    return value if isinstance(value, str) and re.match(r"https?://[^\s/]+", value) else None


def _job(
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
) -> dict | None:
    """One job ready to save, or None when it does not suit our students."""
    title, company = html.unescape(title).strip(), html.unescape(company).strip()
    if _SENIOR_TITLE.search(title) or not (_web_link(url) and _web_link(apply_url)):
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
        "remote": True,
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


def himalayas(client: httpx.Client) -> Iterator[dict]:
    for number, query in enumerate(HIMALAYAS_SEARCHES):
        if number:
            time.sleep(2)
        url = "https://himalayas.app/jobs/api/search"
        params = {"q": query, "country": "PK", "sort": "recent"}
        try:
            jobs = _get(client, url, params=params).json()["jobs"]
        except SourceProblem:
            if number:  # Keep what the earlier searches found.
                return
            raise
        for item in jobs:
            if {level.lower() for level in item.get("seniority") or []} & TOO_SENIOR:
                continue
            open_to = item.get("locationRestrictions") or []
            job = _job(
                source="himalayas",
                external_id=item["guid"],
                title=item["title"],
                company=item["companyName"],
                place="Remote, open to Pakistan" if open_to else "Remote, worldwide",
                kind=item.get("employmentType"),
                description=item["description"],
                url=item["guid"],
                apply_url=item["applicationLink"],
                posted=datetime.fromtimestamp(int(item["pubDate"]), UTC),
                expires=datetime.fromtimestamp(int(item["expiryDate"]), UTC)
                if item.get("expiryDate")
                else None,
            )
            if job:
                yield job


def jobicy(client: httpx.Client) -> Iterator[dict]:
    params = {"count": 100, "geo": "anywhere", "industry": JOBICY_CATEGORIES}
    for _ in range(5):
        page = _get(client, "https://jobicy.com/api/jobs", params=params).json()
        for item in page["jobs"]:
            if set(item.get("jobLevelSlugs") or []) & TOO_SENIOR:
                continue
            kinds = item.get("jobType") or []
            job = _job(
                source="jobicy",
                external_id=str(item["id"]),
                title=item["jobTitle"],
                company=item["companyName"],
                place="Remote, worldwide",
                kind=", ".join(kinds) if isinstance(kinds, list) else kinds,
                description=item["jobDescription"],
                url=item["url"],
                apply_url=item["url"],
                posted=datetime.fromisoformat(item["pubDate"]),
                expires=datetime.fromisoformat(item["expiryDate"])
                if item.get("expiryDate")
                else None,
            )
            if job:
                yield job
        if not page.get("nextCursor"):
            return
        params["cursor"] = page["nextCursor"]


def erasmus_mundus(client: httpx.Client) -> Iterator[dict]:
    feed = _get(client, "https://www.eacea.ec.europa.eu/node/253/rss_en").content
    if b"<!DOCTYPE" in feed or b"<!ENTITY" in feed:
        raise SourceProblem("The feed has an unexpected format.")
    try:
        items = ElementTree.fromstring(feed).iter("item")  # noqa: S314
        for item in items:
            groups: dict[str, list[str]] = {}
            for category in item.iter("category"):
                groups.setdefault(category.get("domain", ""), []).append(category.text or "")
            link = _web_link((item.findtext("link") or "").strip())
            if not link or not COMPUTING_STUDIES & set(groups.get("Studies", [])):
                continue
            length = (groups.get("ECTS Duration") or [""])[0]
            universities = len(groups.get("EMJMD Universities", []))
            yield {
                "source": "erasmus",
                "external_id": item.findtext("{http://www.w3.org/2005/Atom}id") or link,
                "kind": "scholarship",
                "title": (item.findtext("title") or "").strip()[:200],
                "organiser": "Erasmus Mundus, European Union",
                "summary": (
                    f"A joint master's programme run by {universities} universities"
                    f"{f', {length}' if length else ''}. Check who can apply, the scholarship and"
                    " the closing date on the programme's own page."
                ),
                "place": "Europe",
                "url": link,
                "starts_at": None,
                "closes_at": None,
            }
    except ElementTree.ParseError as error:
        raise SourceProblem("The feed could not be read.") from error


def clist(client: httpx.Client) -> Iterator[dict]:
    settings = get_settings()
    now = datetime.now(UTC)
    response = _get(
        client,
        "https://clist.by/api/v4/contest/",
        headers={"Authorization": f"ApiKey {settings.clist_username}:{settings.clist_api_key}"},
        params={
            "format": "json",
            "limit": 100,
            "order_by": "start",
            "start__gte": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "start__lte": (now + timedelta(days=45)).strftime("%Y-%m-%dT%H:%M:%S"),
            "resource__in": ",".join(CONTEST_SITES),
        },
    )
    for item in response.json()["objects"]:
        link = _web_link(item.get("href"))
        if not link:
            continue
        starts = datetime.fromisoformat(item["start"]).replace(tzinfo=UTC)
        yield {
            "source": "clist",
            "external_id": str(item["id"]),
            "kind": "competition",
            "title": item["event"][:200],
            "organiser": str(item.get("host") or item.get("resource") or "CLIST")[:160],
            "summary": "An online programming contest. Register on the contest's own page.",
            "place": "Online",
            "url": link,
            "starts_at": starts,
            "closes_at": starts,
        }


@dataclass(frozen=True)
class Site:
    table: type[Job] | type[Opportunity]
    read: Callable[[httpx.Client], Iterator[dict]]
    every: timedelta
    is_ready: Callable[[], bool] = lambda: True


SITES: dict[str, Site] = {
    "himalayas": Site(Job, himalayas, timedelta(hours=12)),
    "jobicy": Site(Job, jobicy, timedelta(hours=12)),
    "erasmus": Site(Opportunity, erasmus_mundus, timedelta(days=1)),
    "clist": Site(
        Opportunity,
        clist,
        timedelta(hours=12),
        lambda: bool(get_settings().clist_username and get_settings().clist_api_key),
    ),
}


def _save(db: Session, table: type[Job] | type[Opportunity], rows: list[dict]) -> None:
    for row in rows:
        statement = insert(table).values(**row)
        changes = {name: statement.excluded[name] for name in row}
        db.execute(
            statement.on_conflict_do_update(
                index_elements=[table.source, table.external_id],
                set_=changes | {"seen_at": datetime.now(UTC)},
            )
        )


def _without_copies(db: Session, source: str, rows: list[dict]) -> list[dict]:
    """Leave out a job that another site, or a company here, already gave us."""
    now = datetime.now(UTC)
    known = set(
        db.scalars(
            select(Job.fingerprint).where(
                Job.source != source, Job.closed_at.is_(None), Job.expires_at > now
            )
        )
    )
    kept: dict[str, dict] = {}
    for row in rows:
        if row["fingerprint"] not in known and row["expires_at"] > now:
            kept.setdefault(row["fingerprint"], row)
    return list(kept.values())


def _close_ended_jobicy_jobs(client: httpx.Client, db: Session) -> None:
    ids = db.scalars(
        select(Job.external_id).where(Job.source == "jobicy", Job.closed_at.is_(None)).limit(300)
    ).all()
    for start in range(0, len(ids), 100):
        some = ",".join(ids[start : start + 100])
        answer = _get(client, "https://jobicy.com/api/jobs/status", params={"ids": some}).json()
        closed = [str(job["id"]) for job in answer["jobs"] if job["status"] == "closed"]
        db.execute(
            update(Job)
            .where(Job.source == "jobicy", Job.external_id.in_(closed))
            .values(closed_at=datetime.now(UTC))
        )


def claim(db: Session, name: str, every: timedelta) -> bool:
    """Only one server may collect from a site, and only when it is time again."""
    now = datetime.now(UTC)
    db.execute(insert(SourceRun).values(source=name).on_conflict_do_nothing())
    claimed = db.scalar(
        update(SourceRun)
        .where(
            SourceRun.source == name,
            or_(
                SourceRun.started_at.is_(None),
                SourceRun.started_at < now - every,
                # The server stopped in the middle, so nobody is working on it any more.
                (SourceRun.started_at < now - timedelta(hours=1))
                & (
                    SourceRun.finished_at.is_(None) | (SourceRun.finished_at < SourceRun.started_at)
                ),
            ),
        )
        .values(started_at=now)
        .returning(SourceRun.source)
    )
    db.commit()
    return claimed is not None


def collect(name: str) -> None:
    site = SITES[name]
    problem, rows = None, []
    with Session(get_engine()) as db:
        if not site.is_ready() or not claim(db, name, site.every):
            return
    try:
        with open_client() as client:
            rows = list(site.read(client))
            with Session(get_engine()) as db:
                if site.table is Job:
                    rows = _without_copies(db, name, rows)
                _save(db, site.table, rows)
                if name == "jobicy":
                    _close_ended_jobicy_jobs(client, db)
                db.commit()
    except SourceProblem as error:
        problem = str(error)
    except Exception:
        log.exception("Collecting from %s failed", name)
        problem = "The site sent something we could not read."
    finish(name, len(rows), problem)


def finish(name: str, found: int, problem: str | None, keep_found: bool = False) -> None:
    with Session(get_engine()) as db:
        changes = {"finished_at": datetime.now(UTC), "problem": problem}
        if not problem or keep_found:
            changes["found"] = found
        db.execute(update(SourceRun).where(SourceRun.source == name).values(**changes))
        db.commit()


def check_links() -> None:
    """Once a week, see if every page our roadmaps link to is still there."""
    with Session(get_engine()) as db:
        if not claim(db, LINKS, timedelta(days=7)):
            return
    links, gone = all_links(), []
    with open_client() as client:
        for number, link in enumerate(links):
            if number:
                time.sleep(1)
            try:
                if client.get(link).status_code in (404, 410):
                    gone.append(link)
            except httpx.HTTPError:
                log.info("A learning page did not answer: %s", link)
    finish(
        LINKS,
        len(links) - len(gone),
        f"These pages are gone: {', '.join(gone)}." if gone else None,
        keep_found=True,
    )


def tidy_up() -> None:
    """Forget what ended a while ago."""
    now = datetime.now(UTC)
    old = now - timedelta(days=30)
    with Session(get_engine()) as db:
        db.execute(
            delete(Job).where(
                Job.source != "skillverity", or_(Job.expires_at < old, Job.closed_at < old)
            )
        )
        db.execute(
            delete(Opportunity).where(
                or_(
                    Opportunity.closes_at < old,
                    # No closing date is given, so rely on the site still listing it.
                    (Opportunity.closes_at.is_(None))
                    & (Opportunity.seen_at < now - timedelta(days=60)),
                )
            )
        )
        db.commit()


def keep_collecting(stop: threading.Event, more: list[Callable[[], None]]) -> None:
    """Runs beside the API. Each site is only asked when its own time has come."""
    stop.wait(5)
    while not stop.is_set():
        for name in SITES:
            if stop.is_set():
                return
            try:
                collect(name)
            except Exception:
                log.exception("Collecting could not start for %s", name)
        for task in (tidy_up, *more, check_links):
            try:
                task()
            except Exception:
                log.exception("%s failed", task.__name__)
        stop.wait(15 * 60)
