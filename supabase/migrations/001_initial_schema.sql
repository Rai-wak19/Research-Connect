-- ResearchConnect AI — Supabase PostgreSQL + pgvector + RLS Schema
-- Run this in the Supabase SQL Editor or via `psql` before starting the backend.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Profiles
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email VARCHAR(255),
    full_name VARCHAR(255) NOT NULL DEFAULT '',
    avatar_url TEXT,
    institution VARCHAR(255),
    department VARCHAR(255),
    academic_role VARCHAR(64) NOT NULL DEFAULT 'Student',
    areas_of_specialization JSONB NOT NULL DEFAULT '[]'::jsonb,
    bio TEXT,
    academic_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    collaboration_interests JSONB NOT NULL DEFAULT '[]'::jsonb,
    discoverable BOOLEAN NOT NULL DEFAULT TRUE,
    onboarding_completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.research_interests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    topic VARCHAR(200) NOT NULL,
    normalized_topic VARCHAR(200) NOT NULL,
    weight DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_profile_normalized_topic UNIQUE (profile_id, normalized_topic)
);
CREATE INDEX IF NOT EXISTS ix_research_interests_profile_id ON public.research_interests(profile_id);
CREATE INDEX IF NOT EXISTS ix_research_interests_norm ON public.research_interests(normalized_topic);

-- 2. Papers & Embeddings
CREATE TABLE IF NOT EXISTS public.papers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_id VARCHAR(255) NOT NULL,
    source VARCHAR(50) NOT NULL,
    doi VARCHAR(255),
    title TEXT NOT NULL,
    abstract TEXT,
    publication_year INTEGER,
    publication_date VARCHAR(32),
    venue VARCHAR(500),
    publication_type VARCHAR(100),
    fields_of_study JSONB NOT NULL DEFAULT '[]'::jsonb,
    citation_count INTEGER NOT NULL DEFAULT 0,
    is_open_access BOOLEAN NOT NULL DEFAULT FALSE,
    open_access_url TEXT,
    source_url TEXT,
    referenced_dois JSONB NOT NULL DEFAULT '[]'::jsonb,
    raw_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_paper_source_external_id UNIQUE (source, external_id)
);
CREATE INDEX IF NOT EXISTS ix_papers_doi ON public.papers(doi);
CREATE INDEX IF NOT EXISTS ix_papers_pub_year ON public.papers(publication_year);

CREATE TABLE IF NOT EXISTS public.paper_authors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paper_id UUID NOT NULL REFERENCES public.papers(id) ON DELETE CASCADE,
    author_name VARCHAR(300) NOT NULL,
    external_author_id VARCHAR(255),
    orcid VARCHAR(100),
    institution VARCHAR(300),
    position INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_paper_authors_paper_id ON public.paper_authors(paper_id);

CREATE TABLE IF NOT EXISTS public.paper_embeddings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paper_id UUID NOT NULL UNIQUE REFERENCES public.papers(id) ON DELETE CASCADE,
    model_name VARCHAR(200) NOT NULL,
    embedding vector(384),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_paper_embeddings_hnsw ON public.paper_embeddings USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS public.saved_papers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    paper_id UUID NOT NULL REFERENCES public.papers(id) ON DELETE CASCADE,
    saved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_saved_user_paper UNIQUE (user_id, paper_id)
);
CREATE INDEX IF NOT EXISTS ix_saved_papers_user_id ON public.saved_papers(user_id);

CREATE TABLE IF NOT EXISTS public.paper_views (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    paper_id UUID NOT NULL REFERENCES public.papers(id) ON DELETE CASCADE,
    viewed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_paper_view_user_paper UNIQUE (user_id, paper_id)
);
CREATE INDEX IF NOT EXISTS ix_paper_views_user_id ON public.paper_views(user_id);

CREATE TABLE IF NOT EXISTS public.dismissed_recommendations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    paper_id UUID NOT NULL REFERENCES public.papers(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dismissed_rec_user_paper UNIQUE (user_id, paper_id)
);

