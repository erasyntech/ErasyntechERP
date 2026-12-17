# Erasyntech ERP — Verified Tryton 8.0 Module Activation DAG

**Document Status:** Verified Cycle-Free Topological Order (`GAP-001` Resolved)  
**Date:** 2026-12-04  
**Cycle Check:** `has_cycle = false` (`0` missing dependencies across `29` inspected modules)

---

## 1. Verified Topological Activation Order (Kahn's Algorithm)

Computed directly from `tryton.cfg` metadata in `.venv-tryton` by [extract_tryton_deps.py](file:///d:/Erasyntech-ERP/scripts/extract_tryton_deps.py):

1. `ir` *(Phase 2 Initialized)*
2. `res` *(Phase 2 Initialized)*
3. `country` *(Phase 2 Initialized)*
4. `currency` *(Phase 2 Initialized)*
5. `user_role`
6. `party` *(Phase 2 Initialized)*
7. `bank`
8. `company` *(Phase 2 Initialized)*
9. `account`
10. `attendance`
11. `company_work_time`
12. `product`
13. `account_payment`
14. `timesheet`
15. `account_product`
16. `stock`
17. `project`
18. `account_invoice`
19. `account_stock_continental`
20. `production`
21. `stock_lot`
22. `account_asset`
23. `account_invoice_stock`
24. `production_routing`
25. `account_stock_anglo_saxon`
26. `purchase`
27. `sale`
28. `production_work`
29. `production_work_timesheet`

---

## 2. Refuted Legacy Claims

- **`stock_account` (`GAP-009`):** Confirmed absent; replaced by `account_stock_continental` / `account_stock_anglo_saxon`.
- **`product` → `stock` cycle:** Refuted (`product` depends only on `company`, `ir`, `res`).
- **`currency` → `company` cycle:** Refuted (`currency` depends only on `ir`, `res`; `company` depends on `currency`).
- **`timesheet` → `project` cycle:** Refuted (`timesheet` depends on `company`, `company_work_time`, `ir`, `res`; `project` depends on `timesheet`).
