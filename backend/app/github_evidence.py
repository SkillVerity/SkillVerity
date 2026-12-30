"""Reads someone's own public repositories and finds the skills they show.

The code is read in memory, never run and never stored. Only short facts are kept,
such as "12 endpoints".
"""

import hashlib
import io
import json
import re
import tarfile
import time
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import PurePosixPath
from urllib.parse import quote
from zoneinfo import ZoneInfo

import httpx

from app.config import get_settings
from app.scoring import RULES, Evidence, step
from app.skills import LANGUAGES, LIBRARY_SKILLS

MAX_REPOSITORIES = 10
MAX_ARCHIVE_BYTES = 15 * 1024 * 1024
MAX_UNPACKED_BYTES = 120 * 1024 * 1024
MAX_FILES = 6_000
MAX_FILE_BYTES = 400 * 1024
MAX_SECONDS = 300
ACTIVITY_DAYS = 28
PAKISTAN = ZoneInfo("Asia/Karachi")

SKIPPED_FOLDERS = {
    ".git", ".next", ".venv", "__pycache__", "bin", "bower_components", "build", "coverage",
    "dist", "env", "node_modules", "obj", "out", "site-packages", "static", "target",
    "third_party", "vendor", "venv",
}  # fmt: skip
_SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")

_ENDPOINTS = {
    "Python": re.compile(
        r"^\s*@\w+\.(?:get|post|put|patch|delete|route|websocket)\(|^\s*(?:re_)?path\(\s*r?['\"]",
        re.MULTILINE,
    ),
    "JavaScript": re.compile(
        r"\b(?:app|router|server|api)\.(?:get|post|put|patch|delete)\(\s*['\"`]/"
        r"|^export\s+(?:async\s+)?function\s+(?:GET|POST|PUT|PATCH|DELETE)\b"
        r"|^\s*@(?:Get|Post|Put|Patch|Delete)\(",
        re.MULTILINE,
    ),
    "Java": re.compile(r"^\s*@(?:Get|Post|Put|Patch|Delete)Mapping\b", re.MULTILINE),
    "C#": re.compile(r"\[Http(?:Get|Post|Put|Patch|Delete)\b|\.Map(?:Get|Post|Put|Delete)\("),
    "PHP": re.compile(r"\bRoute::(?:get|post|put|patch|delete|apiResource)\("),
    "Go": re.compile(r"\.(?:GET|POST|PUT|PATCH|DELETE)\(\s*\""),
}
_ENDPOINTS["TypeScript"] = _ENDPOINTS["JavaScript"]
_ENDPOINTS["Kotlin"] = _ENDPOINTS["Java"]
_TEST_FILE = re.compile(
    r"^test_.+\.py$|_test\.(?:py|go)$|\.(?:test|spec)\.[jt]sx?$|Tests?\.(?:java|cs|kt)$"
)
# A name at the start of a line, or in quotes, as in requirements.txt and pyproject.toml.
_REQUIREMENT = re.compile(r"(?:^\s*|[\"'])([A-Za-z0-9][\w.-]*)", re.MULTILINE)


class GitHubUnavailable(Exception):
    """GitHub could not be read now. The message is safe to show."""


@dataclass
class Repository:
    """The facts we count in one repository."""

    code_bytes: Counter[str] = field(default_factory=Counter)
    libraries: set[str] = field(default_factory=set)
    endpoints: int = 0
    test_files: int = 0
    database_files: int = 0
    dockerfile: bool = False
    docker_compose: bool = False
    kubernetes: bool = False
    names_postgres: bool = False


def _notebook_code(text: str) -> str:
    """Only the code that was written, not the charts and tables a notebook also saves."""
    try:
        cells = json.loads(text)["cells"]
        return "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    except (ValueError, KeyError, TypeError):
        return ""


def _json_libraries(text: str) -> set[str]:
    """The libraries in package.json (JavaScript) or composer.json (PHP)."""
    libraries = set()
    try:
        data = json.loads(text)
        for group in ("dependencies", "devDependencies", "require"):
            for library in data.get(group) or {}:
                libraries.add(library.lower())
    except (ValueError, AttributeError, TypeError):
        return set()  # The file is damaged.
    return libraries


