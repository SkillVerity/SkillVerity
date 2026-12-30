"""Skill quizzes: the questions, each attempt, and the points in the scores"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table app.evidence drop constraint evidence_source_check")
    op.execute("""
        alter table app.evidence add constraint evidence_source_check
            check (source in ('github', 'quiz', 'leetcode', 'cv'))
    """)
    op.execute("alter table app.skill_scores add column quiz integer not null default 0")
    op.execute("""
        create table app.quiz_questions (
            id int generated always as identity primary key,
            skill varchar not null,
            kind varchar not null check (kind in ('choice', 'theory', 'code')),
            body jsonb not null
        )
    """)
    op.execute("""
        create table app.quizzes (
            id uuid primary key default gen_random_uuid(),
            profile_id uuid not null references app.profiles (id) on delete cascade,
            skill varchar not null,
            status varchar not null default 'open'
                check (status in ('open', 'marking', 'done')),
            questions jsonb not null,
            answers jsonb not null default '{}',
            result jsonb,
            percent int check (percent between 0 and 100),
            started_at timestamptz not null default now(),
            ends_at timestamptz not null,
            finished_at timestamptz
        )
    """)
    op.execute("create index quizzes_profile on app.quizzes (profile_id, started_at desc)")
    # Two clicks on "Start" at the same moment still make one quiz.
    op.execute("""
        create unique index quizzes_one_open on app.quizzes (profile_id) where status = 'open'
    """)
    for table in ("quiz_questions", "quizzes"):
        op.execute(f"alter table app.{table} enable row level security")


def downgrade() -> None:
    op.execute("drop table app.quizzes, app.quiz_questions")
    op.execute("alter table app.skill_scores drop column quiz")
    op.execute("delete from app.evidence where source = 'quiz'")
    op.execute("alter table app.evidence drop constraint evidence_source_check")
    op.execute("""
        alter table app.evidence add constraint evidence_source_check
            check (source in ('github', 'leetcode', 'cv'))
    """)
