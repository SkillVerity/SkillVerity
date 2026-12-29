import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.job_sources import keep_collecting
from app.routers import (
    applications,
    companies,
    evaluations,
    hiring,
    jobs,
    learning,
    me,
    practice,
    sharing,
)
from app.trends import collect_trends


@asynccontextmanager
async def lifespan(_: FastAPI):
    stop = threading.Event()
    if get_settings().collect_jobs:
        threading.Thread(target=keep_collecting, args=(stop, [collect_trends]), daemon=True).start()
    yield
    stop.set()


app = FastAPI(title="SkillVerity API", lifespan=lifespan)
app.include_router(me.router)
app.include_router(companies.router)
app.include_router(evaluations.router)
app.include_router(jobs.router)
app.include_router(hiring.router)
app.include_router(applications.router)
app.include_router(learning.router)
app.include_router(learning.trends_router)
app.include_router(practice.router)
app.include_router(sharing.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
