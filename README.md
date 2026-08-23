# SarkariCopilot

An English-first, agentic web application for discovering Indian government job postings and explaining candidate eligibility from official notifications.

This repository implements **Milestone 1: Foundation** of the supplied build roadmap. It intentionally does **not** claim to retrieve live jobs or determine eligibility yet; those capabilities depend on the ingestion, extraction, RAG, and deterministic rules milestones.

## Stack
- Python 3.12 + FastAPI
- LangChain + LangGraph
- PostgreSQL + async SQLAlchemy + Alembic
- Qdrant (RAG vector store; provisioned now, used later)
- Redis (cache/jobs; provisioned now, used later)
- Ollama (optional local open-source LLM profile)
- Docker Compose

## Repository layout
```text
sarkari-copilot/
├── backend/
│   ├── alembic/                 # schema migrations
│   ├── app/
│   │   ├── agents/              # LangGraph state, graph and specialist nodes
│   │   ├── api/                 # FastAPI routes/dependencies
│   │   ├── core/                # settings + JWT/password security
│   │   ├── db/                  # async DB session, models, source seed
│   │   ├── ingestion/           # source config + scraper contracts
│   │   ├── schemas/             # Pydantic API contracts
│   │   └── services/            # application services
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── configs/sources/             # MPSC + Central source YAMLs
├── docs/                        # architecture, policy, source register, roadmap
├── frontend/                    # Next.js milestone placeholder
├── docker-compose.yml
├── Makefile
└── .env.example
```

## Run Milestone 1
```bash
cp .env.example .env
# Replace JWT_SECRET_KEY before anything except disposable local testing.

docker compose up --build -d postgres redis qdrant api
docker compose exec api alembic upgrade head
docker compose exec api python -m app.db.seed
```

Open:
- API docs: http://localhost:8000/docs
- Liveness: http://localhost:8000/api/v1/health/live
- Readiness: http://localhost:8000/api/v1/health/ready

## Authentication flow
1. `POST /api/v1/auth/register` with email/password/full name.
2. `POST /api/v1/auth/token` as OAuth2 form data. Put the email in the `username` field.
3. Use `Authorization: Bearer <token>`.
4. `GET /api/v1/auth/me` returns the authenticated user only.
5. `PUT /api/v1/profile` creates or updates that user's candidate profile.

Example profile:
```json
{
  "date_of_birth": "1999-04-18",
  "category": "OBC",
  "domicile_state": "Maharashtra",
  "is_pwd": false,
  "qualifications": [
    {
      "level": "Bachelor's",
      "name": "B.E. Mechanical Engineering",
      "institution": "Example University",
      "passing_year": 2021
    }
  ],
  "experience_months": 24,
  "preferred_states": ["Maharashtra"],
  "preferred_departments": ["Railways", "Public Works"]
}
```

## Source safety
Every initial source is disabled. `BaseScraper` refuses to run a connector unless the source YAML is both `enabled: true` and `legal_review.status: approved`. See `docs/SCRAPING_POLICY.md` before implementing Milestone 2.

## Tests
```bash
docker compose exec api pytest -q
```

## Next milestone
Build the generic async ingestion framework and one end-to-end official source connector, including raw-document archival, deduplication, respectful rate limiting, and fixture-based tests.
