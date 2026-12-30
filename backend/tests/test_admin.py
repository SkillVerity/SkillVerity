import copy

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import admin, job_sources
from app.models import Company, RuleVersion, SkillAlias, SourceRun
from app.routers import admin as routes
from app.scoring import RULES
from app.skills import find_skills, use_aliases
from tests.conftest import give_scores
from tests.test_jobs import add, make_job

RULES_NOW = {
    "required": 55, "preferred": 20, "experience": 10, "education": 10, "location": 5,
    "after_month": 90, "after_half_year": 75, "after_year": 50,
}  # fmt: skip


@pytest.fixture(autouse=True)
def same_rules_after_each_test():
    before = copy.deepcopy(RULES)
    yield
    RULES.update(before)
    RULES["match"], RULES["recency"] = before["match"], before["recency"]
    use_aliases({})


@pytest.fixture
def boss(engine, person):
    user = person("admin", email="nadia@skillverity.example")
    with engine.begin() as db:
        db.execute(
            text("update app.profiles set full_name = 'Nadia Aslam' where id = :id"),
            {"id": user.id},
        )
    return user


def call(client, user, method, path, status=200, **json):
    response = client.request(method, f"/admin{path}", json=json or None, headers=user.headers)
    assert response.status_code == status, response.text
    return response.json() if response.content else None


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/home"), ("GET", "/companies"), ("GET", "/people"), ("GET", "/sources"),
        ("GET", "/jobs-by-day"), ("GET", "/repeats"), ("GET", "/skills"), ("GET", "/scoring"),
        ("GET", "/opportunities"), ("GET", "/activity"), ("POST", "/admins"), ("POST", "/scoring"),
        ("POST", "/repeats"), ("POST", "/skills/names"), ("DELETE", "/skills/names/x"),
        ("PUT", "/sources/himalayas"), ("POST", "/sources/himalayas/read"),
        ("PUT", "/people/00000000-0000-0000-0000-000000000000/pause"),
    ],
)  # fmt: skip
def test_only_admins_get_in(client, person, method, path):
    for role in ("student", "employer"):
        response = client.request(method, f"/admin{path}", json={}, headers=person(role).headers)
        assert response.status_code == 403
    assert client.request(method, f"/admin{path}", json={}).status_code == 401


def test_home_counts_what_waits_and_how_far_students_got(client, engine, person, boss):
    ready, new = person("student"), person("student")
    give_scores(engine, ready, Python=60)
    owner = person("employer")
    add(
        engine,
        Company(
            owner_id=owner.id, work_email="a@b.example", name="Chinar Labs", website="b.example",
            secp_number="1", city="Lahore", status="pending",
        ),
        SourceRun(source="jobicy", problem="The site did not answer."),
    )  # fmt: skip
    home = call(client, boss, "GET", "/home")
    assert (home["companies_waiting"], home["oldest_company"]) == (1, "Chinar Labs")
    assert [row["source"] for row in home["problems"]] == ["jobicy"]
    assert (home["students"], home["proved"], home["applied"]) == (2, 1, 0)
    assert home["weeks"][-1] == 2 and sum(home["weeks"]) == 2
    assert new.id != ready.id


def test_people_can_be_found_by_name_and_email(client, person, boss):
    person("student", email="ali@mail.example", name="Ali Hussain")
    person("employer", email="sana@firm.example", name="Sana 100%")
    everyone = call(client, boss, "GET", "/people")
    assert everyone["total"] == 3
    assert everyone["counts"] == {"student": 1, "employer": 1, "admin": 1}
    names = lambda path: [p["name"] for p in call(client, boss, "GET", path)["people"]]  # noqa: E731
    assert names("/people?q=ALI@mail") == ["Ali Hussain"]
    assert names("/people?q=%25") == ["Sana 100%"]
    assert names("/people?role=admin") == ["Nadia Aslam"]
    assert names("/people?page=2") == []


