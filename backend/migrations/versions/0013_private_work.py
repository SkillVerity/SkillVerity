"""What was counted in each repository, and private repositories that a student lets us read"""

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table app.profiles add column private_allowed_at timestamptz")
    op.execute("alter table app.evidence add column private boolean not null default false")
    op.execute("""
        create table app.read_repositories (
            profile_id uuid not null references app.profiles (id) on delete cascade,
            github_id bigint not null,
            username varchar not null,
            private boolean not null,
            pushed_at varchar not null,
            reader int not null,
            own_commits int not null,
            commit_days jsonb not null,
            facts jsonb,
            read_at timestamptz not null default now(),
            primary key (profile_id, github_id)
        )
    """)
    op.execute("alter table app.read_repositories enable row level security")


def downgrade() -> None:
    op.execute("drop table app.read_repositories")
    op.execute("alter table app.evidence drop column private")
    op.execute("alter table app.profiles drop column private_allowed_at")
