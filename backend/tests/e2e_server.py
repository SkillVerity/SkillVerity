"""Runs the real API and a temporary Postgres next to a small stand-in for Supabase.

The browser tests use this, so they never touch the real project:
    python -m tests.e2e_server
"""

import base64
import hashlib
import json
import os
import tempfile
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

import httpx
import jwt
import pixeltable_pgserver
import uvicorn
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from sqlalchemy import create_engine, text

SUPABASE_PORT, API_PORT = 54329, 8009
# Not "localhost": Windows can lose two seconds trying IPv6 for that name first.
URL = f"http://127.0.0.1:{SUPABASE_PORT}"

fake = FastAPI()
key = ec.generate_private_key(ec.SECP256R1())
users: dict[str, dict] = {}  # by email
codes: dict[str, tuple[str, str]] = {}  # code -> (email, challenge)
refresh_tokens: dict[str, str] = {}
links: dict[str, str] = {}  # the last link emailed to each address
files: dict[str, bytes] = {}
database = None
stop_postgres = None


def problem(status: int, code: str) -> JSONResponse:
    return JSONResponse({"code": status, "error_code": code, "msg": code}, status)


def save_user(email: str, password: str | None, data: dict, confirmed: bool) -> dict:
    user = {"id": str(uuid.uuid4()), "email": email, "password": password, "data": data}
    user["confirmed"] = confirmed
    users[email] = user
    with database.begin() as db:
        db.execute(
            text("insert into auth.users values (:id, :email, case when :ok then now() end)"),
            {"id": user["id"], "email": email, "ok": confirmed},
        )
    return user


def confirm(user: dict) -> None:
    user["confirmed"] = True
    with database.begin() as db:
        db.execute(
            text("update auth.users set email_confirmed_at = now() where id = :id"),
            {"id": user["id"]},
        )


def add_github(user: dict, name: str) -> None:
    with database.begin() as db:
        db.execute(
            text(
                "insert into auth.identities values"
                " (:id, 'github', jsonb_build_object('user_name',"
                " cast(:name as text), 'provider_id', '7'))"
            ),
            {"id": user["id"], "name": name},
        )


def public(user: dict) -> dict:
    return {
        "id": user["id"],
        "aud": "authenticated",
        "role": "authenticated",
        "email": user["email"],
        "user_metadata": user["data"],
        "app_metadata": {},
        "identities": [{"provider": "email"}],
        "created_at": "2026-01-01T00:00:00Z",
    }


def session(user: dict) -> dict:
    now = int(time.time())
    claims = {
        "sub": user["id"],
        "email": user["email"],
        "aud": "authenticated",
        "role": "authenticated",
        "iss": f"{URL}/auth/v1",
        "iat": now,
        "exp": now + 3600,
        "user_metadata": user["data"],
    }
    refresh = uuid.uuid4().hex
    refresh_tokens[refresh] = user["email"]
    return {
        "access_token": jwt.encode(claims, key, algorithm="ES256", headers={"kid": "e2e"}),
        "token_type": "bearer",
        "expires_in": 3600,
        "expires_at": now + 3600,
        "refresh_token": refresh,
        "user": public(user),
    }


def new_code(email: str, challenge: str) -> str:
    code = uuid.uuid4().hex
    codes[code] = (email, challenge)
    return code


def signed_in(request: Request) -> dict:
    token = request.headers["authorization"].removeprefix("Bearer ")
    claims = jwt.decode(token, key.public_key(), algorithms=["ES256"], audience="authenticated")
    return users[claims["email"]]


@fake.get("/auth/v1/settings")
def settings():
    return {"external": {"email": True, "github": True, "google": True}}


@fake.get("/auth/v1/.well-known/jwks.json")
def jwks():
    public_key = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(key.public_key()))
    return {"keys": [{**public_key, "kid": "e2e", "alg": "ES256", "use": "sig"}]}


