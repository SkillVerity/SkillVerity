"""Reads someone's own repositories and finds the skills they show.

The code is read in memory, never run and never stored. Only short facts are kept,
such as "12 endpoints". A repository is read once, and again only after it changed.
"""

import hashlib
import io
import json
import re
import tarfile
import time
from collections import Counter
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import PurePosixPath
from urllib.parse import quote
from zoneinfo import ZoneInfo

import httpx

from app import github_app
from app.config import get_settings
from app.library_use import LIBRARIES_WITH_USE, MUST_BE_LISTED, find_use
from app.scoring import RULES, Evidence, step
from app.skills import LANGUAGES, LIBRARY_SKILLS

# Goes up when we count something new, so that every repository is read again.
READER = 1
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
        r"^[ \t]*@\w+\.(?:get|post|put|patch|delete|route|websocket)\("
        r"|^[ \t]*(?:re_)?path\(\s*r?['\"]",
        re.MULTILINE,
    ),
    "JavaScript": re.compile(
        r"\b(?:app|router|server|api)\.(?:get|post|put|patch|delete)\(\s*['\"`]/"
        r"|^export\s+(?:async\s+)?function\s+(?:GET|POST|PUT|PATCH|DELETE)\b"
        r"|^[ \t]*@(?:Get|Post|Put|Patch|Delete)\(",
        re.MULTILINE,
    ),
    "Java": re.compile(r"^[ \t]*@(?:Get|Post|Put|Patch|Delete)Mapping\b", re.MULTILINE),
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
_REQUIREMENT = re.compile(r"(?:^[ \t]*|[\"'])([A-Za-z0-9][\w.-]*)", re.MULTILINE)


class GitHubUnavailable(Exception):
    """GitHub could not be read now. The message is safe to show."""


@dataclass
class CodeFile:
    """What we count in one file. It holds no code and no file name."""

    # A short fingerprint: two files with the same content have the same one.
    fingerprint: str
    language: str
    size: int
    endpoints: int = 0
    is_test: bool = False
    # The libraries it uses, and which parts: {"React": ["state", "forms"]}.
    uses: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class Repository:
    """The facts we count in one repository."""

    files: list[CodeFile] = field(default_factory=list)
    libraries: list[str] = field(default_factory=list)
    database_files: int = 0
    dockerfile: bool = False
    docker_compose: bool = False
    kubernetes: bool = False
    names_postgres: bool = False

    @classmethod
    def from_saved(cls, facts: dict) -> "Repository":
        files = [CodeFile(**file) for file in facts["files"]]
        return cls(**facts | {"files": files})


@dataclass
class Counted:
    """What earlier projects already earned points for, so that nothing counts twice."""

    files: set[str] = field(default_factory=set)
    # The parts of each library: {"React": {"state", "forms"}}.
    parts: dict[str, set[str]] = field(default_factory=dict)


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
        new = _libraries(name, text) - set(repo.libraries)
        repo.libraries += sorted(new)
    if path.suffix == ".sql" or (in_migrations and name != "__init__.py"):
        repo.database_files += 1
    if path.suffix != ".md" and re.search(r"\bpostgres(?:ql)?\b", text, re.IGNORECASE):
        repo.names_postgres = True


def inspect(files: Iterator[tuple[PurePosixPath, bytes]]) -> Repository:
    """Counts the facts in the files of one repository."""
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
        if path.suffix == ".ipynb":
            text = _notebook_code(text)
        file = CodeFile(
            fingerprint=hashlib.sha256(data).hexdigest()[:20],
            language=language,
            size=len(text.encode()),
            is_test=bool(_TEST_FILE.search(path.name)),
        )
        if not file.is_test:
            file.uses = find_use(path.as_posix(), language, text)
            if language in _ENDPOINTS:
                file.endpoints = len(_ENDPOINTS[language].findall(text))
        repo.files.append(file)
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


def _library_depth(uses: list[list[str]], known: set[str], rules: dict) -> tuple[float, str]:
    """How well one library is used in a project: in how many files, and how many parts of it.

    `known` has the parts that another project already showed. Those earn nothing extra, so ten
    small projects that all do the same are not worth more than one good project.
    """
    parts = []
    for file_parts in uses:
        for part in file_parts:
            if part not in parts:
                parts.append(part)
    new_parts = [part for part in parts if part not in known]
    depth = step(rules["library_files"], len(uses)) + step(rules["library_parts"], len(new_parts))
    detail = f"Used in {_count(len(uses), 'file')}"
    if parts:
        named = ", ".join(parts[:4])
        more = f" and {len(parts) - 4} more" if len(parts) > 4 else ""
        detail += f": {named}{more}"
    known.update(parts)
    return depth, detail


