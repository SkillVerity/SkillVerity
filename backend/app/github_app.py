"""Private repositories, read-only, and only the ones a student picked on GitHub.

SkillVerity is registered on GitHub as a "GitHub App" that may only read. The student installs it
and picks the repositories there. We never see a password, and the key we get from GitHub for
one check works for an hour, is never saved, and cannot change anything.
"""

import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx
import jwt

from app.config import ROOT, get_settings

API = "https://api.github.com"
_HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "SkillVerity"}


def is_ready() -> bool:
    settings = get_settings()
    return bool(settings.github_app_id and settings.github_app_name and settings.github_app_key)


def install_link() -> str:
    """The page on GitHub where a student picks repositories."""
    return f"https://github.com/apps/{get_settings().github_app_name}/installations/new"


def _app_token() -> str:
    """Proves to GitHub that it is SkillVerity that asks. Works for a few minutes."""
    settings = get_settings()
    key = Path(ROOT, settings.github_app_key).read_text(encoding="utf-8")
    now = int(time.time())
    # A minute in the past, in case the clock of this computer is a little fast.
    claims = {"iat": now - 60, "exp": now + 300, "iss": settings.github_app_id}
    return jwt.encode(claims, key, algorithm="RS256")


def _client(token: str) -> httpx.Client:
    headers = _HEADERS | {"Authorization": f"Bearer {token}"}
    return httpx.Client(base_url=API, headers=headers, timeout=30, follow_redirects=True)


@contextmanager
def private_access(username: str, account_id: str) -> Iterator[httpx.Client | None]:
    """A client that can read what this student picked, or None when nothing was picked."""
    with _client(_app_token()) as app:
        answer = app.get(f"/users/{username}/installation")
        if answer.status_code == 404:
            yield None
            return
        answer.raise_for_status()
        installation = answer.json()
        # A GitHub name can move to another person, but the number of an account never does.
        if str(installation["account"]["id"]) != account_id or installation["suspended_at"]:
            yield None
            return
        # Ask for reading only, even if the app itself were allowed to do more.
        answer = app.post(
            f"/app/installations/{installation['id']}/access_tokens",
            json={"permissions": {"contents": "read", "metadata": "read"}},
        )
        answer.raise_for_status()
    with _client(answer.json()["token"]) as client:
        yield client


def picked_repositories(client: httpx.Client, account_id: str) -> list[dict]:
    """The student's own private repositories, from the ones they picked."""
    found = []
    for page in range(1, 4):
        answer = client.get("/installation/repositories", params={"per_page": 100, "page": page})
        answer.raise_for_status()
        repositories = answer.json()["repositories"]
        for repo in repositories:
            if repo["private"] and str(repo["owner"]["id"]) == account_id:
                found.append(repo)
        if len(repositories) < 100:
            break
    return found