def _libraries(name: str, text: str) -> set[str]:
    """The names of the libraries that a project says it needs."""
    if name in ("package.json", "composer.json"):
        return _json_libraries(text)
    if name == "pom.xml":
        found = re.findall(r"<artifactId>([^<]+)</artifactId>", text)
    elif name in ("build.gradle", "build.gradle.kts"):
        found = re.findall(r"['\"][\w.-]+:([\w.-]+)", text)
    elif name.endswith(".csproj"):
        found = re.findall(r"Include=\"([\w.-]+)", text)
    else:
        found = _REQUIREMENT.findall(text)
    return {library.lower() for library in found}


def _lists_libraries(name: str) -> bool:
    return (
        name in ("package.json", "composer.json", "pom.xml", "pubspec.yaml", "pyproject.toml")
        or name in ("Pipfile", "build.gradle", "build.gradle.kts")
        or name.endswith(".csproj")
        or (name.startswith("requirements") and name.endswith(".txt"))
    )


def _is_kubernetes(text: str) -> bool:
    has_version = re.search(r"^apiVersion:", text, re.M)
    has_kind = re.search(r"^kind:\s*(?:Deployment|Service|StatefulSet)\b", text, re.M)
    return bool(has_version and has_kind)


def _look_for_tools(repo: Repository, path: PurePosixPath, text: str, in_migrations: bool) -> None:
    """Docker, Kubernetes, libraries and databases show in files that are not program code."""
    name = path.name
    lower = name.lower()
    if lower == "dockerfile" or lower.endswith(".dockerfile"):
        repo.dockerfile = True
    elif re.fullmatch(r"(?:docker-)?compose(?:\.[\w-]+)?\.ya?ml", lower):
        repo.docker_compose = True
    elif path.suffix in (".yaml", ".yml") and _is_kubernetes(text):
        repo.kubernetes = True

    if _lists_libraries(name):
        repo.libraries |= _libraries(name, text)
    if path.suffix == ".sql" or (in_migrations and name != "__init__.py"):
        repo.database_files += 1
    if path.suffix != ".md" and re.search(r"\bpostgres(?:ql)?\b", text, re.IGNORECASE):
        repo.names_postgres = True


def inspect(files: Iterator[tuple[PurePosixPath, bytes]], seen: set[bytes]) -> Repository:
    """Counts the facts. `seen` holds the files of earlier repositories, so that copying the
    same file into several projects earns nothing extra."""
    repo = Repository()
    for path, data in files:
        text = data.decode("utf-8", errors="ignore")
        folders = {part.lower() for part in path.parts[:-1]}
        in_migrations = "migrations" in folders or "migration" in folders
        _look_for_tools(repo, path, text, in_migrations)

        # From here on, only code that a person wrote.
        language = LANGUAGES.get(path.suffix.lower())
        if language is None or in_migrations or ".min." in path.name.lower():
            continue
        # The hash is a short fingerprint: two files with the same content have the same one.
        fingerprint = hashlib.sha256(data).digest()
        if fingerprint in seen:
            continue
        seen.add(fingerprint)

        if path.suffix == ".ipynb":
            text = _notebook_code(text)
        repo.code_bytes[language] += len(text.encode())
        if _TEST_FILE.search(path.name):
            repo.test_files += 1
        elif language in _ENDPOINTS:
            repo.endpoints += len(_ENDPOINTS[language].findall(text))
    return repo


def _count(amount: int, one: str) -> str:
    """Such as "1 endpoint" or "3 endpoints"."""
    return f"{amount} {one}" if amount == 1 else f"{amount} {one}s"


def _docker(repo: Repository, rules: dict) -> tuple[float, str]:
    depth = 0
    parts = []
    if repo.dockerfile:
        depth += rules["dockerfile"]
        parts.append("Dockerfile")
    if repo.docker_compose:
        depth += rules["docker_compose"]
        parts.append("Compose file")
    return depth, " and ".join(parts)


