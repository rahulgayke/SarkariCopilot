.PHONY: setup up down migrate seed test lint format tree ingest-list ingest

setup:
	cp -n .env.example .env || true

up:
	docker compose up --build -d postgres redis qdrant api

up-llm:
	docker compose --profile llm up --build -d

migrate:
	docker compose exec api alembic upgrade head

seed:
	docker compose exec api python -m app.db.seed

test:
	docker compose exec api pytest -q

lint:
	docker compose exec api ruff check .

format:
	docker compose exec api ruff format .

ingest-list:
	docker compose exec api python -m app.ingestion.cli list

# Example: make ingest SOURCE=upsc LIMIT=10
# The command intentionally fails unless the source YAML is enabled and legal review is approved.
ingest:
	docker compose exec api python -m app.ingestion.cli run --source $(SOURCE) $(if $(LIMIT),--limit $(LIMIT),)

down:
	docker compose down

tree:
	find . -maxdepth 4 -type f | sort
