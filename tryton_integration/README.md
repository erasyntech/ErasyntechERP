# Erasyntech Tryton Integration (`erasyntech-tryton-integration`)

Tryton 8.0 integration guards for Erasyntech ERP: fail-closed dependency/
version/entitlement gate (`dependency_gate`), tenant queue-context wrapper
(`queue_context`), and ir.queue access guard (`ir_queue_guard`).

## Baseline (approved, do not change casually)

- Python **3.11** only (supported/tested)
- **trytond==8.0.15** (Tryton 8.0 LTS), **proteus==8.0.0** (tests)
- Internal package only — never published to a public index (D10)

## Install

```bash
python3.11 -m venv .venv
.venv/bin/pip install -e ./platform -e ./tryton_integration[dev]
```

Package discovery uses an explicit package list (`packages=["tryton_integration"]`
with `package-dir` mapping to this directory) — see `pyproject.toml` comment
for why (AUTH-5 proof, 2026-12-10).

## Tests

`python -m pytest tryton_integration/tests` from the repo root. Tests that
need a live Tryton database use the git-ignored local fixture at
`tryton-dev/trytond.conf` and skip when it is absent; CI provisions a
disposable environment from `trytond.conf.template` (placeholders only —
never commit a rendered conf or admin-pass file).

Supported-version statement: Python 3.11 only; other versions are untested.
