# GitHub Project Health Agent

Understand the health of a public GitHub repository through deterministic
evidence and an optional explanatory AI narrative.

[![CI](https://github.com/Aayushhh87/GitHub-Project-Health-Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Aayushhh87/GitHub-Project-Health-Agent/actions/workflows/ci.yml)

## Live demo

Try the hosted demo at
[GitHub Project Health Agent](https://git-hub-project-health-agent-9q9i.vercel.app).
The first load may be slow when the free hosting service is waking up. See
[DEPLOY.md](./DEPLOY.md) to prepare your own deployment.

<!-- SCREENSHOT HERE -->

## Quick start

### Docker

Copy the backend environment example to a root `.env` file, then start both
services:

```bash
cp backend/.env.example .env
docker compose up --build
```

The frontend is available at `http://localhost:3000` and the backend at
`http://localhost:8000`. `GITHUB_TOKEN` and `GEMINI_API_KEY` are optional.

### Manual

Create the backend environment and run it from `backend/`:

```bash
cp .env.example .env
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

In a second terminal, run the frontend:

```bash
cd frontend
npm ci
npm run dev
```

The browser-facing API URL defaults to `http://localhost:8000`. Set
`frontend/.env.local` with `NEXT_PUBLIC_API_BASE_URL` when the backend runs
elsewhere.

### Streamlit

The Streamlit interface uses the same FastAPI analysis endpoint and backend
configuration; it does not duplicate repository analysis. Start the backend
from `backend/` so it loads `backend/.env`, then run Streamlit from the
repository root:

```bash
# Terminal 1 (from the repository root; activate the backend virtual environment)
cd backend
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 (from the repository root)
# Windows PowerShell:
.\backend\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
# macOS/Linux:
backend/.venv/bin/python -m streamlit run streamlit_app.py
```

The app opens at `http://localhost:8501`. Set the optional
`STREAMLIT_API_BASE_URL` in `backend/.env` if the backend is hosted elsewhere.
`GITHUB_TOKEN` is optional and raises GitHub API rate limits; `GEMINI_API_KEY`
is optional and enables the AI-generated narrative and recommendations.
`GEMINI_MODEL` is optional and defaults to `gemini-3.8-flash`.
The dashboard includes the API's actual category scores, finding-backed
insights and roadmap, and an executive summary. It does not estimate projected
scores because the scoring engine has no action-to-score projection rules.

## Project structure

```text
github-project-health-agent/
├── streamlit_app.py
├── .streamlit/
│   └── config.toml
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   ├── ai/
│   │   ├── analyzer/
│   │   ├── github/
│   │   ├── models/
│   │   ├── scoring/
│   │   └── utils/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── app/
│   ├── components/
│   ├── lib/
│   ├── public/
│   ├── types/
│   └── Dockerfile
├── docs/
├── artifacts/          # retained generated/preview artifacts
├── mockup-sandbox/     # retained experiment
├── lib/                # retained workspace libraries
├── scripts/            # retained workspace scripts
├── docker-compose.yml
├── LICENSE
└── README.md
```

## Design decisions

- Deterministic scoring runs first from observable repository evidence.
- AI is optional and explains or summarizes results; it does not change the
  deterministic score.
- The analyzer uses GitHub REST API evidence. Repository code is not cloned or
  executed by the backend.
- Findings, category scores, and recommendations remain visible in the typed
  report returned by the API.

## Backend API

### `GET /`

Returns a lightweight health response:

```json
{ "status": "ok" }
```

### `GET /api/healthz`

Returns the same health response and is used by the Docker Compose backend
healthcheck.

### `POST /api/analyze`

Request:

```json
{
  "repository_url": "https://github.com/owner/repository"
}
```

The response includes repository metadata, category scores, the overall score,
findings, recommendations, and optional AI narrative fields.

## Checks

Backend tests from the repository root:

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
```

Frontend checks from `frontend/`:

```bash
npm run typecheck
npm run build
```

## Configuration

The backend example is at [`backend/.env.example`](backend/.env.example).
The frontend example is at [`frontend/.env.example`](frontend/.env.example).
Never commit `.env` files or real credentials.
