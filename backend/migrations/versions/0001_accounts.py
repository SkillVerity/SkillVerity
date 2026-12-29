"""Accounts, CVs, companies and the audit log"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = ("profiles", "cvs", "companies", "audit_log")


def upgrade() -> None:
    op.execute("""
        create table app.profiles (
            id uuid primary key references auth.users (id) on delete cascade,
            role varchar not null check (role in ('student', 'employer', 'admin')),
            full_name varchar not null,
            goal varchar,
            leetcode_username varchar,
            visible_to_companies boolean not null default false,
            created_at timestamptz not null default now(),
            updated_at timestamptz not null default now()
        )
    """)
    op.execute("""
        create table app.cvs (
            profile_id uuid primary key references app.profiles (id) on delete cascade,
            storage_path varchar not null,
            filename varchar not null,
            size_bytes integer not null,
            uploaded_at timestamptz not null default now()
        )
    """)
    op.execute("""
        create table app.companies (
            id uuid primary key default gen_random_uuid(),
            owner_id uuid not null unique references app.profiles (id) on delete cascade,
            work_email varchar not null,
            name varchar not null,
            website varchar not null,
            secp_number varchar not null,
            city varchar not null,
            status varchar not null
                check (status in ('pending', 'needs_correction', 'approved', 'rejected')),
            review_note varchar,
            created_at timestamptz not null default now(),
            updated_at timestamptz not null default now()
        )
    """)
    op.execute("""
        create table app.audit_log (
            id bigint generated always as identity primary key,
            actor_id uuid references app.profiles (id) on delete set null,
            action varchar not null,
            entity_id uuid,
            details jsonb not null default '{}'::jsonb,
            created_at timestamptz not null default now()
        )
    """)

    # Second lock behind the private schema: no policies means no access for website keys.
    op.execute("revoke all on schema app from anon, authenticated")
    for table in (*TABLES, "alembic_version"):
        op.execute(f"alter table app.{table} enable row level security")

    # Private CV files: each person can only touch the folder named after their own id.
    op.execute("""
        insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
        values ('cvs', 'cvs', false, 5242880, array[
            'application/pdf',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        ])
    """)
    own_folder = "bucket_id = 'cvs' and (storage.foldername(name))[1] = (select auth.uid())::text"
    op.execute(f"""
        create policy "People add their own CV" on storage.objects
        for insert to authenticated with check ({own_folder})
    """)
    for action, verb in (("read", "select"), ("remove", "delete")):
        op.execute(f"""
            create policy "People {action} their own CV" on storage.objects
            for {verb} to authenticated using ({own_folder})
        """)


def downgrade() -> None:
    raise NotImplementedError("Restore a backup instead: undoing this would delete every account.")
