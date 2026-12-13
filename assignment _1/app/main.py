"""FastAPI entrypoint for the Mini Ticket Tracker API."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, status

from app import db
from app.schemas import Priority, Status, TicketCreate, TicketOut, TicketUpdate

# Load variables from `.env` (like DB_PATH) before calling `os.getenv(...)`.
load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DB_PATH", "tickets.db"))


def create_app(db_path: Path | None = None) -> FastAPI:
    """Create a FastAPI app configured with the given SQLite database path (isolated for pytest)."""
    resolved_db = db_path or DEFAULT_DB_PATH
    if db_path is not None:
        db.init_db(resolved_db)

    # What is `@asynccontextmanager` + `lifespan`?
    # FastAPI runs code BEFORE `yield` once when the server starts up (creating the SQLite table),
    # and runs any code AFTER `yield` once when the server shuts down (Ctrl+C).
    # Mental model: like `beforeAll` / `afterAll` in JS tests or `IHostedService` in C#.
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        db.init_db(resolved_db)
        yield

    application = FastAPI(title="Mini Ticket Tracker API", version="0.1.0", lifespan=lifespan)
    # `application.state` stores app-wide config (like which SQLite file to use).
    application.state.db_path = resolved_db

    @application.get("/health")
    def health() -> dict[str, str]:
        """Return API health check status."""
        return {"status": "ok"}

    @application.get("/tickets", response_model=list[TicketOut])
    def get_tickets(
        priority: Priority | None = Query(default=None, description="Filter tickets by priority"),
        ticket_status: Status | None = Query(
            default=None, alias="status", description="Filter tickets by status"
        ),
    ) -> list[dict]:
        """List saved tickets, optionally filtered by priority and/or status."""
        return db.list_tickets(
            application.state.db_path,
            priority=priority,
            status=ticket_status,
        )

    @application.post("/tickets", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
    def post_ticket(payload: TicketCreate) -> dict:
        """Create a new ticket in SQLite and return the saved record."""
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
            ticket_id,
            status=payload.status,
            priority=payload.priority,
        )
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Ticket {ticket_id} not found",
            )
        return updated

    @application.delete("/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_ticket(ticket_id: int) -> None:
        """Delete a ticket by ID, returning 404 if not found."""
        deleted = db.delete_ticket(application.state.db_path, ticket_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Ticket {ticket_id} not found",
            )

    return application


# Default FastAPI instance loaded by `uvicorn app.main:app --reload`.
app = create_app()
