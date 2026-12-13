"""FastAPI entrypoint for the Mini Ticket Tracker."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Response, status

from app import db
from app.schemas import Priority, Status, TicketCreate, TicketOut, TicketUpdate

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DB_PATH", "tickets.db"))


def create_app(db_path: Path | None = None) -> FastAPI:
    """Create a FastAPI app configured with the given SQLite database path."""
    resolved_db = db_path or DEFAULT_DB_PATH
    if db_path is not None:
        db.init_db(resolved_db)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        db.init_db(resolved_db)
        yield

    application = FastAPI(title="Mini Ticket Tracker API", version="1.0.0", lifespan=lifespan)
    application.state.db_path = resolved_db

    @application.get("/health")
    def health() -> dict[str, str]:
        """Health check endpoint."""
        return {"status": "ok"}

    @application.get("/tickets", response_model=list[TicketOut])
    def get_tickets(
        priority: Priority | None = Query(default=None),
        status_filter: Status | None = Query(default=None, alias="status"),
    ) -> list[dict]:
        """List tickets, optionally filtered by priority and/or status."""
        return db.list_tickets(
            application.state.db_path,
            priority=priority,
            status=status_filter,
        )

    @application.get("/tickets/{ticket_id}", response_model=TicketOut)
    def get_single_ticket(ticket_id: int) -> dict:
        """Fetch a single ticket by ID, returning 404 if it does not exist."""
        ticket = db.get_ticket(application.state.db_path, ticket_id)
        if ticket is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
        return ticket

    @application.post("/tickets", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
    def post_ticket(payload: TicketCreate) -> dict:
        """Create a new ticket in SQLite."""
        return db.create_ticket(
            application.state.db_path,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
        )

    @application.patch("/tickets/{ticket_id}", response_model=TicketOut)
    def patch_ticket(ticket_id: int, payload: TicketUpdate) -> dict:
        """Update a ticket's status and/or priority, returning 404 if not found."""
        updated = db.update_ticket(
            application.state.db_path,
            ticket_id=ticket_id,
            status=payload.status,
            priority=payload.priority,
        )
        if updated is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
        return updated

    @application.delete("/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_ticket(ticket_id: int) -> Response:
        """Delete a ticket by ID, returning 404 if it does not exist."""
        deleted = db.delete_ticket(application.state.db_path, ticket_id=ticket_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return application


app = create_app()
