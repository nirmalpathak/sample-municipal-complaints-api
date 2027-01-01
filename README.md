# Municipal Complaints API (Quickstart)

FastAPI + SQLAlchemy service for ingesting, filtering, and updating municipal citizen complaints with SLA breach tracking.

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload &
```

Open Swagger docs at `http://127.0.0.1:8000/docs`.

## Sample Requests

```bash
curl -X POST http://127.0.0.1:8000/complaints \
  -H "Content-Type: application/json" \
  -d '{
    "tracking_code": "MUNI-2026-1042",
    "ward": "Ward-12",
    "category": "sanitation",
    "summary": "Overflowing bin near market entrance for two days",
    "channel": "portal",
    "priority": 2,
    "sla_hours": 24
  }'

curl "http://127.0.0.1:8000/complaints?ward=Ward-12&status=open"
curl "http://127.0.0.1:8000/complaints/summary"
```

## Run Tests

```bash
python -m pytest -v
```

## Assumptions & Limitations

- Uses SQLite by default; switch `DATABASE_URL` to a PostgreSQL connection string for multi-user or Day 2+ pipeline work.
- Table creation uses `Base.metadata.create_all` on startup rather than Alembic migrations.
- No authentication/RBAC yet (added during the security/deployment modules).
