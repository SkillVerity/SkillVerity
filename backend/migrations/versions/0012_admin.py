"""What the admin screens need: paused accounts and sources, rule versions, other skill names"""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table app.profiles add column paused_at timestamptz")
    op.execute("alter table app.source_runs add column paused boolean not null default false")
    op.execute("""
        create table app.rule_versions (
            id int generated always as identity primary key,
            rules jsonb not null,
            note varchar not null,
            created_by_name varchar not null,
            created_at timestamptz not null default now()
        )
    """)
    op.execute("""
        create table app.skill_aliases (
            alias varchar primary key,
            skill varchar not null,
            created_at timestamptz not null default now()
        )
    """)
    for table in ("rule_versions", "skill_aliases"):
        op.execute(f"alter table app.{table} enable row level security")


def downgrade() -> None:
    op.execute("drop table app.skill_aliases, app.rule_versions")
    op.execute("alter table app.source_runs drop column paused")
    op.execute("alter table app.profiles drop column paused_at")
