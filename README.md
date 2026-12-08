# ResearchConnect AI — Intelligent Research Discovery & Academic Collaboration Platform

ResearchConnect AI is a full-stack academic SaaS platform built for university students, postgraduate researchers, lecturers, and independent scholars. It unifies scholarly literature discovery, PDF extraction and grounded RAG analysis, evidence-linked research gap exploration, interactive knowledge graphs, collaborator matching, and structured project management in a single workspace.

---

## 1. Main Features

- **Multi-Registry Paper Discovery:** Search live academic metadata across **OpenAlex**, **Crossref**, and **Semantic Scholar** by title, topic, keywords, author, DOI, or abstract, with filters for year, open-access status, field, publication type, and sorting.
- **Hybrid Semantic & Keyword Search:** Uses `pgvector` semantic embeddings when an embedding provider is configured, with automatic fallback to `scikit-learn` TF-IDF and SQL keyword matching (clearly surfaced in the UI).
- **AI Research Paper Analyzer & Grounded RAG Q&A:** Upload permitted PDFs (`PyMuPDF` extraction + scanned-PDF `needs_ocr` detection), extract structured insights separating **paper-stated facts** from **AI interpretation**, and ask questions grounded in retrieved passages with page numbers and section references.
- **Evidence-Based Research Gap Discovery:** Synthesizes recurring themes, methodologies, and stated author limitations across retrieved literature to suggest qualified potential underexplored directions with supporting papers.
- **Paper Recommendation Engine:** Generates explainable paper recommendations using user interests, saved/viewed reading history, active project topics, and semantic/TF-IDF similarity.
- **Interactive Research Knowledge Graph:** Built with `NetworkX` and rendered in an interactive zoom/pan SVG explorer, showing papers, authors, topics, institutions, direct citation edges, and explicitly marked inferred topic-similarity edges.
- **Researcher Discovery & Collaboration:** Discoverable academic profiles (email addresses remain private), TF-IDF + interest-overlap match scoring, collaboration requests (send/accept/reject/withdraw), and in-app notifications.
- **Research Project Management:** Private, collaborator-only, or public projects with owner/admin/member roles, tasks and milestones, Recharts progress analytics, attached papers, and discussion threads.
- **Personal Library, Citations & Proposal Assistant:** Save papers, organize collections, take linked research notes, export **APA / IEEE / BibTeX** citations with missing-field warnings, and build editable research proposal drafts.

---

## 2. Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | Next.js 15 (App Router), TypeScript, Tailwind CSS, shadcn/ui-style primitives, Lucide React, React Hook Form, Zod, TanStack Query, Recharts |
| **Backend** | Python, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, PyJWT (JWKS + HS256), SlowAPI |
| **Database & Auth** | Supabase PostgreSQL, `pgvector` (`vector(384)` + HNSW indexes), Supabase Auth, Supabase Storage |
| **AI & Data** | PyMuPDF (`pymupdf`), NetworkX, Scikit-learn, NumPy, configurable LLM & Embedding providers (Hugging Face, OpenAI, Gemini, Groq, OpenRouter, Ollama dev) |
| **Deployment** | Vercel (Frontend), Render (Backend), Supabase (DB/Auth/Storage), GitHub (Source Control) |

---

## 3. Architecture & Project Structure

