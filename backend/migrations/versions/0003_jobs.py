"""Jobs, opportunities, where they come from, and the student details that matching uses"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        alter table app.profiles
            add column city varchar,
            add column has_degree boolean,
            add column years_experience integer check (years_experience between 0 and 50)
    """)
    op.execute("""
        create table app.jobs (
            id uuid primary key default gen_random_uuid(),
            source varchar not null,
            external_id varchar not null,
            company_id uuid references app.companies (id) on delete cascade,
            fingerprint varchar not null,
            title varchar not null,
            company_name varchar not null,
            place varchar not null,
            remote boolean not null default false,
            employment_type varchar,
            description varchar not null,
            source_url varchar,
            apply_url varchar not null,
            required_skills varchar[] not null,
            preferred_skills varchar[] not null default '{}',
            min_years integer,
            needs_degree boolean not null default false,
            posted_at timestamptz not null default now(),
            expires_at timestamptz not null,
            closed_at timestamptz,
            seen_at timestamptz not null default now(),
            unique (source, external_id),
            check ((source = 'skillverity') = (company_id is not null))
        )
    """)
    op.execute("create index jobs_open on app.jobs (expires_at) where closed_at is null")
    op.execute("create index jobs_fingerprint on app.jobs (fingerprint)")
    op.execute("create index jobs_company on app.jobs (company_id) where company_id is not null")
    op.execute("""
        create table app.opportunities (
            id uuid primary key default gen_random_uuid(),
            source varchar not null,
            external_id varchar not null,
            kind varchar not null check (
                kind in ('hackathon', 'competition', 'workshop', 'scholarship', 'programme')
            ),
            title varchar not null,
            organiser varchar not null,
            summary varchar not null default '',
            place varchar not null,
            url varchar not null,
            starts_at timestamptz,
            closes_at timestamptz,
            seen_at timestamptz not null default now(),
            unique (source, external_id)
        )
    """)
    op.execute("""
        create table app.source_runs (
            source varchar primary key,
            started_at timestamptz,
            finished_at timestamptz,
            found integer not null default 0,
            problem varchar
        )
    """)
    for table in ("jobs", "opportunities", "source_runs"):
        op.execute(f"alter table app.{table} enable row level security")


def downgrade() -> None:
    for table in ("source_runs", "opportunities", "jobs"):
        op.execute(f"drop table app.{table}")
    op.execute("""
        alter table app.profiles
            drop column city, drop column has_degree, drop column years_experience
    """)
