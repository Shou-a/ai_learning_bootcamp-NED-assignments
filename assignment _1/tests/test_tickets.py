"""Pytest suite for the Mini Ticket Tracker API.

Uses pytest's built-in `tmp_path` fixture so every test runs against its own
isolated temporary SQLite file and never touches your local `tickets.db`.
"""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

# Add the project root to `sys.path` so `from app.main import create_app` works.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    """Create a TestClient backed by a fresh temporary SQLite file."""
    app = create_app(db_path=tmp_path / "test_tickets.db")
    return TestClient(app)


def test_health(tmp_path: Path) -> None:
    """GET /health returns HTTP 200 and {'status': 'ok'}."""
    client = _make_client(tmp_path)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_and_list_ticket(tmp_path: Path) -> None:
    """POST /tickets creates a ticket (201) and GET /tickets lists it."""
    client = _make_client(tmp_path)
    create_resp = client.post(
        "/tickets",
        json={"title": "Finish Class 5 starter", "description": "Implement PATCH", "priority": "high"},
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["title"] == "Finish Class 5 starter"
    assert created["status"] == "open"
    assert created["priority"] == "high"

    list_resp = client.get("/tickets")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == created["id"]


def test_update_ticket_status(tmp_path: Path) -> None:
    """PATCH /tickets/{id} updates status while preserving unchanged fields."""
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Update me", "priority": "high"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "done"})
    assert resp.status_code == 200
    updated = resp.json()
    assert updated["status"] == "done"
    assert updated["priority"] == "high"


def test_update_ticket_priority_and_persistence_across_restart(tmp_path: Path) -> None:
    """PATCH updates priority and changes persist across a fresh app instance."""
    db_file = tmp_path / "persisted.db"
    client_before = TestClient(create_app(db_path=db_file))
    created = client_before.post("/tickets", json={"title": "Persist test", "priority": "low"}).json()

    resp = client_before.patch(
        f"/tickets/{created['id']}",
        json={"status": "in_progress", "priority": "high"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "in_progress"
    assert resp.json()["priority"] == "high"

    # Simulate a server restart by creating a new FastAPI app pointed at the same SQLite file.
    client_after = TestClient(create_app(db_path=db_file))
    items = client_after.get("/tickets").json()
    assert len(items) == 1
    assert items[0]["status"] == "in_progress"
    assert items[0]["priority"] == "high"


def test_create_ticket_invalid_priority(tmp_path: Path) -> None:
    """POST /tickets rejects an invalid priority value with HTTP 422."""
    client = _make_client(tmp_path)
    resp = client.post("/tickets", json={"title": "Bad priority", "priority": "critical"})
    assert resp.status_code == 422


def test_create_ticket_empty_or_whitespace_title(tmp_path: Path) -> None:
    """POST /tickets rejects empty or whitespace-only titles with HTTP 422."""
    client = _make_client(tmp_path)

    empty_resp = client.post("/tickets", json={"title": ""})
    assert empty_resp.status_code == 422

    blank_resp = client.post("/tickets", json={"title": "   \t\n  "})
    assert blank_resp.status_code == 422


def test_update_ticket_invalid_status_or_priority(tmp_path: Path) -> None:
    """PATCH /tickets/{id} rejects invalid status or priority values with HTTP 422."""
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Validate PATCH"}).json()

    bad_status = client.patch(f"/tickets/{created['id']}", json={"status": "archived"})
    assert bad_status.status_code == 422

    bad_priority = client.patch(f"/tickets/{created['id']}", json={"priority": "urgent"})
    assert bad_priority.status_code == 422


def test_update_missing_ticket_returns_404(tmp_path: Path) -> None:
    """PATCH /tickets/{id} returns HTTP 404 when the ticket does not exist."""
    client = _make_client(tmp_path)
    resp = client.patch("/tickets/9999", json={"status": "done"})
    assert resp.status_code == 404


def test_filter_tickets_by_priority_and_status(tmp_path: Path) -> None:
    """GET /tickets filters by priority and/or status query parameters."""
    client = _make_client(tmp_path)
    t1 = client.post("/tickets", json={"title": "High open", "priority": "high"}).json()
    t2 = client.post("/tickets", json={"title": "High done", "priority": "high"}).json()
    client.post("/tickets", json={"title": "Low open", "priority": "low"})
    client.patch(f"/tickets/{t2['id']}", json={"status": "done"})

    high_only = client.get("/tickets", params={"priority": "high"})
    assert high_only.status_code == 200
    assert {item["id"] for item in high_only.json()} == {t1["id"], t2["id"]}

    done_only = client.get("/tickets", params={"status": "done"})
    assert done_only.status_code == 200
    assert [item["id"] for item in done_only.json()] == [t2["id"]]

    high_and_open = client.get("/tickets", params={"priority": "high", "status": "open"})
    assert high_and_open.status_code == 200
    assert [item["id"] for item in high_and_open.json()] == [t1["id"]]

    invalid_filter = client.get("/tickets", params={"priority": "urgent"})
    assert invalid_filter.status_code == 422


def test_delete_ticket_and_missing_returns_404(tmp_path: Path) -> None:
    """DELETE /tickets/{id} removes an existing ticket (204) and returns 404 when missing."""
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Delete me"}).json()

    delete_resp = client.delete(f"/tickets/{created['id']}")
    assert delete_resp.status_code == 204

    remaining = client.get("/tickets").json()
    assert remaining == []

    missing_resp = client.delete(f"/tickets/{created['id']}")
    assert missing_resp.status_code == 404
