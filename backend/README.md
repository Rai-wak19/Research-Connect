# ResearchConnect AI — Backend API

FastAPI + SQLAlchemy 2.x + Alembic + pgvector modular monolith backend.

## Local Run

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

## API Docs

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health Check: `http://localhost:8000/api/v1/health`

## Testing

```bash
.\.venv\Scripts\python.exe -m pytest -v
```

## Migrations

```bash
alembic upgrade head
```