@fake.post("/auth/v1/signup")
async def sign_up(request: Request, redirect_to: str):
    body = await request.json()
    email = body["email"].lower()
    if email not in users:
        # Acts as if "Confirm email" were switched off, for addresses that ask for it.
        if email.startswith("unconfirmed-"):
            return session(save_user(email, body["password"], body["data"], True))
        user = save_user(email, body["password"], body["data"], False)
        links[email] = f"{redirect_to}?code={new_code(email, body['code_challenge'])}"
        return public(user)
    return {**public(users[email]), "identities": []}


@fake.post("/auth/v1/recover")
async def recover(request: Request, redirect_to: str):
    body = await request.json()
    if body["email"] in users:
        code = new_code(body["email"], body["code_challenge"])
        links[body["email"]] = f"{redirect_to}?code={code}"
    return {}


@fake.post("/auth/v1/resend")
def resend():
    return {}


@fake.post("/auth/v1/token")
async def token(request: Request, grant_type: str):
    body = await request.json()
    if grant_type == "password":
        user = users.get(body["email"].lower())
        if not user or user["password"] != body["password"]:
            return problem(400, "invalid_credentials")
        return session(user) if user["confirmed"] else problem(400, "email_not_confirmed")
    if grant_type == "refresh_token":
        return session(users[refresh_tokens.pop(body["refresh_token"])])
    email, challenge = codes.pop(body["auth_code"], ("", ""))
    digest = hashlib.sha256(body["code_verifier"].encode()).digest()
    if base64.urlsafe_b64encode(digest).rstrip(b"=").decode() != challenge:
        return problem(400, "bad_code_verifier")
    confirm(users[email])
    return session(users[email])


@fake.get("/auth/v1/authorize")
def authorize(provider: str, redirect_to: str, code_challenge: str):
    email = f"{provider}-user@example.com"
    if email not in users:
        user = save_user(email, None, {"full_name": "Hina Raza"}, True)
        if provider == "github":
            add_github(user, "hina-raza")
    return RedirectResponse(f"{redirect_to}?code={new_code(email, code_challenge)}")


@fake.get("/auth/v1/user/identities/authorize")
def link_identity(request: Request, redirect_to: str, code_challenge: str):
    query = {"email": signed_in(request)["email"], "to": redirect_to, "challenge": code_challenge}
    return {"url": f"{URL}/fake-github?{urlencode(query)}"}


@fake.get("/fake-github")
def fake_github(email: str, to: str, challenge: str):
    if "taken" in email:
        return RedirectResponse(f"{to}?error=server_error&error_code=identity_already_exists")
    # The second time, they pick their other account.
    again = users[email].setdefault("github", 0)
    users[email]["github"] += 1
    add_github(users[email], "ayesha-second" if again else "ayesha-khan")
    return RedirectResponse(f"{to}?code={new_code(email, challenge)}")


@fake.get("/auth/v1/user")
def read_user(request: Request):
    return public(signed_in(request))


@fake.put("/auth/v1/user")
async def update_user(request: Request):
    user = signed_in(request)
    user["password"] = (await request.json())["password"]
    return public(user)


@fake.post("/auth/v1/logout", status_code=204)
def logout():
    return None


@fake.post("/storage/v1/object/cvs/{path:path}")
async def save_file(path: str, request: Request):
    files[path] = await request.body()
    return {}


@fake.get("/storage/v1/object/authenticated/cvs/{path:path}")
def read_file(path: str):
    return Response(files[path])


@fake.delete("/storage/v1/object/cvs/{path:path}")
def delete_file(path: str):
    files.pop(path, None)
    return {}


@fake.get("/test/link")
def last_link(email: str):
    return {"url": links[email]}


@fake.post("/test/admin")
def add_admin(email: str, password: str):
    user = save_user(email, password, {}, True)
    with database.begin() as db:
        db.execute(
            text("insert into app.profiles (id, role, full_name) values (:id, 'admin', 'Admin')"),
            {"id": user["id"]},
        )
    return {}


@fake.get("/test/pick-projects")
def pick_projects():
    """In place of the page on GitHub where a student picks private projects."""
    return RedirectResponse("http://localhost:3009/profile")


