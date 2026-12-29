"""What each evaluation read, so a student sees their activity and when scores are out of date"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        alter table app.evaluations
            add column github_username varchar,
            add column activity jsonb not null default '[]'::jsonb
    """)


def downgrade() -> None:
    op.execute("alter table app.evaluations drop column github_username, drop column activity")