CREATE TABLE IF NOT EXISTS public.paper_collections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    color VARCHAR(32) NOT NULL DEFAULT 'indigo',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_paper_collections_user_id ON public.paper_collections(user_id);

CREATE TABLE IF NOT EXISTS public.collection_papers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    collection_id UUID NOT NULL REFERENCES public.paper_collections(id) ON DELETE CASCADE,
    paper_id UUID NOT NULL REFERENCES public.papers(id) ON DELETE CASCADE,
    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_collection_paper UNIQUE (collection_id, paper_id)
);

-- 3. Documents, Chunks, RAG & AI Analysis
CREATE TABLE IF NOT EXISTS public.uploaded_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    paper_id UUID REFERENCES public.papers(id) ON DELETE SET NULL,
    title VARCHAR(500) NOT NULL,
    filename VARCHAR(500) NOT NULL,
    storage_path TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    mime_type VARCHAR(100) NOT NULL DEFAULT 'application/pdf',
    page_count INTEGER NOT NULL DEFAULT 0,
    extraction_status VARCHAR(40) NOT NULL DEFAULT 'pending',
    extraction_message TEXT,
    extracted_text TEXT,
    is_private BOOLEAN NOT NULL DEFAULT TRUE,
    embeddings_generated BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_uploaded_documents_user_id ON public.uploaded_documents(user_id);

CREATE TABLE IF NOT EXISTS public.document_chunks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    document_id UUID NOT NULL REFERENCES public.uploaded_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    page_number INTEGER NOT NULL DEFAULT 1,
    section_title VARCHAR(300),
    content TEXT NOT NULL,
    token_estimate INTEGER NOT NULL DEFAULT 0,
    embedding vector(384),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_document_chunks_doc_id ON public.document_chunks(document_id);
CREATE INDEX IF NOT EXISTS ix_document_chunks_hnsw ON public.document_chunks USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS public.paper_analyses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    document_id UUID REFERENCES public.uploaded_documents(id) ON DELETE CASCADE,
    paper_id UUID REFERENCES public.papers(id) ON DELETE CASCADE,
    provider_used VARCHAR(100) NOT NULL,
    model_used VARCHAR(200) NOT NULL,
    short_summary TEXT,
    detailed_summary TEXT,
    research_problem TEXT,
    research_objectives JSONB NOT NULL DEFAULT '[]'::jsonb,
    methodology TEXT,
    dataset_info TEXT,
    main_findings JSONB NOT NULL DEFAULT '[]'::jsonb,
    contributions JSONB NOT NULL DEFAULT '[]'::jsonb,
    limitations JSONB NOT NULL DEFAULT '[]'::jsonb,
    future_directions JSONB NOT NULL DEFAULT '[]'::jsonb,
    keywords JSONB NOT NULL DEFAULT '[]'::jsonb,
    paper_stated_facts JSONB NOT NULL DEFAULT '[]'::jsonb,
    ai_interpretations JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.document_questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES public.uploaded_documents(id) ON DELETE CASCADE,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    citations JSONB NOT NULL DEFAULT '[]'::jsonb,
    provider_used VARCHAR(100) NOT NULL,
    model_used VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.research_questions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    topic VARCHAR(500) NOT NULL,
    seed_paper_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    analysis_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    provider_used VARCHAR(100) NOT NULL,
    model_used VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Collaboration & Projects
CREATE TABLE IF NOT EXISTS public.collaboration_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sender_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    receiver_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    message TEXT,
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_collab_req_sender ON public.collaboration_requests(sender_id);
CREATE INDEX IF NOT EXISTS ix_collab_req_receiver ON public.collaboration_requests(receiver_id);

CREATE TABLE IF NOT EXISTS public.researcher_connections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_a_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    user_b_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    request_id UUID REFERENCES public.collaboration_requests(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_researcher_connection_pair UNIQUE (user_a_id, user_b_id)
);

CREATE TABLE IF NOT EXISTS public.research_projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    owner_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    title VARCHAR(300) NOT NULL,
    description TEXT,
    research_topic VARCHAR(300) NOT NULL,
    objectives TEXT,
    visibility VARCHAR(32) NOT NULL DEFAULT 'private',
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    start_date DATE,
    expected_completion_date DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_research_projects_owner_id ON public.research_projects(owner_id);

