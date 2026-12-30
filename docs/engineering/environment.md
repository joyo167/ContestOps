# Development environment

Use the [v0.1 development guide](phase-2.md) for current setup and shutdown instructions.

Phase 0A inspection on 2026-12-29. These are observed versions on the development machine. They do not select project dependencies or establish compatibility.

| System | Observation |
| --- | --- |
| Operating system | macOS 27.0 |
| Processor and architecture | Apple M2, arm64 |
| Unified memory | 8 GiB |
| Development target | MacBook Air, Apple Silicon |

| Tool | Observed version or availability |
| --- | --- |
| Git | 2.54.0 |
| GitHub CLI (`gh`) | Missing from PATH |
| Python (`python3`) | 3.13.7 |
| pip (`pip3`) | 25.2 for Python 3.13 |
| Node.js | 25.8.0 |
| npm | 11.11.0 |
| PostgreSQL client (`psql`) | 15.17 |
| Docker CLI | 29.6.1 |
| Docker Compose | v5.1.4 via both `docker compose` and `docker-compose` |
| kubectl client | v1.36.1 with Kustomize v5.8.1 |
| Azure CLI | 2.94.1 |

The unversioned `python` and `pip` commands were absent from PATH. The versioned commands were available. Git over HTTPS can operate independently of the GitHub CLI.

## Phase 1 development tools

The [setup guide](scoring-engine.md#setup) uses local CPython 3.13.7 and uv 0.11.12. The standard-library domain has no third-party runtime dependencies. Development dependencies are resolved in [uv.lock](../../uv.lock).

| Tool | Locked version | Purpose |
| --- | --- | --- |
| Pytest | 9.2.0 | Examples, parametrization and independent oracle checks |
| Hypothesis | 6.179.0 | Reproducible generated cases and shrinking |
| coverage.py | 7.18.1 | Line and branch measurement |
| Ruff | 0.17.8 | Lint and format checks |
| mypy | 2.5.0 | Strict static typing |

Python 3.13 was already available and supported the full tool set. Keep one minor series for local and hosted checks. Use locked installs for normal development. Review changes to the tool constraints and regenerated lock together when upgrading.

## Constraints and limits of the Phase 0A inspection

- The inspection installed no packages, created no virtual environments and started no services. The Azure CLI version check used a temporary configuration directory to avoid writing to the normal profile.
- Client versions do not verify a running database, Docker engine, Kubernetes cluster or Azure subscription. No service readiness or performance tests were run.
- Prefer small synthetic workloads and measure memory before running models alongside local services. Apple Silicon compatibility needs checking when dependencies are chosen.
- Keep personal spend at ₹0. No paid APIs or service activation. No cloud provisioning or billing changes in Phase 0A.
