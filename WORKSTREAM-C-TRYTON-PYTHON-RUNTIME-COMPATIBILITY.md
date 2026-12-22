# Workstream C — Tryton/Python Runtime Compatibility

## Status: OPEN — STATIC DEFECTS VERIFIED; RUNTIME VERIFICATION BLOCKED

### 1. Executive Summary
AUTH-6/D8 runtime re-verification remains blocked for the runtime portion, though the static portion is complete. Baseline: Tryton 8.0.15 + Python 3.11 + PostgreSQL 18.6.

### 2. Static Verification (complete, read-only)
Per `DEPENDENCY-ARCHITECTURE-TECHNICAL-BLOCKER-REVIEW.md` §8.2 (U-6):

**Evidence (verified facts, static)**:
- Method: parsed every `tryton.cfg` `depends` list from installed trytond 8.0.15 distribution (`.venv-tryton` site-packages, read-only file inspection; identical module set in `.venv-tryton-linux`)
- Compared token sets against 20 EVD rows from `TRYTON-DEPENDS-EVIDENCE-LOG.md` (collected at tag 8.2.4 per its `:15-16`)
- **Raw identity: 0/20** — every comparable module differs textually (8.0.15 cfgs list `ir`/`res` explicitly; EVD rows never do — series format difference)
- **Normalised (strip `ir`/`res` from both sides): 3 same** (`account`, `account_payment`, `stock_lot`), **12 substantively differ**, e.g.: `bank` 8.2.4=[account, company, currency, party] vs 8.0.15=[currency, party] (+ir); `currency` 8.2.4=[company] vs 8.0.15=[] (+ir/res); `product` 8.2.4=[company, currency, party, stock] vs 8.0.15=[company] (+ir/res); `timesheet` 8.2.4=[company, party, product, project] vs 8.0.15=[company_work_time]; `sale`/`purchase` 8.0.15 add `account_invoice`, `account_invoice_stock`, `account_product` (+`country` for sale) absent from EVD; `production` 8.2.4 includes `timesheet`, 8.0.15 does not; `company` 8.0.15 adds `currency`; `account_asset`, `account_invoice`, `project`, `stock` differ likewise
- **5 EVD modules absent** from the installed 8.0.15 core set (29 modules present): `account_stock` (EVD-004), `calendar` (EVD-017), `mrp` (EVD-021), `sale_stock` (EVD-014), `sale_subscription` (EVD-019) — none appears in the tryton-dev lock either
- **API surface used by project code — verified present in 8.0.15**: `Pool`, `PoolMeta` (`pool.py`), `Transaction`, `_TransactionLockError` (`transaction.py`), `TrytonException`, `UserError` (`exceptions.py`), `AccessError` (`model/modelstorage.py`); proteus `set_trytond`/`set_xmlrpc` present (proteus 8.0.0). No project code calls 8.2-only surfaces.
- **ir.queue premise — corroborated in 8.0.15 source**: `trytond/ir/queue_.py:64` executes tasks `with without_check_access():` and `:219` pops `_check_access` from context — the TB-02/`queue_context` fail-closed wrapper premise holds identically in 8.0.15. This specific 8.2-doc-derived claim **transfers**.
- **Runtime code does not consume EVD data**: `dependency_gate.discover_installed_tryton_modules()` reads *installed* cfgs/metadata at runtime and enforces series `8.0` (`:16,181`) — packaging/runtime behaviour is therefore baseline-correct regardless of EVD staleness.

**Classification of 8.2.4 findings**:
- *Valid for 8.0.15 (statically evidenced)*: module existence for 24 shared modules, 3 normalised-identical depends sets, ir.queue access-bypass premise, all code-used API symbols above, psycopg-3 requirement direction (8.0.15 postgresql extra exists, U-8). *8.2.4-specific / non-transferable*: 12 differing depends sets, `ir`/`res` implicitness, 5 absent modules' edges, any 8.2-only API/doc claims.
- *Cannot be verified statically (needs authorized runtime fixture)*: Pool.init activation-order behaviour, `extras_depend` semantics, queue execution end-to-end (TB-02 tests already exercise this on 8.0.15 locally — their local pass is repo-evidence via test code, but CI-grade re-verification belongs to the §7.4 fixture trial), PG/Python combo matrices beyond 3.11.9/18.6.

### 3. Authorized Work (within existing authorization)
I may:
- Review existing recorded evidence (already done in U-6 analysis)
- Identify confirmed local compatibility defects (none found in already-verified areas)
- Fix defects covered by existing approval (the trytond.config import fix was already completed)
- Prepare a precise runtime verification matrix (for future authorization)
- Document expected package versions (tryton 8.0.15, proteus 8.0.0, Python 3.11.9)
- Document exact verification commands (for future authorization)
- Document compatibility risks (EVD transfer limitations, 12/15 differing depends sets)

I may NOT:
- Execute AUTH-6/D8 gated runtime re-verification until its approval is recorded
- Upgrade Tryton or Python
- Modify dependency locks
- Change migration history
- Install new packages
- Run runtime re-verification on a disposable fixture (requires GATE-5 + AUTH-6)

### 4. Runtime Verification Matrix (documentation only, for future authorization)
| Claim | 8.0.15 Static Verdict | 8.2.4 Evidence Status | Runtime Re-verification Needed |
|---|---|---|---|
| Module existence (24 shared modules) | Present | Verified (statically) | No — already confirmed by cfg inspection |
| depends sets (12 differing) | Differ after normalisation | Not transferable | Yes — F-21 applicability note |
| 5 absent modules | Absent from 8.0.15 env | Unverifiable static | Yes — F-21 annotation |
| ir.queue access-bypass | Holds in 8.0.15 source | Transfers | No — already confirmed |
| API symbols (Pool, Transaction, etc.) | Present in 8.0.15 | Verified | No — already confirmed |
| Pool.init activation-order | Not statically verifiable | Needs fixture | Yes — authorized re-verification |
| extras_depend semantics | Not statically verifiable | Needs fixture | Yes — authorized re-verification |
| PG/Python combo matrices | Beyond 3.11.9/18.6 evidence | Unevidenced | Yes — authorized re-verification |

### 5. Compatibility Risks (carried forward)
| ID | Risk | Mitigation | Status |
|---|---|---|---|
| R-01 | EVD/planning depends claims cited as 8.0.15 truth | Route through F-21 verdicts + runtime `dependency_gate` (already correct-by-construction) | OPEN |
| R-02 | Module activation-order behaviour differs from 8.2.4 claims | Authorized re-verification on disposable fixture | OPEN |
| R-03 | `extras_depend` semantics differ between 8.2.4 and 8.0.15 | Authorized re-verification on disposable fixture | OPEN |
| R-04 | PG/Python combo matrix beyond 3.11.9/18.6 | Documented as unverified; no change to baseline | OPEN |

### 6. Status Summary
**Workstream C**: OPEN — Static compatibility verified (8.0.15 baseline correct for packaging; EVD transfer disproven for most rows). AUTH-6/D8 runtime re-verification blocked until separate authorization recorded. No Tryton/Python upgrades performed. No dependency locks modified. No new packages installed. Runtime verification matrix documented for future authorization.

---
*End of WORKSTREAM-C-TRYTON-PYTHON-RUNTIME-COMPATIBILITY.md*