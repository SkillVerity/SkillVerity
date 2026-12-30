import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app import job_sources
from app.job_ads import fingerprint
from app.matching import match
from app.models import Evaluation, Job, Profile, SkillScoreRow, SourceRun
from app.routers.jobs import matched_jobs

NOW = datetime.now(UTC)
POST = {
    "title": "Junior backend developer",
    "city": "Lahore",
    "description": "Write Python and build REST APIs.",
    "required_skills": ["Python", "REST APIs", "PostgreSQL", "Docker"],
    "preferred_skills": ["Redis", "Python"],
}


def make_job(**changes):
    values = {
        "source": "himalayas",
        "external_id": uuid.uuid4().hex,
        "fingerprint": uuid.uuid4().hex,
        "title": "Python developer",
        "company_name": "Acme",
        "place": "Remote, worldwide",
        "remote": True,
        "description": "Python",
        "source_url": "https://himalayas.app/x",
        "apply_url": "https://himalayas.app/x?apply",
        "required_skills": ["Python"],
        "preferred_skills": [],
        "min_years": None,
        "needs_degree": False,
        "posted_at": NOW,
        "expires_at": NOW + timedelta(days=5),
    }
    return Job(**(values | changes))


def test_the_approved_sample_match_adds_up_to_66():
    """Ayesha and the Lahore job from the designs: 41 + 0 + 10 + 10 + 5."""
    job = make_job(
        remote=False,
        place="Lahore",
        required_skills=["Python", "REST APIs", "PostgreSQL", "Docker"],
        preferred_skills=["Redis"],
        min_years=0,
        needs_degree=True,
    )
    student = Profile(city="Lahore", has_degree=True, years_experience=0)
    fit = match(job, student, {"Python": 78, "REST APIs": 64, "PostgreSQL": 61, "Docker": 6})
    assert [part.points for part in fit.parts] == [41, 0, 10, 10, 5]
    assert fit.percent == 66
    assert [part.reason for part in fit.parts[:3]] == [
        "3 of 4 proven", "0 of 1 proven", "Open to fresh graduates",
    ]  # fmt: skip


def test_missing_details_never_raise_a_match():
    job = make_job(remote=False, place="Karachi", min_years=2, needs_degree=True)
    unknown = match(job, Profile(), {"Python": 90})
    assert [part.points for part in unknown.parts] == [55, 20, 4, 0, 2]
    known = match(
        job, Profile(city="karachi ", has_degree=True, years_experience=2), {"Python": 90}
    )
    assert known.percent == 100


@pytest.fixture
def student(person, engine):
    user = person("student")
    with Session(engine) as db:
        evaluation = Evaluation(profile_id=user.id, status="scored", scored_at=NOW)
        db.add(evaluation)
        db.flush()
        db.add(
            SkillScoreRow(
                evaluation_id=evaluation.id, skill="Python", github=50, leetcode=0, cv=9, total=59
            )
        )
        db.commit()
    return user


def add(engine, *rows):
    with Session(engine, expire_on_commit=False) as db:
        db.add_all(rows)
        db.commit()
    return rows


def test_students_see_related_open_jobs_with_the_best_first(client, student, engine):
    best, weak, *_ = add(
        engine,
        make_job(title="Best"),
        make_job(title="Weak", required_skills=["Python", "Docker"]),
        make_job(title="Unrelated", required_skills=["PHP"]),
        make_job(title="Expired", expires_at=NOW - timedelta(minutes=1)),
        make_job(title="Closed", closed_at=NOW),
    )
    answer = client.get("/me/jobs", headers=student.headers).json()
    assert [job["title"] for job in answer["jobs"]] == ["Best", "Weak"]
    assert answer["has_scores"] and answer["jobs"][0]["match"]["percent"] == 100
    detail = client.get(f"/me/jobs/{weak.id}", headers=student.headers).json()
    assert detail["apply_url"] == weak.apply_url and not detail["closed"]
    assert client.get(f"/me/jobs/{uuid.uuid4()}", headers=student.headers).status_code == 404


def test_a_student_without_scores_is_told_so(client, person, engine):
    add(engine, make_job())
    user = person("student")
    assert client.get("/me/jobs", headers=user.headers).json() == {"has_scores": False, "jobs": []}


def test_a_pasted_ad_is_compared_and_not_saved(client, student, engine):
    def check(ad):
        return client.post("/me/job-ad", json={"text": ad}, headers=student.headers)

    fit = check("Remote job. You write Python and use Docker.").json()
    assert {skill["skill"]: skill["proven"] for skill in fit["skills"]} == {
        "Python": True, "Docker": False,
    }  # fmt: skip
    assert check("We sell shoes.").status_code == 422
    with engine.connect() as db:
        assert db.scalar(text("select count(*) from app.jobs")) == 0