```text
Research/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # FastAPI v1 route handlers (/api/v1/*)
│   │   ├── core/                # Config, Supabase JWT verifier, dependencies, rate limiting
│   │   ├── database/
│   │   │   ├── models/          # SQLAlchemy 2.x models (24 tables)
│   │   │   └── migrations/      # Alembic migration environment & versions
│   │   ├── integrations/        # OpenAlex, Crossref, Semantic Scholar, LLM, Embeddings, Storage
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── services/            # Business logic (search, RAG, analysis, graph, projects, etc.)
│   │   ├── tests/               # Pytest automated test suite
│   │   └── main.py              # FastAPI application entrypoint
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/                 # Marketing, Auth, Onboarding, and Workspace App Router pages
│   │   ├── components/          # Layout, UI primitives, paper cards, knowledge graph canvas
│   │   ├── lib/                 # API client, Supabase browser client, utilities
│   │   ├── schemas/             # Zod form validation schemas
│   │   ├── styles/              # Global Tailwind & CSS design tokens
│   │   └── types/               # TypeScript API types
│   ├── package.json
│   ├── vercel.json
│   └── .env.example
├── supabase/
│   └── migrations/
│       └── 001_initial_schema.sql  # Full PostgreSQL + pgvector + RLS + Storage bucket SQL
├── docs/
│   └── database_setup.md
├── render.yaml
└── .gitignore
```

---

## 4. Prerequisites

- **Node.js** 20+ and **npm** 10+
- **Python** 3.11–3.13
- A **Supabase** project (free tier works for PostgreSQL + Auth + Storage)
- Optional hosted AI keys (e.g., Hugging Face token, Gemini API key, OpenAI API key, or Groq API key)

---

## 5. Local Installation & Setup

### Step 1: Clone the repository

```bash
git clone <your-github-repo-url>
cd Research
```

### Step 2: Supabase Project, Database, Auth & Storage Setup

