# AI Story Game

A compact full-stack project that generates interactive, branching stories using an LLM-backed backend and a small React frontend. The application creates a brand-new three-decision story on each session, presents choices to the player, and deterministically resolves endings based on the player's choices.

---

## Project Overview

- Project name: AI Story Game
- Purpose: Allow authenticated users to generate, play, and persist short interactive stories (3 decisions deep) that are produced by an LLM (OpenAI by default) or a local fallback.
- Business goals: Provide delightful, replayable narrative experiences that are unique each session; serve as a demonstration / prototype of LLM-driven interactive fiction with deterministic branching and simple session persistence.
- Target users: Game designers, product prototypes, narrative designers, and developers exploring LLM-driven interactive storytelling.

## Main Features

- Authenticated users (signup/login) with JWT tokens.
- Generate a fresh interactive story per session with exactly 3 decision depths.
- 2–4 options per decision (current local generator produces 2–4; starter endpoints present choices to the frontend as strings).
- Deterministic branching: the full story JSON is stored in the DB and advanced server-side so client choices map to stable endings.
- OpenAI integration with a robust local fallback generator for offline development.

---

## High-level Architecture

The project is a two-tier web app:

- Frontend: React (Vite) SPA that authenticates and calls the backend API to start and progress through a story.
- Backend: FastAPI application that handles auth, story generation (OpenAI or local fallback), session persistence (MySQL via SQLAlchemy), and deterministic branching.

**Mermaid architecture diagram**

```mermaid
flowchart TB
  subgraph Frontend
    A[React UI] -->|HTTP| B[API client (axios)]
  end

  subgraph Backend
    B --> C[FastAPI endpoints]
    C --> D[Story router]
    C --> E[Auth router]
    D --> F[ai_service.py (LLM + fallback)]
    D --> G[GameSession (DB)]
    E --> H[User model (DB)]
  end

  subgraph External
    F --> I[OpenAI API]
    G --> J[(MySQL DB)]
  end

  style Frontend fill:#0b2545,stroke:#333,color:#fff
  style Backend fill:#07203a,stroke:#333,color:#fff
  style External fill:#02111a,stroke:#333,color:#fff
```

---

## Technology Stack

- Backend
  - FastAPI — Web framework (routing, dependency injection). Used for all API endpoints (version pinned in `requirements.txt`).
  - Uvicorn — ASGI server for running the FastAPI app.
  - SQLAlchemy — ORM used for `User` and `GameSession` models and DB access.
  - PyMySQL — MySQL driver.
  - httpx — async HTTP client used to call the OpenAI API.
  - python-dotenv — load `.env` values in development.
  - passlib, bcrypt, python-jose — password hashing and JWT handling.

- Frontend
  - React (18) — UI framework.
  - Vite — dev server and build tooling.
  - axios — HTTP client to talk to the backend.
  - react-router-dom — page routing.

- AI / LLM
  - OpenAI Chat Completions API (configurable via `OPENAI_API_URL` and `OPENAI_MODEL`).
  - If `OPENAI_API_KEY` is missing or API calls fail, the backend uses a local generator fallback to return a complete JSON story.

Versions (from repository files)

- fastapi==0.118.0
- uvicorn[standard]==0.23.2
- sqlalchemy==2.0.25
- pymysql==1.1.0
- httpx==0.27.0
- react ^18.3.1, vite ^5.4.0, axios ^1.6.0

Why these choices

- FastAPI + Uvicorn: lightweight, async-friendly, quick to develop and suitable for API-first projects.
- SQLAlchemy + MySQL: simple relational persistence for sessions and users; easy to run locally or in managed DB services.
- OpenAI: quality of LLM responses suitable for narrative generation; `httpx` provides async requests.

---

## Folder Structure

Use this tree as the canonical layout (trimmed to the important files and directories):

```
ai-story-game/
  backend/
    app/
      __init__.py
      main.py                # FastAPI app entry
      database.py            # SQLAlchemy engine + Base
      models.py              # User, GameSession models
      schemas.py             # Pydantic request/response models
      auth.py                # user helpers
      dependencies.py        # DI helpers (get_db, get_current_user)
      utils/
        security.py         # password hashing, JWT helpers
      routes/
        auth_routes.py      # /signup, /login, /me
        story_routes.py     # /start-game, /next-story
      ai_service.py         # LLM integration + local fallback
    playthrough.py          # CLI smoke test to exercise the API
    requirements.txt
    .env                    # local environment variables (not committed ideally)
  frontend/
    index.html
    package.json
    src/
      main.jsx
      App.jsx
      pages/
        Game.jsx
        Login.jsx
        Signup.jsx
        Result.jsx
      components/
        StoryCard.jsx
        ChoiceButton.jsx
      services/
        api.js               # axios client

```

