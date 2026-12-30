from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from app import open_lists
from app.config import get_settings
from app.db import get_engine
from tests.test_jobs import add, make_job


def test_lists_are_kept_until_something_changes(engine, monkeypatch):
    monkeypatch.setattr(get_settings(), "keep_lists_seconds", 60)
    soon = datetime.now(UTC) + timedelta(milliseconds=600)
    add(engine, make_job(title="First"), make_job(title="Ends soon", expires_at=soon))
    with Session(engine) as db:
        assert len(open_lists.open_jobs(db)) == 2
        with engine.begin() as other:
            other.execute(text("update app.jobs set title = 'Changed' where title = 'First'"))
        while datetime.now(UTC) < soon:
            pass
        # Still from memory, but a job that ended is never shown.
        assert [job.title for job in open_lists.open_jobs(db)] == ["First"]
        add(engine, make_job(title="New"))
        assert {job.title for job in open_lists.open_jobs(db)} == {"Changed", "New"}
    open_lists.forget()


def test_a_connection_that_was_closed_while_idle_is_replaced(client, engine, person, monkeypatch):
    user = person("student")
    assert client.get("/me", headers=user.headers).status_code == 200
    monkeypatch.setattr("app.db.IDLE_SECONDS", -1)
    with get_engine().connect() as db:
        mine = db.scalar(text("select pg_backend_pid()"))
        db.execute(
            text(
                "select pg_terminate_backend(pid) from pg_stat_activity"
                " where pid <> :mine and datname = current_database()"
            ),
            {"mine": mine},
        )
    for _ in range(3):
        assert client.get("/me", headers=user.headers).status_code == 200
    engine.dispose()  # The connection of the tests themselves was closed too.
