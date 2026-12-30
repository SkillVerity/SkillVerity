"""The sources that need no key: employers, RemoteJobs.org, Codeforces, events and our own list."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import events, job_boards, job_sources
from app.config import get_settings

NOW = datetime.now(UTC)
WEEK_AGO = (NOW - timedelta(days=7)).isoformat()
YEARS_AGO = (NOW - timedelta(days=900)).isoformat()


@pytest.fixture
def web(monkeypatch):
    """Answers by a part of the address."""
    answers = {}

    def handle(request):
        for part, answer in answers.items():
            if part in str(request.url):
                return httpx.Response(200, json=answer)
        return httpx.Response(404)

    client = lambda: httpx.Client(transport=httpx.MockTransport(handle))  # noqa: E731
    monkeypatch.setattr(job_sources, "open_client", client)
    return answers


def saved(engine, table):
    with engine.connect() as db:
        return db.execute(text(f"select * from app.{table} order by title")).mappings().all()


def greenhouse(number, title="Python Developer", place="Hybrid - Lahore", posted=WEEK_AGO):
    return {
        "id": number,
        "title": title,
        "location": {"name": place},
        "content": "&lt;p&gt;Python&lt;/p&gt;",
        "absolute_url": f"https://boards.greenhouse.io/x/jobs/{number}",
        "first_published": posted,
    }


def test_jobs_in_pakistan_come_from_the_employers_own_lists(engine, web, monkeypatch):
    monkeypatch.setattr(job_boards, "GREENHOUSE", {"x": "Motive"})
    monkeypatch.setattr(job_boards, "LEVER", {"y": "Educative"})
    monkeypatch.setattr(job_boards, "SMARTRECRUITERS", {"z": "NielsenIQ"})
    web["greenhouse"] = {
        "jobs": [
            greenhouse(1),
            greenhouse(2, title="Python Tester", posted=YEARS_AGO),
            greenhouse(3, title="Python Analyst", place="Austin, Texas"),
            greenhouse(4, title="Senior Python Developer"),
        ]
    }
    lever = {
        "id": "a",
        "text": "Django Developer",
        "country": "PK",
        "categories": {"commitment": "Full-time", "allLocations": ["Lahore"]},
        "description": "Django",
        "lists": [{"text": "You need", "content": "<li>Docker</li>"}],
        "hostedUrl": "https://jobs.lever.co/y/a",
        "createdAt": (NOW - timedelta(days=3)).timestamp() * 1000,
    }
    web["lever.co"] = [lever, lever | {"id": "b", "text": "Go", "country": "US"}]
    old = {"id": "8", "name": "PHP", "releasedDate": YEARS_AGO}
    new = {
        "id": "9",
        "name": "React Developer",
        "releasedDate": WEEK_AGO,
        "location": {"city": "Karachi"},
        "typeOfEmployment": {"label": "Full-time"},
    }
    web["postings/9"] = {
        "jobAd": {"sections": {"a": {"text": "React"}, "b": {"title": "No text"}}},
        "postingUrl": "https://jobs.smartrecruiters.com/z/9",
    }
    web["postings?"] = {"content": [old, new]}

    job_sources.collect("employers")
    rows = {row["title"]: row for row in saved(engine, "jobs")}
    assert set(rows) == {"Python Developer", "Django Developer", "React Developer"}
    assert rows["Django Developer"]["place"] == "Lahore, Pakistan"
    assert set(rows["Django Developer"]["required_skills"]) == {"Django", "Docker"}
    assert rows["React Developer"]["apply_url"] == "https://jobs.smartrecruiters.com/z/9"
    assert not rows["Python Developer"]["remote"]
    # It stays only as long as the employer keeps listing it.
    assert rows["Python Developer"]["expires_at"] < NOW + timedelta(days=3)


def test_a_worldwide_label_is_not_enough(engine, web):
    job = {
        "company": {"name": "Acme"},
        "type": "internship",
        "description": "Python",
        "url": "https://remotejobs.org/a",
        "apply_url": "https://remotejobs.org/a",
        "posted_at": WEEK_AGO,
    }
    web["remotejobs.org"] = {
        "data": [
            job | {"id": "1", "title": "Python Intern", "location": "India, Pakistan"},
            job | {"id": "2", "title": "US Python Job", "location": "Anywhere in the World"},
            job | {"id": "3", "title": "Python Job", "location": None},
        ],
        "pagination": {"has_more": False},
    }
    job_sources.collect("remotejobs")
    (row,) = saved(engine, "jobs")
    assert (row["title"], row["employment_type"]) == ("Python Intern", "Internship")


def test_every_official_entry_is_complete_and_on_a_safe_page():
    entries = events.OFFICIAL["opportunities"]
    assert len({item["id"] for item in entries}) == len(entries)
    for item in entries:
        assert item["url"].startswith("https://")
        assert item["title"] and item["organiser"] and item["summary"] and item["place"]
        for name in ("opens_at", "closes_at"):
            if name in item:
                assert datetime.fromisoformat(item[name]).tzinfo, item["id"]


def test_closed_and_unchecked_programmes_are_left_out(client, person, engine, web, monkeypatch):
    def entry(name, **more):
        return {
            "id": name, "kind": "internship", "title": name, "organiser": "O", "summary": "S",
            "place": "Remote", "url": "https://o.example/",
        } | more  # fmt: skip

    later, before = (NOW + timedelta(days=9)).isoformat(), (NOW - timedelta(days=1)).isoformat()
    listed = {
        "check_again": later,
        "opportunities": [entry("Open", closes_at=later), entry("No date"),
                          entry("Closed", closes_at=before)],
    }  # fmt: skip
    monkeypatch.setattr(events, "OFFICIAL", listed)

    def titles():
        with engine.begin() as db:
            db.execute(text("delete from app.source_runs"))
        job_sources.collect("official")
        rows = client.get("/me/opportunities", headers=person("student").headers).json()
        return [row["title"] for row in rows]

    assert titles() == ["Open", "No date"]
    # Nobody checked again in time, and an entry was taken off the list.
    listed["check_again"] = before
    assert titles() == ["Open"]
    listed["opportunities"].pop(0)
    assert titles() == []


def test_contests_and_events_that_a_student_can_join(engine, web):
    soon = (NOW + timedelta(days=5)).timestamp()
    web["codeforces"] = {
        "result": [
            {"id": 5, "name": "Round 5", "phase": "BEFORE", "startTimeSeconds": soon},
            {"id": 4, "name": "Round 4", "phase": "FINISHED", "startTimeSeconds": soon},
            {"id": 6, "name": "No date yet", "phase": "BEFORE"},
        ]
    }
    english, german = [[{"key": "language", "value": value}] for value in ("english", "german")]

    def event(name, place="Online", tags=english, day=soon, link="https://e.example/"):
        return {
            "name": name, "location": place, "tags": tags, "date": [day * 1000],
            "hyperlink": link, "status": "open",
        }  # fmt: skip

    web["developers.events"] = [
        event("AI Hackathon"),
        event("DevFest", place="Lahore (Pakistan)", tags=[], link="https://d.example/"),
        event("Konferenz", tags=german),
        event("Far away", place="Paris (France)"),
        event("Next year", day=soon + 300 * 86_400),
        event("Trick", link="javascript:alert(1)"),
    ]
    job_sources.collect("codeforces")
    job_sources.collect("events")
    rows = {row["title"]: (row["kind"], row["place"]) for row in saved(engine, "opportunities")}
    assert rows == {
        "Round 5": ("competition", "Online"),
        "AI Hackathon": ("hackathon", "Online"),
        "DevFest": ("event", "Lahore (Pakistan)"),
    }


def test_hackathons_in_pakistan_that_students_can_join(engine, web):
    start = (NOW + timedelta(days=20)).isoformat()

    def event(name, **more):
        return {
            "id": name, "title": name, "status": "published", "start_at": start,
            "event_summary": "Open to everyone.", "location": {"city": "Lahore"},
            "organizer": "FAST", "schedule": [], "registration_url": "https://h.example/",
        } | more  # fmt: skip

    closing = [{"event": "Registration closes", "date": f"{NOW + timedelta(days=9):%Y-%m-%d}"}]
    closed = [{"event": "Registration closes", "date": f"{NOW - timedelta(days=9):%Y-%m-%d}"}]
    web["pakistanhackathons.com"] = {
        "events": [
            event("Code Night", schedule=closing),
            event("Online Jam", location=None),
            event("Teen Hack", event_summary="A teen-only hackathon"),
            event("Too late", schedule=closed),
            event("Draft", status="draft"),
        ]
    }
    job_sources.collect("pakistan-hackathons")
    first, second = saved(engine, "opportunities")
    assert (first["title"], first["place"], first["kind"]) == ("Code Night", "Lahore", "hackathon")
    assert first["closes_at"] < first["starts_at"]
    assert (second["title"], second["place"]) == ("Online Jam", "Online")
    assert second["closes_at"] == second["starts_at"]


def test_himalayas_is_read_page_by_page(engine, monkeypatch):
    asked = []

    def job(number):
        return {
            "guid": f"https://himalayas.app/{number}", "title": f"Python Job {number}",
            "companyName": "A", "description": "Python", "pubDate": NOW.timestamp(),
            "applicationLink": f"https://himalayas.app/{number}/apply",
        }  # fmt: skip

    def handle(request):
        asked.append(dict(request.url.params))
        page = int(request.url.params["page"])
        jobs = [job(page * 100 + n) for n in range(20 if page == 1 else 3)]
        return httpx.Response(200, content=json.dumps({"jobs": jobs}))

    client = lambda: httpx.Client(transport=httpx.MockTransport(handle))  # noqa: E731
    monkeypatch.setattr(job_sources, "open_client", client)
    monkeypatch.setattr(job_sources.time, "sleep", lambda _: None)
    job_sources.collect("himalayas")
    assert len(asked) == 2 * len(job_sources.HIMALAYAS_SEARCHES)
    assert len(saved(engine, "jobs")) == 23


def jooble_job(number, title="Python Developer", **changes):
    return {
        "id": number,
        "title": title,
        "location": "Lahore",
        "snippet": "...We need <b>Python</b> and Docker...",
        "type": "Full-time",
        "link": f"https://pk.jooble.org/jdp/{number}",
        "company": "Ravi Tech",
        "updated": WEEK_AGO[:19] + ".0000000",
    } | changes


@pytest.fixture
def jooble(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "jooble_api_key", "secret-key")
    monkeypatch.setattr(settings, "site_url", "http://localhost:3000")
    monkeypatch.setattr(job_boards, "JOOBLE_SEARCHES", ("one", "two"))
    monkeypatch.setattr(job_boards.time, "sleep", lambda _: None)
    answers = [httpx.Response(200, json={"jobs": []})]

    def handle(request):
        assert request.url.path == "/api/secret-key"
        return answers.pop(0) if len(answers) > 1 else answers[0]

    client = lambda: httpx.Client(transport=httpx.MockTransport(handle))  # noqa: E731
    monkeypatch.setattr(job_sources, "open_client", client)
    return answers


def test_jooble_jobs_keep_their_link_and_name(engine, jooble):
    found = [
        jooble_job(1),
        jooble_job(2, title="Python Tester", updated=YEARS_AGO[:19]),
        jooble_job(3, title="Senior Python Developer"),
        jooble_job(4, title="React Intern", location="Work from home", company=""),
    ]
    jooble.insert(0, httpx.Response(200, json={"jobs": found}))
    jooble[1] = httpx.Response(429)  # The second search is refused, and the first one stays.
    job_sources.collect("jooble")
    first, second = saved(engine, "jobs")
    assert (first["title"], first["place"]) == ("Python Developer", "Lahore, Pakistan")
    assert first["apply_url"] == first["source_url"] == "https://pk.jooble.org/jdp/1"
    assert set(first["required_skills"]) == {"Python", "Docker"}
    assert "Read the full advert on Jooble" in first["description"] and not first["remote"]
    assert second["remote"] and second["place"] == "Remote, open to Pakistan"
    assert second["company_name"] == "Company named on Jooble"


@pytest.mark.parametrize(("status", "words"), [(403, "key"), (429, "tomorrow"), (500, "500")])
def test_a_jooble_problem_is_explained_without_the_key(engine, jooble, status, words):
    jooble[0] = httpx.Response(status)
    job_sources.collect("jooble")
    with engine.connect() as db:
        problem = db.scalar(text("select problem from app.source_runs where source = 'jooble'"))
    assert words in problem and "secret" not in problem


def test_jooble_jobs_are_not_shown_on_a_public_website_without_permission(
    engine, jooble, monkeypatch
):
    jooble[0] = httpx.Response(200, json={"jobs": [jooble_job(1)]})
    job_sources.collect("jooble")
    settings = get_settings()

    def start_api():
        with Session(engine) as db:
            job_sources.remove_jobs_we_may_not_show(db)
        return len(saved(engine, "jobs"))

    assert start_api() == 1
    monkeypatch.setattr(settings, "site_url", "https://skillverity.example")
    monkeypatch.setattr(settings, "jooble_allowed", True)
    assert start_api() == 1
    monkeypatch.setattr(settings, "jooble_allowed", False)
    assert start_api() == 0
    with engine.begin() as db:
        db.execute(text("delete from app.source_runs"))
    job_sources.collect("jooble")
    assert saved(engine, "jobs") == []
