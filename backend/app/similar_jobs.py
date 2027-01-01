"""Finds jobs that are about the same kind of work, with embeddings.

An embedding is a list of 256 numbers that stands for the meaning of a text. Two texts about the
same thing get numbers that are close to each other, even when they use other words. So "Growth
Analyst" is close to "Business Intelligence Analyst", although they share no skill by name.

1. When new jobs arrive, `fill_missing` turns each one into an embedding and saves it.
2. When a student opens a job, `similar_jobs` lets the database find the closest ones (pgvector).

The model is small (30 MB), free and runs on our own server, so no text leaves it. Embeddings only
choose what this one list shows. They never change a skill score or a match.
"""

import logging
from functools import lru_cache

from sqlalchemy import select, text
from sqlalchemy.orm import Session, undefer

from app.config import get_settings
from app.db import get_engine
from app.models import Job
from app.open_lists import open_jobs

log = logging.getLogger(__name__)

MODEL = "minishlab/potion-base-8M"
# Always this exact version, because numbers of two versions cannot be compared.
VERSION = "bf8b056651a2c21b8d2565580b8569da283cab23"
FILES = ["model.safetensors", "tokenizer.json", "config.json"]
TEXT_LENGTH = 1_500
AT_ONCE = 200
SHOWN = 4
# From 0 (nothing in common) to 1 (the same). Checked with real jobs: below this, a job is often
# about other work.
CLOSE_ENOUGH = 0.7


@lru_cache
def _model():
    """Downloads the model the first time, and keeps it in memory after that."""
    from huggingface_hub import snapshot_download
    from model2vec import StaticModel

    folder = snapshot_download(
        MODEL, revision=VERSION, cache_dir=get_settings().models_folder, allow_patterns=FILES
    )
    return StaticModel.from_pretrained(folder)


def describe(job: Job) -> str:
    """What the model reads. The title is there twice, because it says the most."""
    skills = ", ".join([*job.required_skills, *job.preferred_skills])
    return f"{job.title}. {job.title}. {skills}. {job.description[:TEXT_LENGTH]}"


def embed(texts: list[str]) -> list[list[float]]:
    return [[float(number) for number in row] for row in _model().encode(texts)]


def fill_missing() -> int:
    """Gives every job without an embedding one. Runs after new jobs were collected."""
    with Session(get_engine()) as db:
        jobs = db.scalars(
            select(Job)
            .where(Job.embedding.is_(None), Job.closed_at.is_(None))
            .options(undefer(Job.description))
            .limit(AT_ONCE)
        ).all()
        if not jobs:
            return 0
        for job, numbers in zip(jobs, embed([describe(job) for job in jobs]), strict=True):
            job.embedding = numbers
        db.commit()
    return len(jobs)


def similar_jobs(db: Session, job: Job) -> list[Job]:
    """The open jobs closest in meaning, the closest first."""
    # "<=>" is the distance of pgvector: 0 means the same direction, so 1 - distance is closeness.
    closest = db.execute(
        text("""
            select other.id
            from app.jobs this
            join app.jobs other on other.id <> this.id and other.fingerprint <> this.fingerprint
            where this.id = :id
              and other.closed_at is null and other.expires_at > now()
              and other.embedding operator(extensions.<=>) this.embedding <= :farthest
            order by other.embedding operator(extensions.<=>) this.embedding
            limit :shown
        """),
        {"id": job.id, "farthest": 1 - CLOSE_ENOUGH, "shown": SHOWN},
    ).scalars()
    known = {open_job.id: open_job for open_job in open_jobs(db)}
    return [known[job_id] for job_id in closest if job_id in known]


if __name__ == "__main__":
    # Downloads the model and fills every gap: python -m app.similar_jobs
    while filled := fill_missing():
        print(f"{filled} jobs have an embedding now.")