@pytest.fixture
def employer(client, person):
    user, admin = person("employer", email="sana@northline.example"), person("admin")
    details = {"name": "Northline", "website": "northline.example", "secp_number": "1", "city": "L"}
    company = client.put("/me/company", json=details, headers=user.headers).json()

    def approve():
        client.post(
            f"/admin/companies/{company['id']}/decision",
            json={"decision": "approved"},
            headers=admin.headers,
        )

    user.approve = approve
    return user


def post(client, user, **changes):
    return client.post("/me/company/jobs", json=POST | changes, headers=user.headers)


def test_only_a_checked_company_can_post(client, employer, student):
    assert post(client, employer).status_code == 403
    employer.approve()
    job = post(client, employer)
    assert job.status_code == 201 and job.json()["preferred_skills"] == ["Redis"]
    assert post(client, employer).status_code == 409
    assert post(client, employer, city="Karachi").status_code == 201
    assert post(client, student, title="X").status_code == 403

    seen = client.get("/me/jobs", headers=student.headers).json()["jobs"]
    assert {row["source"] for row in seen} == {"skillverity"} and len(seen) == 2
    detail = client.get(f"/me/jobs/{job.json()['id']}", headers=student.headers).json()
    assert detail["apply_url"] is None and detail["can_apply"]

    closed = client.post(
        f"/me/company/jobs/{job.json()['id']}/close", headers=employer.headers
    ).json()
    assert closed["closed_at"]
    assert len(client.get("/me/jobs", headers=student.headers).json()["jobs"]) == 1


def test_a_company_cannot_close_the_job_of_another(client, employer, engine):
    employer.approve()
    (other,) = add(engine, make_job())
    url = f"/me/company/jobs/{other.id}/close"
    assert client.post(url, headers=employer.headers).status_code == 404


@pytest.mark.parametrize(
    "changes",
    [
        {"required_skills": []},
        {"required_skills": ["Juggling"]},
        {"title": " "},
        {"min_years": -1},
    ],
)
def test_bad_posts_are_refused(client, employer, changes):
    employer.approve()
    assert post(client, employer, **changes).status_code == 422


def himalayas_job(**changes):
    return {
        "guid": f"https://himalayas.app/companies/acme/jobs/{uuid.uuid4().hex}",
        "title": "Python Developer",
        "companyName": "Acme &amp; Sons",
        "seniority": ["Mid-level"],
        "locationRestrictions": [],
        "employmentType": "Full Time",
        "description": "<p>Write <b>Python</b>.</p>",
        "applicationLink": "https://himalayas.app/apply?utm=1",
        "pubDate": int(NOW.timestamp()),
        "expiryDate": int((NOW + timedelta(days=20)).timestamp()),
    } | changes


def sites(monkeypatch, **answers):
    """Answers by the last part of the address. A number is an error code."""
    asked = []

    def handle(request):
        asked.append(request)
        key = request.url.path.rstrip("/").rsplit("/", 1)[-1]
        answer = answers.get(key, 404)
        if isinstance(answer, int):
            return httpx.Response(answer)
        if isinstance(answer, bytes):
            return httpx.Response(200, content=answer)
        return httpx.Response(200, json=answer)

    monkeypatch.setattr(
        job_sources, "open_client", lambda: httpx.Client(transport=httpx.MockTransport(handle))
    )
    monkeypatch.setattr(job_sources.time, "sleep", lambda _: None)
    return asked


def saved(engine, table="jobs"):
    with engine.connect() as db:
        return db.execute(text(f"select * from app.{table} order by title")).mappings().all()


def test_himalayas_jobs_are_saved_once_with_their_own_link(engine, monkeypatch):
    jobs = [
        himalayas_job(),
        himalayas_job(title="Senior Python Developer"),
        himalayas_job(title="Coach", seniority=["Director"]),
        himalayas_job(title="Cook", description="Cooking"),
        himalayas_job(title="Trick Python", applicationLink="javascript:alert(1)"),
    ]
    asked = sites(monkeypatch, search={"jobs": jobs})
    job_sources.collect("himalayas")
    (row,) = saved(engine)
    assert row["apply_url"] == "https://himalayas.app/apply?utm=1"
    assert (row["company_name"], row["description"]) == ("Acme & Sons", "Write Python.")
    count = len(asked)
    job_sources.collect("himalayas")
    assert len(asked) == count  # Not asked again before its time.


def test_a_job_on_two_sites_is_shown_once(engine, monkeypatch):
    add(engine, make_job(fingerprint=fingerprint("Python developer", "Acme & Sons")))
    sites(monkeypatch, search={"jobs": [himalayas_job(title="Python Developer")]})
    with Session(engine) as db:
        db.execute(text("update app.jobs set source = 'jobicy'"))
        db.commit()
    job_sources.collect("himalayas")
    assert len(saved(engine)) == 1