CREATE TABLE IF NOT EXISTS public.project_members (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES public.research_projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    role VARCHAR(32) NOT NULL DEFAULT 'member',
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_project_member UNIQUE (project_id, user_id)
);

CREATE TABLE IF NOT EXISTS public.project_papers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES public.research_projects(id) ON DELETE CASCADE,
    paper_id UUID NOT NULL REFERENCES public.papers(id) ON DELETE CASCADE,
    added_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_project_paper UNIQUE (project_id, paper_id)
);

CREATE TABLE IF NOT EXISTS public.project_tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES public.research_projects(id) ON DELETE CASCADE,
    title VARCHAR(300) NOT NULL,
    description TEXT,
    status VARCHAR(32) NOT NULL DEFAULT 'todo',
    priority VARCHAR(32) NOT NULL DEFAULT 'medium',
    assigned_to UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    due_date DATE,
    is_milestone BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.project_comments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES public.research_projects(id) ON DELETE CASCADE,
    author_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.research_notes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    paper_id UUID REFERENCES public.papers(id) ON DELETE SET NULL,
    project_id UUID REFERENCES public.research_projects(id) ON DELETE SET NULL,
    title VARCHAR(300) NOT NULL,
    content TEXT NOT NULL,
    tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.proposal_drafts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    project_id UUID REFERENCES public.research_projects(id) ON DELETE SET NULL,
    research_topic VARCHAR(400) NOT NULL,
    research_problem TEXT NOT NULL,
    research_objectives TEXT NOT NULL,
    research_field VARCHAR(200) NOT NULL,
    preferred_methodology VARCHAR(300),
    proposed_title VARCHAR(500) NOT NULL,
    background TEXT NOT NULL,
    problem_statement TEXT NOT NULL,
    objectives_section TEXT NOT NULL,
    research_questions JSONB NOT NULL DEFAULT '[]'::jsonb,
    methodology_section TEXT NOT NULL,
    expected_contributions TEXT NOT NULL,
    preliminary_references JSONB NOT NULL DEFAULT '[]'::jsonb,
    provider_used VARCHAR(100) NOT NULL DEFAULT 'template',
    model_used VARCHAR(200) NOT NULL DEFAULT 'none',
    is_ai_generated BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    actor_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    event_type VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    link VARCHAR(500),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_notifications_user_unread ON public.notifications(user_id, is_read);

CREATE TABLE IF NOT EXISTS public.activity_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    project_id UUID REFERENCES public.research_projects(id) ON DELETE CASCADE,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    entity_id VARCHAR(100),
    summary TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_activity_logs_user_id ON public.activity_logs(user_id);

-- 5. Enable Row Level Security (RLS)
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.research_interests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.papers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.paper_authors ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.paper_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.saved_papers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.paper_views ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dismissed_recommendations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.paper_collections ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.collection_papers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.uploaded_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.paper_analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.research_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.collaboration_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.researcher_connections ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.research_projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_papers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.research_notes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.proposal_drafts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.activity_logs ENABLE ROW LEVEL SECURITY;

-- Profiles: own profile full access; discoverable profiles readable by authenticated users (column filtering handled in API)
DROP POLICY IF EXISTS "profiles_select_own_or_discoverable" ON public.profiles;
CREATE POLICY "profiles_select_own_or_discoverable" ON public.profiles
    FOR SELECT USING (auth.uid() = id OR (discoverable = TRUE AND auth.role() = 'authenticated'));
DROP POLICY IF EXISTS "profiles_insert_own" ON public.profiles;
CREATE POLICY "profiles_insert_own" ON public.profiles
    FOR INSERT WITH CHECK (auth.uid() = id);
DROP POLICY IF EXISTS "profiles_update_own" ON public.profiles;
CREATE POLICY "profiles_update_own" ON public.profiles
    FOR UPDATE USING (auth.uid() = id);

