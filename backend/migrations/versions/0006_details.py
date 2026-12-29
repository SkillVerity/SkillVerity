"""The details a student can fill in from the CV"""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        alter table app.profiles
            add column contact_email varchar,
            add column phone varchar,
            add column about varchar not null default '',
            add column education varchar not null default '',
            -- [{title, company, period, summary}], newest first
            add column experience jsonb not null default '[]'::jsonb
    """)


def downgrade() -> None:
    op.execute("""
        alter table app.profiles drop column contact_email, drop column phone,
            drop column about, drop column education, drop column experience
    """)