def repository_evidence(
    name: str, repo: Repository, own_commits: int, worked_at: datetime
) -> list[Evidence]:
    """Turns the facts of one repository into evidence, one piece for each skill."""
    rules = RULES["github_depth"]
    # For each skill: how deep the work is (0 to 1), and one line that explains it.
    found: dict[str, tuple[float, str]] = {}

    for language, size in repo.code_bytes.items():
        kb = size / 1024
        found[language] = (step(rules["code_kb"], kb), f"{max(1, round(kb))} KB of code")
    for library in sorted(repo.libraries):
        skill = LIBRARY_SKILLS.get(library)
        if skill and skill not in found:
            found[skill] = (rules["uses_library"], f"Uses {library} in the project")
    if repo.endpoints:
        depth = step(rules["endpoints"], repo.endpoints)
        found["REST APIs"] = (depth, _count(repo.endpoints, "endpoint"))
    if "PostgreSQL" in found or (repo.names_postgres and repo.database_files):
        detail = "Connects to PostgreSQL"
        if repo.database_files:
            detail = _count(repo.database_files, "database file")
        found["PostgreSQL"] = (step(rules["database_files"], repo.database_files), detail)
    if repo.dockerfile or repo.docker_compose:
        found["Docker"] = _docker(repo, rules)
    if repo.kubernetes:
        found["Kubernetes"] = (rules["uses_library"], "Kubernetes settings")
    if repo.test_files:
        depth = step(rules["test_files"], repo.test_files)
        found["Testing"] = (depth, _count(repo.test_files, "test file"))

    # Work that arrives in one or two commits may be someone else's, so it earns less.
    share = step(rules["own_commits_share"], own_commits)
    evidence = []
    for skill, (depth, detail) in found.items():
        if depth:
            depth = round(depth * share, 4)
            evidence.append(Evidence(skill, "github", name, detail, depth, worked_at))

    git_depth = step(rules["commits"], own_commits)
    if git_depth:
        commits = "100 or more commits" if own_commits >= 100 else _count(own_commits, "commit")
        evidence.append(Evidence("Git", "github", name, commits, git_depth, worked_at))
    return evidence


def unpack(archive: bytes) -> Iterator[tuple[PurePosixPath, bytes]]:
    """Reads files from the archive in memory, with limits so a huge one cannot fill it.

    `yield` hands over one file at a time, so all files are never in memory together.
    """
    total = 0
    try:
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r|gz") as tar:
            for number, member in enumerate(tar):
                total += member.size
                if number >= MAX_FILES or total > MAX_UNPACKED_BYTES:
                    return
                if not member.isfile() or member.size > MAX_FILE_BYTES:
                    continue
                # GitHub puts everything in one folder. Leave its name out.
                path = PurePosixPath(*PurePosixPath(member.name).parts[1:])
                folders = {part.lower() for part in path.parts[:-1]}
                if folders & SKIPPED_FOLDERS:
                    continue
                file = tar.extractfile(member)
                if file:
                    yield path, file.read()
    except (tarfile.TarError, EOFError, OSError):
        return


def _client() -> httpx.Client:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "SkillVerity"}
    token = get_settings().github_token
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return httpx.Client(headers=headers, timeout=30, follow_redirects=True)


def _get(client: httpx.Client, path: str, **params: str | int) -> httpx.Response:
    try:
        response = client.get(f"https://api.github.com{path}", params=params)
    except httpx.HTTPError as error:
        raise GitHubUnavailable("GitHub did not answer. Try again in a moment.") from error
    if response.status_code in (403, 429):
        raise GitHubUnavailable("GitHub is busy right now. Try again in about an hour.")
    return response


def _download(full_name: str, branch: str, stop_at: float) -> bytes | None:
    url = f"https://codeload.github.com/{full_name}/tar.gz/refs/heads/{quote(branch)}"
    data = bytearray()
    try:
        # Our token is left out on purpose: only what everyone can see may count.
        with httpx.stream("GET", url, timeout=30) as response:
            if response.is_error:
                return None
            for chunk in response.iter_bytes():
                data += chunk
                if len(data) > MAX_ARCHIVE_BYTES or time.monotonic() > stop_at:
                    return None
    except httpx.HTTPError:
        return None
    return bytes(data)


@dataclass
class GitHubWork:
    evidence: list[Evidence] = field(default_factory=list)
    # For the student: what was read, and why anything was left out.
    notes: list[str] = field(default_factory=list)
    # Commits of the last four weeks: {day, repository, commits}, newest first.
    activity: list[dict] = field(default_factory=list)


def _commits_by_day(commits: list[dict], since: date) -> Counter[date]:
    days: Counter[date] = Counter()
    for commit in commits:
        try:
            when = datetime.fromisoformat(commit["commit"]["author"]["date"])
        except (KeyError, TypeError, ValueError):
            continue
        day = when.astimezone(PAKISTAN).date()
        # A commit date is typed in by the author's own computer, so it can lie in the future.
        if since <= day <= datetime.now(PAKISTAN).date():
            days[day] += 1
    return days


