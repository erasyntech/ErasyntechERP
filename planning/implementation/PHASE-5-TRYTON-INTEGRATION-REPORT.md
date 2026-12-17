# Erasyntech ERP — Phase 5 Tryton Integration Report

**Date:** 2026-12-04  
**Adapter:** [tryton_adapter.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/tryton_adapter.py)

---

## 1. Integration Summary

- **Mechanism:** In-process Python BFF `TrytonAdapter` delegating to Tryton `8.0.15` `Pool` & `Transaction` against the server-resolved tenant PostgreSQL `18.6` database (`erp_dev_tryton_core` in dev).
- **Access Enforcement:** Every transaction sets `context={'_check_access': True, 'company': company_id}` and runs under the authenticated `tryton_user_id`.
- **Serialization & Safety:** Converts `Decimal`, `date`, `datetime`, and `Many2One` relations to JSON-safe DTOs; enforces pagination bounds (`1 <= limit <= 100`, `offset >= 0`); maps `AccessError` → `403`, `TrytonException` → `422`, and suppresses raw internal tracebacks.
- **Boundary Compliance:** Frontend never accesses PostgreSQL or Tryton XML-RPC directly and never duplicates Tryton business logic.
