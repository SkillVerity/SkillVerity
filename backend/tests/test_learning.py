from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy.orm import Session

from app import job_sources, library_use
from app.events import OFFICIAL
from app.models import SavedRepository, SourceRun
from app.roadmaps import LEVELS, ROADS, TOPICS, all_links, read_road
from app.skills import NAMES, file_name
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


def topics(roadmap, level):
    return next(item for item in roadmap["levels"] if item["name"] == level)["topics"]


def test_every_skill_has_three_levels_with_topics_and_a_project():
    assert set(ROADS) == set(NAMES)
    for skill, item in ROADS.items():
        assert tuple(item.levels) == LEVELS, skill
        assert all(needed in ROADS and level in LEVELS for needed, level in item.needs), skill
        for level in item.levels.values():
            *lessons, project = level
            assert project.is_project and not any(lesson.is_project for lesson in lessons)
            assert len(lessons) >= 2, skill
    for topic in TOPICS.values():
        assert topic.goal and len(topic.subtopics) >= 2 and topic.hours, topic.id
        assert topic.is_project or topic.links[0].kind in ("doc", "read", "do"), topic.id
        # These names must be the ones that the reader of the code uses.
        skill = next(name for name in NAMES if topic.id.startswith(slug(name) + "/"))
        assert set(topic.seen) <= set(library_use._LIBRARIES.get(skill, (0, 0, {}))[2]), topic.id
        assert topic.skill in ("", *NAMES), topic.id


def slug(skill):
    return file_name(skill).removesuffix(".txt").replace(".", "-")


def test_links_are_safe_and_nothing_comes_from_roadmap_sh():
    assert all(link.startswith("https://") for link in all_links())
    # Its terms allow only a link to its homepage, which is on the website.
    assert not any("roadmap.sh" in link for link in all_links())
    assert len(all_links()) > 500


def test_a_file_is_read_line_by_line():
    road_ = read_road(
        "Python",
        """
        @ docs https://docs.python.org/3/
        needs Linux basic
        ## basic
        # Loops | 4
        Repeat work
        - for
        - while
        skill Testing
        doc The tutorial | docs/tutorial/
        watch A course | Someone | abc
        ! A game | 5
        Build it
        - It can be won
        """,
    )
    loops, game = road_.levels["basic"]
    assert road_.needs == [("Linux", "basic")]
    assert (loops.id, loops.hours, loops.goal) == ("python/basic/loops", 4, "Repeat work")
    assert loops.subtopics == ["for", "while"] and loops.skill == "Testing"
    guide, video, search = loops.links
    assert (guide.url, guide.source) == (
        "https://docs.python.org/3/tutorial/",
        "Python documentation",
    )
    assert video.url.endswith("watch?v=abc") and "Python+Loops" in search.url
    assert game.is_project and game.links == []


def test_the_score_decides_where_to_start_and_the_reason_is_told(client, student):
    for skill in ("React", "JavaScript", "Python"):
        assert open_road(client, student, skill).status_code == 204
    react = road(client, student, "React")
    assert (react["start"], react["score"]) == ("basic", 0)
    assert react["why"][0] == "We found no React in your work yet, so you start with the basics."
    assert react["needs"] == [
        {"skill": "JavaScript", "level": "medium", "score": 20, "ready": False}
    ]
    assert not any(level["before_start"] for level in react["levels"])
    assert "score is 20" in road(client, student, "JavaScript")["why"][0]

    python = road(client, student, "Python")
    assert python["start"] == "advanced" and "You have proven this skill" in python["why"][0]
    assert [level["before_start"] for level in python["levels"]] == [True, True, False]
    # What comes before the start is still there, for someone who wants to learn it again.
    assert "learn it again" in topics(python, "basic")[0]["why"]
    assert topics(python, "basic")[0]["links"]


def test_a_student_can_start_anywhere(client, student):
    open_road(client, student, "Python", level="basic", hours_a_week=3)
    python = road(client, student, "Python")
    assert (python["start"], python["suggested"]) == ("basic", "advanced")
    assert "You chose to start at the basic level again" in python["why"][0]
    assert not any(level["before_start"] for level in python["levels"])
    # Choosing nothing follows the score again.
    open_road(client, student, "Python")
    assert road(client, student, "Python")["start"] == "advanced"
    assert open_road(client, student, "Python", level="expert").status_code == 422


def test_a_roadmap_knows_what_your_projects_use(client, engine, person):
    ali, sana = person("student"), person("student")
    give_scores(engine, ali, React=30, Testing=60)
    facts = {"files": [{"uses": {"React": ["state", "forms"]}}, {"uses": {"React": ["effects"]}}]}
    with Session(engine) as db:
        for number, own in ((1, 5), (2, 0)):
            # The second project has no commits of Ali, so it says nothing about Ali.
            used = facts if own else {"files": [{"uses": {"React": ["lazy loading"]}}]}
            db.add(
                SavedRepository(
                    profile_id=ali.id, github_id=number, username="ali", private=False,
                    pushed_at="2026", reader=1, own_commits=own, commit_days={}, facts=used,
                )
            )  # fmt: skip
        db.commit()
    open_road(client, ali, "React")
    react = road(client, ali, "React")
    assert react["start"] == "medium"
    why = {t["title"]: (t["why"], t["hours"]) for t in topics(react, "basic")}
    assert why["State and events"][0] == "Your projects already use state. New for you: lists."
    assert why["Forms"] == ("Your projects already use forms, so this can be a short review.", 2)
    medium = {t["title"]: t["why"] for t in topics(react, "medium")}
    assert medium["Tests"] == "You have proven Testing (60), so this is a review."
    advanced = {t["title"]: t["why"] for t in topics(react, "advanced")}
    assert advanced["Speed"] == ""
    open_road(client, sana, "React")
    assert topics(road(client, sana, "React"), "basic")[1]["why"] == ""


def test_finished_topics_are_kept(client, student, person):
    topic = "docker/basic/your-first-dockerfile"
    open_road(client, student, "Docker")
    assert mark(client, student, topic).status_code == 204
    assert mark(client, student, topic).status_code == 204
    done = [t["id"] for t in topics(road(client, student, "Docker"), "basic") if t["done"]]
    assert done == [topic]
    # Removing the roadmap does not forget them.
    assert client.delete("/me/roadmaps/Docker", headers=student.headers).status_code == 204
    assert client.get("/me/roadmaps", headers=student.headers).json()["roadmaps"] == []
    open_road(client, student, "Docker")
    assert topics(road(client, student, "Docker"), "basic")[1]["done"]
    mark(client, student, topic, done=False)
    assert not topics(road(client, student, "Docker"), "basic")[1]["done"]
    assert client.get("/me/roadmaps", headers=person("student").headers).json()["roadmaps"] == []


def test_wrong_requests_are_refused(client, student, person):
    assert open_road(client, student, "Knitting").status_code == 422
    assert open_road(client, student, "Docker", hours_a_week=99).status_code == 422
    assert mark(client, student, "nothing").status_code == 404
    assert mark(client, student, "docker/basic/other").status_code == 404
    assert client.get("/me/roadmaps", headers=person("employer").headers).status_code == 403


def test_without_jobs_the_goal_says_what_to_learn(client, student):
    client.patch("/me/student", headers=student.headers, json={"goal": "Backend developer"})
    body = client.get("/me/roadmaps", headers=student.headers).json()
    wanted = [item["skill"] for item in body["wanted"]]
    assert "Python" not in wanted
    assert {"skill": "Docker", "job": ""} in body["wanted"]
    assert not set(wanted) & set(body["others"]) and "Python" in body["others"]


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
