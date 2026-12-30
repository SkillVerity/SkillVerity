"""Internships and events as kinds of opportunity"""

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

OLD = "'hackathon', 'competition', 'workshop', 'scholarship', 'programme'"


def _allow(kinds: str) -> None:
    op.execute("alter table app.opportunities drop constraint opportunities_kind_check")
    op.execute(f"""
        alter table app.opportunities
            add constraint opportunities_kind_check check (kind in ({kinds}))
    """)


def upgrade() -> None:
    _allow(f"{OLD}, 'internship', 'event'")


def downgrade() -> None:
    op.execute("delete from app.opportunities where kind in ('internship', 'event')")
    _allow(OLD)
