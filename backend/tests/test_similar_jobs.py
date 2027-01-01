import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import similar_jobs
from tests.conftest import give_scores
from tests.test_jobs import add, make_job
from tests.test_private_work import call


@pytest.fixture
def small_model(monkeypatch):
    """Three numbers instead of a real model: data work, web work and everything else."""
    read = []

    def embed(texts):
        read.extend(texts)
        rows = []
        for words in texts:
            data = words.lower().count("analyst")
            web = words.lower().count("web")
            rows.append([float(data), float(web), 0.1, *[0.0] * 253])
        return rows

    monkeypatch.setattr(similar_jobs, "embed", embed)
    return read


def test_similar_jobs_are_about_the_same_work(client, engine, person, small_model):
    add(
        engine,
        make_job(title="Growth Analyst", description="Numbers for a shop."),
        make_job(title="Data Analyst", company_name="Ravi Tech"),
        make_job(title="Analyst for web reports", company_name="Indus"),
        make_job(title="Web Developer", company_name="Chenab"),
        make_job(title="Old Analyst", closed_at=text("now()")),
    )
    student = person("student")
    give_scores(engine, student, Python=60)
    with engine.connect() as db:
        job = db.scalar(text("select id from app.jobs where title = 'Growth Analyst'"))
    path = f"/me/jobs/{job}/similar"
    assert call(client, student, "GET", path) == []  # Nothing has an embedding yet.

    assert similar_jobs.fill_missing() == 4
    assert similar_jobs.fill_missing() == 0
    assert any(read.startswith("Growth Analyst. Growth Analyst. ") for read in small_model)
    found = call(client, student, "GET", path)
    assert [row["title"] for row in found] == ["Data Analyst", "Analyst for web reports"]
    assert found[0]["match"]["percent"] > 0
    call(client, person("employer"), "GET", path, 403)
    call(client, student, "GET", "/me/jobs/00000000-0000-0000-0000-000000000000/similar", 404)


def test_the_same_job_on_two_sites_is_not_similar_to_itself(engine, small_model):
    add(
        engine,
        make_job(title="Data Analyst", fingerprint="same"),
        make_job(title="Data Analyst", fingerprint="same", source="jobicy"),
    )
    similar_jobs.fill_missing()
    with Session(engine) as db:
        job = db.query(similar_jobs.Job).first()
        assert similar_jobs.similar_jobs(db, job) == []
