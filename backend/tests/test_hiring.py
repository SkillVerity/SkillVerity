from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError

from app.hiring import candidate_letter
from app.questions import QUESTIONS
from app.routers.hiring import PAKISTAN
from app.skills import NAMES
from tests.conftest import give_scores

COMPANY = {"website": "northline.example", "secp_number": "1", "city": "Lahore"}


@pytest.fixture
def firm(client, person):
    """An approved company with helpers for the calls that every test needs."""

    def create(name="Northline", email="sana@northline.example"):
        user, admin = person("employer", email=email, name="Sana Malik"), person("admin")
        details = COMPANY | {"name": name, "website": email.split("@")[1]}
        company = client.put("/me/company", json=details, headers=user.headers).json()
        client.post(
            f"/admin/companies/{company['id']}/decision",
            json={"decision": "approved"},
            headers=admin.headers,
        )

        def call(method, path, status=None, **json):
            response = client.request(
                method, f"/me/company{path}", json=json or None, headers=user.headers
            )
            assert status is None or response.status_code == status, response.text
            return response.json() if response.content else None

        def post_job(title="Backend developer", required=("Python", "Docker")):
            body = {"title": title, "city": "Lahore", "description": "Work with us."}
            return call("POST", "/jobs", 201, **body, required_skills=list(required))["id"]

        return SimpleNamespace(user=user, call=call, post_job=post_job)

    return create


@pytest.fixture
def northline(firm):
    return firm()


@pytest.fixture
def student(client, person, engine):
    def create(name="Ayesha Khan", visible=False, city="Lahore", **scores):
        user = person("student", name=name)
        body = {"city": city, "has_degree": True, "visible_to_companies": visible}
        client.patch("/me/student", json=body, headers=user.headers)
        if scores:
            give_scores(engine, user, **scores)
        return user

    return create


def apply(client, user, job, status=204):
    response = client.post(f"/me/jobs/{job}/apply", headers=user.headers)
    assert response.status_code == status, response.text


def mine(client, user):
    return client.get("/me/applications", headers=user.headers).json()


def next_hour(days=1, hour=11):
    day = datetime.now(PAKISTAN) + timedelta(days=days)
    return day.replace(hour=hour, minute=0, second=0, microsecond=0).isoformat()


def invite(company, application, status=201, **changes):
    body = {"application_id": application, "starts_at": next_hour(), "place": "online"}
    return company.call("POST", "/interviews", status, **(body | changes))


def test_every_skill_has_questions():
    assert QUESTIONS.keys() == NAMES.keys()
    assert all(len(q.covers) == 3 for group in QUESTIONS.values() for q in group)
    assert all(len({q.text for q in group}) == 3 for group in QUESTIONS.values())


def test_candidate_letters():
    assert [candidate_letter(n) for n in (1, 2, 26, 27, 52, 53)] == [
        "A",
        "B",
        "Z",
        "AA",
        "AZ",
        "BA",
    ]


def test_people_are_ranked_by_the_fixed_match(client, northline, student):
    job = northline.post_job()
    weak, strong = student("Weak", Python=60, Docker=10), student("Strong", Python=60, Docker=60)
    apply(client, weak, job)
    apply(client, weak, job)  # Pressing twice changes nothing.
    apply(client, strong, job)
    people = northline.call("GET", f"/candidates?job_id={job}")
    assert [(p["name"], p["match"]["percent"]) for p in people] == [("Strong", 100), ("Weak", 73)]
    assert people[0]["stage"] == "new" and people[0]["study"] == "Computing degree"
    (row,) = northline.call("GET", "/jobs")
    assert row["counts"] == {"new": 2}


def test_applying_needs_scores_and_an_open_job(client, northline, student, person):
    job = northline.post_job()
    apply(client, student(), job, 409)
    apply(client, person("employer"), job, 403)
    northline.call("POST", f"/jobs/{job}/close")
    apply(client, student(Python=60), job, 409)


