.PHONY: setup test lint dev
setup:
	cd backend && python -m pip install -e '.[dev]'
	cd frontend && npm install
test:
	cd backend && python -m pytest
	cd frontend && npm test
lint:
	cd backend && ruff check .
	cd frontend && npm run lint && npm run typecheck
dev:
	docker compose up --build
