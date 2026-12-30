"""The connection to the database.

The database can be far away: one trip to Mumbai and back takes about 0.13 seconds from Pakistan.
So this file saves every trip it can.
"""

import time
from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.exc import DisconnectionError
from sqlalchemy.orm import Session

from app.config import get_settings

# After this many seconds without use, a connection may have been closed by the other side.
IDLE_SECONDS = 30


@lru_cache
def get_engine() -> Engine:
    engine = create_engine(get_settings().database_url, pool_size=8, max_overflow=4)

    @event.listens_for(engine, "checkin")
    def remember_time(_connection, record) -> None:
        record.info["used_at"] = time.monotonic()

    @event.listens_for(engine, "checkout")
    def test_when_idle(connection, record, _proxy) -> None:
        """Tests a connection only after a pause, because the test itself costs a trip."""
        used_at = record.info.get("used_at")
        if used_at is None or time.monotonic() - used_at < IDLE_SECONDS:
            return
        try:
            engine.dialect.do_ping(connection)
        except engine.dialect.dbapi.Error as error:
            raise DisconnectionError from error  # The pool opens a new connection.

    return engine


def open_connections(number: int = 4) -> None:
    """Runs when the API starts. Opening a connection takes seconds, so the first visitor
    should not wait for it. A page asks several things at the same time, so one is not enough."""
    connections = [get_engine().connect() for _ in range(number)]
    for connection in connections:
        connection.close()


def get_session(request: Request) -> Iterator[Session]:
    engine = get_engine()
    if request.method == "GET":
        # Reading needs no transaction, which saves the trip that would end it.
        engine = engine.execution_options(isolation_level="AUTOCOMMIT")
    with Session(engine, expire_on_commit=False) as session:
        yield session


DbSession = Annotated[Session, Depends(get_session)]
