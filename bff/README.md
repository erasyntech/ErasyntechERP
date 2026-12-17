# Erasyntech BFF (`erasyntech-bff`)

FastAPI backend-for-frontend. Canonical import package: `erasyntech_bff`.

## Install (supported Python: 3.11 only — D5)

Internal packages are never published; install editable from this repo in dependency order:

```bash
python3.11 -m venv .venv
.venv/bin/pip install -e ./platform -e ./tryton_integration -e ./bff[dev]
```

Optional ASGI server: `pip install -e ./bff[server]` (uvicorn; D6).

Dependency lockfiles with hashes are pending the separate AUTH-2 authorization
(see `planning/implementation/PHASE-7-MASTER-REMEDIATION-AND-CLOSURE-REPORT.md`) —
do not edit pins here by hand; ranges live in `pyproject.toml` (D3).

## Run / test

- Serve: `uvicorn erasyntech_bff.app:app` (with `[server]` extra installed).
- Tests: `python -m pytest bff/tests` from the repo root after editable installs.
- Environment: see `.env.example` (names/placeholders only, never secrets).

Tryton-bound tests additionally need a provisioned disposable Tryton
environment in CI (see spec §7.4); locally they skip when the git-ignored
`tryton-dev/trytond.conf` fixture is absent.
