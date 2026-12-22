# Erasyntech ERP — Phase 4 Tryton Package & Dependency Verification

**Date:** 2026-12-04  
**Source:** Machine-extracted `tryton.cfg` from `D:\Erasyntech-ERP\.venv-tryton`

---

## 1. Phase 4 Package & `tryton.cfg` Evidence (`9` Newly Activated Modules)

| Module | Package & Exact Version | `tryton.cfg` SHA-256 | Mandatory `depends` | `extras_depend` |
|---|---|---|---|---|
| `sale` | `trytond_sale==8.0.5` | `294d2ca6e48cf9104ff505d5d92780970cf5979f244e6a6140f50e489f3f6f84` | `account`, `account_invoice`, `account_invoice_stock`, `account_product`, `company`, `country`, `currency`, `ir`, `party`, `product`, `res`, `stock` | *(none)* |
| `purchase` | `trytond_purchase==8.0.3` | `b47a4aec0498f4fe4378d9f69d2c861a5a72332ba1f83ae5f8bc9ca76fe1145d` | `account`, `account_invoice`, `account_invoice_stock`, `account_product`, `company`, `currency`, `ir`, `party`, `product`, `res`, `stock` | *(none)* |
| `production` | `trytond_production==8.0.4` | `758f4bd98eaa470fe4ae844e67cdbda7b564d6f4a0cf8e6542b33f20bacce53b` | `company`, `ir`, `product`, `res`, `stock` | `stock_lot` |
| `production_routing` | `trytond_production_routing==8.0.0` | `b3d9a04522d6767488727f777588949ffeb30b17c197a1bdff421fd9d136c459` | `ir`, `production` | `stock_supply_production` |
| `production_work` | `trytond_production_work==8.0.0` | `4d33d6695271286f8b865dd8bd082de91ce3f55ff6a09faced00be9e4f9b7dc6` | `company`, `ir`, `product`, `production`, `production_routing`, `stock` | *(none)* |
| `company_work_time` | `trytond_company_work_time==8.0.0` | `5df28afd7d8ab1ab7a75f9b903c8bb48c434e97386dec4f4052f7c3373065c63` | `company`, `ir` | *(none)* |
| `timesheet` | `trytond_timesheet==8.0.0` | `a0aaa29731bfec2059dd2effa85ba296fcdece1a4879ad34f4c9659f8ff17ed9` | `company`, `company_work_time`, `ir`, `res` | *(none)* |
| `project` | `trytond_project==8.0.4` | `da1ee342648077638725cb5c7aaa1fb24f187c45971f587f33139b8f0a9f7b01` | `company`, `company_work_time`, `ir`, `party`, `timesheet` | *(none)* |
| `attendance` | `trytond_attendance==8.0.0` | `2d0729564489158cb860c3ebd933fb9cc618bdd8f6c016e01b1ca98234d7d5ee` | `ir`, `company` | `timesheet` |

## 2. DAG Order Adjustment Note

Per §6, the candidate planning sequence listed Project before Timesheet. The verified `tryton.cfg` DAG requires **`company_work_time` → `timesheet` → `project`** because `project` declares `timesheet` in its mandatory `depends`. `resolve_activation_order(PHASE3_AND_4_MODULES)` enforces this cycle-free order (`26` modules, `0` missing, `0` cycles).