def test_a_paused_account_is_closed_and_hidden_until_it_is_opened(client, engine, person, boss):
    student = person("student")
    give_scores(engine, student, Python=60)
    choice = {
        "show_city": True, "show_unproven": True, "show_other_skills": True, "show_links": True,
        "days": None,
    }  # fmt: skip
    token = client.put("/me/share", json=choice, headers=student.headers).json()["token"]
    path = f"/people/{student.id}/pause"
    call(client, boss, "PUT", path, 422, paused=True)
    call(client, boss, "PUT", path, 204, paused=True, reason="Copied work")
    assert client.get("/me/jobs", headers=student.headers).status_code == 403
    me = client.get("/me", headers=student.headers).json()
    assert me["paused"] and me["student"] is None
    assert client.get(f"/shared/{token}").status_code == 404
    call(client, boss, "PUT", path, 204, paused=False)
    assert client.get("/me/jobs", headers=student.headers).status_code == 200
    assert client.get(f"/shared/{token}").status_code == 200
    call(client, boss, "PUT", f"/people/{boss.id}/pause", 409, paused=True, reason="x")


def test_an_admin_can_add_another_admin(client, engine, person, boss):
    call(client, boss, "POST", "/admins", 404, email="nobody@mail.example")
    friend = person("student", email="omar@mail.example")
    with engine.begin() as db:
        db.execute(text("update auth.users set email_confirmed_at = now()"))
    call(client, boss, "POST", "/admins", 204, email="Omar@mail.example")
    assert client.get("/me", headers=friend.headers).json()["role"] == "admin"
    (entry,) = [r for r in call(client, boss, "GET", "/activity") if r["action"] == "admin.granted"]
    assert entry["by"] == "Nadia Aslam"


def test_a_source_can_be_stopped_and_read_again(client, engine, boss, monkeypatch):
    read = []
    monkeypatch.setattr(routes, "collect", read.append)
    call(client, boss, "PUT", "/sources/jobicy", 204, paused=True)
    call(client, boss, "POST", "/sources/jobicy/read", 409)
    with Session(engine) as db:
        assert not job_sources.claim(db, "jobicy", job_sources.SITES["jobicy"].every)
    call(client, boss, "PUT", "/sources/jobicy", 204, paused=False)
    call(client, boss, "POST", "/sources/jobicy/read", 202)
    with Session(engine) as db:
        assert job_sources.claim(db, "jobicy", job_sources.SITES["jobicy"].every)
    call(client, boss, "POST", "/sources/jobicy/read", 409)  # Read less than an hour ago.
    call(client, boss, "PUT", "/sources/unknown", 404, paused=True)
    rows = {r["source"]: r for r in call(client, boss, "GET", "/sources")}
    assert rows["jobicy"]["paused"] is False


def test_repeats_are_decided_by_a_person(client, engine, boss):
    add(
        engine,
        make_job(title="Python Developer (Remote)"),
        make_job(title="Python Developer", source="jobicy"),
        make_job(title="Data Analyst"),
        make_job(title="Python Developer", company_name="Other"),
    )
    (pair,) = call(client, boss, "GET", "/repeats")
    ids = {"first": pair["first"]["id"], "second": pair["second"]["id"]}
    call(client, boss, "POST", "/repeats", 204, **ids, same=False)
    assert call(client, boss, "GET", "/repeats") == []
    call(client, boss, "POST", "/repeats", 204, **ids, same=True)
    with engine.connect() as db:
        assert db.scalar(text("select count(*) from app.jobs where closed_at is not null")) == 1
    assert sum(call(client, boss, "GET", "/jobs-by-day").values()) == 3


