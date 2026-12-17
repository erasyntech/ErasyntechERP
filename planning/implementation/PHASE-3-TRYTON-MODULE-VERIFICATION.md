# Erasyntech ERP — Phase 3 Tryton Module Verification

**Date:** 2026-12-04  
**Target Database:** `erp_dev_tryton_core` (PostgreSQL `18.6`)

---

## 1. Activated Core Module Verification (`17` Modules)

All `17` Phase 3 core modules were initialized via `trytond-admin` and verified at runtime via `trytond.pool.Pool('erp_dev_tryton_core').init()`:

- **System & User:** `ir` (`8.0.15`), `res` (`8.0.15`), `user_role` (`8.0.3`)
- **Foundation:** `country` (`8.0.0`), `currency` (`8.0.0`), `party` (`8.0.5`), `company` (`8.0.1`)
- **Product & UOM:** `product` (`8.0.2`)
- **Accounting & Finance:** `bank` (`8.0.0`), `account` (`8.0.6`), `account_product` (`8.0.1`), `account_payment` (`8.0.2`), `account_invoice` (`8.0.2`), `account_invoice_stock` (`8.0.0`)
- **Inventory & Warehouse:** `stock` (`8.0.6`), `stock_lot` (`8.0.3`), `account_stock_continental` (`8.0.0`)

## 2. Notable Native Tryton 8.0 Behaviors Observed & Verified

1. **`user_role` Model Name:** The role model is `res.role` (not `user.role`).
2. **Model Default-Open Behavior:** `party.party` has `0` `ir.model.access` rows (`PARTY_ACCESS: []`), whereas `account.account` / `account.account.type` enforce group-based restrictions (`ACCOUNT_ACCESS: [(None, True, False), ('Accounting Administration', True, True)]`).
3. **Access Control Flag:** Direct ORM calls in Python require `_check_access=True` in `Transaction().context` (which Tryton RPC/REST sets automatically) to enforce `ir.model.access`.
4. **Fiscal Year Strict Sequence:** `account.fiscalyear.move_sequence` references `ir.sequence.strict` (not `ir.sequence`).
5. **Lot-Aware Inventory Adjustment:** When `stock_lot` is active and stock is received with a `stock.lot`, `stock.inventory.line` must specify the matching `lot` and the warehouse must define `lost_found_location`.
