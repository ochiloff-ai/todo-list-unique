# Todo List API

![CI](https://github.com/ochiloff-ai/todo-list-unique/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-D71F00)

A multi-user to-do **REST API** built with **FastAPI** and **SQLAlchemy 2**, with JWT authentication, filtering, search, pagination, statistics, a small web client, tests and Docker.

## Features

- **Auth:** register, log in (OAuth2 password flow → JWT), `GET /me`. Passwords hashed with PBKDF2-SHA256.
- **Todos:** create, read, partial update (`PATCH`), delete. Each user only sees their own todos.
- **Querying:** filter by `completed` / `priority` / `overdue`, full-text search (`q`), sort by date, due date or priority (ranked low → high), `limit`/`offset` pagination.
- **Stats:** totals, completion rate, overdue count and a per-priority breakdown.
- **Web client:** a dependency-free HTML/JS page at `/` that uses the API.
- **Quality:** 13 pytest tests (auth, ownership isolation, filters, sorting, stats, validation), Ruff linting, GitHub Actions CI.

## Tech stack

| Layer | Tools |
|---|---|
| API | FastAPI, Pydantic v2 |
| Database | SQLAlchemy 2.x ORM, SQLite (any SQLAlchemy URL works, e.g. PostgreSQL) |
| Auth | OAuth2 password flow, JWT (PyJWT) |
| Testing | pytest, FastAPI TestClient, in-memory SQLite |
| DevOps | Docker, GitHub Actions, Ruff |

## Quick start

```bash
git clone https://github.com/ochiloff-ai/todo-list-unique.git
cd todo-list-unique
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # then set SECRET_KEY
uvicorn app.main:app --reload
```

- Web client: http://127.0.0.1:8000
- Interactive API docs (Swagger): http://127.0.0.1:8000/docs

### With Docker

```bash
docker build -t todo-api .
docker run -p 8000:8000 -e SECRET_KEY=change-me todo-api
```

### Run tests

```bash
pytest -q
ruff check .
```

## API overview

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/register` | Create an account (`email`, `password` ≥ 8 chars) |
| `POST` | `/api/auth/login` | Form data `username` + `password` → `access_token` |
| `GET` | `/api/auth/me` | Current user |
| `GET` | `/api/todos` | List with `completed`, `priority`, `overdue`, `q`, `sort`, `desc`, `limit`, `offset` |
| `POST` | `/api/todos` | Create (`title`, `description`, `priority`, `due_date`) |
| `GET` | `/api/todos/stats` | Totals, completion rate, overdue, by priority |
| `GET` | `/api/todos/{id}` | Get one |
| `PATCH` | `/api/todos/{id}` | Update only the fields you send |
| `DELETE` | `/api/todos/{id}` | Delete |
| `GET` | `/api/health` | Health check |

Example:

```bash
curl -X POST localhost:8000/api/auth/register -H "Content-Type: application/json" \
     -d '{"email":"demo@example.com","password":"demo12345"}'
TOKEN=$(curl -s -X POST localhost:8000/api/auth/login -d "username=demo@example.com&password=demo12345" | jq -r .access_token)
curl -X POST localhost:8000/api/todos -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
     -d '{"title":"Ship the API","priority":"high","due_date":"2026-12-31"}'
curl "localhost:8000/api/todos?priority=high&sort=due_date&desc=false" -H "Authorization: Bearer $TOKEN"
```

## Project structure

```
app/
  main.py          FastAPI app, routers, web client route
  config.py        Settings from environment / .env
  database.py      Engine, session, Base
  models.py        User, Todo (SQLAlchemy 2 typed models)
  schemas.py       Pydantic request/response models
  security.py      Password hashing, JWT
  deps.py          Auth + DB dependencies
  routers/         auth.py, todos.py
  static/          index.html web client
tests/             pytest suite
```

## License

MIT
