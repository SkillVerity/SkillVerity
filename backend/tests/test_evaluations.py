from datetime import UTC, datetime

import pytest
from sqlalchemy import text

from app import evaluation
from app.github_evidence import GitHubUnavailable, GitHubWork
from app.scoring import Evidence
from tests.test_cv_evidence import LINES, docx


@pytest.fixture
def github(monkeypatch):
    now = datetime.now(UTC)
    result = [
        Evidence("Python", "github", "hostel", "64 KB of code", 0.4, now),
        Evidence("PHP", "github", "blog", "9 KB of code", 0.22, now),
    ]
    work = GitHubWork(
        result,
        ["We read 2 public projects."],
        [{"day": now.date().isoformat(), "repository": "hostel", "commits": 3}],
    )
    monkeypatch.setattr(evaluation, "github_evidence", lambda *_, **__: work)


@pytest.fixture
def student(client, person, storage, github):
    user = person("student", github="ayesha-khan")
    client.put("/me/cv", files={"file": ("cv.docx", docx(*LINES))}, headers=user.headers)
    client.patch(
        "/me/student",
        json={"leetcode_username": "ayesha_k", "goal": "Data engineer"},
        headers=user.headers,
    )
    return user


def start(client, user):
    # The test client finishes background work before it returns.
    response = client.post("/me/evaluation", headers=user.headers)
    assert response.status_code == 202, response.text
    return read(client, user)


def read(client, user):
    return client.get("/me/evaluation", headers=user.headers).json()


def confirm(client, user, evaluation_id, *removed):
    return client.post(
        "/me/evaluation/confirm",
        json={"evaluation_id": evaluation_id, "removed_skills": removed},
        headers=user.headers,
    )


def test_a_student_checks_the_skills_before_they_are_scored(client, student, engine):
    assert read(client, student) == {"pending": None, "scored": None}
    state = start(client, student)
    assert state["scored"] is None and state["pending"]["status"] == "review"
    assert state["pending"]["notes"] == ["We read 2 public projects."]
    assert {s["skill"] for s in state["pending"]["skills"]} == {
        "Python", "PHP", "PostgreSQL", "Docker", "Git",
    }  # fmt: skip

    after = confirm(client, student, state["pending"]["id"], "PHP", "Not found").json()
    assert after["pending"] is None
    skills = {s["skill"]: s for s in after["scored"]["skills"]}
    assert "PHP" not in skills
    python = skills["Python"]
    assert (python["github"], python["leetcode"], python["cv"], python["total"]) == (12, 0, 14, 26)
    assert not python["proven"] and len(python["evidence"]) == 3
    assert after["scored"]["overall"] == int((26 + 7) / 2 + 0.5)
    assert confirm(client, student, state["pending"]["id"]).status_code == 409
    with engine.connect() as db:
        assert db.scalar(text("select rules->>'proven_from' from app.evaluations")) == "50"


def test_changes_after_scoring_are_pointed_out(client, student, engine):
    confirm(client, student, start(client, student)["pending"]["id"])
    scored = read(client, student)["scored"]
    assert scored["changed"] is None
    assert scored["activity"][0]["repository"] == "hostel" and scored["activity"][0]["commits"] == 3
    client.put("/me/cv", files={"file": ("new.docx", docx(*LINES))}, headers=student.headers)
    assert read(client, student)["scored"]["changed"] == "cv"
    with engine.begin() as db:
        db.execute(
            text("insert into auth.identities values (:id, 'github', :data)"),
            {"id": student.id, "data": '{"user_name": "other"}'},
        )
    assert read(client, student)["scored"]["changed"] == "github"
    with engine.begin() as db:
        db.execute(text("update app.evaluations set github_username = null"))
    assert read(client, student)["scored"]["changed"] == "old"


def test_old_scores_stay_until_new_ones_are_confirmed(client, student):
    first = start(client, student)["pending"]
    confirm(client, student, first["id"], "PHP")
    again = start(client, student)
    assert again["scored"]["skills"] and again["pending"]["removed_skills"] == ["PHP"]


def test_evaluation_waits_for_leetcode_github_and_cv(client, person, storage, github):
    user = person("student", github="x")
    assert client.post("/me/evaluation", headers=user.headers).status_code == 409


def test_checks_are_limited_each_hour(client, student):
    for _ in range(3):
        start(client, student)
        confirm(client, student, read(client, student)["pending"]["id"])
    assert client.post("/me/evaluation", headers=student.headers).status_code == 429


def test_a_github_problem_can_be_tried_again(client, student, monkeypatch):
    working = evaluation.github_evidence

    def busy(*_, **__):
        raise GitHubUnavailable("GitHub is busy right now. Try again in about an hour.")

    monkeypatch.setattr(evaluation, "github_evidence", busy)
    for _ in range(5):
        state = start(client, student)
        assert state["pending"]["status"] == "failed" and "busy" in state["pending"]["problem"]
    monkeypatch.setattr(evaluation, "github_evidence", working)
    assert start(client, student)["pending"]["status"] == "review"


def test_an_unreadable_cv_still_lets_github_count(client, student, storage):
    client.put("/me/cv", files={"file": ("cv.pdf", b"%PDF-1.7 scan")}, headers=student.headers)
    state = start(client, student)["pending"]
    assert state["status"] == "review" and any("CV" in note for note in state["notes"])


def test_the_newest_github_account_is_used(client, student, engine):
    with engine.begin() as db:
        db.execute(
            text("insert into auth.identities values (:id, 'github', :data)"),
            {"id": student.id, "data": '{"user_name": "second-account"}'},
        )
    me = client.get("/me", headers=student.headers).json()
    assert me["student"]["github_username"] == "second-account"


def test_a_check_that_stopped_can_be_started_again(client, student, engine):
    with engine.begin() as db:
        db.execute(
            text(
                "insert into app.evaluations (profile_id, status, created_at)"
                " values (:id, 'collecting', now() - interval '11 minutes')"
            ),
            {"id": student.id},
        )
    assert read(client, student)["pending"]["status"] == "failed"
    assert start(client, student)["pending"]["status"] == "review"


def test_two_presses_start_one_check(client, student, engine):
    with engine.begin() as db:
        db.execute(
            text("insert into app.evaluations (profile_id, status) values (:id, 'collecting')"),
            {"id": student.id},
        )
    assert start(client, student)["pending"]["status"] == "collecting"
    with engine.connect() as db:
        assert db.scalar(text("select count(*) from app.evaluations")) == 1


def test_nobody_else_can_confirm_or_read(client, student, person):
    evaluation_id = start(client, student)["pending"]["id"]
    other = person("student")
    assert confirm(client, other, evaluation_id).status_code == 409
    assert read(client, other) == {"pending": None, "scored": None}
    assert client.get("/me/evaluation", headers=person("employer").headers).status_code == 403
