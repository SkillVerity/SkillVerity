from fastapi import FastAPI

from app.routers import companies, evaluations, me

app = FastAPI(title="SkillVerity API")
app.include_router(me.router)
app.include_router(companies.router)
app.include_router(evaluations.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
