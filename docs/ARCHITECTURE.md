# Architecture — Milestone 1 Baseline

## Boundaries

### API / identity
FastAPI owns HTTP APIs, JWT authentication, user identity, and candidate profile access. Password hashes live only on the `users` table. Eligibility agents will receive a user/candidate identifier and a sanitized candidate profile, never authentication credentials.

### Structured data
PostgreSQL is the source of truth for users, profiles, sources, postings, watchlists, notification history, and extraction evaluation data. Alembic owns schema changes.

### Source ingestion
Each government source has a YAML definition. A `BaseScraper` refuses to run unless the source is explicitly enabled and its legal review is approved. Milestone 2 adds the generic HTTP/HTML/PDF ingestion implementation.

### Agent layer
LangGraph owns orchestration. The initial graph establishes four specialist roles:
- router;
- retrieval agent;
- eligibility agent;
- critic agent.

The current nodes are intentionally non-LLM stubs. This proves routing/state contracts without pretending RAG or eligibility exists before the data pipeline is ready. Later milestones replace the stubs with LangChain tools, local model calls, deterministic eligibility rules, and grounded synthesis.

### RAG / cache infrastructure
Qdrant and Redis are provisioned in Docker Compose now so later milestones do not require an infrastructure reshuffle. Qdrant is unused until indexing/retrieval is built; Redis is unused until caching/background execution is introduced.

### Local model
Ollama is an optional Compose profile. It is deliberately not required to boot Milestone 1 because authentication/schema development should not depend on a local LLM being present.

## Intended agent flow
`candidate -> FastAPI -> LangGraph router -> retrieval/eligibility specialist -> critic -> grounded response`

Eligibility will be deterministic-first: age, category relaxation, dates, domicile and normalized qualifications are evaluated with explicit rules. LLMs are used for extraction, fuzzy terminology matching, routing, and explanation — not as the sole authority on whether someone can apply.
