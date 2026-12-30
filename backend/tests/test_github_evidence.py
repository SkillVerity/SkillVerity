import io
import json
import tarfile
from datetime import UTC, datetime

import httpx
import pytest

from app import github_evidence as github

NOW = datetime(2026, 12, 30, tzinfo=UTC)
API = '@app.get("/a")\ndef a(): ...\n\n@router.post("/b")\ndef b(): ...\n'


def archive(files):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, content in files.items():
            data = content.encode() if isinstance(content, str) else content
            info = tarfile.TarInfo(f"repo-main/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def found(files, commits=50, seen=None):
    repo = github.inspect(github.unpack(archive(files)), set() if seen is None else seen)
    return {i.skill: i for i in github.repository_evidence("repo", repo, commits, NOW)}


def test_a_backend_project_shows_its_skills():
    items = found(
        {
            "app/main.py": API + "# " + "x" * 6000,
            "app/test_main.py": "def test(): ...\n" * 100,
            "requirements.txt": "fastapi==0.1\npsycopg[binary]>=3\n# redis\n",
            "migrations/0001_first.py": "x = 1\n",
            "migrations/__init__.py": "",
            "Dockerfile": "FROM python",
            "docker-compose.yml": "services:\n  db:\n    image: postgres:17\n",
        }
    )
    assert set(items) == {
        "Python",
        "FastAPI",
        "PostgreSQL",
        "REST APIs",
        "Docker",
        "Testing",
        "Git",
    }
    assert items["REST APIs"].detail == "2 endpoints" and items["REST APIs"].depth == 0.2
    assert items["Docker"].depth == pytest.approx(0.55)
    assert items["PostgreSQL"].detail == "1 database file"


def test_a_web_project_shows_its_skills():
    package = {"dependencies": {"react": "19", "express": "5"}, "devDependencies": {"pg": "8"}}
    items = found(
        {
            "package.json": json.dumps(package),
            "src/app.js": "app.get('/x', f)\napp.post(`/y`, g)\nmap.get('key')\n" + "//" * 700,
        }
    )
    assert set(items) == {"JavaScript", "React", "Node.js", "PostgreSQL", "REST APIs", "Git"}
    assert items["REST APIs"].detail == "2 endpoints"


def test_code_from_others_does_not_count():
    code = "x = 1\n" * 5000
    assert set(found({"node_modules/a/i.js": code, "venv/lib/a.py": code, "a.min.js": code})) == {
        "Git"
    }


def test_the_same_file_counts_once_over_all_repositories():
    seen = set()
    files = {"tool.py": "x = 1\n" * 5000}
    assert "Python" in found(files, seen=seen)
    assert "Python" not in found(files, seen=seen)


def test_a_project_added_in_one_go_earns_half():
    files = {"a.py": "x = 1\n" * 5000}
    assert found(files, commits=1)["Python"].depth == found(files, commits=10)["Python"].depth / 2


def test_notebook_output_is_not_code():
    cells = [
        {"cell_type": "code", "source": ["x = 1\n"], "outputs": ["y" * 90_000]},
        {"cell_type": "markdown", "source": "z" * 90_000},
    ]
    assert "Python" not in found({"lab.ipynb": json.dumps({"cells": cells})})
    assert "Python" not in found({"lab.ipynb": "not json" * 900})


def test_harmful_archives_are_only_read(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert list(github.unpack(b"not an archive")) == []
    list(github.unpack(archive({"../../outside.py": "x", "/root.py": "x"})))
    assert list(tmp_path.iterdir()) == []
    monkeypatch.setattr(github, "MAX_UNPACKED_BYTES", 1000)
    assert list(github.unpack(archive({"a.py": b"0" * 2000}))) == []


def fake_github(monkeypatch, repos, status=200):
    asked = []

    def answer(request):
        asked.append(request.url.path)
        if request.url.path.endswith("/repos"):
            return httpx.Response(status, json=repos)
        return httpx.Response(200, json=[{}] * 12)

    monkeypatch.setattr(
        github, "_client", lambda: httpx.Client(transport=httpx.MockTransport(answer))
    )
    monkeypatch.setattr(
        github,
        "_download",
        lambda name, *_: None if "big" in name else archive({"a.py": f"# {name}\n" * 900}),
    )
    return asked


def repository(name, **changes):
    return {
        "name": name,
        "full_name": f"ayesha/{name}",
        "fork": False,
        "private": False,
        "size": 10,
        "pushed_at": "2026-12-01T00:00:00Z",
        "default_branch": "main",
    } | changes


def test_forks_and_empty_repositories_are_left_out(monkeypatch):
    repos = [
        repository("mine"),
        repository("copied", fork=True),
        repository("empty", size=0),
        repository("odd", full_name="ayesha/../x"),
        repository("big"),
    ]
    fake_github(monkeypatch, repos)
    work = github.github_evidence("ayesha")
    evidence, notes = work.evidence, work.notes
    assert {item.title for item in evidence} == {"mine"}
    assert notes == [
        "We read 1 public project on the GitHub account ayesha. Not counted: 1 fork of other"
        " people's work; 1 empty project; too large or not readable: big."
    ]


def test_an_account_without_projects_is_explained(monkeypatch):
    fake_github(monkeypatch, [])
    work = github.github_evidence("ayesha")
    evidence, (note,) = work.evidence, work.notes
    assert evidence == [] and "no public projects" in note and "another GitHub account" in note


def test_only_the_newest_repositories_are_read(monkeypatch):
    asked = fake_github(monkeypatch, [repository(f"r{n}") for n in range(30)])
    (note,) = github.github_evidence("ayesha").notes
    assert "We read 10 public projects" in note and "20 older projects" in note
    assert len(asked) == 1 + github.MAX_REPOSITORIES


@pytest.mark.parametrize("status", [403, 429, 404, 500])
def test_github_problems_have_a_clear_message(monkeypatch, status):
    fake_github(monkeypatch, {}, status)
    with pytest.raises(github.GitHubUnavailable, match="Try again"):
        github.github_evidence("ayesha")


def test_activity_counts_commits_on_pakistani_days():
    def commit(when):
        return {"commit": {"author": {"date": when}}}

    since = datetime.now(github.PAKISTAN).date() - github.timedelta(days=27)
    late = datetime.combine(since, datetime.min.time(), github.PAKISTAN).astimezone(UTC)
    commits = [
        commit(late.isoformat()),
        commit((late + github.timedelta(hours=5)).isoformat()),
        commit((late - github.timedelta(minutes=1)).isoformat()),
        commit("2199-01-01T00:00:00Z"),
        commit("nonsense"),
        {},
    ]
    assert github._commits_by_day(commits, since) == {since: 2}


def test_commits_of_another_account_are_explained(monkeypatch):
    fake_github(monkeypatch, [repository("shop")])

    def answer(request):
        if request.url.path.endswith("/repos"):
            return httpx.Response(200, json=[repository("shop")])
        if "author" in request.url.params:
            return httpx.Response(200, json=[])
        commits = [{"author": {"login": "Old-Account"}}, {"author": {"login": "Ayesha"}}, {}]
        return httpx.Response(200, json=commits)

    monkeypatch.setattr(
        github, "_client", lambda: httpx.Client(transport=httpx.MockTransport(answer))
    )
    work = github.github_evidence("ayesha")
    assert work.activity == []
    assert "No commits in shop belong to ayesha. They belong to Old-Account" in work.notes[1]