DROP POLICY IF EXISTS "interests_manage_own" ON public.research_interests;
CREATE POLICY "interests_manage_own" ON public.research_interests
    FOR ALL USING (auth.uid() = profile_id) WITH CHECK (auth.uid() = profile_id);
DROP POLICY IF EXISTS "interests_read_discoverable" ON public.research_interests;
CREATE POLICY "interests_read_discoverable" ON public.research_interests
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM public.profiles p WHERE p.id = profile_id AND p.discoverable = TRUE)
    );

-- Papers are public academic metadata readable by authenticated users
DROP POLICY IF EXISTS "papers_read_authenticated" ON public.papers;
CREATE POLICY "papers_read_authenticated" ON public.papers
    FOR SELECT USING (auth.role() = 'authenticated');
DROP POLICY IF EXISTS "paper_authors_read_authenticated" ON public.paper_authors;
CREATE POLICY "paper_authors_read_authenticated" ON public.paper_authors
    FOR SELECT USING (auth.role() = 'authenticated');
DROP POLICY IF EXISTS "paper_embeddings_read_authenticated" ON public.paper_embeddings;
CREATE POLICY "paper_embeddings_read_authenticated" ON public.paper_embeddings
    FOR SELECT USING (auth.role() = 'authenticated');

-- Personal library & documents
DROP POLICY IF EXISTS "saved_papers_own" ON public.saved_papers;
CREATE POLICY "saved_papers_own" ON public.saved_papers
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "paper_views_own" ON public.paper_views;
CREATE POLICY "paper_views_own" ON public.paper_views
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "dismissed_recs_own" ON public.dismissed_recommendations;
CREATE POLICY "dismissed_recs_own" ON public.dismissed_recommendations
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "collections_own" ON public.paper_collections;
CREATE POLICY "collections_own" ON public.paper_collections
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "collection_papers_own" ON public.collection_papers;
CREATE POLICY "collection_papers_own" ON public.collection_papers FOR ALL USING (
    EXISTS (SELECT 1 FROM public.paper_collections c WHERE c.id = collection_id AND c.user_id = auth.uid())
) WITH CHECK (
    EXISTS (SELECT 1 FROM public.paper_collections c WHERE c.id = collection_id AND c.user_id = auth.uid())
);

DROP POLICY IF EXISTS "uploaded_docs_own" ON public.uploaded_documents;
CREATE POLICY "uploaded_docs_own" ON public.uploaded_documents
    FOR ALL USING (auth.uid() = user_id OR is_private = FALSE) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "document_chunks_own" ON public.document_chunks;
CREATE POLICY "document_chunks_own" ON public.document_chunks
    FOR SELECT USING (
        EXISTS (SELECT 1 FROM public.uploaded_documents d WHERE d.id = document_id AND (d.user_id = auth.uid() OR d.is_private = FALSE))
    );
DROP POLICY IF EXISTS "paper_analyses_own" ON public.paper_analyses;
CREATE POLICY "paper_analyses_own" ON public.paper_analyses
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "document_questions_own" ON public.document_questions;
CREATE POLICY "document_questions_own" ON public.document_questions
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "research_questions_own" ON public.research_questions;
CREATE POLICY "research_questions_own" ON public.research_questions
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

-- Collaboration
DROP POLICY IF EXISTS "collab_requests_participants" ON public.collaboration_requests;
CREATE POLICY "collab_requests_participants" ON public.collaboration_requests
    FOR ALL USING (auth.uid() = sender_id OR auth.uid() = receiver_id)
    WITH CHECK (auth.uid() = sender_id OR auth.uid() = receiver_id);
DROP POLICY IF EXISTS "connections_participants" ON public.researcher_connections;
CREATE POLICY "connections_participants" ON public.researcher_connections
    FOR SELECT USING (auth.uid() = user_a_id OR auth.uid() = user_b_id);

-- Helper function (SECURITY DEFINER) to check project membership without RLS self-recursion
CREATE OR REPLACE FUNCTION public.is_project_member(p_project_id UUID, p_user_id UUID)
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.project_members pm
        WHERE pm.project_id = p_project_id
          AND pm.user_id = p_user_id
    );
