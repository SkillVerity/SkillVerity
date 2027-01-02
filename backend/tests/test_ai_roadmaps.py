import json
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ai, link_care, link_finder, roadmap_helper, roadmap_writer
from app.link_finder import Want
from app.models import AiRoadmap, FoundLink, LinkFact, TopicNote
from app.roadmaps import ROADS, read_road
from tests.conftest import give_scores
from tests.test_learning import open_road, road, topics

DOCS = "https://doc.rust-lang.org/book/"
VIDEO = "https://www.youtube.com/watch?v=abc"


def level(name):
    lessons = [
        {
            "title": f"{name} part {n}",
            "goal": "do | it.",
            "subtopics": ["One", "Two"],
            "hours": 3,
        }
        for n in (1, 2, 3)
    ]
    project = {"title": f"{name} app", "goal": "Build it", "must": ["Runs", "Saves"], "hours": 9}
    return {"topics": lessons, "project": project}


def outline(name="Rust", is_skill=True, **more):
    needs = [{"skill": "Git", "level": "basic"}, {"skill": "Cobol", "level": "basic"}]
    levels = {part: level(part) for part in ("basic", "medium", "advanced")}
    return {"is_skill": is_skill, "name": name, "needs": needs, **levels, **more}


@pytest.fixture
def service(monkeypatch):
    """An AI service and a web that answer without the internet."""
    seen = SimpleNamespace(asked=[], searched=[], outline=outline(), busy=False, opened=[])

    def ask(instructions, body, form, **_):
        seen.asked.append((form.__name__, body))
        if seen.busy:
            raise ai.AiUnavailable("The AI service is busy.")
        if form is roadmap_writer._Outline:
            return form(**seen.outline)
        if form is link_finder._Choices:
            numbers = [int(part.split(":")[0]) for part in body.split("TOPIC ")[1:]]
            # 1 is the page that does not open, and 99 is not in the list.
            choice = {
                "documentation": [0, 1, 99],
                "articles": [2],
                "videos": [3, 0],
                "practice": [],
            }
            return form(topics=[{"topic": number, **choice} for number in numbers])
        if form is link_finder._VideoChoices:
            # Nothing fits the last topic of each group.
            last = body.count("TOPIC ") - 1
            picks = [{"topic": n, "video": n if n < last else -1} for n in range(last + 1)]
            return form(topics=picks)
        if form is roadmap_helper._Notes:
            notes = []
            for number, part in enumerate(body.split("TOPIC ")[1:]):
                names = [line[2:] for line in part.splitlines() if line.startswith("- ")]
                notes.append(
                    {
                        "number": number,
                        "purpose": "You need it at work.",
                        "parts": [{"title": "x", "text": "Short.", "example": "a"} for _ in names],
                        "more": [
                            {"title": "Extra", "text": "More.", "example": "b"},
                            {"title": names[0], "text": "Again.", "example": "c"},
                        ],
                        "mistake": "None.",
                    }
                )
            return form(topics=notes)
        return form(
            summary="You know Python.",
            focus=[{"topic": 0, "why": "First."}, {"topic": 999, "why": "Made up."}],
            project_title="A tool",
            project="Build it.",
        )

    def search(lines):
        seen.searched += lines
        found = {
            "official": [("The Book", DOCS), ("Gone", "https://gone.example.com/")],
            "article": [("A | good one", "https://blog.example.com/a"), ("No", "http://10.0.0.1/")],
            "youtube": [("Old title", VIDEO)],
            "udemy": [
                ("A course", "https://www.udemy.com/course/a/"),
                ("A list", "https://www.udemy.com/topic/a/"),
            ],
            "coursera": [("B | Coursera", "https://www.coursera.org/learn/b")],
        }
        return [next((v for k, v in found.items() if k in line), []) for line in lines]

    def web(request):
        seen.opened.append(str(request.url))
        if "gone" in request.url.host:
            return httpx.Response(404)
        if "oembed" in request.url.path:
            return httpx.Response(200, json={"title": "Real title", "author_name": "A channel"})
        if "/search" in request.url.path:
            return httpx.Response(200, json={"items": [{"id": {"videoId": "new"}}]})
        if "/videos" in request.url.path:
            assert request.headers["x-goog-api-key"] == "secret"
            snippet = {"title": "Python and Docker tutorial", "channelTitle": "Someone"}
            numbers = {"viewCount": "50000", "likeCount": "900"}
            ids = [name for name in request.url.params["id"].split(",") if name != "lost"]
            items = [{"id": name, "snippet": snippet, "statistics": numbers} for name in ids]
            return httpx.Response(200, json={"items": items})
        return httpx.Response(200)

    monkeypatch.setattr(ai, "is_ready", lambda: True)
    monkeypatch.setattr(ai, "ask", ask)
    monkeypatch.setattr(ai, "search_web", search)
    client = lambda: httpx.Client(transport=httpx.MockTransport(web))  # noqa: E731
    monkeypatch.setattr(link_finder, "open_browser", client)
    monkeypatch.setattr(link_care, "open_browser", client)
    return seen


