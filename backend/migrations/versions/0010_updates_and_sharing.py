"""When a student last read the updates, and the page they share"""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table app.profiles add column updates_read_at timestamptz")
    op.execute("""
        create table app.shared_pages (
            profile_id uuid primary key references app.profiles (id) on delete cascade,
            token varchar not null unique,
            show_city boolean not null,
            show_unproven boolean not null,
            show_other_skills boolean not null,
            show_links boolean not null,
            days int check (days in (7, 30)),
            -- Empty: it works until the student stops it.
            expires_at timestamptz,
            created_at timestamptz not null default now()
        )
    """)
    op.execute("alter table app.shared_pages enable row level security")


def downgrade() -> None:
    op.execute("drop table app.shared_pages")
    op.execute("alter table app.profiles drop column updates_read_at")