Purpose of important files

- `app/ai_service.py`: Core of story generation. Exposes `generate_story_response()` for episodic continuation and `generate_full_story()` which builds a complete story JSON (title, decisions, endings). Uses OpenAI when configured; otherwise uses a local fallback generator. It also normalizes the API endpoint and ensures graceful fallback on errors.
- `app/routes/story_routes.py`: Implements `/start-game` (creates and stores a full story JSON in the DB and returns the introduction + decision 1) and `/next-story` (walks the stored story deterministically using `current_path` and `step_number`).
- `app/models.py`: Contains `User` and `GameSession`. `GameSession` stores `current_story` (serialized JSON), `current_path` (choice path like "AB"), `step_number`, and `is_completed`.
- `playthrough.py`: lightweight smoke test script that signs up/logs in a test user, calls `/start-game` then `/next-story` three times to validate the flow end-to-end.
- `frontend/src/pages/Game.jsx`: The main game page; starts a game, renders story text and choice buttons, and advances via `startGame()` and `nextStory()`.

---

## Environment Variables

Create a `.env` in `backend/` (or set environment variables). Below is a summary of variables the backend reads.

| Variable | Required | Description | Example |
|---|---:|---|---|
| MYSQL_HOST | Optional (default: localhost) | MySQL host | localhost |
| MYSQL_PORT | Optional (default: 3306) | MySQL port | 3306 |
| MYSQL_USER | Optional (default: root) | MySQL username | root |
| MYSQL_PASSWORD | Optional | MySQL password | secret |
| MYSQL_DATABASE | Optional (default: ai_story_game) | Database name | ai_story_game |
| SECRET_KEY | Required (for JWT) | HMAC secret for token signing | replace-with-a-strong-secret |
| ALGORITHM | Optional | JWT algorithm | HS256 |
| ACCESS_TOKEN_EXPIRE_MINUTES | Optional | Token expiry minutes | 60 |
| OPENAI_API_KEY | Optional (use local fallback if absent) | OpenAI API key | sk-... (do not commit) |
| OPENAI_API_URL | Optional | Base API URL (defaults to https://api.openai.com/v1) | https://api.openai.com/v1 |
| OPENAI_MODEL | Optional | Model name for chat completions | gpt-3.5-turbo |

Security note: never commit secrets into repo. Use environment variables or a secrets manager in production.

---

## API Documentation

All backend endpoints are implemented in `app/routes/*.py`. Authentication uses OAuth2 password flow with JWT; `Authorization: Bearer <token>` header is required for protected routes.

Base URL (development): `http://localhost:8001`

Endpoints:

- POST /signup
  - Purpose: Create a new user.
  - Request body (JSON): `{ "username": "string", "email": "email", "password": "string" }`
  - Response: `UserRead` (`id`, `username`, `email`)
  - Auth: none

- POST /login
  - Purpose: Authenticate and receive access token.
  - Request body: `{ "email": "email", "password": "string" }`
  - Response: `{ "access_token": "<token>", "token_type": "bearer" }`
  - Auth: none

- GET /me
  - Purpose: Get current user profile.
  - Response: `UserRead`
  - Auth: Bearer token

- POST /start-game
  - Purpose: Create a fresh story session and return introduction + decision 1 options.
  - Request body: none
  - Response: `{ "story": "string", "choices": ["string", ...], "completed": false }`
  - Auth: Bearer token

- POST /next-story
  - Purpose: Advance the story using the user's choice.
  - Request body: `{ "choice": "<choice-text>" }` (choice text must match the returned option labels)
  - Response:
    - If not completed: `{ "story": "string", "choices": ["string", ...], "completed": false }`
    - If completed: `{ "story": "<ending text>", "choices": [], "completed": true }`
  - Auth: Bearer token

- GET /health
  - Purpose: Health check
  - Response: `{ "status": "ok" }`

Notes: The backend stores the generated full story JSON inside `GameSession.current_story` and then deterministically advances by mapping choice text to option IDs. This ensures consistent endings and auditability.

---

## Frontend Documentation

Pages and routes (React + react-router):

- `/login` — Login page (`Login.jsx`)
- `/signup` — Signup page (`Signup.jsx`)
- `/game` — Main game UI (`Game.jsx`) — starts a new story and renders choices
- `/result` — Final result page showing final story saved in `localStorage` by the game page

Key components

- `StoryCard.jsx` — Displays story text passed from server.
- `ChoiceButton.jsx` — Reusable button; passes the selected choice string back to `Game.jsx`.
- `services/api.js` — axios client with an interceptor that attaches `Authorization` header using `localStorage.token`.

State flow

1. `Game.jsx` calls `startGame()` on mount.
2. Backend returns `story` + `choices` array.
3. Player selects a choice → `Game.jsx` calls `nextStory(choice)`.
4. If `completed: true`, `Game.jsx` stores the final story in `localStorage` and navigates to `/result`.

Error handling

- Frontend surfaces `err.response?.data?.detail` when available. If the backend is unreachable, a generic message is displayed.

---

## Backend Documentation

Services and modules

- `ai_service.py` — Two responsibilities:
  1. `generate_story_response(previous_story, choice, step_number)` — used for incremental continuation (legacy support in the repo).
  2. `generate_full_story()` — requested by `/start-game` and returns a complete JSON structure matching the app's schema (title, decisions, three decision layers, and endings). Uses OpenAI when `OPENAI_API_KEY` exists; otherwise uses a local fallback generator. It also normalizes the OpenAI URL to `/chat/completions` and falls back on HTTP errors.

- `routes/story_routes.py` — Controls story lifecycle:
  - `start_game()` calls `generate_full_story()` and stores the serialized JSON in `GameSession.current_story` and returns the intro + decision1 scene and options.
  - `next_story()` reads `GameSession.current_story`, looks up nodes by `current_path` and `step_number`, maps the user's choice text to the internal option id (A/B/C/D...), updates `current_path` and `step_number`, and returns the next scene or final ending.

- `auth.py`, `routes/auth_routes.py` — user creation, lookup, and authentication.

- `utils/security.py` — password hashing and JWT token creation/validation.

Models (DB)

- `User` table (`models.User`):
  - `id`, `username`, `email`, `password` (hashed), `created_at`.

- `GameSession` table (`models.GameSession`):
  - `id`, `user_id`, `current_story` (TEXT containing JSON), `current_path` (VARCHAR, e.g. "AB"), `step_number` (int), `is_completed` (bool), `created_at`.

Database notes

- DB engine is created in `database.py` using `mysql+pymysql://` and configured from `.env`. The app currently creates tables on startup via `Base.metadata.create_all(bind=engine)`.
- A schema change was applied locally to add `current_path`. For production use, add a proper migration system (Alembic) to version schema changes.

---

## AI / LLM Integration

Which models are used

- The backend supports configuring `OPENAI_MODEL`. Default in project `.env` is `gpt-3.5-turbo`. The code constructs chat completions payloads and requests strict JSON output.

Prompting and generation flow

1. `start_game()` → `generate_full_story()` creates a single strict instruction to the model requesting a complete story JSON with:
   - Exactly 3 decision depths
   - 2–4 options per decision
   - Total endings between 6 and 15
   - Strong atmosphere, motivations, and earned endings
2. If `OPENAI_API_KEY` is not set or the HTTP call fails, `generate_full_story()` returns a local fallback story generator that constructs a valid full JSON story.
3. For incremental continuations (legacy route), `generate_story_response()` accepts `previous_story`, `choice`, and `step_number` and requests a small continuation JSON from the model.

Memory / Context handling

- The full story JSON is stored in the DB inside `GameSession.current_story`. The server does not rely on LLM memory beyond the one-shot generation of the JSON. This design keeps subsequent story progress deterministic and reproducible.

Error handling and rate limiting

- Network/API errors: `ai_service` catches `httpx` errors and falls back to the local story builder.
- There is no built-in rate limiting in the backend. For production, put the app behind an API gateway / rate-limiter and use a retry/backoff strategy when calling OpenAI.

Token management

- The app reads OpenAI key from `OPENAI_API_KEY`. Keep it secret and set it in environment (do not commit to source control). The README does not expose secrets.

---

## Authentication & Security

- Flow: Username/email + password → `/signup` creates user with bcrypt-hashed password → `/login` returns JWT access token (HS256 by default). Token is placed in `localStorage.token` by the frontend and sent in `Authorization` header.
- Authorization: `get_current_user()` dependency decodes the token and returns the `User` object. Protected routes depend on it.
- Secret management: Use environment variables. In production consider using Vault / Secrets Manager.

Security practices in the repo

- Passwords are hashed with bcrypt via `passlib`.
- Tokens use `python-jose` for encoding/decoding.
- Input validation is handled by Pydantic models (`schemas.py`) on request bodies.

---

## Installation Guide

Prerequisites

- Python 3.11+ (project used Python 3.12 in dev environment)
- Node.js 18+ and npm
- MySQL server (or compatible RDBMS)

Backend setup

1. Create & activate a venv

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

2. Configure environment variables

Create `backend/.env` (copy from `.env.example` if you create one). The important variables are described in the Environment Variables section above.

3. Ensure database exists and user privileges are configured. Then start the backend:

```powershell
# create DB (example, adjust for your MySQL setup)
# mysql -u root -p -e "CREATE DATABASE ai_story_game;"

python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

Verify installation

- Visit `http://localhost:5173` (frontend) — or use Postman to call `http://localhost:8001/health`.

---

## Running & Development Commands

- Backend (dev):
  - Start server with reload: `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001`
  - Smoke test: `python playthrough.py`

- Frontend:
  - Dev: `npm run dev` (from `frontend/`)
  - Build: `npm run build`
  - Preview: `npm run preview`

---

## Troubleshooting & Common Issues

- 500 on `/start-game` after model changes: Ensure `current_path` column exists in `game_sessions`. If you add columns to `models.py`, run a migration or add the column manually. Example SQL:

```sql
ALTER TABLE game_sessions ADD COLUMN current_path VARCHAR(64) NOT NULL DEFAULT '';
```

- OpenAI 404 or API errors: Verify `OPENAI_API_URL` points to the chat completions endpoint. The app normalizes a `/v1` base by adding `/chat/completions`. Confirm `OPENAI_API_KEY` is set.

- Duplicate stories across sessions: The current implementation does not perform global dedup checks. If you require guaranteed uniqueness, we can implement a fingerprinting/dedup mechanism before storing new sessions.

---

## Dependencies Analysis (major ones)

| Dependency | Purpose | Used in |
|---|---|---|
| FastAPI | Web API framework | `app/main.py`, routes |
| Uvicorn | ASGI server | running the app |
| SQLAlchemy | ORM | `app/models.py`, DB access |
| PyMySQL | MySQL driver | `database.py` |
| httpx | Async HTTP client | `ai_service.py` |
| passlib, bcrypt | Password hashing | `utils/security.py`, `auth.py` |
| python-jose | JWT handling | `utils/security.py`, `dependencies.py` |
| React / Vite / axios | Frontend app and API client | `frontend/` |

---

## Project Workflow (example request)

User action → Frontend → Backend → AI → DB → Response

1. User logs in via `/login` → frontend stores token.
2. User navigates to `/game`. `Game.jsx` calls `POST /start-game` with token.
3. Backend `start_game()` calls `generate_full_story()`:
   - If `OPENAI_API_KEY` set, call OpenAI Chat Completions with a strict JSON instruction.
   - On failure or missing key, use the local fallback generator.
4. Backend stores full JSON in `GameSession.current_story` and returns intro + decision1 options.
5. Frontend renders story and options. User clicks a choice.
6. Frontend calls `POST /next-story` with `{ choice }`.
7. Backend maps choice text to option ID, updates `current_path`, advances `step_number`, and returns the next scene or final ending.

---

## Developer Notes

Assumptions

- The model can return strict JSON when instructed; but the code contains resilient parsing and a local fallback.
- Stories are stored server-side for deterministic progression; clients do not reconstruct branching themselves.

Known limitations & technical debt

- No Alembic migrations; the repo currently relies on `Base.metadata.create_all` and manual ALTER statements for schema updates.
- No global dedup or fingerprinting for story uniqueness across sessions.
- Rate limiting / API usage controls are not implemented.
- The incremental continuation function `generate_story_response()` remains in the codebase for legacy uses but `generate_full_story()` is the recommended flow.

Future improvements

- Add Alembic migrations and a clear DB upgrade path.
- Add server-side dedup/fingerprint checks for new stories to ensure session uniqueness.
- Add rate limiting and metrics around OpenAI calls and session creation.
- Improve frontend to show title, setting, and ending metadata (currently only story text is shown).

---

If you'd like, I can now:

- add an Alembic migration for schema changes,
- implement dedup/fingerprinting for story uniqueness, or
- expand the frontend to display story metadata (title, setting, genre).

Thank you — this README should give a new developer everything they need to understand, run, and extend the project.