def test_jobicy_jobs_that_ended_are_closed(engine, monkeypatch):
    add(engine, make_job(source="jobicy", external_id="7"))
    item = {
        "id": 8,
        "url": "https://jobicy.com/jobs/8",
        "jobTitle": "Data Engineer",
        "companyName": "B",
        "jobLevelSlugs": [],
        "jobType": ["Full-Time"],
        "jobDescription": "Python",
        "pubDate": NOW.isoformat(),
        "expiryDate": None,
    }
    status = {"jobs": [{"id": 7, "status": "closed"}, {"id": 8, "status": "unknown"}]}
    sites(monkeypatch, jobs={"jobs": [item], "nextCursor": None}, status=status)
    job_sources.collect("jobicy")
    assert {row["external_id"]: bool(row["closed_at"]) for row in saved(engine)} == {
        "7": True, "8": False,
    }  # fmt: skip


FEED = """<?xml version="1.0"?><rss xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<item><title>Master in AI</title><link>https://ai.example/</link><atom:id>n/1</atom:id>
<category domain="Studies">AI</category><category domain="EMJMD Universities">A</category></item>
<item><title>Master in Art</title><link>https://art.example/</link>
<category domain="Studies">Art (ART)</category></item></channel></rss>"""


def test_only_computing_scholarships_are_kept(client, person, engine, monkeypatch):
    sites(monkeypatch, rss_en=FEED.encode())
    job_sources.collect("erasmus")
    rows = client.get("/me/opportunities", headers=person("student").headers).json()
    assert [(row["title"], row["kind"]) for row in rows] == [("Master in AI", "scholarship")]


def test_contests_need_a_key(engine, monkeypatch):
    asked = sites(monkeypatch, contest={"objects": []})
    job_sources.collect("clist")
    assert asked == []


def test_contests_are_read_with_a_key(engine, monkeypatch):
    settings = job_sources.get_settings().model_copy(
        update={"clist_username": "u", "clist_api_key": "k"}
    )
    monkeypatch.setattr(job_sources, "get_settings", lambda: settings)
    contest = {
        "id": 1,
        "event": "Round 1",
        "href": "https://codeforces.com/1",
        "host": "codeforces.com",
    }
    contest["start"] = (NOW + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S")
    asked = sites(monkeypatch, contest={"objects": [contest]})
    job_sources.collect("clist")
    assert asked[0].headers["authorization"] == "ApiKey u:k"
    assert saved(engine, "opportunities")[0]["organiser"] == "codeforces.com"


@pytest.mark.parametrize("answer", [500, b"not json", {"other": 1}])
def test_a_broken_site_is_noted_and_keeps_old_jobs(client, person, engine, monkeypatch, answer):
    add(engine, make_job())
    sites(monkeypatch, search=answer)
    job_sources.collect("himalayas")
    assert len(saved(engine)) == 1
    rows = client.get("/admin/sources", headers=person("admin").headers).json()
    himalayas = next(row for row in rows if row["source"] == "himalayas")
    assert himalayas["problem"] and himalayas["finished_at"]


def test_old_jobs_are_forgotten_but_company_jobs_stay(engine, client, employer):
    employer.approve()
    post(client, employer)
    add(engine, make_job(expires_at=NOW - timedelta(days=40)), SourceRun(source="x"))
    with engine.begin() as db:
        db.execute(text("update app.jobs set expires_at = now() - interval '40 days'"))
    job_sources.tidy_up()
    assert [row["source"] for row in saved(engine)] == ["skillverity"]


def test_admins_add_and_remove_opportunities(client, person):
    admin, student = person("admin"), person("student")
    body = {
        "kind": "hackathon",
        "title": "Lahore Code Sprint",
        "organiser": "Ravi Tech Hub",
        "place": "Lahore",
        "url": "https://sprint.example/register",
        "closes_on": (NOW + timedelta(days=9)).date().isoformat(),
    }

    def send(user=admin, **changes):
        return client.post("/admin/opportunities", json=body | changes, headers=user.headers)

    assert send(student).status_code == 403
    assert send(url="javascript:alert(1)").status_code == 422
    assert send(closes_on="2020-01-01").status_code == 422
    added = send().json()
    assert len(client.get("/me/opportunities", headers=student.headers).json()) == 1
    url = f"/admin/opportunities/{added['id']}"
    assert client.delete(url, headers=student.headers).status_code == 403
    assert client.delete(url, headers=admin.headers).status_code == 204
    assert client.get("/me/opportunities", headers=student.headers).json() == []


def test_matching_details_are_saved(client, person):
    user = person("student")
    body = {"city": " Lahore ", "has_degree": True, "years_experience": 1}
    student = client.patch("/me/student", json=body, headers=user.headers).json()["student"]
    assert (student["city"], student["has_degree"], student["years_experience"]) == (
        "Lahore",
        True,
        1,
    )
    bad = client.patch("/me/student", json={"years_experience": 99}, headers=user.headers)
    assert bad.status_code == 422


def test_lists_do_not_load_the_long_text_of_every_job(engine, person):
    add(engine, make_job(description="Python " * 1000))
    with Session(engine) as db:
        student = db.get(Profile, person("student").id)
        ((job, _),) = matched_jobs(db, student, {"Python": 60})
        assert "description" in inspect(job).unloaded
        assert job.description.startswith("Python")
