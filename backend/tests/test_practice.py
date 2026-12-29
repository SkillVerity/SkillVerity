import json

import httpx
import pytest

from app import ai
from app.questions import QUESTIONS
from tests.conftest import give_scores

ANSWER = "I would read the logs first and then compare the settings."


def send(client, student, **body):
    json_body = {"skill": "Docker", "question": 0, "answer": ANSWER} | body
    return client.post("/me/practice", headers=student.headers, json=json_body)


@pytest.fixture
def service(monkeypatch):
    settings = ai.get_settings().model_copy(update={"ai_api_key": "secret"})
    monkeypatch.setattr(ai, "get_settings", lambda: settings)
    state = {"asked": [], "status": 200, "feedback": {"covered": [1, 9, 1], "follow_up": "Why?"}}

    def handle(request):
        state["asked"].append(json.loads(request.content))
        content = json.dumps(state["feedback"])
        body = {"choices": [{"message": {"content": content}}]}
        return httpx.Response(state["status"], json=body)

    monkeypatch.setattr(ai, "_client", lambda: httpx.Client(transport=httpx.MockTransport(handle)))
    return state


def test_ai_compares_an_answer_and_asks_a_follow_up(client, engine, person, service):
    student = person("student")
    give_scores(engine, student, Docker=12)
    points = list(QUESTIONS["Docker"][0].covers)
    first = send(client, student).json()
    assert (first["covered"], first["missed"]) == (points[:1], points[1:])
    assert first["follow_up"] == "Why?"
    system, user = service["asked"][0]["messages"]
    assert ANSWER in user["content"]
    assert ANSWER not in system["content"]

    service["feedback"] = {"covered": [1, 2], "follow_up": "Not needed"}
    again = send(client, student, follow_up_of=first["id"], by_voice=True).json()
    assert (again["question"], again["covered"], again["missed"]) == ("Why?", points[1:], [])
    assert again["follow_up"] == ""

    page = client.get("/me/practice", headers=student.headers).json()
    assert [row["id"] for row in page["past"]] == [again["id"], first["id"]]
    assert page["skills"][0]["skill"] == "Docker"
    # Practice never changes a score.
    scores = client.get("/me/evaluation", headers=student.headers).json()["scored"]["skills"]
    assert scores[0]["total"] == 12


def test_without_ai_the_student_compares_the_answer(client, person):
    student = person("student")
    row = send(client, student).json()
    points = list(QUESTIONS["Docker"][0].covers)
    assert (row["by_ai"], row["covered"], row["missed"]) == (False, [], points)
    path = f"/me/practice/{row['id']}/covered"
    body = {"covered": [points[1], "invented"]}
    marked = client.put(path, headers=student.headers, json=body).json()
    assert (marked["covered"], marked["missed"]) == ([points[1]], [points[0], points[2]])
    assert client.put(path, headers=person("student").headers, json=body).status_code == 404


def test_the_feedback_of_ai_cannot_be_changed(client, person, service):
    student = person("student")
    row = send(client, student).json()
    path = f"/me/practice/{row['id']}/covered"
    assert client.put(path, headers=student.headers, json={"covered": []}).status_code == 404


def test_wrong_requests_are_refused(client, person, service):
    student = person("student")
    assert send(client, student, skill="Knitting").status_code == 404
    assert send(client, student, question=99).status_code == 404
    assert send(client, student, answer="Too few").status_code == 422
    first = send(client, student).json()
    assert send(client, person("student"), follow_up_of=first["id"]).status_code == 404
    assert client.get("/me/practice", headers=person("employer").headers).status_code == 403


def test_a_failing_service_saves_nothing_and_has_a_daily_limit(client, person, service):
    student = person("student")
    service["status"] = 500
    failed = send(client, student)
    assert failed.status_code == 503
    assert "did not answer" in failed.json()["detail"]
    assert client.get("/me/practice", headers=student.headers).json()["past"] == []
    service["status"] = 200
    for _ in range(29):
        assert send(client, student).status_code == 201
    assert "30 times a day" in send(client, student).json()["detail"]
