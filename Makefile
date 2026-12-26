# PS-Trading Makefile — Common Development Commands
# Usage: make <target>

.PHONY: help dev backend frontend test lint clean

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# --- Development ---
dev: ## Start both backend and frontend in dev mode
	@echo "Starting PS-Trading development stack..."
	$(MAKE) -j2 backend frontend

backend: ## Start backend server
	cd backend && uvicorn app.main:app --reload --port 8000

frontend: ## Start frontend dev server
	cd frontend && npm run dev

# --- Testing ---
test: ## Run all tests
	cd backend && pytest ../tests/backend/ -v --tb=short
	cd frontend && npm test

test-backend: ## Run backend tests only
	cd backend && pytest ../tests/backend/ -v --tb=short

test-frontend: ## Run frontend tests only
	cd frontend && npm test

# --- Code Quality ---
lint: ## Run linters
	cd backend && ruff check .
	cd frontend && npm run lint

format: ## Format code
	cd backend && ruff format .

# --- Database ---
db-migrate: ## Generate a new migration
	cd backend && alembic revision --autogenerate -m "$(msg)"

db-upgrade: ## Apply all pending migrations
	cd backend && alembic upgrade head

db-downgrade: ## Rollback last migration
	cd backend && alembic downgrade -1

# --- Docker ---
docker-up: ## Start Docker Compose stack
	docker compose up -d

docker-down: ## Stop Docker Compose stack
	docker compose down

docker-build: ## Rebuild Docker images
	docker compose build --no-cache

# --- Setup ---
setup: ## Initial project setup
	cp .env.example .env
	cd backend && pip install -r requirements-dev.txt
	cd frontend && npm install
	@echo "Setup complete. Edit .env with your configuration."

clean: ## Clean generated files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name node_modules -prune -exec rm -rf {} + 2>/dev/null || true
