"""Answers to practice interview questions"""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        create table app.practice_answers (
            id uuid primary key default gen_random_uuid(),
            profile_id uuid not null references app.profiles (id) on delete cascade,
            skill varchar not null,
            question varchar not null,
            answer varchar not null,
            by_voice boolean not null default false,
            by_ai boolean not null,
            covered varchar[] not null,
            missed varchar[] not null,
            follow_up varchar not null default '',
            created_at timestamptz not null default now()
        )
    """)
    op.execute("""
        create index practice_answers_by_profile
        on app.practice_answers (profile_id, created_at desc)
    """)
    op.execute("alter table app.practice_answers enable row level security")


def downgrade() -> None:
    op.execute("drop table app.practice_answers")