def test_another_name_for_a_skill_is_used_at_once_and_after_a_restart(client, engine, boss):
    add(engine, make_job(description="We use AWS and Postgres DB."), make_job(description="aws"))
    page = call(client, boss, "GET", "/skills")
    assert {"word": "AWS", "jobs": 2} in page["words"]
    assert page["skills"][0]["skill"] == "Python" and page["skills"][0]["open_jobs"] == 2
    assert find_skills("I know T-SQL") == set()
    call(client, boss, "POST", "/skills/names", 204, alias="T-SQL", skill="PostgreSQL")
    assert find_skills("I know T-SQL") == {"PostgreSQL"}
    call(client, boss, "POST", "/skills/names", 409, alias="postgres", skill="MySQL")
    call(client, boss, "POST", "/skills/names", 422, alias="abc", skill="Cooking")
    use_aliases({})  # As after a restart.
    with Session(engine) as db:
        assert db.get(SkillAlias, "t-sql").skill == "PostgreSQL"
        admin.load_admin_settings(db)
    assert find_skills("I know T-SQL") == {"PostgreSQL"}
    call(client, boss, "DELETE", "/skills/names/t-sql", 204)
    assert find_skills("I know T-SQL") == set()


def test_rules_have_versions_and_old_scores_stay(client, engine, person, boss):
    page = call(client, boss, "GET", "/scoring")
    assert page["current"] == RULES_NOW and page["versions"] == []
    wrong = RULES_NOW | {"required": 60, "note": "More for skills"}
    call(client, boss, "POST", "/scoring", 422, **wrong)
    upside_down = RULES_NOW | {"after_year": 95, "note": "Older is better"}
    call(client, boss, "POST", "/scoring", 422, **upside_down)

    recruiter = person("employer")
    parts = client.get("/me/company/match-parts", headers=recruiter.headers).json()
    assert parts["required"] == 55
    student = person("student")
    give_scores(engine, student, Python=60)
    new = RULES_NOW | {"required": 60, "preferred": 15, "after_year": 40}
    call(client, boss, "POST", "/scoring", 204, **new, note="More for skills")
    page = call(client, boss, "GET", "/scoring")
    assert page["current"] == new
    parts = client.get("/me/company/match-parts", headers=recruiter.headers).json()
    assert parts["required"] == 60
    assert [(v["note"], v["by"]) for v in page["versions"]] == [
        ("More for skills", "Nadia Aslam"), ("First rules", "SkillVerity"),
    ]  # fmt: skip
    assert page["versions"][1]["rules"] == RULES_NOW
    scored = client.get("/me/evaluation", headers=student.headers).json()["scored"]
    assert scored["skills"][0]["total"] == 60

    admin.use_rules(admin.ChangeableRules(**RULES_NOW))  # As after a restart.
    with Session(engine) as db:
        assert db.query(RuleVersion).count() == 2
        admin.load_admin_settings(db)
    assert RULES["match"]["required"] == 60


def test_added_opportunities_can_be_changed_and_others_cannot(client, engine, boss):
    body = {
        "kind": "hackathon", "title": "Code Sprint", "organiser": "Hub", "summary": "",
        "place": "Lahore", "url": "https://hub.example/", "closes_on": "2099-01-05",
    }  # fmt: skip
    row = call(client, boss, "POST", "/opportunities", 201, **body)
    path = f"/opportunities/{row['id']}"
    changed = call(client, boss, "PUT", path, **(body | {"title": "Lahore Code Sprint"}))
    assert changed["title"] == "Lahore Code Sprint"
    with engine.begin() as db:
        db.execute(text("update app.opportunities set source = 'events'"))
    call(client, boss, "PUT", path, 404, **body)
    call(client, boss, "DELETE", path, 404)


def test_activity_shows_who_did_what_but_not_which_student(client, person, boss):
    student = person("student", name="Ayesha Khan")
    client.post("/me/roadmaps", json={"skill": "Docker"}, headers=student.headers)
    client.delete("/me/share", headers=student.headers)
    call(client, boss, "PUT", "/sources/jobicy", 204, paused=True)
    rows = call(client, boss, "GET", "/activity")
    assert (rows[0]["action"], rows[0]["by"]) == ("source.stopped", "Nadia Aslam")
    assert "Ayesha" not in str(rows)
    only_admins = call(client, boss, "GET", "/activity?group=admins")
    assert {row["role"] for row in only_admins} == {"admin"}
    older = call(client, boss, "GET", f"/activity?before={rows[0]['id']}")
    assert rows[0] not in older
