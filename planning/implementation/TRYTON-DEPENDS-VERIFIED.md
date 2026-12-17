# Erasyntech ERP — Verified Tryton 8.0 `tryton.cfg` Dependencies (`GAP-001` Resolved)

**Document Status:** **`GAP-001` RESOLVED**  
**Date:** 2026-12-04  
**Extraction Tool:** [extract_tryton_deps.py](file:///d:/Erasyntech-ERP/scripts/extract_tryton_deps.py)  
**Machine Output:** `tryton-dev/tryton_deps_verified.json` (`29` modules inspected, `0` missing dependencies, `has_cycle: false`)

> **Supersession Notice:** This document supersedes the unverified/circular entries in `planning/module-planning/TRYTON-DEPENDS-EVIDENCE-LOG.md` (which had `commit SHA pending` and false cycles `product ↔ stock`, `currency ↔ company`, `timesheet ↔ project`). Historical records are preserved untouched.

---

## 1. Machine-Extracted `tryton.cfg` Evidence (Tryton 8.0 LTS)

| Module | Package & Version | `tryton.cfg` SHA-256 (Prefix) | Mandatory `depends` | `extras_depend` (Optional) |
|---|---|---|---|---|
| `ir` | `trytond==8.0.15` | `0ec163549452e7ed...` | *(none)* | *(none)* |
| `res` | `trytond==8.0.15` | `0809d25db4f52425...` | `ir` | *(none)* |
| `country` | `trytond_country==8.0.0` | `b7e8c47820fbfb80...` | `ir`, `res` | *(none)* |
| `currency` | `trytond_currency==8.0.0` | `85b7600790634b46...` | `ir`, `res` | *(none)* |
| `user_role` | `trytond_user_role==8.0.3` | `6e540f06ead3b73e...` | `ir`, `res` | *(none)* |
| `party` | `trytond_party==8.0.5` | `b7eb165499ef3876...` | `country`, `ir`, `res` | *(none)* |
| `bank` | `trytond_bank==8.0.0` | `18fa6e2084af68ed...` | `ir`, `party`, `currency` | *(none)* |
| `company` | `trytond_company==8.0.1` | `344e2f26c11d1490...` | `currency`, `ir`, `party`, `res` | *(none)* |
| `company_work_time` | `trytond_company_work_time==8.0.0` | `5df28afd7d8ab1ab...` | `company`, `ir` | *(none)* |
| `attendance` | `trytond_attendance==8.0.0` | `2d0729564489158c...` | `ir`, `company` | `timesheet` |
| `product` | `trytond_product==8.0.2` | `44ff0a366d7c8bb4...` | `company`, `ir`, `res` | *(none)* |
| `account` | `trytond_account==8.0.6` | `7342fca3b032b467...` | `company`, `currency`, `ir`, `party`, `res` | *(none)* |
| `account_payment` | `trytond_account_payment==8.0.2` | `621b7cb6bf36c70a...` | `account`, `company`, `currency`, `ir`, `party`, `res` | `account_dunning`, `account_invoice`, `account_statement`, `account_statement_rule` |
| `account_product` | `trytond_account_product==8.0.1` | `8d7fcf731c60e826...` | `account`, `company`, `ir`, `product` | `analytic_account` |
| `account_invoice` | `trytond_account_invoice==8.0.2` | `1ec223625b48f37c...` | `account`, `account_product`, `company`, `currency`, `ir`, `party`, `product`, `res` | `bank` |
| `stock` | `trytond_stock==8.0.6` | `85359cecd0883db9...` | `company`, `currency`, `ir`, `party`, `product`, `res` | *(none)* |
| `stock_lot` | `trytond_stock_lot==8.0.3` | `8b60ace0a634919e...` | `ir`, `product`, `stock` | `sale_supply_drop_shipment`, `stock_split` |
| `account_invoice_stock` | `trytond_account_invoice_stock==8.0.0` | `0d2412ce88ccb577...` | `account_invoice`, `stock`, `ir`, `product` | *(none)* |
| `account_stock_continental` | `trytond_account_stock_continental==8.0.0` | `21d19b643c6724b0...` | `account`, `account_product`, `ir`, `product`, `res`, `stock` | *(none)* |
| `account_stock_anglo_saxon` | `trytond_account_stock_anglo_saxon==8.0.0` | `54e6d4ae19efb7f1...` | `account`, `account_invoice`, `account_invoice_stock`, `account_product`, `account_stock_continental`, `ir`, `res` | *(none)* |
| `account_asset` | `trytond_account_asset==8.0.0` | `445486b8c947a081...` | `ir`, `res`, `account`, `account_product`, `product`, `account_invoice` | `purchase` |
| `purchase` | `trytond_purchase==8.0.3` | `b47a4aec0498f4fe...` | `account`, `account_invoice`, `account_invoice_stock`, `account_product`, `company`, `currency`, `ir`, `party`, `product`, `res`, `stock` | *(none)* |
| `sale` | `trytond_sale==8.0.5` | `294d2ca6e48cf910...` | `account`, `account_invoice`, `account_invoice_stock`, `account_product`, `company`, `country`, `currency`, `ir`, `party`, `product`, `res`, `stock` | *(none)* |
| `production` | `trytond_production==8.0.4` | `758f4bd98eaa470f...` | `company`, `ir`, `product`, `res`, `stock` | `stock_lot` |
| `production_routing` | `trytond_production_routing==8.0.0` | `b3d9a04522d67674...` | `ir`, `production` | `stock_supply_production` |
| `production_work` | `trytond_production_work==8.0.0` | `4d33d6695271286f...` | `company`, `ir`, `product`, `production`, `production_routing`, `stock` | *(none)* |
| `timesheet` | `trytond_timesheet==8.0.0` | `a0aaa29731bfec20...` | `company`, `company_work_time`, `ir`, `res` | *(none)* |
| `production_work_timesheet` | `trytond_production_work_timesheet==8.0.1` | `3982f20673238ab6...` | `ir`, `production_routing`, `production_work`, `timesheet` | `timesheet_cost` |
| `project` | `trytond_project==8.0.4` | `da1ee34264807763...` | `company`, `company_work_time`, `ir`, `party`, `timesheet` | *(none)* |
