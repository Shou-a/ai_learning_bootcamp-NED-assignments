# Mini Task/Ticket Tracker

A full-stack Mini Task/Ticket Tracker built with **FastAPI**, **SQLite**, **Pydantic**, **Streamlit**, and **pytest**.

## Features

- **FastAPI + SQLite Persistence (`app/`)**:
  - `GET /health` — API health check returning `{"status": "ok"}`.
  - `POST /tickets` — Create a ticket in SQLite (`201 Created`).
  - `GET /tickets` — List saved tickets newest-first, with optional `?priority=` and `?status=` query filters (`200 OK`).
  - `PATCH /tickets/{ticket_id}` — Partially or fully update a ticket's `status` and/or `priority`, returning `404 Not Found` if the ID does not exist.
  - `DELETE /tickets/{ticket_id}` — Delete a ticket by ID (`204 No Content`), returning `404 Not Found` if missing.
  - All database queries live in `app/db.py` and use parameterized `?` placeholders.
- **Input Validation (`app/schemas.py`)**:
  - Pydantic validates `priority` (`low`, `medium`, `high`), `status` (`open`, `in_progress`, `done`), and rejects empty or whitespace-only titles with HTTP `422`.
- **Streamlit UI (`ui/streamlit_app.py`)**:
  - Create new tickets, filter by priority and status, view a summary table with formatted UTC `created_at` timestamps, update ticket status/priority, and delete tickets.
- **Automated Tests (`tests/test_tickets.py`)**:
  - 10 `pytest` tests using `tmp_path` isolation so tests never touch your local `tickets.db`.

## Project Structure

```text
.
├── app/
│   ├── __init__.py      # Marks app as a Python package
│   ├── schemas.py       # Pydantic request/response models & validation
│   ├── db.py            # Parameterized SQLite CRUD queries
│   └── main.py          # FastAPI app factory and route handlers
├── ui/
│   └── streamlit_app.py # Streamlit frontend communicating with FastAPI
├── tests/
│   └── test_tickets.py  # Pytest suite using FastAPI TestClient + tmp_path
├── .env.example         # Sample environment configuration
├── .gitignore           # Excludes .venv/, .env, *.db, __pycache__/, etc.
├── requirements.txt     # Python dependencies
└── README.md
```

## Setup (Fresh Clone)

1. **Create and activate a virtual environment:**

   **Windows (PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **Windows (Git Bash):**
   ```bash
   python -m venv .venv
   source .venv/Scripts/activate
   ```

   **macOS / Linux:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create your `.env` file from `.env.example`:**

   **Windows (PowerShell):**
   ```powershell
   Copy-Item .env.example .env
   ```

   **macOS / Linux / Git Bash:**
   ```bash
   cp .env.example .env
   ```

   > Never commit `.env`, `.venv/`, or `*.db` files to Git.

## Run the Application

Open **two terminals** with `.venv` activated in both:

### Terminal 1 — Start the FastAPI Backend
```bash
uvicorn app.main:app --reload
```
- API base URL: `http://127.0.0.1:8000`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`

### Terminal 2 — Start the Streamlit UI
```bash
streamlit run ui/streamlit_app.py
```
- Browser UI: `http://localhost:8501`

## Run Tests

```bash
pytest -v
```
Expected output: **10 passed**. All tests use pytest's `tmp_path` fixture so every test creates a clean temporary SQLite file and never modifies your local `tickets.db`.

## API Reference

| Method | Endpoint | Description | Status Codes |
|---|---|---|---|
| `GET` | `/health` | Health check | `200` |
| `POST` | `/tickets` | Create a ticket (`title`, `description`, `priority`) | `201`, `422` |
| `GET` | `/tickets` | List tickets (optional `?priority=` & `?status=` filters) | `200`, `422` |
| `PATCH` | `/tickets/{ticket_id}` | Update `status` and/or `priority` | `200`, `404`, `422` |
| `DELETE` | `/tickets/{ticket_id}` | Delete a ticket by ID | `204`, `404` |
