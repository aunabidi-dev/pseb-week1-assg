"""SQLite persistence layer for the Mini Ticket Tracker.

All SQL queries live in this module so `app/main.py` and `ui/streamlit_app.py`
remain cleanly decoupled from raw database operations.
"""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _connect(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite connection with row access by column name."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    """Create the `tickets` table if it does not exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def create_ticket(
    db_path: Path,
    title: str,
    description: str = "",
    priority: str = "medium",
) -> dict[str, Any]:
    """Insert a ticket using parameterized SQL and return the created row."""
    created_at = datetime.now(UTC).isoformat()
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO tickets (title, description, priority, status, created_at)
            VALUES (?, ?, ?, 'open', ?)
            """,
            (title.strip(), description.strip(), priority, created_at),
        )
        conn.commit()
        ticket_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row)


def list_tickets(
    db_path: Path,
    priority: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """Return tickets ordered newest first, with optional priority/status filters."""
    clauses: list[str] = []
    params: list[str] = []
    if priority is not None:
        clauses.append("priority = ?")
        params.append(priority)
    if status is not None:
        clauses.append("status = ?")
        params.append(status)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT * FROM tickets {where_sql} ORDER BY id DESC"

    with _connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_ticket(db_path: Path, ticket_id: int) -> dict[str, Any] | None:
    """Return a single ticket by ID, or None if not found."""
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row) if row is not None else None


def update_ticket(
    db_path: Path,
    ticket_id: int,
    status: str | None = None,
    priority: str | None = None,
) -> dict[str, Any] | None:
    """Update status and/or priority for a ticket; return None if ticket is missing."""
    existing = get_ticket(db_path, ticket_id)
    if existing is None:
        return None

    new_status = status if status is not None else existing["status"]
    new_priority = priority if priority is not None else existing["priority"]

    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE tickets SET status = ?, priority = ? WHERE id = ?",
            (new_status, new_priority, ticket_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return dict(row) if row is not None else None


def delete_ticket(db_path: Path, ticket_id: int) -> bool:
    """Delete a ticket by ID. Return True if a row was deleted, False otherwise."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        conn.commit()
    return cursor.rowcount > 0
