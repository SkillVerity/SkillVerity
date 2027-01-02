"""Roadmaps that AI wrote, links it found, its explanations, and its advice for one student"""

from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        create table app.ai_roadmaps (
            id bigint generated always as identity primary key,
            -- What the student typed, in small letters.
            asked varchar not null,
            asked_by uuid references app.profiles (id) on delete set null,
            for_myself boolean not null,
            level varchar check (level in ('basic', 'medium', 'advanced')),
            status varchar not null default 'writing'
                check (status in ('writing', 'linking', 'ready', 'failed')),
            problem varchar,
            -- The name of the skill, and the roadmap in the form of the files in roadmap_files.
            skill varchar unique,
            content text not null default '',
            accepted boolean not null default false,
            created_at timestamptz not null default now(),
            check (status not in ('linking', 'ready') or skill is not null)
        );
        create index on app.ai_roadmaps (asked_by);

        -- What we know about a link. YouTube wants its figures refreshed within 30 days.
        create table app.link_facts (
            url varchar primary key,
            gone boolean not null default false,
            views bigint,
            likes bigint,
            checked_at timestamptz not null default now()
        );

        -- Links that were found later: a new video, or a page that replaces a broken one.
        create table app.found_links (
            id bigint generated always as identity primary key,
            step varchar not null,
            kind varchar not null check (kind in ('doc', 'read', 'do', 'watch')),
            title varchar not null,
            source varchar not null,
            url varchar not null,
            instead_of varchar,
            found_at timestamptz not null default now(),
            unique (step, url)
        );

        -- An explanation of the subtopics. AI writes it once, for everyone.
        create table app.topic_notes (
            step varchar primary key,
            body jsonb not null,
            made_at timestamptz not null default now()
        );

        -- The roadmap comes first, and the time is only an estimate for a number of hours a day.
        alter table app.roadmaps
            add column advice jsonb,
            add column hours_a_day integer not null default 2 check (hours_a_day between 1 and 8),
            alter column hours_a_week set default 6;

        alter table app.ai_roadmaps enable row level security;
        alter table app.link_facts enable row level security;
        alter table app.found_links enable row level security;
        alter table app.topic_notes enable row level security;
    """)


def downgrade() -> None:
    op.execute("""
        alter table app.roadmaps
            drop column advice, drop column hours_a_day, alter column hours_a_week drop default;
        drop table app.topic_notes, app.found_links, app.link_facts, app.ai_roadmaps;
    """)
