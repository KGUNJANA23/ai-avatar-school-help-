# ai-mini

ai-mini is a full-stack AI support platform with a React frontend and a FastAPI backend. The frontend provides a polished product experience with routes for the landing page, authentication, conversation UI, telephony, analytics, API docs, integrations, and a prompt studio. The backend exposes REST endpoints for status checks, chat history, and user authentication, and can persist data to a database when configured.

## Tech Stack

- Frontend: React 19, CRACO, React Router, Tailwind CSS, Radix UI, Framer Motion, Three.js
- Backend: FastAPI, SQLAlchemy, Pydantic, asyncpg, psycopg2-binary, passlib
- Tooling: Yarn 1, Python, pytest, black, isort, flake8, mypy

## Project Structure

```text
ai-mini/
├── backend/
│   ├── requirements.txt
│   └── server.py
├── frontend/
│   ├── package.json
│   └── src/
│       ├── App.js
│       ├── components/
│       └── pages/
├── INSTALLATION.md
├── BACKEND.md
└── README.md
```

## Prerequisites

- Node.js 20 or newer
- Yarn 1.22 or newer
- Python 3.11 or newer
- A database connection string if you want the backend to persist data

## Setup

### Frontend

```bash
cd frontend
yarn install
yarn start
```

The app runs in development mode at http://localhost:3000.

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn server:app --reload --host 0.0.0.0 --port 8001
```

## Environment Variables

Create a `backend/.env` file with at least:

```env
DATABASE_URL=postgresql://user:password@localhost:5432/ai_mini
CORS_ORIGINS=http://localhost:3000
```

If `DATABASE_URL` is not set, the backend will still start, but database-backed endpoints will return an error until a connection is configured.

## Database

The backend is designed to connect to a PostgreSQL database through `DATABASE_URL`. If the value starts with `postgresql://`, the app converts it to the async-compatible `postgresql+asyncpg://` form at startup.

When the backend starts with a valid database connection, it creates these tables automatically:

- `profiles`
- `chat_history`
- `users`

If you only want to run the frontend, you can leave `DATABASE_URL` unset. In that case the UI still works, but the database-backed API routes will not be available until a database connection is configured.

## Main Routes

Frontend routes are defined in `frontend/src/App.js` and include:

- `/` landing page
- `/auth` sign in and sign up
- `/app` conversation experience
- `/telephony` telephony view
- `/analytics` analytics dashboard
- `/api` API docs
- `/integrations` integrations page
- `/studio` prompt studio

Backend routes are mounted under `/api` and include:

- `GET /api/` health-style welcome response
- `POST /api/status` create a profile record
- `GET /api/status` list profile records
- `POST /api/chat/messages` save a chat message
- `GET /api/chat/messages/{session_id}` fetch chat history
- `POST /api/auth/signup` create a user
- `POST /api/auth/signin` authenticate a user

## Notes

- The backend creates its database tables on startup when a valid `DATABASE_URL` is available.
- The frontend uses local storage to gate protected routes in the browser.
- `INSTALLATION.md` contains a longer setup and design-system guide if you want more implementation detail.

## Testing

- Backend tests: `pytest` from the `backend` directory
- Frontend tests: `yarn test` from the `frontend` directory