@pytest.fixture
def student(engine, person):
    someone = person("student")
    give_scores(engine, someone, Python=78)
    return someone


def ask_for(client, student, skill, status=202, **more):
    answer = client.post("/me/roadmaps/ask", headers=student.headers, json={"skill": skill, **more})
    assert answer.status_code == status, answer.text
    return answer.json()


def page(client, student):
    return client.get("/me/roadmaps", headers=student.headers).json()


def test_ai_makes_a_roadmap_for_a_new_skill(client, student, person, service):
    assert ask_for(client, student, "rust lang") == {"skill": "rust lang"}
    rust = road(client, student, "Rust")
    assert (rust["by_ai"], rust["checked"], rust["links_coming"]) == (True, False, False)
    assert rust["measured"] is False and "cannot measure Rust yet" in rust["why"][0]
    # Cobol is not a skill of ours, so nobody is sent there.
    assert [need["skill"] for need in rust["needs"]] == ["Git"]
    *lessons, project = topics(rust, "basic")
    assert len(lessons) == 3 and project["is_project"]
    first = lessons[0]
    assert (first["id"], first["goal"]) == ("rust/basic/basic-part-1", "Do - it")
    links = {link["url"]: link for link in first["links"]}
    # Only pages from the search that opened. Nothing that AI or a strange site made up.
    assert list(links)[:3] == [DOCS, "https://blog.example.com/a", VIDEO] and len(links) == 4
    assert all(link["by_ai"] for link in first["links"][:3]) and not first["links"][3]["by_ai"]
    assert links[VIDEO]["title"] == "Real title" and links[VIDEO]["source"] == "A channel"
    assert links["https://blog.example.com/a"]["title"] == "A - good one"
    assert rust["advice"]["summary"] and "Rust" in page(client, student)["others"]

    # The next student gets it at once, and AI does not write it again.
    service.asked.clear()
    other = person("student")
    assert ask_for(client, other, "RUST") == {"skill": "Rust"}
    assert road(client, other, "Rust")["skill"] == "Rust"
    assert "_Outline" not in [name for name, _ in service.asked]


def test_names_we_know_and_things_that_are_no_skill(client, student, service, engine):
    assert ask_for(client, student, "golang") == {"skill": "Go"}
    assert road(client, student, "Go")["by_ai"] is False
    # AI can also find out that it is one of ours.
    service.outline = outline(name="Kubernetes")
    ask_for(client, student, "kube cluster thing")
    assert road(client, student, "Kubernetes")["by_ai"] is False

    service.outline = outline(name="", is_skill=False)
    ask_for(client, student, "Knitting")
    asked = page(client, student)["asked"]
    assert [item["asked"] for item in asked] == ["knitting"]
    assert "not a skill for work in software" in asked[0]["problem"]
    ask_for(client, student, "", status=422)
    ask_for(client, student, "x" * 41, status=422)


