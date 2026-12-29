"""Evaluations, their evidence and the skill scores"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        create table app.evaluations (
            id uuid primary key default gen_random_uuid(),
            profile_id uuid not null references app.profiles (id) on delete cascade,
            status varchar not null
                check (status in ('collecting', 'review', 'scored', 'failed')),
            problem varchar,
            notes varchar[] not null default '{}',
            removed_skills varchar[] not null default '{}',
            rules jsonb,
            created_at timestamptz not null default now(),
            scored_at timestamptz,
            check ((status = 'scored') = (scored_at is not null))
        )
    """)
    # One open evaluation at a time, even if someone presses the button twice.
    op.execute("""
        create unique index evaluations_one_open on app.evaluations (profile_id)
        where status in ('collecting', 'review')
    """)
    op.execute("""
        create index evaluations_latest on app.evaluations (profile_id, created_at desc)
    """)
    op.execute("""
        create table app.evidence (
            id bigint generated always as identity primary key,
            evaluation_id uuid not null references app.evaluations (id) on delete cascade,
            skill varchar not null,
            source varchar not null check (source in ('github', 'leetcode', 'cv')),
            title varchar not null,
            detail varchar not null,
            depth double precision not null check (depth between 0 and 1),
            worked_at timestamptz
        )
    """)
    op.execute("create index evidence_by_evaluation on app.evidence (evaluation_id)")
    op.execute("""
        create table app.skill_scores (
            evaluation_id uuid not null references app.evaluations (id) on delete cascade,
            skill varchar not null,
            github integer not null,
            leetcode integer not null,
            cv integer not null,
            total integer not null check (total between 0 and 100),
            primary key (evaluation_id, skill)
        )
    """)
    for table in ("evaluations", "evidence", "skill_scores"):
        op.execute(f"alter table app.{table} enable row level security")


def downgrade() -> None:
    for table in ("skill_scores", "evidence", "evaluations"):
        op.execute(f"drop table app.{table}")