def _report(username: str, listed: list[dict], own: list[dict], unread: list[str]) -> list[str]:
    """Tells the student what was read, and why anything was left out."""
    chosen = min(len(own), MAX_REPOSITORIES)
    if not chosen:
        lines = [f"We found no public projects of your own on the GitHub account {username}."]
    else:
        read = _count(chosen - len(unread), "public project")
        lines = [f"We read {read} on the GitHub account {username}."]
    forks = sum(repo["fork"] for repo in listed)
    empty = sum(not repo["fork"] and not repo["size"] for repo in listed)
    left_out = []
    if forks:
        left_out.append(f"{_count(forks, 'fork')} of other people's work")
    if empty:
        left_out.append(_count(empty, "empty project"))
    if len(own) > chosen:
        older = _count(len(own) - chosen, "older project")
        left_out.append(f"{older}, because we read the newest {MAX_REPOSITORIES}")
    if unread:
        left_out.append(f"too large or not readable: {', '.join(unread)}")
    if left_out:
        lines.append(f"Not counted: {'; '.join(left_out)}.")
    if not chosen:
        lines.append(
            "Private projects are not read. If your work is on another GitHub account, connect that"
            " one on your profile."
        )
    return [" ".join(lines)]


def _other_authors(client: httpx.Client, full_name: str, username: str) -> set[str]:
    """The GitHub accounts that the commits of a project belong to, without this student's."""
    answer = _get(client, f"/repos/{full_name}/commits", per_page=100)
    if answer.is_error:
        return set()
    names = set()
    for commit in answer.json():
        author = commit.get("author") or {}
        name = author.get("login")
        if name and name.lower() != username.lower():
            names.add(name)
    return names


def _note_about_authors(username: str, others: dict[str, set[str]]) -> str:
    """Explains why a project gives few points: its commits are by another account."""
    projects = ", ".join(sorted(others))
    accounts = ", ".join(sorted(set().union(*others.values())))
    return (
        f"No commits in {projects} belong to {username}. They belong to {accounts}, so they are"
        " not in your activity, and the project earns less. If that is also your account, connect"
        " it on your profile, then check your work again."
    )


def _own_projects(listed: list[dict]) -> list[dict]:
    own = []
    for repo in listed:
        # A fork is mostly someone else's work.
        if repo["fork"] or not repo["size"] or not repo["pushed_at"]:
            continue
        # The name becomes part of a web address, so it may only have safe letters.
        if _SAFE_NAME.match(repo["full_name"]):
            own.append(repo)
    return own


def github_evidence(username: str) -> GitHubWork:
    """Reads the public projects of one GitHub account."""
    stop_at = time.monotonic() + MAX_SECONDS
    work = GitHubWork()
    unread: list[str] = []
    seen: set[bytes] = set()
    others: dict[str, set[str]] = {}
    since = datetime.now(PAKISTAN).date() - timedelta(days=ACTIVITY_DAYS - 1)
    with _client() as client:
        response = _get(
            client, f"/users/{username}/repos", type="owner", sort="pushed", per_page=100
        )
        if response.is_error:
            raise GitHubUnavailable("We could not find your GitHub work. Try again in a moment.")
        listed = [repo for repo in response.json() if not repo["private"]]
        own = _own_projects(listed)
        for repo in own[:MAX_REPOSITORIES]:
            full_name, name = repo["full_name"], repo["name"]
            # Step 1: the student's own commits.
            answer = _get(client, f"/repos/{full_name}/commits", author=username, per_page=100)
            commits = [] if answer.is_error else answer.json()
            for day, count in _commits_by_day(commits, since).items():
                work.activity.append({"day": day.isoformat(), "repository": name, "commits": count})
            if not commits:
                authors = _other_authors(client, full_name, username)
                if authors:
                    others[name] = authors
            # Step 2: the files. They are read as text and never run.
            archive = _download(full_name, repo["default_branch"], stop_at)
            if archive is None:
                unread.append(name)
                continue
            facts = inspect(unpack(archive), seen)
            # Step 3: turn what was found into evidence.
            pushed_at = datetime.fromisoformat(repo["pushed_at"])
            work.evidence += repository_evidence(name, facts, len(commits), pushed_at)
    work.activity.sort(key=lambda item: (item["day"], item["commits"]), reverse=True)
    work.notes = _report(username, listed, own, unread)
    if others:
        work.notes.append(_note_about_authors(username, others))
    return work
