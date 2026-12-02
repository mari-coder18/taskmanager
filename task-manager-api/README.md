# Task Management API

A REST API for managing tasks, built with **FastAPI**, **SQLAlchemy** and **SQLite**.
Supports filtering, sorting, pagination and an enforced status workflow.

![CI](../../actions/workflows/ci.yml/badge.svg)

## Features
- Full CRUD for tasks (title, description, status, priority, due date)
- Filter by `status` and `priority`, sort by `due_date`, `priority`, `created_at`, `title`
- Pagination (`page`, `limit`)
- Status workflow enforced server-side: `pending -> in_progress -> done`
  (invalid transitions return `409 Conflict`)
- Input validation via Pydantic, interactive docs at `/docs`
- Automated tests (pytest) and CI via GitHub Actions

## Run locally
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs

## Run tests
```bash
pip install -r requirements-dev.txt
pytest
```

## Endpoints
| Method | Path | Description |
|--------|------|-------------|
| POST | `/tasks` | Create a task |
| GET | `/tasks` | List tasks (`?status=&priority=&sort=&page=&limit=`) |
| GET | `/tasks/{id}` | Get one task |
| PUT | `/tasks/{id}` | Update a task (partial: only sent fields change) |
| DELETE | `/tasks/{id}` | Delete a task |
| GET | `/health` | Health check |

### Examples
```bash
curl -X POST localhost:8000/tasks -H "Content-Type: application/json" \
  -d '{"title":"Ship v1","priority":"high","due_date":"2026-12-31"}'

curl "localhost:8000/tasks?status=pending&sort=due_date"
curl -X PUT localhost:8000/tasks/1 -H "Content-Type: application/json" -d '{"status":"in_progress"}'
```
Sort with a `-` prefix for descending, e.g. `sort=-due_date`.

## Project structure
```
app/
  main.py      routes + error handling
  models.py    SQLAlchemy models
  schemas.py   Pydantic request/response schemas
  database.py  engine + session
  crud.py      DB operations + status workflow rules
tests/         pytest suite
```

## Design notes
- Routes stay thin; business rules (status transitions) live in `crud.py`.
- No auth by design: the project focuses on API and database design.
- Tasks with no due date always sort last.
