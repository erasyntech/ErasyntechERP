# Erasyntech ERP — Phase 3 Dependency & Activation Report

**Date:** 2026-12-04  
**Gate Implementation:** [dependency_gate.py](file:///d:/Erasyntech-ERP/tryton_integration/dependency_gate.py)

---

## 1. Reproducible Topological Activation Order (`17` Phase 3 Core Modules)

Validated against actual installed `tryton.cfg` metadata (`0` missing dependencies, `0` cycles):

1. `ir`
2. `res`
3. `country`
4. `currency`
5. `user_role`
6. `party`
7. `bank`
8. `company`
9. `account`
10. `product`
11. `account_payment`
12. `account_product`
13. `stock`
14. `account_invoice`
15. `account_stock_continental`
16. `stock_lot`
17. `account_invoice_stock`

## 2. Fail-Closed Gate Verification

- **Missing Dependency Rejection:** `resolve_activation_order(["account"], catalog)` raises `DependencyGateError("Missing mandatory dependency ...")` (`PASSED`).
- **Version Mismatch Rejection:** `resolve_activation_order(["ir"], catalog, required_series="8.2")` raises `DependencyGateError("Incompatible Tryton version ...")` (`PASSED`).
- **Entitlement Denial:** `verify_tenant_entitlements_fail_closed(...)` raises `DependencyGateError` when `EntitlementService.evaluate()` returns `allowed=False` (`PASSED`).
