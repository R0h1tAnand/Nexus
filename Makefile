.PHONY: help install lint format typecheck test check demo \
        web-install web-dev web-build web-lint \
        api-dev fixtures docker-up docker-down \
        lab-up lab-destroy clean

PYTHON ?= python3

help:
	@echo "NEXUS — common developer tasks"
	@echo ""
	@echo "  make install       Install the backend in editable mode with all extras"
	@echo "  make lint          Ruff lint (src/tests/scripts)"
	@echo "  make format        Ruff format (write)"
	@echo "  make typecheck     mypy src/nexus"
	@echo "  make test          pytest with coverage"
	@echo "  make check         lint + typecheck + test (what CI runs)"
	@echo "  make demo          Run the full fixture-backed pipeline end-to-end"
	@echo "  make fixtures      Export fixtures/ -> web/public/fixtures/"
	@echo ""
	@echo "  make web-install   pnpm install in web/"
	@echo "  make web-dev       Next.js dev server (demo mode)"
	@echo "  make web-build     Next.js production build (demo mode)"
	@echo "  make web-lint      eslint + tsc --noEmit"
	@echo ""
	@echo "  make api-dev       FastAPI control API with autoreload (uvicorn)"
	@echo "  make docker-up     Full stack: neo4j + api + web"
	@echo "  make docker-down   Stop the docker-compose stack"
	@echo ""
	@echo "  make lab-up        Provision the vulnerable AD lab (vagrant, light profile)"
	@echo "  make lab-destroy   Tear the lab down"
	@echo "  make clean         Remove generated reports/runs and Python caches"

install:
	$(PYTHON) -m pip install -e ".[all]"

lint:
	ruff check src/ tests/ scripts/

format:
	ruff format src/ tests/ scripts/

typecheck:
	mypy src/nexus

test:
	pytest tests/ -v --cov=nexus --cov-report=term-missing

check: lint typecheck test

demo:
	nexus demo

fixtures:
	$(PYTHON) scripts/export_web_fixtures.py

web-install:
	cd web && pnpm install

web-dev:
	cd web && NEXT_PUBLIC_NEXUS_MODE=demo pnpm dev

web-build:
	cd web && NEXT_PUBLIC_NEXUS_MODE=demo pnpm build

web-lint:
	cd web && pnpm lint && pnpm exec next typegen && pnpm exec tsc --noEmit

api-dev:
	uvicorn nexus.api:app --reload --port 8000

docker-up:
	docker compose up --build

docker-down:
	docker compose down

lab-up:
	nexus lab up --provider vagrant --profile light

lab-destroy:
	nexus lab destroy --provider vagrant

clean:
	rm -rf fixtures/generated fixtures/reports/report-*.json fixtures/reports/report-*.html
	find . -type d -name __pycache__ -not -path "./web/*" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -not -path "./web/*" -exec rm -rf {} +
	rm -rf .mypy_cache .ruff_cache htmlcov .coverage
