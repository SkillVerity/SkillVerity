"""Private projects count, but nobody except the student may see which ones they are."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app import evaluation, github_app
from app.github_evidence import GitHubWork, ReadRepository
from app.models import SavedRepository
from app.scoring import Evidence, private_points
from tests.test_cv_evidence import docx
from tests.test_hiring import apply, firm, northline  # noqa: F401
from tests.test_sharing import share

NOW = datetime.now(UTC)


def saved(number, private):
    return ReadRepository(number, "ayesha", private, "2026", 1, 3, {}, {"files": []})


@pytest.fixture
def asked(monkeypatch):
    """What the reader was asked for. It finds one public and one private project."""
    calls = []

    def read(username, known, account_id, private_allowed):
        calls.append((set(known), account_id, private_allowed))
        work = GitHubWork(notes=["We counted secret-shop."])
        work.repositories = [saved(1, False)]
        work.evidence = [Evidence("Python", "github", "open-tool", "9 KB of code", 0.2, NOW)]
        if private_allowed:
            work.repositories.append(saved(2, True))
            work.evidence += [
                Evidence("Python", "github", "secret-shop", "88 KB of code", 0.5, NOW, True),
                Evidence("Docker", "github", "secret-shop", "Dockerfile", 0.4, NOW, True),
            ]
        return work

    monkeypatch.setattr(evaluation, "github_evidence", read)
    monkeypatch.setattr(github_app, "is_ready", lambda: True)
    return calls


@pytest.fixture
def ayesha(client, person, storage, asked):
    user = person("student", github="ayesha", name="Ayesha Khan")
    client.put("/me/cv", files={"file": ("cv.docx", docx("Hello"))}, headers=user.headers)
    client.patch("/me/student", json={"leetcode_username": "a"}, headers=user.headers)
    return user


def call(client, user, method, path, status=200, **json):
    response = client.request(method, path, json=json or None, headers=user.headers)
    assert response.status_code == status, response.text
    return response.json() if response.content else None


def check(client, user):
    pending = call(client, user, "POST", "/me/evaluation", 202)["pending"]
    return call(client, user, "POST", "/me/evaluation/confirm", evaluation_id=pending["id"])


def test_private_points_are_what_public_work_does_not_already_give():
    public = Evidence("Python", "github", "open", "", 0.4, NOW)
    private = Evidence("Python", "github", "secret", "", 0.8, NOW, private=True)
    most = evaluation.RULES["source_points"]["github"]
    alone = round(most * 0.4)
    assert private_points([public], alone, NOW) == 0
    assert private_points([public, private], most, NOW) == most - alone
    assert private_points([private], 7, NOW) == 7
    assert private_points([public] * 3 + [private], most, NOW) == 0


def test_companies_see_points_from_private_work_and_nothing_else(
    client,
    ayesha,
    northline,  # noqa: F811
):
    link = call(client, ayesha, "PUT", "/me/private-projects")["url"]
    assert link.startswith("https://github.com/apps/")
    skills = {item["skill"]: item for item in check(client, ayesha)["scored"]["skills"]}
    # The student sees everything.
    assert {i["title"] for i in skills["Python"]["evidence"]} == {"open-tool", "secret-shop"}
    assert 0 < skills["Python"]["private_points"] < skills["Python"]["github"]
    assert skills["Docker"]["private_points"] == skills["Docker"]["github"]

    apply(client, ayesha, northline.post_job())
    (row,) = northline.call("GET", "/candidates", 200)
    page = northline.call("GET", f"/candidates/{row['id']}", 200)
    proof = {item["skill"]: item for item in page["proof"]}
    assert proof["Python"]["private_points"] == skills["Python"]["private_points"]
    assert [i["title"] for i in proof["Python"]["evidence"]] == ["open-tool"]
    assert proof["Docker"]["evidence"] == [] and proof["Docker"]["private_points"] > 0
    sheet = share(client, ayesha)["sheet"]
    assert sheet["links"] == ["https://github.com/ayesha/open-tool"]
    assert {i["skill"]: i["repositories"] for i in sheet["skills"]} == {"Python": 1, "Docker": 0}
    for shown in (row, page, sheet):
        for secret in ("secret-shop", "88 KB", "Dockerfile"):
            assert secret not in str(shown)


def test_permission_is_asked_first_and_can_be_taken_back(client, engine, ayesha, asked):
    def state():
        me = call(client, ayesha, "GET", "/me")["student"]["private_projects"]
        return me, call(client, ayesha, "GET", "/me/evaluation")["scored"]["changed"]

    check(client, ayesha)
    assert state() == ("off", None)
    call(client, ayesha, "PUT", "/me/private-projects")
    assert state() == ("on", "private_on")
    check(client, ayesha)
    assert state() == ("on", None)

    call(client, ayesha, "DELETE", "/me/private-projects", 204)
    assert state() == ("off", "private_off")
    with Session(engine) as db:
        assert db.scalars(select(SavedRepository.github_id)).all() == [1]
    check(client, ayesha)
    assert state() == ("off", None)
    # Each check knows what the one before it read, and whether it may look at private work.
    assert asked == [(set(), "7", False), ({1}, "7", True), ({1}, "7", False)]


def test_private_work_that_was_still_being_read_is_not_kept(client, engine, ayesha, monkeypatch):
    call(client, ayesha, "PUT", "/me/private-projects")
    read = evaluation.github_evidence

    def stop_during_reading(*args, **options):
        work = read(*args, **options)
        call(client, ayesha, "DELETE", "/me/private-projects", 204)
        return work

    monkeypatch.setattr(evaluation, "github_evidence", stop_during_reading)
    skills = check(client, ayesha)["scored"]["skills"]
    assert [item["skill"] for item in skills] == ["Python"] and skills[0]["private_points"] == 0
    with engine.connect() as db:
        assert db.scalar(text("select count(*) from app.read_repositories where private")) == 0


def test_without_the_github_app_nothing_can_be_allowed(client, person):
    user = person("student")
    assert call(client, user, "GET", "/me")["student"]["private_projects"] == "not_ready"
    call(client, user, "PUT", "/me/private-projects", 503)
