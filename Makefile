export PLAYWRIGHT_BROWSERS_PATH := $(CURDIR)/.cache/playwright
PY = .venv/bin/python
WEB = npm --prefix apps/web
.PHONY: accounts reset-accounts worker install browsers db migrate status seed test-db test web-test contracts api web dev stop browser
install:
	uv sync --locked
	$(WEB) ci
browsers:
	apps/web/node_modules/.bin/playwright install chromium firefox webkit
db:
	sh scripts/postgres.sh start
migrate:
	$(PY) -m database.migrate
status:
	$(PY) -m database.migrate --status
seed:
	$(PY) -m database.seeds.demo
	$(PY) -m scripts.prepare
test-db: db
	$(PY) -m database.migrate --test
test:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .
	.venv/bin/mypy
	$(PY) -m coverage run -m pytest -q
	$(PY) -m coverage report
contracts:
	mkdir -p .cache
	$(PY) -c 'from apps.api.main import app;import json;print(json.dumps(app.openapi()))' > .cache/openapi.json
	$(WEB) run contracts
web-test:
	$(WEB) run lint
	$(WEB) test
	$(WEB) run build
browser:
	CONTESTOPS_DB=contestops_test $(MAKE) migrate seed reset-accounts
	$(WEB) run e2e
accounts:
	$(PY) -m scripts.accounts
reset-accounts:
	$(PY) -m scripts.accounts --reset
worker:
	$(PY) -m apps.worker.main
api:
	$(PY) -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8173 --no-access-log
web:
	$(WEB) run dev
dev: db
	$(MAKE) migrate seed accounts
	$(PY) -m scripts.console
stop:
	$(PY) -m scripts.console stop
	sh scripts/postgres.sh stop