@fake.post("/test/quiz")
def add_quiz_questions():
    """Every multiple choice question has "Yes" as its right answer."""
    from sqlalchemy.orm import Session

    from app.load_quiz import read_questions
    from tests.test_quizzes import QUESTIONS

    questions = QUESTIONS
    for number in range(10):
        questions = questions.replace(f"+ right {number}", "+ Yes")
    with Session(database) as db:
        db.execute(text("delete from app.quiz_questions"))
        db.add_all(read_questions("Python", questions) + read_questions("Docker", questions))
        db.commit()


@fake.post("/test/quiz-over")
def end_quizzes():
    with database.begin() as db:
        db.execute(text("update app.quizzes set ends_at = now() where status = 'open'"))


@fake.post("/test/embeddings")
def add_embeddings():
    """The same numbers for every job, so all of them are similar."""
    with database.begin() as db:
        numbers = str([1.0] * 256)
        db.execute(text("update app.jobs set embedding = :numbers"), {"numbers": numbers})


@fake.post("/test/stop")
def stop():
    """Windows would keep Postgres running after the tests end, so they ask it to stop."""
    database.dispose()
    stop_postgres()
    return {}


@fake.post("/ai/chat/completions")
async def fake_ai(request: Request):
    """Answers in the form each feature asks for."""
    body = await request.json()
    answers = {
        "AiCv": {
            "full_name": "Ayesha Khan",
            "contact_email": "",
            "phone": "",
            "city": "Lahore",
            "goal": "Backend developer",
            "computing_degree": True,
            "education": "BSCS, final year",
            "years_of_paid_work": 1,
            "about": "I build booking systems.",
            "experience": [
                {"title": "Intern", "company": "Ravi Tech", "period": "2026", "summary": "APIs."},
                {"title": "Chief", "company": "Invented Ltd", "period": "", "summary": ""},
            ],
        },
        "AiFeedback": {"covered": [1], "follow_up": "How would you check the port mapping?"},
    }
    text = body["messages"][1]["content"]
    if "tools" in body:
        return sample_search(text.splitlines())
    name = body["response_format"]["json_schema"]["name"]
    if name == "_Outline":
        answers[name] = sample_roadmap(text)
    if name == "_Choices":
        # For each topic: its first page is documentation, its second an article, its third a video.
        topics, first = [], 0
        for part in text.split("TOPIC ")[1:]:
            picks = {"documentation": [first], "articles": [first + 1], "videos": [first + 2]}
            topics.append({"topic": int(part.split(":")[0]), **picks, "practice": []})
            first += 3
        answers[name] = {"topics": topics}
    if name == "_Notes":
        names = [line[2:] for line in text.splitlines() if line.startswith("- ")]
        parts = [{"title": n, "text": f"About {n}.", "example": "docker run hello"} for n in names]
        more = [{"title": "Image tags", "text": "Names for versions.", "example": "app:1.0"}]
        note = {"number": 0, "purpose": "Every team ships its software this way.", "parts": parts}
        answers[name] = {"topics": [note | {"more": more, "mistake": "Forgetting the port."}]}
    if name == "_Advice":
        answers[name] = {
            "summary": "You know Python, and your jobs ask for Docker.",
            "focus": [{"topic": 1, "why": "Your jobs put each app in a container."}],
            "project_title": "A Python API in a container",
            "project": "Pack one of your own APIs.",
        }
    if name == "_Written":
        question = {"text": "Which command shows the running containers?", "code": ""}
        question |= {"right": "docker ps", "wrong": ["docker run", "docker show", "docker up"]}
        answers[name] = {"questions": [question]}
    if name == "_Answers":
        lines = body["messages"][1]["content"].splitlines()
        letter = next(line[0] for line in lines if line.endswith(". docker ps"))
        answers[name] = {"answers": [{"number": 0, "letter": letter, "only_one_right": True}]}
    if name == "_AllMarked":
        # Two of the three points for each theory answer of a quiz.
        lines = body["messages"][1]["content"].splitlines()
        numbers = [int(line.split()[1]) for line in lines if line.startswith("ANSWER ")]
        answers[name] = {"answers": [{"number": n, "covered": [1, 2]} for n in numbers]}
    return {"choices": [{"message": {"content": json.dumps(answers[name])}}]}


