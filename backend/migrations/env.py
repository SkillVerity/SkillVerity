from alembic import context
from sqlalchemy import text

from app.db import get_engine
from app.models import SCHEMA, Base


def include_name(name, type_, parent_names):
    return name == SCHEMA if type_ == "schema" else True


with get_engine().connect() as connection:
    connection.execute(text(f"create schema if not exists {SCHEMA}"))
    connection.commit()
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        include_schemas=True,
        include_name=include_name,
        version_table_schema=SCHEMA,
    )
    with context.begin_transaction():
        context.run_migrations()
