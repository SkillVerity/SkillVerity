"""The level at which a student chose to start a roadmap"""

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        alter table app.roadmaps
            add column level varchar check (level in ('basic', 'medium', 'advanced'))
    """)


def downgrade() -> None:
    op.execute("alter table app.roadmaps drop column level")
