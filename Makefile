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
	CONTESTOPS_DB=contestops_test $(PY) -m scripts.routing_demo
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

SEED ?= 41
POPULATION ?= 40
CASE ?= healthy
METHOD ?= handbook
THROUGH ?= 3900
LAB = $(PY) -m scripts.replay_lab
.PHONY: generate replay detect reference eda evaluate measure-monitor
generate:
	$(LAB) generate --seed $(SEED) --population $(POPULATION) --case $(CASE)
replay:
	$(LAB) replay --seed $(SEED) --population $(POPULATION) --case $(CASE) --through $(THROUGH)
detect:
	$(LAB) detect --seed $(SEED) --population $(POPULATION) --case $(CASE) --through $(THROUGH) --method $(METHOD)
reference:
	$(LAB) reference
eda:
	MPLCONFIGDIR="$(CURDIR)/.cache/mpl" uv run --locked --group analysis python -m intelligence.experiments.eda
evaluate:
	$(PY) -m intelligence.evaluation.study development
	$(PY) -m intelligence.evaluation.study validation
	$(PY) -m intelligence.evaluation.study test
	$(PY) -m intelligence.evaluation.report
measure-monitor: test-db
	$(PY) -m scripts.measure_monitor

ML_TASKS = data validate eda train evaluate report predict activate rollback
.PHONY: $(addprefix ml-,$(ML_TASKS))
$(addprefix ml-,$(ML_TASKS)): ml-%:
	OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR="$(CURDIR)/.cache/mpl" uv run --locked --group ml python -m intelligence.training.cli $*
