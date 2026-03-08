.PHONY: up down seed test lint build backfill

up:
	docker compose up -d

down:
	docker compose down

seed:
	docker compose exec backend python -m app.seed --count 500

test:
	docker compose exec backend pytest tests/

lint:
	docker compose exec backend ruff check .

build:
	docker compose build

backfill:
	docker compose exec backend python -m app.backfill_document_owners
