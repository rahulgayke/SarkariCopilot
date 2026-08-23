.PHONY: setup up down migrate seed test lint format tree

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

down:
	docker compose down

tree:
	find . -maxdepth 4 -type f | sort
