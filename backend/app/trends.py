"""What developers in Pakistan build with, from the GitHub Innovation Graph.

GitHub publishes it every quarter under CC0, so anyone may reuse it. It counts the people who
pushed code in each language. It says what developers use, not what job ads ask for: the sites our
jobs come from do not clearly allow statistics about their ads.
"""

import csv
import io
import logging
from collections.abc import Iterator
from datetime import timedelta

import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import job_sources
from app.db import get_engine
from app.models import Trend

log = logging.getLogger(__name__)

SOURCE = "github-trends"
URL = "https://raw.githubusercontent.com/github/innovationgraph/main/data/languages.csv"
# GitHub's name for a language, and the skill it shows.
LANGUAGES = {
    name: name
    for name in (
        "Python",
        "JavaScript",
        "TypeScript",
        "Java",
        "C#",
        "C++",
        "PHP",
        "Go",
        "Kotlin",
        "Dart",
    )
} | {"Dockerfile": "Docker"}


def read_figures(text: str) -> Iterator[dict]:
    for row in csv.DictReader(io.StringIO(text)):
        if row["iso2_code"] == "PK" and row["language"] in LANGUAGES:
            yield {
                "skill": LANGUAGES[row["language"]],
                "year": int(row["year"]),
                "quarter": int(row["quarter"]),
                "developers": int(row["num_pushers"]),
            }


def collect_trends() -> None:
    with Session(get_engine()) as db:
        if not job_sources.claim(db, SOURCE, timedelta(days=2)):
            return
    try:
        with job_sources.open_client() as client:
            answer = client.get(URL)
        answer.raise_for_status()
        rows = list(read_figures(answer.text))
        if not rows:
            raise ValueError("no figures")
        with Session(get_engine()) as db:
            statement = insert(Trend).values(rows)
            db.execute(
                statement.on_conflict_do_update(
                    index_elements=[Trend.skill, Trend.year, Trend.quarter],
                    set_={"developers": statement.excluded.developers},
                )
            )
            db.commit()
    except (httpx.HTTPError, KeyError, ValueError) as error:
        log.warning("GitHub's figures could not be read: %s", type(error).__name__)
        job_sources.finish(SOURCE, 0, "The figures could not be read.")
        return
    job_sources.finish(SOURCE, len(rows), None)