def test_a_roadmap_that_is_not_complete_is_refused(client, student, service, engine):
    service.outline["medium"]["topics"] = service.outline["medium"]["topics"][:1]
    ask_for(client, student, "Rust")
    assert "did not write a complete roadmap" in page(client, student)["asked"][0]["problem"]
    with Session(engine) as db:
        assert db.scalar(select(AiRoadmap.skill)) is None


def test_making_roadmaps_is_limited(client, student, person, service, monkeypatch):
    service.outline = outline(is_skill=False)
    for number in range(3):
        ask_for(client, student, f"thing {number}")
    assert "3 times a day" in ask_for(client, student, "thing 4", status=503)["detail"]
    monkeypatch.setattr(roadmap_writer, "A_DAY_FOR_ALL", 3)
    assert "enough new roadmaps" in ask_for(client, person("student"), "x", status=503)["detail"]


def test_without_ai_the_roadmaps_still_work(client, student, service, monkeypatch):
    service.busy = True
    open_road(client, student, "Docker")
    docker = road(client, student, "Docker")
    assert docker["advice"]["problem"] == "The AI service is busy." and docker["levels"]
    monkeypatch.setattr(ai, "is_ready", lambda: False)
    assert open_road(client, student, "Git").status_code == 204
    assert road(client, student, "Git")["advice"] is None
    assert page(client, student)["ai"] == ""


def test_advice_knows_the_facts_but_not_the_name(client, student, service):
    open_road(client, student, "Docker")
    text = next(body for name, body in service.asked if name == "_Advice")
    assert "Python 78" in text and "GOAL:" in text and "0. What a container is" in text
    assert "Ayesha" not in text and "@" not in text
    advice = road(client, student, "Docker")["advice"]
    # A topic that is not in the list is left out.
    first = {"step": "docker/basic/what-a-container-is", "title": "What a container is"}
    assert advice["focus"] == [{**first, "why": "First."}]
    send = {"headers": student.headers, "json": {"skill": "Docker"}}
    assert client.post("/me/roadmaps/advice", **send).status_code == 202
    send["json"] = {"skill": "Redis"}
    assert client.post("/me/roadmaps/advice", **send).status_code == 404


def test_ai_explains_a_topic_once_for_everyone(client, student, person, service, engine):
    step = {"step": "docker/basic/what-a-container-is"}
    open_road(client, student, "Docker")
    assert topics(road(client, student, "Docker"), "basic")[0]["note"] is None
    note = client.post("/me/roadmaps/explain", headers=student.headers, json=step).json()
    names = ROADS["Docker"].levels["basic"][0].subtopics
    # The names are ours, and a subtopic that we have already is not "more".
    assert [part["title"] for part in note["parts"]] == names
    assert [part["title"] for part in note["more"]] == ["Extra"]
    assert topics(road(client, student, "Docker"), "basic")[0]["note"] == note
    service.busy = True
    other = person("student").headers
    assert client.post("/me/roadmaps/explain", headers=other, json=step).json() == note
    for wrong in ("nothing", "docker/basic/your-app-in-a-container"):
        send = {"headers": other, "json": {"step": wrong}}
        assert client.post("/me/roadmaps/explain", **send).status_code == 404

    # In the background, the roadmaps that students opened come first.
    service.busy = False
    roadmap_helper.explain_more()
    roadmap_helper.explain_more()  # It is not time yet.
    with Session(engine) as db:
        steps = list(db.scalars(select(TopicNote.step)))
    assert len(steps) == 4 and all(name.startswith("docker/") for name in steps)


