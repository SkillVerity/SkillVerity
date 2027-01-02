import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.admin import load_admin_settings
from app.config import get_settings
from app.db import get_engine, open_connections
from app.job_sources import keep_collecting, remove_jobs_we_may_not_show
from app.link_care import TASKS, check_links
from app.roadmap_helper import explain_more
from app.routers import (
    admin,
    ai_roadmaps,
    applications,
    companies,
    evaluations,
    hiring,
    jobs,
    learning,
    me,
    practice,
    questions,
    quizzes,
    sharing,
)
from app.similar_jobs import fill_missing
from app.trends import collect_trends


@asynccontextmanager
async def lifespan(_: FastAPI):
    with Session(get_engine()) as db:
        load_admin_settings(db)
        remove_jobs_we_may_not_show(db)
    threading.Thread(target=open_connections, daemon=True).start()
    stop = threading.Event()
    if get_settings().collect_jobs:
        threading.Thread(
            target=keep_collecting,
            args=(stop, [collect_trends, fill_missing, *TASKS, explain_more, check_links]),
            daemon=True,
        ).start()
    yield
    stop.set()


app = FastAPI(title="SkillVerity API", lifespan=lifespan)
app.include_router(admin.router)
app.include_router(me.router)
app.include_router(companies.router)
app.include_router(evaluations.router)
app.include_router(jobs.router)
app.include_router(hiring.router)
app.include_router(applications.router)
app.include_router(learning.router)
app.include_router(learning.trends_router)
app.include_router(practice.router)
app.include_router(quizzes.router)
app.include_router(questions.router)
app.include_router(ai_roadmaps.router)
app.include_router(sharing.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
