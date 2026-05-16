.PHONY: install web worker test smoke lint clean

install:
	cd apps/worker && python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"
	cd apps/web && npm install

web:
	cd apps/web && npm run dev

worker:
	cd apps/worker && . .venv/bin/activate && uvicorn src.api.routes:app --reload --port 8000

smoke:
	cd apps/worker && . .venv/bin/activate && python -m src.jobs.daily_run --dry-run --tickers AAPL,MSFT,NVDA,GOOGL,SPY

test:
	cd apps/worker && . .venv/bin/activate && pytest -q
	cd apps/web && npm run lint && npm run typecheck

lint:
	cd apps/worker && . .venv/bin/activate && ruff check src tests
	cd apps/web && npm run lint

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	rm -rf apps/web/.next apps/web/node_modules apps/worker/.venv
