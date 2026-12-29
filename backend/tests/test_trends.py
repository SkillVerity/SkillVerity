import httpx
import pytest

from app import job_sources
from app.trends import LANGUAGES, collect_trends
from tests.conftest import give_scores

HEAD = "num_pushers,language,language_type,iso2_code,year,quarter\n"


def rows(language="Python", country="PK", start=1000):
    quarters = [(year, quarter) for year in (2024, 2025, 2026) for quarter in (1, 2, 3, 4)][:10]
    return "".join(
        f"{start + 100 * n},{language},programming,{country},{year},{quarter}\n"
        for n, (year, quarter) in enumerate(quarters)
    )


@pytest.fixture
def github(monkeypatch):
    state = {"text": HEAD + rows() + rows("Dockerfile", start=500), "status": 200, "asked": 0}

    def handle(_):
        state["asked"] += 1
        return httpx.Response(state["status"], text=state["text"])

    client = lambda: httpx.Client(transport=httpx.MockTransport(handle))  # noqa: E731
    monkeypatch.setattr(job_sources, "open_client", client)
    return state


def test_figures_for_pakistan_are_shown_beside_the_students_scores(client, engine, person, github):
    github["text"] += rows(country="IN", start=90_000) + rows("Emacs Lisp") + "7,Go,x,PK,2026,2\n"
    collect_trends()
    collect_trends()
    assert github["asked"] == 1
    student = person("student")
    give_scores(engine, student, Python=78)
    body = client.get("/me/trends", headers=student.headers).json()
    assert body["quarters"][0] == {"year": 2024, "quarter": 2}
    assert body["quarters"][-1] == {"year": 2026, "quarter": 2}
    # Go has only one quarter, so it cannot be compared.
    assert [item["skill"] for item in body["trends"]] == ["Docker", "Python"]
    python = body["trends"][1]
    assert (python["developers"][0], python["developers"][-1]) == (1100, 1900)
    assert (python["score"], python["jobs"], body["matched_jobs"]) == (78, 0, 0)
    assert body["checked_at"]


@pytest.mark.parametrize("change", [{"status": 500}, {"text": "<html>"}, {"text": HEAD}])
def test_a_bad_answer_is_reported_and_nothing_is_lost(client, person, github, change):
    github.update(change)
    collect_trends()
    body = client.get("/me/trends", headers=person("student").headers).json()
    assert (body["quarters"], body["trends"]) == ([], [])
    sources = client.get("/admin/sources", headers=person("admin").headers).json()
    problem = next(row["problem"] for row in sources if row["source"] == "github-trends")
    assert problem == "The figures could not be read."


def test_only_skills_we_know_are_followed():
    from app.skills import NAMES

    assert set(LANGUAGES.values()) <= set(NAMES)
