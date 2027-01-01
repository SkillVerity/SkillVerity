from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy.orm import Session

from app import job_sources
from app.events import OFFICIAL
from app.learning_links import COURSES, EXTRA
from app.models import SourceRun
from app.roadmaps import ROADS, TOPICS, all_links
from app.skills import NAMES
from tests.conftest import give_scores


@pytest.fixture
def student(engine, person):
    someone = person("student")
    give_scores(engine, someone, Python=78, JavaScript=20)
    return someone


def road(client, student, skill):
    body = client.get("/me/roadmaps", headers=student.headers).json()
    return next(item for item in body["roadmaps"] if item["skill"] == skill)


def open_road(client, student, skill, **more):
    return client.post("/me/roadmaps", headers=student.headers, json={"skill": skill, **more})


def mark(client, student, step, done=True):
    body = {"step": step, "done": done}
    return client.put("/me/roadmaps/steps", headers=student.headers, json=body)


def test_every_skill_has_a_roadmap_with_links():
    assert set(ROADS) == set(NAMES)
    used = set()
    for skill, item in ROADS.items():
        assert len(item.own) >= 2
        for needed, topic in item.first:
            assert topic in ROADS[needed].own
            assert TOPICS[topic].why, f"{skill} needs {topic} first, so it must say why"
            assert topic not in item.own
        used |= {*item.own, *(topic for _, topic in item.first)}
    assert used == set(TOPICS)
    assert all(link.startswith("https://") for link in all_links())
    assert set(EXTRA) == set(TOPICS) and set(COURSES) == set(NAMES)
    # Its terms allow only a link to its homepage, which is on the website.
    assert not any("roadmap.sh" in link for link in all_links())
    for topic in TOPICS.values():
        links = [link.url for link in (*topic.links, *EXTRA[topic.id])]
        assert len(links) == len(set(links)), topic.id


def test_a_roadmap_comes_with_lessons_practice_and_a_course(client, student):
    open_road(client, student, "Docker")
    docker = road(client, student, "Docker")
    step = next(item for item in docker["steps"] if item["id"] == "docker-images")
    assert [link["source"] for link in step["more"]] == ["Docker Curriculum", "Play with Docker"]
    assert {link["kind"] for link in step["more"]} == {"practise"}
    assert [link["kind"] for link in docker["courses"]] == ["watch"]
    assert docker["steps"][-1]["more"] == []


def test_a_roadmap_skips_what_is_proven_and_shortens_what_is_started(client, student):
    assert open_road(client, student, "Django").status_code == 204
    assert open_road(client, student, "React", hours_a_week=10).status_code == 204

    django = road(client, student, "Django")
    assert django["known"] == ["Python"]
    assert [step["stage"] for step in django["steps"]] == ["own", "own", "prove", "prove"]

    react = road(client, student, "React")
    assert (react["score"], react["known"], react["hours_a_week"]) == (0, [], 10)
    first = react["steps"][0]
    assert (first["title"], first["hours"]) == ("Functions and arrays", 3)
    assert first["why"].startswith("You have 20 of the 50 points for JavaScript")


def test_a_finished_step_counts_in_every_roadmap(client, student, person):
    for skill in ("Docker", "Linux"):
        open_road(client, student, skill)
    assert mark(client, student, "linux-shell").status_code == 204
    assert mark(client, student, "linux-shell").status_code == 204
    assert road(client, student, "Docker")["steps"][0]["done"]
    assert road(client, student, "Linux")["steps"][0]["done"]

    mark(client, student, "Docker/project")
    assert [s["done"] for s in road(client, student, "Docker")["steps"]][-2:] == [True, False]
    assert not any(s["done"] for s in road(client, student, "Linux")["steps"][-2:])

    mark(client, student, "linux-shell", done=False)
    assert not road(client, student, "Docker")["steps"][0]["done"]
    assert client.get("/me/roadmaps", headers=person("student").headers).json()["roadmaps"] == []


def test_a_roadmap_can_be_removed_and_keeps_its_steps(client, student):
    open_road(client, student, "C#")
    mark(client, student, "csharp-basics")
    assert client.delete("/me/roadmaps/C%23", headers=student.headers).status_code == 204
    assert client.get("/me/roadmaps", headers=student.headers).json()["roadmaps"] == []
    open_road(client, student, "C#")
    assert road(client, student, "C#")["steps"][0]["done"]


def test_wrong_requests_are_refused(client, student, person):
    proven = open_road(client, student, "Python")
    assert proven.status_code == 409
    assert "already proven Python" in proven.json()["detail"]
    assert open_road(client, student, "Knitting").status_code == 422
    assert open_road(client, student, "Docker", hours_a_week=99).status_code == 422
    assert mark(client, student, "nothing").status_code == 404
    assert mark(client, student, "Docker/other").status_code == 404
    assert client.get("/me/roadmaps", headers=person("employer").headers).status_code == 403


def test_without_jobs_the_goal_says_what_to_learn(client, student):
    client.patch("/me/student", headers=student.headers, json={"goal": "Backend developer"})
    body = client.get("/me/roadmaps", headers=student.headers).json()
    wanted = [item["skill"] for item in body["wanted"]]
    assert "Python" not in wanted
    assert {"skill": "Docker", "job": ""} in body["wanted"]
    assert not {"Python", *wanted} & set(body["others"])


def test_the_weekly_check_reports_pages_that_are_gone(client, person, monkeypatch):
    asked = []

    def handle(request):
        asked.append(str(request.url))
        gone = "docker" in request.url.host
        return httpx.Response(404 if gone else 403 if "mozilla" in request.url.host else 200)

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(job_sources, "open_client", lambda: httpx.Client(transport=transport))
    monkeypatch.setattr(job_sources.time, "sleep", lambda _: None)
    job_sources.check_links()
    job_sources.check_links()
    assert len(asked) == len(all_links()) + len(OFFICIAL["opportunities"])
    rows = client.get("/admin/sources", headers=person("admin").headers).json()
    links = next(row for row in rows if row["source"] == "links")
    assert "docs.docker.com" in links["problem"]
    # A video is looked up, because its page opens even after it was removed.
    assert any("youtube.com/oembed" in address for address in asked)
    assert "mozilla" not in links["problem"]


def test_a_check_that_was_cut_off_starts_again_after_an_hour(engine):
    now = datetime.now(UTC)
    with Session(engine) as db:
        db.add(SourceRun(source="cut-off", started_at=now - timedelta(minutes=50), found=0))
        db.commit()
        assert not job_sources.claim(db, "cut-off", timedelta(days=7))
        db.get(SourceRun, "cut-off").started_at = now - timedelta(minutes=70)
        db.commit()
        assert job_sources.claim(db, "cut-off", timedelta(days=7))
        job_sources.finish("cut-off", 1, None)
        db.get(SourceRun, "cut-off").started_at = now - timedelta(minutes=70)
        db.commit()
        assert not job_sources.claim(db, "cut-off", timedelta(days=7))