def test_hidden_names_stay_hidden_until_the_interview(client, northline, student):
    northline.call("PATCH", "", hide_names=True)
    job = northline.post_job()
    user = student(Python=60, Docker=20)
    apply(client, user, job)
    (row,) = northline.call("GET", "/candidates")
    path = f"/candidates/{row['id']}"
    before = northline.call("GET", path)
    assert before["name"] == "Candidate A" and before["names_hidden"]
    assert "Ayesha" not in str(before) and "secret-repo" not in str(before)
    northline.call("POST", f"{path}/decision", decision="shortlisted", reason="Good proof")
    assert "Ayesha" not in str(northline.call("GET", "/overview"))
    assert "Ayesha" not in str(northline.call("GET", "/reports"))

    assert invite(northline, row["id"])["name"] == "Ayesha Khan"
    after = northline.call("GET", path)
    assert after["name"] == "Ayesha Khan" and "secret-repo" in str(after)
    # The record keeps how each decision was made.
    record = northline.call("GET", "/reports")["decisions"]
    assert [(d["decision"], d["names_hidden"]) for d in record] == [
        ("invited", True),
        ("shortlisted", True),
    ]
    # Refusing later does not hide someone the company has met.
    northline.call("POST", f"{path}/decision", decision="not_selected", reason="No")
    assert northline.call("GET", path)["name"] == "Ayesha Khan"


def test_names_can_be_hidden_for_one_job(client, northline, student):
    job = northline.post_job()
    apply(client, student(Python=60), job)
    northline.call("PUT", f"/jobs/{job}/hide-names", 200, hide=True)
    assert northline.call("GET", "/candidates")[0]["name"] == "Candidate A"


def test_the_whole_way_to_a_hire(client, northline, student):
    job = northline.post_job()
    user = student(Python=60, Docker=20)
    apply(client, user, job)
    (row,) = northline.call("GET", "/candidates")
    path = f"/candidates/{row['id']}"
    northline.call("POST", f"{path}/decision", 409, decision="hired")
    invite(northline, row["id"], 409)
    northline.call("POST", f"{path}/decision", 200, decision="shortlisted")
    northline.call("POST", f"{path}/decision", 409, decision="shortlisted")
    interview = invite(northline, row["id"], details="https://meet.example/1")

    (application,) = mine(client, user)["applications"]
    assert application["stage"] == "invited"
    assert application["interview"]["details"] == "https://meet.example/1"
    assert [h["decision"] for h in application["history"]] == ["invited", "shortlisted"]
    assert "Sana" not in str(application) and "Good" not in str(application)

    overview = northline.call("GET", "/overview")
    assert overview["next_interview"]["name"] == "Ayesha Khan"
    assert overview["next_question"]["skill"] == "Docker"

    def answer(value, status):
        url = f"/me/interviews/{interview['id']}/answer"
        response = client.post(url, json={"answer": value}, headers=user.headers)
        assert response.status_code == status, response.text

    answer("accepted", 204)
    answer("accepted", 409)
    detail = northline.call("POST", f"{path}/decision", 200, decision="hired", reason="All good")
    assert detail["stage"] == "hired" and detail["history"][0]["by"] == "Sana Malik"
    report = northline.call("GET", f"/reports?job_id={job}")
    assert [report[k] for k in ("applied", "shortlisted", "invited", "hired")] == [1, 1, 1, 1]
    assert report["missing"] == [{"skill": "Docker", "missing": 1, "people": 1}]


def test_a_refusal_needs_a_reason_unless_switched_off(client, northline, student):
    job = northline.post_job()
    apply(client, student(Python=60), job)
    path = f"/candidates/{northline.call('GET', '/candidates')[0]['id']}/decision"
    northline.call("POST", path, 422, decision="not_selected", reason="  ")
    northline.call("PATCH", "", ask_reason=False)
    northline.call("POST", path, 200, decision="not_selected")
    northline.call("POST", path, 200, decision="shortlisted")


def test_interview_times(client, northline, student):
    job = northline.post_job()
    ids = []
    for name in ("One", "Two"):
        apply(client, student(name, Python=60), job)
    for row in northline.call("GET", "/candidates"):
        northline.call("POST", f"/candidates/{row['id']}/decision", decision="shortlisted")
        ids.append(row["id"])
    invite(northline, ids[0], 422, starts_at=next_hour(-1))
    invite(northline, ids[0], 422, starts_at=next_hour(120))
    invite(northline, ids[0], 422, starts_at=next_hour().replace(":00:00", ":30:00"))
    invite(northline, ids[0], 422, starts_at="2027-01-01T10:00:00")
    first = invite(northline, ids[0])
    assert "already have an interview" in invite(northline, ids[1], 409)["detail"]
    assert "open invitation" in invite(northline, ids[0], 409, starts_at=next_hour(2))["detail"]
    northline.call("POST", f"/interviews/{first['id']}/cancel", 204)
    invite(northline, ids[1])
    week = (datetime.now(PAKISTAN)).date().isoformat()
    (shown,) = northline.call("GET", f"/interviews?week={week}")
    assert shown["application_id"] == ids[1]


