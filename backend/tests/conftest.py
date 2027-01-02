import os
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import jwt
import pixeltable_pgserver
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

BACKEND = Path(__file__).resolve().parents[1]
URL = "https://project.supabase.test"

# Set before the app is imported, so a test can never reach the real project.
os.environ.update(
    COLLECT_JOBS="false",
    AI_API_KEY="",
    ADZUNA_LIVE="false",
    ADZUNA_APP_ID="",
    ADZUNA_APP_KEY="",
    CLIST_USERNAME="",
    CLIST_API_KEY="",
    GITHUB_TOKEN="",
    GITHUB_APP_ID="",
    YOUTUBE_API_KEY="",
    KEEP_LISTS_SECONDS="0",
    JOOBLE_API_KEY="",
    SUPABASE_URL=URL,
    SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
    DATABASE_URL="postgresql://unset",
)

from app import auth, cv_files  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db import get_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Evaluation, EvidenceItem, SkillScoreRow  # noqa: E402
from app.roadmap_extras import forget_notes  # noqa: E402

SIGNING_KEY = ec.generate_private_key(ec.SECP256R1())


@pytest.fixture(scope="session")
def engine(tmp_path_factory):
    server = pixeltable_pgserver.get_server(tmp_path_factory.mktemp("pg"), cleanup_mode="stop")
    os.environ["GITHUB_TOKEN"] = ""
    os.environ["DATABASE_URL"] = server.get_uri()
    get_settings.cache_clear()
    get_engine.cache_clear()
    setup = create_engine(get_settings().database_url)
    with setup.begin() as db:
        db.exec_driver_sql((Path(__file__).parent / "supabase_stub.sql").read_text())
    setup.dispose()
    command.upgrade(Config(BACKEND / "alembic.ini"), "head")
    yield get_engine()
    get_engine().dispose()
    server.cleanup()


@pytest.fixture(autouse=True)
def clean_tables(engine):
    yield
    forget_notes()
    with engine.begin() as db:
        db.execute(
            text(
                "truncate auth.users, app.audit_log, app.jobs, app.opportunities, app.source_runs,"
                " app.trends, app.rule_versions, app.skill_aliases, app.quiz_questions,"
                " app.ai_roadmaps, app.link_facts, app.found_links, app.topic_notes,"
                " storage.objects cascade"
            )
        )


@pytest.fixture
def storage(monkeypatch):
    """Stands in for Supabase Storage and remembers what it was asked to do."""
    state = SimpleNamespace(files={}, requests=[], fail=False)

    def handle(request: httpx.Request) -> httpx.Response:
        state.requests.append(request)
        if state.fail:
            return httpx.Response(500)
        path = request.url.path.split("/cvs/", 1)[1]
        if request.method == "GET":
            found = path in state.files
            return httpx.Response(200 if found else 404, content=state.files.get(path, b""))
        if request.method == "POST":
            state.files[path] = request.content
        elif state.files.pop(path, None) is None:
            return httpx.Response(404)
        return httpx.Response(200, json={})

    client = httpx.Client(transport=httpx.MockTransport(handle))
    monkeypatch.setattr(cv_files, "get_http", lambda: client)
    return state


@pytest.fixture
def client(engine, monkeypatch):
    fake_jwks = SimpleNamespace(get_signing_key_from_jwt=lambda _: SIGNING_KEY.public_key())
    monkeypatch.setattr(auth, "get_jwks_client", lambda: fake_jwks)
    with TestClient(app) as test_client:
        yield test_client


def make_token(account_id, email, key=SIGNING_KEY, algorithm="ES256", **changes):
    claims = {
        "sub": str(account_id),
        "email": email,
        "aud": "authenticated",
        "iss": f"{URL}/auth/v1",
        "exp": int(time.time()) + 600,
        **changes,
    }
    return jwt.encode(claims, key, algorithm=algorithm)


@pytest.fixture
def person(client, engine):
    """Create a confirmed account, and a profile when a role is given."""

    def create(role=None, email=None, name="Ayesha Khan", github=None):
        account_id = uuid.uuid4()
        email = email or f"{account_id.hex[:8]}@example.com"
        headers = {"Authorization": f"Bearer {make_token(account_id, email)}"}
        with engine.begin() as db:
            db.execute(
                text("insert into auth.users values (:id, :email, now())"),
                {"id": account_id, "email": email},
            )
            if github:
                db.execute(
                    text(
                        "insert into auth.identities values"
                        " (:id, 'github', jsonb_build_object('user_name',"
                        " cast(:name as text), 'provider_id', '7'))"
                    ),
                    {"id": account_id, "name": github},
                )
            if role == "admin":
                db.execute(
                    text(
                        "insert into app.profiles (id, role, full_name) values (:id, 'admin', 'A')"
                    ),
                    {"id": account_id},
                )
        if role in ("student", "employer"):
            response = client.post("/me", json={"role": role, "full_name": name}, headers=headers)
            assert response.status_code == 200, response.text
        return SimpleNamespace(id=account_id, email=email, headers=headers)

    return create


def give_scores(engine, user, **totals):
    """Save scores for a student without reading any real work."""
    with Session(engine) as db:
        evaluation = Evaluation(
            profile_id=user.id, status="scored", scored_at=datetime.now(UTC), github_username="x"
        )
        db.add(evaluation)
        db.flush()
        for skill, total in totals.items():
            name = skill.replace("_", " ")
            github = min(total, 50)
            db.add(
                SkillScoreRow(
                    evaluation_id=evaluation.id,
                    skill=name,
                    github=github,
                    leetcode=0,
                    cv=total - github,
                    total=total,
                )
            )
            db.add_all(
                EvidenceItem(
                    evaluation_id=evaluation.id,
                    skill=name,
                    source=source,
                    title=title,
                    detail="Proof",
                    depth=0.5,
                )
                for source, title in (("github", "secret-repo"), ("cv", "“I am Ayesha”"))
            )
        db.commit()
