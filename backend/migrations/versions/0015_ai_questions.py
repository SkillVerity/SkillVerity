"""Quiz questions that AI wrote wait until an admin accepts them"""

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        alter table app.quiz_questions
            add column by_ai boolean not null default false,
            add column accepted boolean not null default true
    """)


def downgrade() -> None:
    op.execute("delete from app.quiz_questions where by_ai")
    op.execute("alter table app.quiz_questions drop column by_ai, drop column accepted")
