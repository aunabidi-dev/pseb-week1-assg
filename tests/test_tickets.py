"""Automated pytest suite for the Mini Ticket Tracker API.

Uses pytest's built-in `tmp_path` fixture so every test runs against an
isolated temporary SQLite file and never modifies `tickets.db`.
"""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    """Create a TestClient backed by a fresh temporary SQLite file."""
    app = create_app(db_path=tmp_path / "test_tickets.db")
    return TestClient(app)


def test_health(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_and_list_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    create_resp = client.post(
        "/tickets",
        json={"title": "Finish Class 5 starter", "description": "Implement PATCH", "priority": "high"},
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["title"] == "Finish Class 5 starter"
    assert created["priority"] == "high"
    assert created["status"] == "open"

    list_resp = client.get("/tickets")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == created["id"]


def test_update_ticket_status_and_priority(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Update me", "priority": "low"}).json()

    status_resp = client.patch(f"/tickets/{created['id']}", json={"status": "in_progress"})
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "in_progress"
    assert status_resp.json()["priority"] == "low"

    priority_resp = client.patch(f"/tickets/{created['id']}", json={"priority": "high"})
    assert priority_resp.status_code == 200
    assert priority_resp.json()["status"] == "in_progress"
    assert priority_resp.json()["priority"] == "high"


def test_create_ticket_validation_failures(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    bad_priority = client.post("/tickets", json={"title": "Bad priority", "priority": "critical"})
    assert bad_priority.status_code == 422

    empty_title = client.post("/tickets", json={"title": "", "priority": "medium"})
    assert empty_title.status_code == 422

    blank_title = client.post("/tickets", json={"title": "   ", "priority": "medium"})
    assert blank_title.status_code == 422


def test_update_invalid_status_returns_422(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Check status validation"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "archived"})
    assert resp.status_code == 422


def test_update_missing_ticket_returns_404(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.patch("/tickets/9999", json={"status": "done"})
    assert resp.status_code == 404


def test_filter_tickets_by_priority_and_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    t1 = client.post("/tickets", json={"title": "Low open", "priority": "low"}).json()
    t2 = client.post("/tickets", json={"title": "High done", "priority": "high"}).json()
    client.patch(f"/tickets/{t2['id']}", json={"status": "done"})

    high_resp = client.get("/tickets", params={"priority": "high"})
    assert high_resp.status_code == 200
    assert [item["id"] for item in high_resp.json()] == [t2["id"]]

    open_resp = client.get("/tickets", params={"status": "open"})
    assert open_resp.status_code == 200
    assert [item["id"] for item in open_resp.json()] == [t1["id"]]


def test_delete_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Delete me"}).json()

    del_resp = client.delete(f"/tickets/{created['id']}")
    assert del_resp.status_code == 204

    list_resp = client.get("/tickets")
    assert list_resp.status_code == 200
    assert list_resp.json() == []

    missing_resp = client.delete(f"/tickets/{created['id']}")
    assert missing_resp.status_code == 404
