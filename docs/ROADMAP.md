# Build Roadmap

This keeps the sequence of the supplied implementation plan but narrows state coverage to Maharashtra for the first release and keeps the product English-only until the core system is reliable.

## Milestone 1 — Foundation (implemented here)
- monorepo skeleton;
- Docker Compose for API, PostgreSQL, Redis, Qdrant, optional Ollama;
- initial Alembic schema;
- JWT + Argon2 authentication;
- per-user candidate profile;
- config-driven source registry: MPSC + selected Central sources;
- scraper legal-review gate and policy;
- LangGraph multi-agent state/routing scaffold;
- basic unit tests.

## Milestone 2 — Generic ingestion framework
- async HTTP client, retry/backoff and rate limiting;
- raw HTML/PDF archive with content hashes;
- generic listing parser driven by YAML selectors;
- first production connector (recommended: UPSC);
- deduplication/idempotency;
- connector tests with saved fixtures.

## Milestone 3 — Maharashtra connector
- map MPSC's JavaScript/network behavior;
- implement config-based connector if feasible, otherwise a custom adapter behind the same interface;
- ingest and archive MPSC notifications;
- build source health metrics.

## Milestone 4 — Extraction agent
- PDF text extraction with PyMuPDF/pdfplumber;
- OCR fallback only when required;
- strict Pydantic posting/eligibility schema;
- source-specific extraction prompts;
- confidence/critic review queue;
- hand-labeled evaluation set.

## Milestone 5 — RAG
- section-aware chunking;
- BGE embeddings;
- Qdrant indexing;
- BM25 + semantic hybrid retrieval;
- re-ranking;
- citation-mandatory answers.

## Milestone 6 — Eligibility agent
- deterministic age/category/domicile/date logic;
- qualification normalization/fuzzy matching;
- explanation model;
- critic gate preventing unsupported eligibility assertions.

## Milestone 7 — Candidate memory + alerts
- watchlists;
- saved/viewed posting history;
- scheduled source refresh;
- new-posting/profile matching;
- notification agent.

## Milestone 8 — Web frontend
- Next.js login/signup/profile onboarding;
- chat streaming;
- eligible/not-eligible/uncertain result cards;
- official-source citations;
- saved jobs/watchlists.

## Milestone 9 — Observability and evaluation
- agent traces;
- ingestion metrics;
- extraction/eligibility evaluation dashboards;
- failure review tooling.

## Milestone 10 — Scale
- additional Central/state sources;
- deploy production stack;
- harden privacy/security;
- multilingual design after English metrics are satisfactory.
