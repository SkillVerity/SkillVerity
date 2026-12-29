"""Roadmaps, and the learning steps a student finished"""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        create table app.roadmaps (
            profile_id uuid not null references app.profiles (id) on delete cascade,
            skill varchar not null,
            for_myself boolean not null default false,
            hours_a_week int not null check (hours_a_week in (3, 6, 10)),
            created_at timestamptz not null default now(),
            primary key (profile_id, skill)
        )
    """)
    # Steps are shared: one finished for a roadmap is finished in every other one.
    op.execute("""
        create table app.finished_steps (
            profile_id uuid not null references app.profiles (id) on delete cascade,
            step varchar not null,
            finished_at timestamptz not null default now(),
            primary key (profile_id, step)
        )
    """)
    for table in ("roadmaps", "finished_steps"):
        op.execute(f"alter table app.{table} enable row level security")


def downgrade() -> None:
    op.execute("drop table app.finished_steps, app.roadmaps")
