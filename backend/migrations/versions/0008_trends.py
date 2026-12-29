"""How many developers in Pakistan use each technology, per quarter"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        create table app.trends (
            skill varchar not null,
            year int not null,
            quarter int not null check (quarter between 1 and 4),
            developers int not null check (developers > 0),
            primary key (skill, year, quarter)
        )
    """)
    op.execute("alter table app.trends enable row level security")


def downgrade() -> None:
    op.execute("drop table app.trends")
