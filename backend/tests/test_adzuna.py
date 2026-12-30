import httpx
import pytest

from app import adzuna

JOB = {
    "id": 7,
    "title": "Remote <strong>Developer</strong>",
    "company": {"display_name": "Acme"},
    "location": {"display_name": "London"},
    "description": "Write code…",
    "redirect_url": "https://www.adzuna.co.uk/jobs/land/ad/7",
    "created": "2026-12-29T10:00:00Z",
}


@pytest.fixture
def site(monkeypatch):
    settings = adzuna.get_settings().model_copy(
        update={"adzuna_live": True, "adzuna_app_id": "id", "adzuna_app_key": "secret-key"}
    )
    monkeypatch.setattr(adzuna, "get_settings", lambda: settings)
    monkeypatch.setattr(adzuna, "_kept", {})
    state = {"asked": [], "status": 200, "body": {"results": [JOB]}}

    def handle(request):
        state["asked"].append(request)
        return httpx.Response(state["status"], json=state["body"])

    client = lambda: httpx.Client(transport=httpx.MockTransport(handle))  # noqa: E731
    monkeypatch.setattr(adzuna, "open_client", client)
    return state


def test_anyone_can_read_the_jobs_and_each_page_is_asked_once(client, site):
    trick = JOB | {"id": 8, "redirect_url": "javascript:alert(1)"}
    site["body"] = {"results": [JOB, trick]}
    body = client.get("/adzuna", params={"country": "us", "field": "web"}).json()
    (job,) = body["jobs"]
    assert (job["title"], job["company"], job["place"]) == ("Remote Developer", "Acme", "London")
    assert job["url"] == JOB["redirect_url"]
    client.get("/adzuna", params={"country": "us", "field": "web"})
    (asked,) = site["asked"]
    assert asked.url.path == "/v1/api/jobs/us/search/1"
    assert asked.url.params["what"] == "remote web developer"
    client.get("/adzuna", params={"country": "us", "field": "web", "remote": False})
    assert site["asked"][1].url.params["what"] == "web developer"


@pytest.mark.parametrize("answer", [{"status": 401}, {"body": {"other": 1}}])
def test_a_failure_is_told_and_the_key_is_never_written_down(client, site, caplog, answer):
    site.update(answer)
    text = client.get("/adzuna").text
    assert '"problem":true' in text
    assert "secret-key" not in text + caplog.text
    site.update(status=200, body={"results": [JOB]})
    assert client.get("/adzuna").json()["jobs"]  # A failure is not kept.


def test_without_a_key_or_with_a_made_up_choice(client):
    assert client.get("/adzuna").json() == {"ready": False, "jobs": [], "problem": False}
    assert client.get("/adzuna", params={"country": "xx"}).status_code == 422


def test_a_saved_key_is_not_used_while_the_switch_is_off(client, site, monkeypatch):
    off = adzuna.get_settings().model_copy(update={"adzuna_live": False})
    monkeypatch.setattr(adzuna, "get_settings", lambda: off)
    assert client.get("/adzuna").json()["ready"] is False
    assert site["asked"] == []