def test_asking_for_another_time(client, northline, student):
    job = northline.post_job()
    user = student(Python=60)
    apply(client, user, job)
    application = northline.call("GET", "/candidates")[0]["id"]
    northline.call("POST", f"/candidates/{application}/decision", decision="shortlisted")
    interview = invite(northline, application)["id"]
    url = f"/me/interviews/{interview}/answer"
    stranger = student("Stranger")
    assert (
        client.post(url, json={"answer": "accepted"}, headers=stranger.headers).status_code == 404
    )
    client.post(url, json={"answer": "another_time"}, headers=user.headers)
    detail = northline.call("GET", f"/candidates/{application}")
    assert detail["interview"]["status"] == "another_time" and detail["stage"] == "invited"
    invite(northline, application, starts_at=next_hour(2))


def test_withdrawing_takes_the_person_away(client, northline, student):
    job = northline.post_job()
    user = student(Python=60)
    apply(client, user, job)
    application = mine(client, user)["applications"][0]["id"]
    url = f"/me/applications/{application}/withdraw"
    assert client.post(url, headers=student("Other").headers).status_code == 404
    assert client.post(url, headers=user.headers).status_code == 204
    assert northline.call("GET", "/candidates") == []
    northline.call("GET", f"/candidates/{application}", 404)
    apply(client, user, job)
    assert len(northline.call("GET", "/candidates")) == 1


def test_find_people_shows_only_those_who_agreed(client, northline, student):
    job = northline.post_job()
    student("Hidden", visible=False, Python=90, REST_APIs=90)
    both = student("Both", visible=True, Python=74, REST_APIs=60)
    student("Close", visible=True, city="Karachi", Python=80, REST_APIs=46)
    student("Far", visible=True, Python=80)
    student("No scores", visible=True)
    query = f"/people?skill=Python&skill=REST%20APIs&job_id={job}"
    found = northline.call("GET", query)
    assert [(p["name"], p["average"]) for p in found["people"]] == [("Both", 67), ("Close", 63)]
    assert found["cities"] == ["Karachi", "Lahore"]
    assert [p["name"] for p in northline.call("GET", f"{query}&city=karachi")["people"]] == [
        "Close"
    ]
    assert northline.call("GET", "/people")["people"] == []

    northline.call("POST", "/invites", 204, job_id=job, person_id=str(both.id))
    northline.call("POST", "/invites", 204, job_id=job, person_id=str(both.id))
    assert northline.call("GET", query)["people"][0]["state"] == "invited"
    assert mine(client, both)["invites"][0]["job"]["id"] == job
    apply(client, both, job)
    assert mine(client, both)["invites"] == []
    assert northline.call("GET", query)["people"][0]["state"] == "applied"


def test_find_people_never_gives_hidden_names_away(client, northline, student):
    first, second = northline.post_job(), northline.post_job("Other job")
    user = student("Ayesha Khan", visible=True, Python=60)
    apply(client, user, first)
    northline.call("PUT", f"/jobs/{first}/hide-names", 200, hide=True)
    for job in (first, second):
        found = northline.call("GET", f"/people?skill=Python&job_id={job}")
        assert found["people"] == []
    northline.call("PUT", f"/jobs/{first}/hide-names", 200, hide=False)
    assert len(northline.call("GET", "/people?skill=Python")["people"]) == 1


def test_nobody_hidden_can_be_invited(client, northline, student):
    job = northline.post_job()
    hidden = student("Hidden", Python=90)
    northline.call("POST", "/invites", 404, job_id=job, person_id=str(hidden.id))


def test_companies_cannot_reach_each_other(client, northline, firm, student):
    job = northline.post_job()
    apply(client, student(Python=60), job)
    application = northline.call("GET", "/candidates")[0]["id"]
    northline.call("POST", f"/candidates/{application}/decision", decision="shortlisted")
    interview = invite(northline, application)["id"]
    other = firm("Other", "ali@other.example")
    assert other.call("GET", "/candidates") == []
    assert other.call("GET", f"/candidates?job_id={job}") == []
    other.call("GET", f"/candidates/{application}", 404)
    other.call("POST", f"/candidates/{application}/decision", 404, decision="hired")
    other.call("POST", f"/interviews/{interview}/cancel", 404)
    other.call("PUT", f"/jobs/{job}/hide-names", 404, hide=True)
    other.call("GET", f"/reports?job_id={job}", 404)
    invite(other, application, 404)
    assert other.call("GET", "/reports")["decisions"] == []


