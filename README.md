# Mini Task/Ticket Tracker

A full-stack Mini Task/Ticket Tracker built with **FastAPI**, **SQLite**, **Pydantic**, **Streamlit**, and **pytest**.

## Features

- **FastAPI REST API** with automatic Swagger documentation at `/docs`
- **SQLite Persistence** using parameterized SQL queries (`?` placeholders)
- **Pydantic Validation** rejecting blank titles, invalid priorities (`low | medium | high`), and invalid statuses (`open | in_progress | done`) with HTTP `422`
- **Streamlit UI** for creating tickets, filtering by priority/status, updating ticket status (`open` -> `in_progress` -> `done`), deleting tickets, and viewing formatted UTC timestamps
- **Isolated pytest Suite** using `tmp_path` so tests never touch your local `tickets.db`

## Project Structure

```text
ticket-tracker/
├── app/
│   ├── __init__.py
│   ├── db.py          # Parameterized SQLite CRUD helpers
│   ├── main.py        # FastAPI app & route handlers
│   └── schemas.py     # Pydantic request/response models
├── ui/
│   └── streamlit_app.py  # Streamlit frontend calling FastAPI via httpx
├── tests/
│   └── test_tickets.py   # Isolated pytest suite using tmp_path
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Setup & Installation

### 1. Create and activate a virtual environment

**Windows PowerShell:**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Windows Git Bash:**
```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env`:

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux / Git Bash:**
```bash
cp .env.example .env
```

*(Never commit `.env`, `.venv/`, or `*.db` files to Git.)*

## Running the Application

Open **two terminals** inside the project folder and activate `.venv` in both.

### Terminal 1: Start the FastAPI Backend
```bash
uvicorn app.main:app --reload
```
- API Base URL: `http://127.0.0.1:8000`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`

### Terminal 2: Start the Streamlit UI
```bash
streamlit run ui/streamlit_app.py
```
- Browser UI: `http://localhost:8501`

## Running Tests

Run the full automated test suite:
```bash
pytest -v
```
All tests use pytest's `tmp_path` fixture to run against temporary SQLite databases.

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Returns `{"status": "ok"}` |
| `GET` | `/tickets` | Lists tickets (supports optional `?priority=` and `?status=` filters) |
| `GET` | `/tickets/{ticket_id}` | Fetches a single ticket by ID (`404` if missing) |
| `POST` | `/tickets` | Creates a new ticket (`201 Created`, `422` on invalid input) |
| `PATCH` | `/tickets/{ticket_id}` | Updates `status` and/or `priority` (`404` if missing) |
| `DELETE` | `/tickets/{ticket_id}` | Deletes a ticket by ID (`204 No Content`, `404` if missing) |
