"""Applications, decisions, interviews, invitations and hiring teams"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        alter table app.companies
            add column about varchar not null default '',
            add column hide_names boolean not null default false,
            add column ask_reason boolean not null default true,
            add column approved_at timestamptz
    """)
    op.execute("""
        update app.companies set approved_at = updated_at where status = 'approved'
    """)
    op.execute("alter table app.jobs add column hide_names boolean not null default false")
    # Students apply to these jobs inside SkillVerity, so there is no outside link.
    op.execute("alter table app.jobs alter column apply_url drop not null")
    op.execute("""
        create table app.team_members (
            id uuid primary key default gen_random_uuid(),
            company_id uuid not null references app.companies (id) on delete cascade,
            email varchar not null,
            -- Empty until the person has accepted.
            profile_id uuid unique references app.profiles (id) on delete cascade,
            created_at timestamptz not null default now(),
            unique (company_id, email)
        )
    """)
    op.execute("""
        create table app.applications (
            id uuid primary key default gen_random_uuid(),
            job_id uuid not null references app.jobs (id) on delete cascade,
            profile_id uuid not null references app.profiles (id) on delete cascade,
            -- 1 for the first person who applied. Shown as "Candidate A" while names are hidden.
            number integer not null,
            stage varchar not null default 'new' check (
                stage in ('new', 'shortlisted', 'invited', 'hired', 'not_selected', 'withdrawn')
            ),
            applied_at timestamptz not null default now(),
            unique (job_id, profile_id),
            unique (job_id, number)
        )
    """)
    op.execute("create index applications_by_profile on app.applications (profile_id)")
    op.execute("""
        create table app.decisions (
            id bigint generated always as identity primary key,
            company_id uuid not null references app.companies (id) on delete cascade,
            job_id uuid references app.jobs (id) on delete set null,
            application_id uuid references app.applications (id) on delete set null,
            job_title varchar not null,
            decision varchar not null check (
                decision in ('shortlisted', 'invited', 'hired', 'not_selected')
            ),
            decided_by uuid references app.profiles (id) on delete set null,
            decided_by_name varchar not null,
            names_hidden boolean not null,
            reason varchar not null default '',
            created_at timestamptz not null default now()
        )
    """)
    op.execute("create index decisions_by_company on app.decisions (company_id, id desc)")
    op.execute("create index decisions_by_application on app.decisions (application_id)")
    # The record can grow, but what was decided can never be rewritten.
    op.execute("""
        create function app.keep_decision() returns trigger language plpgsql as $$
        begin
            if (old.company_id, old.job_title, old.decision, old.decided_by_name,
                old.names_hidden, old.reason, old.created_at)
                is distinct from
               (new.company_id, new.job_title, new.decision, new.decided_by_name,
                new.names_hidden, new.reason, new.created_at)
            then
                raise exception 'A decision cannot be changed';
            end if;
            return new;
        end $$
    """)
    op.execute("""
        create trigger keep_decision before update on app.decisions
        for each row execute function app.keep_decision()
    """)
    op.execute("""
        create table app.interviews (
            id uuid primary key default gen_random_uuid(),
            company_id uuid not null references app.companies (id) on delete cascade,
            application_id uuid not null references app.applications (id) on delete cascade,
            starts_at timestamptz not null,
            place varchar not null check (place in ('online', 'office')),
            details varchar not null default '',
            status varchar not null default 'waiting' check (
                status in ('waiting', 'accepted', 'declined', 'another_time', 'cancelled')
            ),
            created_at timestamptz not null default now()
        )
    """)
    # A company has one interview at a time, and a person one open invitation per job.
    op.execute("""
        create unique index interviews_one_at_a_time on app.interviews (company_id, starts_at)
        where status in ('waiting', 'accepted')
    """)
    op.execute("""
        create unique index interviews_one_open on app.interviews (application_id)
        where status in ('waiting', 'accepted')
    """)
    op.execute("""
        create table app.job_invites (
            job_id uuid not null references app.jobs (id) on delete cascade,
            profile_id uuid not null references app.profiles (id) on delete cascade,
            dismissed boolean not null default false,
            created_at timestamptz not null default now(),
            primary key (job_id, profile_id)
        )
    """)
    for table in ("team_members", "applications", "decisions", "interviews", "job_invites"):
        op.execute(f"alter table app.{table} enable row level security")


def downgrade() -> None:
    for table in ("job_invites", "interviews", "decisions", "applications", "team_members"):
        op.execute(f"drop table app.{table}")
    op.execute("drop function app.keep_decision()")
    op.execute("alter table app.jobs drop column hide_names")
    op.execute("""
        alter table app.companies drop column about, drop column hide_names,
            drop column ask_reason, drop column approved_at
    """)