def test_the_time_is_only_an_estimate(client, student):
    open_road(client, student, "Docker")
    before = road(client, student, "Docker")
    assert before["hours_a_day"] == 2
    send = {"headers": student.headers, "json": {"skill": "Docker", "hours_a_day": 4}}
    assert client.put("/me/roadmaps/pace", **send).status_code == 204
    assert road(client, student, "Docker") == before | {"hours_a_day": 4}
    send["json"]["hours_a_day"] = 30
    assert client.put("/me/roadmaps/pace", **send).status_code == 422


def test_an_admin_corrects_or_removes_what_ai_made(client, student, person, service, engine):
    ask_for(client, student, "Rust")
    admin = person("admin").headers
    assert client.get("/admin/roadmaps", headers=student.headers).status_code == 403
    row = client.get("/admin/roadmaps", headers=admin).json()["roadmaps"][0]
    assert (row["name"], row["accepted"], row["status"]) == ("Rust", False, "ready")
    address = f"/admin/roadmaps/{row['id']}"
    new = row["content"].replace("basic part 1", "First steps")
    for wrong in (new.replace("## medium", ""), new.replace("- One", ""), "# broken", ""):
        answer = client.put(address, headers=admin, json={"content": wrong})
        assert answer.status_code == 422 and answer.json()["detail"]
    assert client.put(address, headers=admin, json={"content": new}).status_code == 204
    rust = road(client, student, "Rust")
    assert rust["checked"] and topics(rust, "basic")[0]["title"] == "First steps"
    assert client.delete(address, headers=admin).status_code == 204
    assert client.delete(address, headers=admin).status_code == 404
    assert page(client, student)["roadmaps"] == []


def test_a_broken_link_is_hidden_and_replaced(client, student, person, service, engine):
    open_road(client, student, "Docker")
    topic = ROADS["Docker"].levels["basic"][0]
    old = topic.links[0].url
    with Session(engine) as db:
        db.add(LinkFact(url=old, gone=True))
        db.commit()
    shown = topics(road(client, student, "Docker"), "basic")[0]["links"]
    assert old not in [link["url"] for link in shown]
    link_care.repair_links()
    shown = topics(road(client, student, "Docker"), "basic")[0]["links"]
    assert (shown[0]["url"], shown[0]["by_ai"], shown[0]["kind"]) == (DOCS, True, "doc")

    admin = person("admin").headers
    found = client.get("/admin/roadmaps", headers=admin).json()
    assert found["replaced"][0]["old"] == old and found["gone"] == []
    address = f"/admin/roadmaps/links/{found['replaced'][0]['id']}"
    assert client.delete(address, headers=admin).status_code == 204
    assert client.get("/admin/roadmaps", headers=admin).json()["gone"] == [old]


def test_links_that_were_not_found_are_looked_for_again(client, student, service, monkeypatch):
    def refuse(_):
        raise ai.AiUnavailable("busy")

    search = ai.search_web
    monkeypatch.setattr(ai, "search_web", refuse)
    ask_for(client, student, "Rust")
    first = topics(road(client, student, "Rust"), "basic")[0]
    assert len(first["links"]) == 1 and not road(client, student, "Rust")["links_coming"]
    monkeypatch.setattr(ai, "search_web", search)
    link_care.add_missing_links()
    first = topics(road(client, student, "Rust"), "basic")[0]
    assert len(first["links"]) == 4 and "/results?" in first["links"][-1]["url"]


def test_paid_courses_are_kept_apart(client, student, service, engine):
    open_road(client, student, "Python")
    assert road(client, student, "Python")["paid"] == []
    link_care.add_paid_courses()
    paid = road(client, student, "Python")["paid"]
    assert [(link["source"], link["title"]) for link in paid] == [
        ("Udemy", "A course"),
        ("Coursera", "B"),
    ]