def repository_evidence(
    name: str,
    repo: Repository,
    own_commits: int,
    worked_at: datetime,
    counted: Counted,
    private: bool = False,
) -> list[Evidence]:
    """Turns the facts of one repository into evidence, one piece for each skill."""
    rules = RULES["github_depth"]
    # Step 1: add up the files. The same file in several projects counts once.
    code_bytes: Counter[str] = Counter()
    uses: dict[str, list[list[str]]] = {}
    endpoints = test_files = 0
    for file in repo.files:
        if file.fingerprint in counted.files:
            continue
        counted.files.add(file.fingerprint)
        code_bytes[file.language] += file.size
        endpoints += file.endpoints
        test_files += file.is_test
        for skill, parts in file.uses.items():
            uses.setdefault(skill, []).append(parts)
    listed = {LIBRARY_SKILLS[name] for name in repo.libraries if name in LIBRARY_SKILLS}

    # Step 2: for each skill, how deep the work is (0 to 1), and one line that explains it.
    found: dict[str, tuple[float, str]] = {}
    for language, size in code_bytes.items():
        kb = size / 1024
        found[language] = (step(rules["code_kb"], kb), f"{max(1, round(kb))} KB of code")
    for skill, skill_uses in uses.items():
        if skill in listed or skill not in MUST_BE_LISTED:
            known = counted.parts.setdefault(skill, set())
            found[skill] = _library_depth(skill_uses, known, rules)
    if endpoints:
        found["REST APIs"] = (step(rules["endpoints"], endpoints), _count(endpoints, "endpoint"))
    if "PostgreSQL" in listed or (repo.names_postgres and repo.database_files):
        detail = "Connects to PostgreSQL"
        if repo.database_files:
            detail = _count(repo.database_files, "database file")
        found["PostgreSQL"] = (step(rules["database_files"], repo.database_files), detail)
    if repo.dockerfile or repo.docker_compose:
        found["Docker"] = _docker(repo, rules)
    if repo.kubernetes:
        found["Kubernetes"] = (rules["kubernetes"], "Kubernetes settings")
    if test_files:
        found["Testing"] = (step(rules["test_files"], test_files), _count(test_files, "test file"))

    # Step 3: work that arrives in one or two commits may be someone else's, so it earns less.
    share = step(rules["own_commits_share"], own_commits)
    evidence = []
    for skill, (depth, detail) in found.items():
        if depth:
            depth = round(depth * share, 4)
            evidence.append(Evidence(skill, "github", name, detail, depth, worked_at, private))

    git_depth = step(rules["commits"], own_commits)
    if git_depth:
        commits = "100 or more commits" if own_commits >= 100 else _count(own_commits, "commit")
        evidence.append(Evidence("Git", "github", name, commits, git_depth, worked_at, private))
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


class TooLarge(Exception):
    """The repository is bigger than we read."""


def _download(client: httpx.Client, repo: dict, stop_at: float) -> bytes | None:
    """The files of a repository in one packed file, or None when it could not be read now."""
    branch = quote(repo["default_branch"])
    if repo["private"]:
        url = f"{github_app.API}/repos/{repo['full_name']}/tarball/{branch}"
        stream = client.stream("GET", url)
    else:
        # Our token is left out on purpose: only what everyone can see may count as public.
        url = f"https://codeload.github.com/{repo['full_name']}/tar.gz/refs/heads/{branch}"
        stream = httpx.stream("GET", url, timeout=30)
    data = bytearray()
    try:
        with stream as response:
            if response.is_error:
                return None
            for chunk in response.iter_bytes():
                data += chunk
                if len(data) > MAX_ARCHIVE_BYTES:
                    raise TooLarge
                if time.monotonic() > stop_at:
                    return None
    except httpx.HTTPError:
        return None
    return bytes(data)


@dataclass
class ReadRepository:
    """One repository as we read it last time. This is what we save for the next check."""

    github_id: int
    username: str
    private: bool
    # From GitHub. It changes when new work is pushed, and then we read the repository again.
    pushed_at: str
    reader: int
    own_commits: int
    # The student's commits: {"2026-12-30": 4}.
    commit_days: dict[str, int]
    # None when the repository is too large to read.
    facts: dict | None