$$ LANGUAGE sql SECURITY DEFINER STABLE SET search_path = public, pg_temp;

-- Projects & members
DROP POLICY IF EXISTS "projects_access" ON public.research_projects;
CREATE POLICY "projects_access" ON public.research_projects
    FOR SELECT USING (
        visibility = 'public'
        OR owner_id = auth.uid()
        OR public.is_project_member(id, auth.uid())
    );
DROP POLICY IF EXISTS "projects_write_owner" ON public.research_projects;
CREATE POLICY "projects_write_owner" ON public.research_projects
    FOR ALL USING (owner_id = auth.uid()) WITH CHECK (owner_id = auth.uid());

DROP POLICY IF EXISTS "project_members_access" ON public.project_members;
CREATE POLICY "project_members_access" ON public.project_members
    FOR SELECT USING (
        user_id = auth.uid()
        OR public.is_project_member(project_id, auth.uid())
    );

DROP POLICY IF EXISTS "project_papers_access" ON public.project_papers;
CREATE POLICY "project_papers_access" ON public.project_papers
    FOR ALL USING (public.is_project_member(project_id, auth.uid()))
    WITH CHECK (public.is_project_member(project_id, auth.uid()));
DROP POLICY IF EXISTS "project_tasks_access" ON public.project_tasks;
CREATE POLICY "project_tasks_access" ON public.project_tasks
    FOR ALL USING (public.is_project_member(project_id, auth.uid()))
    WITH CHECK (public.is_project_member(project_id, auth.uid()));
DROP POLICY IF EXISTS "project_comments_access" ON public.project_comments;
CREATE POLICY "project_comments_access" ON public.project_comments
    FOR ALL USING (public.is_project_member(project_id, auth.uid()))
    WITH CHECK (public.is_project_member(project_id, auth.uid()));

DROP POLICY IF EXISTS "research_notes_own" ON public.research_notes;
CREATE POLICY "research_notes_own" ON public.research_notes
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "proposal_drafts_own" ON public.proposal_drafts;
CREATE POLICY "proposal_drafts_own" ON public.proposal_drafts
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "notifications_own" ON public.notifications;
CREATE POLICY "notifications_own" ON public.notifications
    FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
DROP POLICY IF EXISTS "activity_logs_own" ON public.activity_logs;
CREATE POLICY "activity_logs_own" ON public.activity_logs
    FOR SELECT USING (auth.uid() = user_id);

-- 6. Storage Buckets (Private PDFs & Profile Images)
INSERT INTO storage.buckets (id, name, public)
VALUES ('research-documents', 'research-documents', FALSE)
ON CONFLICT (id) DO NOTHING;

INSERT INTO storage.buckets (id, name, public)
VALUES ('profile-images', 'profile-images', TRUE)
ON CONFLICT (id) DO NOTHING;

DROP POLICY IF EXISTS "Users manage own research documents" ON storage.objects;
CREATE POLICY "Users manage own research documents" ON storage.objects
    FOR ALL TO authenticated
    USING (bucket_id = 'research-documents' AND (storage.foldername(name))[1] = auth.uid()::text)
    WITH CHECK (bucket_id = 'research-documents' AND (storage.foldername(name))[1] = auth.uid()::text);

DROP POLICY IF EXISTS "Public read profile images" ON storage.objects;
CREATE POLICY "Public read profile images" ON storage.objects
    FOR SELECT USING (bucket_id = 'profile-images');

DROP POLICY IF EXISTS "Users manage own profile images" ON storage.objects;
CREATE POLICY "Users manage own profile images" ON storage.objects
    FOR ALL TO authenticated
    USING (bucket_id = 'profile-images' AND (storage.foldername(name))[1] = auth.uid()::text)
    WITH CHECK (bucket_id = 'profile-images' AND (storage.foldername(name))[1] = auth.uid()::text);

-- 7. Trigger to auto-create profile row on Supabase Auth signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, email, full_name)
    VALUES (
        NEW.id,
        NEW.email,
        COALESCE(NEW.raw_user_meta_data->>'full_name', split_part(NEW.email, '@', 1))
    )
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

