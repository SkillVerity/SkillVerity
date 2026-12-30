import io
import json
import tarfile
import time
from contextlib import contextmanager
from dataclasses import asdict
from datetime import UTC, datetime

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app import github_app
from app import github_evidence as github
from app.config import get_settings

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


def found(files, commits=50, counted=None):
    repo = github.inspect(github.unpack(archive(files)))
    counted = counted or github.Counted()
    return {i.skill: i for i in github.repository_evidence("repo", repo, commits, NOW, counted)}


def test_a_backend_project_shows_its_skills():
    items = found(
        {
            "app/main.py": "from fastapi import FastAPI\n" + API + "# " + "x" * 6000,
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
            "src/App.jsx": "const [a, setA] = useState(0)\nreturn <p>{a}</p>\n" + "//" * 700,
            "src/app.js": "import express from 'express'\napp.get('/x', f)\napp.post(`/y`, g)\n"
            + "map.get('key')\n"
            + "//" * 700,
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
    counted = github.Counted()
    files = {"tool.py": "x = 1\n" * 5000}
    assert "Python" in found(files, counted=counted)
    assert "Python" not in found(files, counted=counted)


def react_file(number, *lines):
    return f"import {{ useState }} from 'react'\n// {number}\n" + "\n".join(lines)


REACT = json.dumps({"dependencies": {"react": "19", "redis": "5"}})


def test_a_library_counts_by_how_well_it_is_used():
    assert "React" not in found({"package.json": REACT, "index.js": "console.log(1)\n" * 200})
    small = found({"package.json": REACT, "a.tsx": react_file(1, "useState(0)")})["React"]
    assert (small.depth, small.detail) == (0.05, "Used in 1 file: state")
    lines = ["useEffect(f)", "useRef(0)", "<form onSubmit={f}>", "<li key={x}>", "useMemo(f)"]
    files = {f"{n}.tsx": react_file(n, "useState(0)", *lines) for n in range(20)}
    good = found({"package.json": REACT} | files)["React"]
    assert good.depth == pytest.approx(0.3 + 0.16)
    assert good.detail == "Used in 20 files: state, effects, refs, saved results and 2 more"


def test_many_small_projects_that_do_the_same_do_not_prove_a_library():
    counted = github.Counted()
    total = 0
    for number in range(8):
        files = {"package.json": REACT, "a.tsx": react_file(number, "useState(0)", "useRef(0)")}
        total += found(files, counted=counted)["React"].depth
    assert total == pytest.approx(8 * 0.05 + 0.08)


def test_the_path_of_a_file_shows_pages_only_in_a_next_project():
    files = {"app/shop/[id]/page.tsx": "export default function Page() { return <p>1</p> }"}
    listed = {"package.json": json.dumps({"dependencies": {"next": "16", "react": "19"}})}
    assert "Next.js" not in found(files) and "React" not in found(files)
    items = found(files | listed)
    assert "pages, pages with a parameter" in items["Next.js"].detail and "React" in items


def test_a_strange_file_does_not_make_the_reader_slow():
    started = time.monotonic()
    for text in ("\n" * 300_000, " " * 300_000, "a" * 300_000, "import " * 40_000, "<" * 300_000):
        for name in ("a.py", "a.tsx", "a.php", "a.dart"):
            github.inspect(iter([(github.PurePosixPath(name), text.encode())]))
    assert time.monotonic() - started < 20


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
        download,
    )
    return asked


def download(client, repo, stop_at):
    if repo["name"] == "big":
        raise github.TooLarge
    return archive({"a.py": f"# {repo['name']}\n" * 900})


def repository(name, **changes):
    return {
        "id": int.from_bytes(name.encode()),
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
        "We counted 1 public project on the GitHub account ayesha. Not counted: 1 fork of other"
        " people's work; 1 empty project; too large: big."
    ]


def test_an_account_without_projects_is_explained(monkeypatch):
    fake_github(monkeypatch, [])
    work = github.github_evidence("ayesha")
    evidence, (note,) = work.evidence, work.notes
    assert evidence == [] and "no projects" in note and "another GitHub account" in note


def saved(work):
    """The repositories as they come back from the database at the next check."""
    rows = json.loads(json.dumps([asdict(row) for row in work.repositories]))
    return {row["github_id"]: github.ReadRepository(**row) for row in rows}


def test_only_changed_projects_are_read_again(monkeypatch):
    repos = [repository(f"r{n:02}") for n in range(30)]
    asked = fake_github(monkeypatch, repos)
    first = github.github_evidence("ayesha")
    assert "We counted 30 public projects" in first.notes[0] and len(asked) == 31

    asked = fake_github(monkeypatch, repos)
    second = github.github_evidence("ayesha", saved(first))
    assert len(asked) == 1 and second.evidence == first.evidence
    assert "30 of them are the same as last time" in second.notes[0]

    repos[3]["pushed_at"] = "2026-12-20T00:00:00Z"
    asked = fake_github(monkeypatch, repos)
    third = github.github_evidence("ayesha", saved(first))
    assert asked == ["/users/ayesha/repos", "/repos/ayesha/r03/commits"]
    assert len(third.evidence) == len(first.evidence)

    # Another account did not make the same commits, so everything is read again.
    asked = fake_github(monkeypatch, repos)
    github.github_evidence("sana", saved(first))
    assert len(asked) == 31


def test_a_check_goes_on_later_when_github_has_had_enough(monkeypatch):
    repos = [repository(name) for name in ("one", "two", "three")]
    fake_github(monkeypatch, repos)
    read = github._read

    def busy(client, repo, *rest):
        if repo["name"] == "two":
            raise github.GitHubUnavailable("busy")
        return read(client, repo, *rest)

    monkeypatch.setattr(github, "_read", busy)
    first = github.github_evidence("ayesha")
    assert {item.title for item in first.evidence} == {"one"}
    assert "two, three this time" in first.notes[1]
    monkeypatch.setattr(github, "_read", read)
    second = github.github_evidence("ayesha", saved(first))
    assert {item.title for item in second.evidence} == {"one", "two", "three"}

    # A project that changed keeps its old points until it can be read.
    for repo in repos:
        repo["pushed_at"] = "2026-12-20T00:00:00Z"
    monkeypatch.setattr(github, "_read", busy)
    third = github.github_evidence("ayesha", saved(second))
    assert {item.title for item in third.evidence} == {"one", "two", "three"}


def private_access(picked):
    @contextmanager
    def access(username, account_id):
        assert (username, account_id) == ("ayesha", "7")
        client = httpx.Client(
            base_url=github_app.API,
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=[{}] * 12)),
        )
        yield client if picked else None

    return access