@pytest.mark.parametrize(
    "path",
    ["overview", "candidates", "people", "interviews?week=2027-01-04", "reports", "team"],
)
def test_the_area_is_closed_until_the_company_is_checked(client, person, path):
    for role in ("employer", "student", "admin"):
        response = client.get(f"/me/company/{path}", headers=person(role).headers)
        assert response.status_code == 403


def test_a_teammate_can_decide_but_not_change_the_company(client, northline, person, student):
    northline.call("POST", "/team", 422, email="imran@gmail.example")
    northline.call("POST", "/team", 204, email="Imran@Northline.example")
    northline.call("POST", "/team", 409, email="imran@northline.example")
    stranger = person("employer", email="else@northline.example")
    assert client.post("/me/company/join", headers=stranger.headers).status_code == 404
    imran = person("employer", email="imran@northline.example", name="Imran Sheikh")
    assert client.get("/me", headers=imran.headers).json()["team_invite"] == "Northline"
    assert client.get("/me/company/candidates", headers=imran.headers).status_code == 403
    assert client.post("/me/company/join", headers=imran.headers).status_code == 204

    me = client.get("/me", headers=imran.headers).json()
    assert me["company"]["name"] == "Northline" and not me["owns_company"]
    job = northline.post_job()
    apply(client, student(Python=60), job)
    application = northline.call("GET", "/candidates")[0]["id"]
    decided = client.post(
        f"/me/company/candidates/{application}/decision",
        json={"decision": "shortlisted"},
        headers=imran.headers,
    )
    assert decided.json()["history"][0]["by"] == "Imran Sheikh"
    for method, path in (("PATCH", ""), ("POST", "/team")):
        body = {"about": "x", "email": "x@northline.example"}
        response = client.request(method, f"/me/company{path}", json=body, headers=imran.headers)
        assert response.status_code == 403
    assert (
        client.put(
            "/me/company", json=COMPANY | {"name": "Mine"}, headers=imran.headers
        ).status_code
        == 409
    )

    member = next(m for m in northline.call("GET", "/team") if not m["owner"])
    northline.call("DELETE", f"/team/{member['id']}", 204)
    assert client.get("/me/company/candidates", headers=imran.headers).status_code == 403


def test_decisions_survive_and_cannot_be_rewritten(client, northline, student, storage, engine):
    job = northline.post_job()
    user = student(Python=60)
    apply(client, user, job)
    application = northline.call("GET", "/candidates")[0]["id"]
    northline.call(
        "POST", f"/candidates/{application}/decision", decision="shortlisted", reason="Yes"
    )
    with pytest.raises(DatabaseError, match="cannot be changed"), engine.begin() as db:
        db.execute(text("update app.decisions set reason = 'No'"))
    assert client.delete("/me", headers=user.headers).status_code == 204
    (row,) = northline.call("GET", "/reports")["decisions"]
    assert (row["name"], row["reason"]) == ("Deleted account", "Yes")


def test_a_student_gets_updates_about_what_companies_decide(client, northline, student, engine):
    job, other = northline.post_job(), northline.post_job("Other job")
    user, stranger = student("Ayesha Khan", visible=True, Python=60), student("Else", Python=60)
    apply(client, user, job)
    application = northline.call("GET", "/candidates")[0]["id"]
    path = f"/candidates/{application}/decision"
    northline.call("POST", path, decision="shortlisted", reason="A private note")
    northline.call("POST", "/invites", job_id=other, person_id=str(user.id))

    def updates(who=user):
        return client.get("/me/updates", headers=who.headers).json()

    def new(who=user):
        return client.get("/me", headers=who.headers).json()["student"]["new_updates"]

    invited, shortlisted, scores = updates()
    assert (invited["kind"], invited["job_title"], invited["new"]) == ("invite", "Other job", True)
    assert (shortlisted["decision"], shortlisted["company"]) == ("shortlisted", "Northline")
    assert "private" not in str(updates())
    assert (scores["first"], scores["new"]) == (True, False)
    assert scores["changes"] == [{"skill": "Python", "before": 0, "now": 60}]
    assert (new(), new(stranger)) == (2, 0)
    assert [row["kind"] for row in updates(stranger)] == ["scores"]

    client.post("/me/updates/read", headers=user.headers)
    assert new() == 0
    assert not any(row["new"] for row in updates())
    northline.call("POST", path, decision="not_selected", reason="No")
    assert new() == 1

    give_scores(engine, user, Python=50, Docker=70)
    changes = updates()[0]["changes"]
    assert [(row["skill"], row["before"], row["now"]) for row in changes] == [
        ("Docker", 0, 70),
        ("Python", 60, 50),
    ]
