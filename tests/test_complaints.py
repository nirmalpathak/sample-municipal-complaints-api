import os
import pytest
from fastapi.testclient import TestClient

# Use an isolated SQLite DB for tests before importing app
os.environ["DATABASE_URL"] = "sqlite:///./test_complaints.db"

from app.db import engine  # noqa: E402
from app.models import Base  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_create_duplicate_and_patch_complaint():
    payload = {
        "tracking_code": "MUNI-2026-0001",
        "ward": "Ward-07",
        "category": "water",
        "summary": "Low water pressure during morning supply window",
        "channel": "helpline",
        "priority": 2,
        "sla_hours": 24,
    }
    created = client.post("/complaints", json=payload)
    assert created.status_code == 201
    data = created.json()
    assert data["tracking_code"] == "MUNI-2026-0001"
    assert data["status"] == "open"

    # Duplicate tracking_code should return 409
    dup = client.post("/complaints", json=payload)
    assert dup.status_code == 409

    # Resolve complaint
    updated = client.patch(f"/complaints/{data['id']}", json={"status": "resolved"})
    assert updated.status_code == 200
    assert updated.json()["resolved_at"] is not None
    assert updated.json()["sla_breached"] is False


def test_not_found_and_summary():
    missing = client.get("/complaints/9999")
    assert missing.status_code == 404

    summary = client.get("/complaints/summary")
    assert summary.status_code == 200
    assert summary.json()["total"] == 0