def test_private_projects_are_read_only_after_permission(monkeypatch):
    fake_github(monkeypatch, [repository("open")])
    secret = [repository("secret", private=True)]
    monkeypatch.setattr(github_app, "private_access", private_access(secret))
    monkeypatch.setattr(github_app, "picked_repositories", lambda *_: secret)
    assert {i.title for i in github.github_evidence("ayesha", {}, "7", True).evidence} == {"open"}

    monkeypatch.setattr(github_app, "is_ready", lambda: True)
    assert {i.title for i in github.github_evidence("ayesha", {}, "7").evidence} == {"open"}
    work = github.github_evidence("ayesha", {}, "7", private_allowed=True)
    assert {(i.title, i.private) for i in work.evidence} == {("open", False), ("secret", True)}
    assert "1 public project and 1 private project" in work.notes[0]

    monkeypatch.setattr(github_app, "private_access", private_access([]))
    work = github.github_evidence("ayesha", {}, "7", private_allowed=True)
    assert {i.title for i in work.evidence} == {"open"} and "picked none" in work.notes[-1]


def fake_app(monkeypatch, tmp_path, account_id):
    """GitHub's side of a GitHub App. Returns what was asked for."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    form = serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    (tmp_path / "app.pem").write_bytes(key.private_bytes(serialization.Encoding.PEM, *form))
    settings = get_settings()
    monkeypatch.setattr(settings, "github_app_id", "42")
    monkeypatch.setattr(settings, "github_app_name", "skillverity-test")
    monkeypatch.setattr(settings, "github_app_key", str(tmp_path / "app.pem"))
    asked = []

    def answer(request):
        token = request.headers["Authorization"].removeprefix("Bearer ")
        path = request.url.path
        asked.append((request.method, path, request.content))
        if path == "/installation/repositories":
            assert token == "for-an-hour"
            mine, other = {"owner": {"id": 7}}, {"owner": {"id": 8}}
            rows = [repository("a", private=True) | mine, repository("b") | mine]
            rows.append(repository("c", private=True) | other)
            return httpx.Response(200, json={"repositories": rows})
        assert jwt.decode(token, key.public_key(), ["RS256"])["iss"] == "42"
        if path == "/users/ayesha/installation":
            data = {"id": 5, "account": {"id": account_id}, "suspended_at": None}
            return httpx.Response(200, json=data)
        if path == "/app/installations/5/access_tokens":
            return httpx.Response(201, json={"token": "for-an-hour"})
        return httpx.Response(404)

    monkeypatch.setattr(
        github_app,
        "_client",
        lambda token: httpx.Client(
            base_url=github_app.API,
            headers={"Authorization": f"Bearer {token}"},
            transport=httpx.MockTransport(answer),
        ),
    )
    return asked


def test_the_github_app_asks_to_read_and_nothing_more(monkeypatch, tmp_path):
    asked = fake_app(monkeypatch, tmp_path, account_id=7)
    with github_app.private_access("ayesha", "7") as client:
        names = [repo["name"] for repo in github_app.picked_repositories(client, "7")]
    assert names == ["a"]  # Not a public one, and not one of another account.
    (body,) = [json.loads(content) for method, _, content in asked if method == "POST"]
    assert body == {"permissions": {"contents": "read", "metadata": "read"}}
    with github_app.private_access("nobody", "9") as client:
        assert client is None


def test_a_github_name_that_moved_to_someone_else_opens_nothing(monkeypatch, tmp_path):
    asked = fake_app(monkeypatch, tmp_path, account_id=99)
    with github_app.private_access("ayesha", "7") as client:
        assert client is None
    assert [method for method, _, _ in asked] == ["GET"]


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