@dataclass
class GitHubWork:
    evidence: list[Evidence] = field(default_factory=list)
    # For the student: what was read, and why anything was left out.
    notes: list[str] = field(default_factory=list)
    # Commits of the last four weeks: {day, repository, commits}, newest first.
    activity: list[dict] = field(default_factory=list)
    # Everything we know about the repositories now, to save for the next check.
    repositories: list[ReadRepository] = field(default_factory=list)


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


def _public_repositories(client: httpx.Client, username: str) -> list[dict]:
    listed = []
    for page in range(1, 4):
        response = _get(
            client,
            f"/users/{username}/repos",
            type="owner",
            sort="pushed",
            per_page=100,
            page=page,
        )
        if response.is_error:
            raise GitHubUnavailable("We could not find your GitHub work. Try again in a moment.")
        listed += response.json()
        if len(response.json()) < 100:
            break
    return [repo for repo in listed if not repo["private"]]


def _is_unchanged(repo: dict, before: ReadRepository | None, username: str) -> bool:
    """Whether what we read last time is still right."""
    return (
        before is not None
        and before.pushed_at == repo["pushed_at"]
        and before.username == username
        and before.reader == READER
        # Commits can start to belong to the student later, after they add an email on GitHub.
        and before.own_commits > 0
    )


def _read(
    client: httpx.Client, repo: dict, before: ReadRepository | None, username: str, stop_at: float
) -> ReadRepository | None:
    """Reads one repository, or returns None when it could not be read now."""
    full_name = repo["full_name"]
    answer = _get(client, f"/repos/{full_name}/commits", author=username, per_page=100)
    commits = [] if answer.is_error else answer.json()
    since = datetime.now(PAKISTAN).date() - timedelta(days=ACTIVITY_DAYS - 1)
    days = _commits_by_day(commits, since)

    # Only the commits can be different when nothing was pushed, so the files are not read again.
    if before and before.pushed_at == repo["pushed_at"] and before.reader == READER:
        facts = before.facts
    else:
        try:
            archive = _download(client, repo, stop_at)
        except TooLarge:
            facts = None
        else:
            if archive is None:
                return None
            facts = asdict(inspect(unpack(archive)))
    return ReadRepository(
        github_id=repo["id"],
        username=username,
        private=repo["private"],
        pushed_at=repo["pushed_at"],
        reader=READER,
        own_commits=len(commits),
        commit_days={day.isoformat(): count for day, count in days.items()},
        facts=facts,
    )


def _unused_libraries(repositories: list[Repository], evidence: list[Evidence]) -> list[str]:
    """Skills that a project only lists. They earn nothing, and the student should know why."""
    listed = set()
    for repo in repositories:
        listed |= {LIBRARY_SKILLS[name] for name in repo.libraries if name in LIBRARY_SKILLS}
    return sorted((listed & LIBRARIES_WITH_USE) - {item.skill for item in evidence})


@dataclass
class _Report:
    """What happened with each project, for the notes to the student."""

    public: int = 0
    private: int = 0
    unchanged: int = 0
    too_large: list[str] = field(default_factory=list)
    later: list[str] = field(default_factory=list)

    def lines(self, username: str, listed: list[dict]) -> list[str]:
        if self.public + self.private == 0:
            text = f"We found no projects of your own on the GitHub account {username}."
        else:
            text = f"We counted {_count(self.public, 'public project')}"
            if self.private:
                text += f" and {_count(self.private, 'private project')}"
            text += f" on the GitHub account {username}."
        if self.unchanged:
            are = "is" if self.unchanged == 1 else "are"
            text += f" {self.unchanged} of them {are} the same as last time, so we did not read"
            text += " them again."
        left_out = []
        forks = sum(repo["fork"] for repo in listed)
        empty = sum(not repo["fork"] and not repo["size"] for repo in listed)
        if forks:
            left_out.append(f"{_count(forks, 'fork')} of other people's work")
        if empty:
            left_out.append(_count(empty, "empty project"))
        if self.too_large:
            left_out.append(f"too large: {', '.join(self.too_large)}")
        if left_out:
            text += f" Not counted: {'; '.join(left_out)}."
        lines = [text]
        if self.public + self.private == 0:
            lines[0] += " If your work is on another GitHub account, connect that one."
        if self.later:
            lines.append(
                f"We could not read the newest work in {', '.join(self.later)} this time. Check"
                " your work again in about an hour, and we go on from there."
            )
        return lines


