# Erasyntech ERP — Tryton 8.0 LTS Version & Package Lock

**Document Status:** Phase 2 Deliverable (`OQ-007` Approved)  
**Date:** 2026-12-04  
**Environment:** `D:\Erasyntech-ERP\.venv-tryton` (Isolated from `platform/` `.venv`)

---

## 1. Approved Runtime Baseline

| Component | Approved Baseline | Exact Installed Version | Support / Notes |
|---|---|---|---|
| **Python** | `3.11` | `3.11.9` | `C:\Users\Mypc\AppData\Local\Programs\Python\Python311\python.exe` |
| **Tryton Server** | `8.0 LTS` | `trytond==8.0.15` | Official 8.0 LTS series (EOL April 2031) |
| **PostgreSQL** | `18.6` (`PG-COMPAT`) | `PostgreSQL 18.6 on x86_64-windows` | Minimum supported baseline; PG 16/17 untested/unsupported |
| **PostgreSQL Driver** | `psycopg[binary,pool]>=3.1` | `psycopg==3.3.9`, `psycopg-binary==3.3.9`, `psycopg-pool==3.3.3` | Required by `trytond.backend.postgresql` |
| **Console / RPC Client** | `proteus` | `proteus==8.0.0` | Used for authenticated RPC verification |

---

## 2. Exact Locked Package Set (`tryton-dev/requirements-tryton-8.0.lock.txt`)

```text
argon2-cffi==25.1.0
argon2-cffi-bindings==26.2.0
cffi==2.1.1
defusedxml==0.7.1
Genshi==0.7.12
lxml==6.2.1
MarkupSafe==3.0.4
polib==1.2.0
proteus==8.0.0
psycopg==3.3.9
psycopg-binary==3.3.9
psycopg-pool==3.3.3
puremagic==1.30
pwdlib==0.4.2
pycparser==3.12
python-dateutil==4.0.0
python-sql==1.8.1
python-stdnum==2.2
relatorio==1.0.0
simpleeval==1.0.8
trytond==8.0.15
trytond_account==8.0.6
trytond_account_asset==8.0.0
trytond_account_invoice==8.0.2
trytond_account_invoice_stock==8.0.0
trytond_account_payment==8.0.2
trytond_account_product==8.0.1
trytond_account_stock_anglo_saxon==8.0.0
trytond_account_stock_continental==8.0.0
trytond_attendance==8.0.0
trytond_bank==8.0.0
trytond_company==8.0.1
trytond_company_work_time==8.0.0
trytond_country==8.0.0
trytond_currency==8.0.0
trytond_party==8.0.5
trytond_product==8.0.2
trytond_production==8.0.4
trytond_production_routing==8.0.0
trytond_production_work==8.0.0
trytond_production_work_timesheet==8.0.1
trytond_project==8.0.4
trytond_purchase==8.0.3
trytond_sale==8.0.5
trytond_stock==8.0.6
trytond_stock_lot==8.0.3
trytond_timesheet==8.0.0
trytond_user_role==8.0.3
typing_extensions==4.16.0
tzdata==2026.6
Werkzeug==3.1.9
```

---

## 3. Controlled Patch-Update Policy

- Pin `trytond` and all `trytond_*` modules to the **`8.0.*`** LTS series (`>=8.0,<8.1`).
- Never upgrade to `8.2.*` or `9.0.*` without a separate Project Owner `OQ-007` revision.
- Re-run `scripts/extract_tryton_deps.py` and full integration tests after any `8.0.x` patch update.
