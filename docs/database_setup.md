# Database & Supabase Setup Guide

ResearchConnect AI uses **Supabase PostgreSQL** with the **`pgvector`** extension, **Row Level Security (RLS)**, and **Supabase Storage**.

## Option A: Recommended Supabase SQL Setup

1. Open your Supabase project -> **SQL Editor**.
2. Paste and execute [`supabase/migrations/001_initial_schema.sql`](../supabase/migrations/001_initial_schema.sql).
3. Verify under **Database -> Extensions** that `vector` (`pgvector`) is enabled.
4. Verify under **Storage -> Buckets** that:
   - `research-documents` exists and is **Private**.
   - `profile-images` exists and is **Public**.

## Option B: Alembic Migrations

If applying schema changes via Alembic against an empty PostgreSQL database with `pgvector` available:

```bash
cd backend
alembic upgrade head
```

Note: Supabase RLS policies, Storage buckets, and the `on_auth_user_created` trigger live in `supabase/migrations/001_initial_schema.sql` because they target Supabase's `auth` and `storage` schemas.

