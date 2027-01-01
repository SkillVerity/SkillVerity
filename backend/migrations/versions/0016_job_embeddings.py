"""An embedding for each job, to find jobs that are about the same kind of work"""

from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Supabase keeps its extensions in this schema.
    op.execute("create schema if not exists extensions")
    op.execute("create extension if not exists vector with schema extensions")
    # No index: with a few thousand jobs, comparing them all takes a few milliseconds.
    op.execute("alter table app.jobs add column embedding extensions.vector(256)")


def downgrade() -> None:
    op.execute("alter table app.jobs drop column embedding")