1. Create a new project in [Supabase](https://supabase.com).
2. Open **SQL Editor** in the Supabase dashboard and run the contents of:
   `supabase/migrations/001_initial_schema.sql`
   This enables `uuid-ossp` and `vector` (`pgvector`), creates all normalized tables, creates `HNSW` vector indexes, configures **Row Level Security (RLS)** policies, sets up the `research-documents` (private) and `profile-images` (public) storage buckets, and installs the `auth.users` profile trigger.
3. In **Authentication -> URL Configuration**, add:
   - Site URL: `http://localhost:3000` (update to your Vercel URL in production)
   - Redirect URLs: `http://localhost:3000/onboarding`, `http://localhost:3000/reset-password`
4. Copy your **Project URL**, **Anon Key**, **Service Role Key**, and **Database Connection String** (Transaction/Session Pooler URL using `postgresql+psycopg://...`).

See [docs/database_setup.md](docs/database_setup.md) for Alembic instructions and troubleshooting.

### Step 3: Backend Setup (`backend/`)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # or `cp .env.example .env`
```

Edit `backend/.env` with your `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and optional AI/academic keys.

Run database migrations (if not already applied via Supabase SQL Editor):

```bash
alembic upgrade head
```

Start the FastAPI backend:

```bash
uvicorn app.main:app --reload --port 8000
```

Interactive API documentation is available at `http://localhost:8000/docs`.

### Step 4: Frontend Setup (`frontend/`)

```bash
cd frontend
npm install
copy .env.example .env.local   # or `cp .env.example .env.local`
```

Edit `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://your-project-ref.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key
```

Start the Next.js development server:

```bash
npm run dev
```

Open `http://localhost:3000`.

---

## 6. Academic API & AI Provider Configuration

### Academic Paper APIs

- **OpenAlex & Crossref:** Work out of the box without API keys. Setting `OPENALEX_MAILTO` and `CROSSREF_MAILTO` enables polite pool routing with higher reliability.
- **Semantic Scholar:** Works unauthenticated at lower rate limits; set `SEMANTIC_SCHOLAR_API_KEY` if you have an API key.

### Configurable AI Providers

All AI functionality is abstracted behind `LLMProvider` and `EmbeddingProvider`.

- **LLM (`LLM_PROVIDER`):** Supports `none`, `huggingface`, `gemini`, `openai`, `groq`, `openrouter`, `openai_compatible`, and `ollama` (local development only — **do not use local Ollama for public Render deployments**).
- **Embeddings (`EMBEDDING_PROVIDER`):** Supports `none`, `huggingface` (default `sentence-transformers/all-MiniLM-L6-v2`, 384 dims), `openai`, `gemini`, and `local`.

If `LLM_PROVIDER=none` or `EMBEDDING_PROVIDER=none`, the platform remains fully usable for paper search, saved libraries, collections, citations, researcher matching, projects, tasks, notes, and knowledge graphs; AI-only actions return a clear configuration notice.

---

## 7. Environment Variables Reference

### Backend (`backend/.env`)

| Variable | Required | Description |
| --- | --- | --- |
| `DATABASE_URL` | Yes | PostgreSQL connection string (`postgresql+psycopg://...`) |
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_ANON_KEY` | Yes | Supabase anon public key |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | Supabase service role key (server-side only; never expose to frontend) |
| `SUPABASE_JWT_SECRET` | Only for legacy HS256 | Leave empty for modern Supabase projects using JWKS (`ES256`/`RS256`) |
| `CORS_ORIGINS` | Yes | Comma-separated allowed frontend origins |
| `OPENALEX_MAILTO` / `CROSSREF_MAILTO` | Recommended | Contact email for academic API polite pools |
| `SEMANTIC_SCHOLAR_API_KEY` | Optional | Optional S2 key |
| `LLM_PROVIDER` / `LLM_API_KEY` / `LLM_MODEL` | Optional | Hosted LLM configuration |
| `EMBEDDING_PROVIDER` / `EMBEDDING_API_KEY` / `EMBEDDING_MODEL` | Optional | Hosted embedding configuration |
| `MAX_UPLOAD_SIZE_MB` | Optional | Default `15` MB |

### Frontend (`frontend/.env.local`)

| Variable | Required | Description |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | Yes | Public URL of FastAPI backend |
| `NEXT_PUBLIC_SUPABASE_URL` | Yes | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Yes | Supabase public anon key |

---

## 8. Running Tests

### Backend (`pytest`)

```bash
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Typecheck & Production Build

```bash
cd frontend
npm run typecheck
npm run build
```

---

## 9. Deployment (GitHub + Vercel + Render + Supabase)

### 1. Push to GitHub

```bash
git add .
git commit -m "Initial ResearchConnect AI platform"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

### 2. Deploy Backend to Render

1. Create a **New Web Service** (or use the root `render.yaml` Blueprint) connected to your GitHub repo.
2. Root Directory: `backend`
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Health Check Path: `/api/v1/health`
6. Add environment variables (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `CORS_ORIGINS` pointing to your Vercel domain, plus optional `LLM_*` / `EMBEDDING_*`).

### 3. Deploy Frontend to Vercel

1. Import the GitHub repository in **Vercel**.
2. Set **Root Directory** to `frontend`.
3. Add environment variables:
   - `NEXT_PUBLIC_API_URL` = `https://<your-render-service>.onrender.com`
   - `NEXT_PUBLIC_SUPABASE_URL` = `https://<your-project>.supabase.co`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY` = `<your-anon-key>`
4. Deploy, then add your Vercel URL to Supabase **Authentication -> URL Configuration** and backend `CORS_ORIGINS`.

---

## 10. Troubleshooting & Current Limitations

- **Scanned PDFs:** PDFs without embedded text layers are detected as `needs_ocr`. OCR (e.g., Tesseract) is not bundled on free-tier hosting to respect memory limits.
- **Hosting & AI Inference Costs:** Academic metadata search (OpenAlex/Crossref), PostgreSQL storage, and collaboration work without paid AI keys. Hosted LLM and embedding APIs may incur provider usage limits or costs depending on your chosen provider tier.
- **Render Free Tier Cold Starts:** Free-tier Render web services spin down after inactivity; initial requests after idle periods may take ~30–50 seconds.
- **JWT Verification:** Both asymmetric JWKS (`ES256`/`RS256`) and legacy `HS256` (`SUPABASE_JWT_SECRET`) are supported automatically.