@fake.post("/test/ai")
def switch_ai(on: bool):
    from app.config import get_settings

    get_settings().ai_api_key = "test" if on else ""


@fake.post("/test/adzuna")
def connect_adzuna():
    from app import adzuna
    from app.schemas import AdzunaJob

    settings = adzuna.get_settings()
    settings.adzuna_live = True
    settings.adzuna_app_id = settings.adzuna_app_key = "test"
    job = AdzunaJob(
        id="7",
        title="Remote Software Developer",
        company="Thames Software",
        place="London",
        summary="Build web services with a small team. You can work from home.",
        url="https://www.adzuna.co.uk/jobs/land/ad/7",
        posted_at=datetime.now(UTC),
    )
    adzuna._kept["gb", "software", True] = (time.time(), [job])
    adzuna._kept["gb", "data", True] = (time.time(), [])


@fake.post("/test/official")
def add_official_programmes():
    from app.job_sources import collect

    collect("official")


@fake.post("/test/trends")
def add_trends():
    """Two years of figures, close to the real ones."""
    from sqlalchemy.orm import Session

    from app.models import Trend

    ends = {
        "JavaScript": (45_804, 109_199),
        "Python": (14_876, 64_292),
        "TypeScript": (14_302, 52_227),
        "Docker": (4_825, 21_162),
        "C++": (7_346, 18_153),
        "Kotlin": (5_187, 11_161),
        "PHP": (5_674, 10_167),
        "Java": (4_995, 9_472),
        "Dart": (3_843, 8_122),
        "C#": (2_994, 5_686),
        "Go": (571, 1_657),
    }
    quarters = [(2024 + (1 + n) // 4, (1 + n) % 4 + 1) for n in range(9)]
    with Session(database) as db:
        for skill, (start, end) in ends.items():
            for n, (year, quarter) in enumerate(quarters):
                people = start + (end - start) * n // 8
                db.merge(Trend(skill=skill, year=year, quarter=quarter, developers=people))
        db.commit()


@fake.post("/test/student")
async def add_student(request: Request):
    """A student who already has scores. Body: email, password, name, city, visible, scores."""
    from sqlalchemy.orm import Session

    from app.models import Evaluation, EvidenceItem, Profile, SkillScoreRow

    body = await request.json()
    user = save_user(body["email"], body["password"], {}, True)
    with Session(database) as db:
        db.add(
            Profile(
                id=user["id"],
                role="student",
                full_name=body["name"],
                city=body["city"],
                has_degree=True,
                goal="Backend developer",
                leetcode_username="x",
                visible_to_companies=body["visible"],
            )
        )
        db.flush()
        evaluation = Evaluation(profile_id=user["id"], status="scored", scored_at=datetime.now(UTC))
        db.add(evaluation)
        db.flush()
        for skill, total in body["scores"].items():
            github = min(50, total)
            row = {"evaluation_id": evaluation.id, "skill": skill}
            db.add(SkillScoreRow(**row, github=github, leetcode=0, cv=total - github, total=total))
            db.add(
                EvidenceItem(**row, source="github", title="hostel-booking", detail="x", depth=1)
            )
        db.commit()
    return {}


@fake.post("/test/company")
async def add_company(request: Request):
    """An employer with a checked company. Body: email, password, name, company."""
    from sqlalchemy.orm import Session

    from app.models import Company, Profile

    body = await request.json()
    user = save_user(body["email"], body["password"], {}, True)
    with Session(database) as db:
        db.add(Profile(id=user["id"], role="employer", full_name=body["name"]))
        db.flush()
        db.add(
            Company(
                owner_id=user["id"],
                work_email=body["email"],
                name=body["company"],
                website=body["email"].split("@")[1],
                secp_number="0162207",
                city="Lahore",
                status="approved",
                approved_at=datetime.now(UTC),
            )
        )
        db.commit()
    return {}


def sample_github_evidence(username: str, *_, private_allowed: bool = False):
    """What the GitHub reader would find, so the browser tests need no internet."""
    from app.github_evidence import GitHubWork
    from app.scoring import Evidence

    time.sleep(1)
    now = datetime.now(UTC)
    old = now - timedelta(days=200)
    evidence = [
        Evidence("Python", "github", "hostel-booking", "64 KB of code", 0.4, now),
        Evidence("Python", "github", "attendance-api", "24 KB of code", 0.32, old),
        Evidence("REST APIs", "github", "hostel-booking", "14 endpoints", 0.56, now),
        Evidence("PostgreSQL", "github", "hostel-booking", "11 database files", 0.4, now),
        Evidence("JavaScript", "github", "attendance-api", "2 KB of code", 0.12, old),
    ]
    if private_allowed:
        secret = "secret-shop"
        evidence.append(Evidence("Docker", "github", secret, "Dockerfile", 0.35, now, private=True))
    days = [(0, 2), (3, 5), (8, 1), (9, 4)]
    activity = [
        {
            "day": (now - timedelta(days=ago)).date().isoformat(),
            "repository": "hostel-booking",
            "commits": commits,
        }
        for ago, commits in days
    ]
    note = f"We read 3 public projects on the GitHub account {username}."
    return GitHubWork(evidence, [note], activity)


def open_sample_web():
    """Every page opens, and YouTube knows every video."""
    video = {"title": "Rust for beginners", "author_name": "Sample channel"}
    return httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=video)))