def test_views_and_likes_come_from_youtube(client, student, service, engine, monkeypatch):
    settings = ai.get_settings().model_copy(update={"youtube_api_key": "secret"})
    monkeypatch.setattr(link_care, "get_settings", lambda: settings)
    monkeypatch.setattr(link_finder, "get_settings", lambda: settings)
    monkeypatch.setattr(link_care, "NEW_VIDEOS_A_DAY", 300)
    open_road(client, student, "Docker")
    first = lambda: topics(road(client, student, "Docker"), "basic")[0]["links"]  # noqa: E731
    assert all(link["views"] is None for link in first())
    link_care.refresh_videos()
    videos = [link for link in first() if link["kind"] == "watch"]
    assert videos[0]["views"] == 50_000 and videos[0]["likes"] == 900
    # A topic without a video gets one that names the skill. The search stays at the end.
    link_care.add_videos()
    second = topics(road(client, student, "Docker"), "basic")[1]["links"]
    assert second[-2]["url"].endswith("v=new") and "/results?" in second[-1]["url"]
    with Session(engine) as db:
        steps = list(db.scalars(select(FoundLink.step)))
        assert "docker/basic/your-first-dockerfile" in steps
        # Figures older than 30 days are not shown.
        for fact in db.scalars(select(LinkFact)):
            fact.checked_at = fact.checked_at.replace(year=2020)
        db.commit()
    assert all(link["views"] is None for link in first())


def test_videos_are_found_when_the_limit_of_youtube_is_used_up(service, monkeypatch):
    settings = ai.get_settings().model_copy(update={"youtube_api_key": "secret"})
    monkeypatch.setattr(link_finder, "get_settings", lambda: settings)

    def refuse(*_):
        raise httpx.HTTPError("quota")

    monkeypatch.setattr(link_finder, "find_videos", refuse)
    links = link_finder.find_links([Want("Rust", "Ownership", ["Borrowing"])])[0]
    assert VIDEO in [link.url for link in links]


def test_links_come_only_from_the_search(service):
    links = link_finder.find_links([Want("Rust", "Ownership", ["Borrowing"])])[0]
    assert [link.url for link in links] == [DOCS, "https://blog.example.com/a", VIDEO]
    for bad in (
        "http://a.com/", "https://roadmap.sh/rust", "https://127.0.0.1/", "https://localhost/",
        "https://a.com:8080/", "https://www.udemy.com/course/x", "https://me@a.com/", "ftp://a.com",
    ):  # fmt: skip
        assert not link_finder._usable(bad), bad


def test_the_search_reads_results_and_waits_when_it_is_busy(monkeypatch):
    settings = ai.get_settings().model_copy(update={"ai_api_key": "secret"})
    monkeypatch.setattr(ai, "get_settings", lambda: settings)
    waited = []
    monkeypatch.setattr(ai.time, "sleep", waited.append)
    tool = {
        "type": "browser_search",
        "search_results": {"results": [{"title": "The Book", "url": DOCS}]},
    }
    answers = [
        httpx.Response(400),
        httpx.Response(429, headers={"retry-after": "3"}),
        httpx.Response(
            200,
            json={"choices": [{"message": {"content": "See x.com", "executed_tools": [tool]}}]},
        ),
        httpx.Response(429, headers={"retry-after": "900"}),
    ]
    sent = []

    def handle(request):
        sent.append(json.loads(request.content))
        return answers.pop(0)

    client = lambda: httpx.Client(transport=httpx.MockTransport(handle))  # noqa: E731
    monkeypatch.setattr(ai, "_client", client)
    assert ai.search_web(["rust docs"]) == [[("The Book", DOCS)]]
    assert waited == [4] and sent[0]["tools"] == [{"type": "browser_search"}]
    with pytest.raises(ai.AiUnavailable):
        ai.search_web(["rust docs"])
    assert len(waited) == 1


def test_our_files_can_be_written_back(service):
    text = roadmap_writer.write_text(roadmap_writer._Outline(**outline()), [])
    assert roadmap_writer.why_not_right("Rust", text) is None
    assert read_road("Rust", text).levels["basic"][0].goal == "Do - it"
