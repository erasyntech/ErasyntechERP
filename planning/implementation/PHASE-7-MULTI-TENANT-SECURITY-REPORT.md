# Phase 7 — Multi-Tenant Security Report

**Date:** 2026-12-04  
**Verification Suite:** `bff/tests/test_phase6_multitenant_platform.py` (`7 passed`)

---

## 1. Multi-Tenant Isolation Proof (Real PostgreSQL 18.6 + Tryton 8.0.15)

Two independent tenant databases (`alpha-mfg` and `beta-trade`) were provisioned on PostgreSQL `18.6` with distinct least-privilege roles and `PUBLIC` revoked:
1. **Cross-Database Denial**: Tenant A's PostgreSQL role failed to connect to Tenant B's database (`psycopg.OperationalError`), and vice versa.
2. **BFF Data Isolation**: `party.party` records created in Tenant A are completely invisible in Tenant B, and vice versa.
3. **Tenant Spoofing Rejection**: Tenant A admin attempting `POST /api/v1/context/tenant` for Tenant B received HTTP `403`.
4. **Authorized Multi-Tenant Switching**: Only principals with server-granted membership (`multi-ops@group.example`) can switch `Tenant A -> Tenant B` via `TenantResolver`.
5. **Concurrent Request Isolation**: 20 concurrent `ThreadPoolExecutor` BFF requests interleaved across Tenant A and Tenant B showed zero `Pool(db_name)` or session leakage.
6. **Lifecycle & Entitlement Enforcement**: Suspending Tenant B immediately blocked login (`403`); revoking `MOD-02` immediately blocked `/api/v1/sales/orders` (`403`).
7. **D-05 Compliance**: Zero HTTP provisioning routes exist in the BFF.