def sample_roadmap(typed: str) -> dict:
    """What AI writes when a student asks for a skill that we do not know."""

    def level(name: str) -> dict:
        topics = [
            {"title": title, "goal": f"Use {title.lower()} in a program", "hours": 4}
            | {"subtopics": ["The idea", "A first example", "What goes wrong"]}
            for title in (f"{name} syntax", f"{name} ownership", f"{name} errors")
        ]
        project = {"title": f"{name} search tool", "goal": "Search in files", "hours": 9}
        return {"topics": topics, "project": project | {"must": ["Reads files", "Shows lines"]}}

    levels = {"basic": "First", "medium": "More", "advanced": "Expert"}
    answer = {"is_skill": typed != "knitting", "name": typed.capitalize(), "needs": []}
    return answer | {key: level(name) for key, name in levels.items()}


def sample_search(lines: list[str]) -> dict:
    """The answer of the web search, in the form of the AI service."""
    tools = []
    for line in lines:
        name = line.replace(" ", "-")
        video = line.startswith("youtube")
        url = (
            f"https://www.youtube.com/watch?v={len(name)}"
            if video
            else f"https://example.com/{name}"
        )
        results = {"results": [{"title": line.capitalize(), "url": url}]}
        tools.append({"type": "browser_search", "search_results": results})
    return {"choices": [{"message": {"content": "done", "executed_tools": tools}}]}


def main() -> None:
    global database, stop_postgres
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        server = pixeltable_pgserver.get_server(Path(folder) / "pg", cleanup_mode="stop")
        stop_postgres = server.cleanup
        os.environ.update(
            COLLECT_JOBS="false",
            KEEP_LISTS_SECONDS="0",
            AI_BASE_URL=f"{URL}/ai",
            AI_API_KEY="test",
            YOUTUBE_API_KEY="",
            SUPABASE_URL=URL,
            SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
            DATABASE_URL=server.get_uri(),
        )
        from alembic import command
        from alembic.config import Config

        from app import evaluation, github_app, link_finder
        from app.config import get_settings
        from app.main import app

        link_finder.open_browser = open_sample_web
        evaluation.github_evidence = sample_github_evidence
        github_app.is_ready = lambda: True
        github_app.install_link = lambda: f"http://127.0.0.1:{SUPABASE_PORT}/test/pick-projects"

        database = create_engine(get_settings().database_url)
        with database.begin() as db:
            db.exec_driver_sql((Path(__file__).parent / "supabase_stub.sql").read_text())
        command.upgrade(Config(Path(__file__).resolve().parents[1] / "alembic.ini"), "head")

        fake_server = uvicorn.Server(uvicorn.Config(fake, port=SUPABASE_PORT, log_level="warning"))
        threading.Thread(target=fake_server.run, daemon=True).start()
        uvicorn.run(app, port=API_PORT, log_level="warning")


if __name__ == "__main__":
    main()