def github_evidence(
    username: str,
    known: dict[int, ReadRepository] | None = None,
    account_id: str = "",
    private_allowed: bool = False,
) -> GitHubWork:
    """Reads the projects of one GitHub account.

    `known` is what we saved at the last check. A project that did not change since then is not
    read again. Private projects are read only when the student allowed it and picked them.
    """
    if not private_allowed or not github_app.is_ready():
        with _client() as client:
            listed = _public_repositories(client, username)
            return _collect(username, [(client, repo) for repo in listed], known or {})
    try:
        with _client() as client, github_app.private_access(username, account_id) as app:
            listed = [(client, repo) for repo in _public_repositories(client, username)]
            if app:
                picked = github_app.picked_repositories(app, account_id)
                listed += [(app, repo) for repo in picked]
            work = _collect(username, listed, known or {})
    except httpx.HTTPError as error:
        raise GitHubUnavailable(
            "GitHub did not let us read your private projects. Try again in a moment."
        ) from error
    if app is None:
        work.notes.append(
            "You allowed private projects, but picked none on GitHub yet, so only public ones"
            " count."
        )
    return work


def _collect(
    username: str, listed: list[tuple[httpx.Client, dict]], known: dict[int, ReadRepository]
) -> GitHubWork:
    """Reads what changed, and turns everything we know into evidence."""
    stop_at = time.monotonic() + MAX_SECONDS
    work = GitHubWork()
    report = _Report()
    others: dict[str, set[str]] = {}
    projects = _own_projects([repo for _, repo in listed])
    clients = {repo["id"]: client for client, repo in listed}
    # The newest work first, so that it is never the part we have no time for.
    projects.sort(key=lambda repo: repo["pushed_at"], reverse=True)

    # Step 1: read each project, or use what we know from last time.
    usable: list[tuple[dict, ReadRepository]] = []
    github_answers = True
    for repo in projects:
        client, before = clients[repo["id"]], known.get(repo["id"])
        now = None
        if _is_unchanged(repo, before, username):
            now = before
            now.private = repo["private"]
        elif github_answers and time.monotonic() < stop_at:
            try:
                now = _read(client, repo, before, username, stop_at)
                if now and not now.own_commits:
                    authors = _other_authors(client, repo["full_name"], username)
                    if authors:
                        others[repo["name"]] = authors
            except GitHubUnavailable:
                # We asked too much for this hour. What we have so far is kept.
                github_answers = False
        if now is None:
            report.later.append(repo["name"])
            # What we counted last time is better than nothing.
            if before is None or before.username != username or before.reader != READER:
                continue
            now = before
        work.repositories.append(now)
        if now.facts is None:
            report.too_large.append(repo["name"])
            continue
        usable.append((repo, now))
        report.unchanged += _is_unchanged(repo, before, username)
        if repo["private"]:
            report.private += 1
        else:
            report.public += 1
    if projects and not work.repositories:
        raise GitHubUnavailable("GitHub is busy right now. Try again in about an hour.")

    # Step 2: turn it into evidence. Projects with more of the student's own commits go first,
    # because a file or a part of a library counts only the first time.
    share = RULES["github_depth"]["own_commits_share"]
    usable.sort(key=lambda pair: step(share, pair[1].own_commits), reverse=True)
    counted = Counted()
    repositories = []
    for repo, now in usable:
        facts = Repository.from_saved(now.facts)
        repositories.append(facts)
        pushed_at = datetime.fromisoformat(repo["pushed_at"])
        work.evidence += repository_evidence(
            repo["name"], facts, now.own_commits, pushed_at, counted, repo["private"]
        )

    # Step 3: the commits of the last four weeks, and the notes.
    since = (datetime.now(PAKISTAN).date() - timedelta(days=ACTIVITY_DAYS - 1)).isoformat()
    for repo, now in usable:
        for day, count in now.commit_days.items():
            if day >= since:
                item = {"day": day, "repository": repo["name"], "commits": count}
                work.activity.append(item)
    work.activity.sort(key=lambda item: (item["day"], item["commits"]), reverse=True)
    work.notes = report.lines(username, [repo for _, repo in listed])
    unused = _unused_libraries(repositories, work.evidence)
    if unused:
        work.notes.append(
            f"Listed in your projects, but not used in the code, so no points: {', '.join(unused)}."
        )
    if others:
        work.notes.append(_note_about_authors(username, others))
    return work
