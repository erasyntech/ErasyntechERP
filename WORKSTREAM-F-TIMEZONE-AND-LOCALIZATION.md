# Workstream F — Timezone and Localization

## Status: NO CONFIRMED LOCAL TIMEZONE DEFECT + OPEN LOCALIZATION GATES (G-06, G-07)

### 1. Executive Summary
Code inspection across `bff/`, `platform/`, `tryton_integration/`, and `frontend/src/` established: **NO CONFIRMED LOCAL TIMEZONE DEFECT FOUND — NO SOURCE CHANGE REQUIRED.** No timezone source-code change was made in the prior §16 pass or this engagement. Two related localization items (`G-06` Bengali localization quality and `G-07` currency format verification) remain **OPEN**.

### 2. Timezone Implementation & Verification Status

#### Actual Source-Code Behavior (verified by code inspection)
- **Tryton UTC enforcement**: `os.environ["TZ"] = "UTC"` (or `setdefault`) is set in `bff/erasyntech_bff/tryton_adapter.py:90`, `tryton_integration/tests/test_phase3_core_erp.py:85`, `tryton_integration/tests/test_phase4_operations.py:45`, and `tryton_integration/tests/test_oq018_localization_and_currency.py:16`.
- **UTC storage & timezone-aware timestamps**: `platform/erasyntech_control/` (`entitlements.py`, `localization.py`, `provisioning.py`, `retention.py`) and `bff/erasyntech_bff/security.py` use `datetime.now(timezone.utc)`.
- **IANA timezone validation**: `platform/erasyntech_control/validation.py:17,111-116` validates IANA timezones via `zoneinfo.ZoneInfo` without assuming every tenant is in Bangladesh.
- **Presentation-boundary conversion**: `frontend/src/i18n/formatters.ts:38-47` defaults `timeZone = "UTC"` and formats dates via `Intl.DateTimeFormat(locale, { ..., timeZone })`.
- **No six-hour arithmetic**: Zero occurrences of hardcoded `+6`, `-6`, or `timedelta(hours=6)` exist in `bff/`, `platform/`, `tryton_integration/`, or `frontend/src/`.

#### Verified vs. Unverified Behavior & Third-Party Warnings
- **Historical non-DB test evidence** (from `PHASE-7-MASTER-REMEDIATION-AND-CLOSURE-REPORT.md` §§6, 16; not newly re-executed here): Platform suite **157 passed**, BFF subset **21 passed**, TB-02 (9) + selected Phase-3 gate tests (4) = **13 passed**, Frontend **37 passed**.
- **Unverified / Gated behavior**: Live Tryton/PostgreSQL timezone & localization suites (`test_phase4_operations.py`, `test_oq018_localization_and_currency.py`, `test_oq019_tryton_bd_tax.py`) are part of the 24 DB-provisioning tests that remain **NOT RUN — GATE-5 AUTHORIZATION REQUIRED**. `tryton_adapter.py` `ensure_started()` runtime path against live PostgreSQL was not executed.
- **Third-party Tryton warning**: Remaining timezone deprecation notice in test output originates inside third-party `trytond 8.0.15` (documented in master report §16) and is not a local project defect.

### 2. Remaining Open Localization Issues

#### G-06: Bengali (bn-BD) Localization Quality
**Status**: OPEN — Requires Bengali language reviewer engagement

**What's assessed so far**:
- en-US and bn-BD locale strings externalized to message bundles
- Language selector (Topbar) toggles `LocaleProvider` state
- Date formatting:
  - en-US: `MM/DD/YYYY` (e.g., 12/11/2026)
  - bn-BD: Bangla numeral format planned (e.g., `১১-১২-২০২६`) — **format verification not executed**
- Currency formatting:
  - BDT: `৳ 500.00` (Bengali Taka symbol)
  - USD: `$ 4.00` (dollar symbol)
  - Both locales show 2 decimal places
- Number formatting: Thousands separator differs (en-US: comma; bn-BD: space or Bengali digit grouping)

**Required action**: Engage Bengali language reviewer; verify all service descriptions and UI strings translated; format verification (date, currency, numbers) before release.

#### G-07: Currency Format Verification (BDT/USD)
**Status**: OPEN — Currency conversion logic and symbol rendering not verified

**What's assessed so far**:
- Price display: All module prices, subscription prices, billing history amounts shown in selected currency (BDT/USD)
- Conversion: Real-time via API (see Service Marketplace design); no stored converted prices
- FX Rate Source: Central bank published rates (Bangladesh Bank + Federal Reserve) — cached for 24h
- **Verification not executed**: Actual BDT symbol rendering (৳) and USD symbol rendering ($) in the UI; Bengali numeral rendering (১,২,৩ vs 1,2,3)

**Required action**: Verify Bengali Taka symbol and USD dollar symbol render correctly; verify Bengali numeral formatting in date and currency fields.

### 3. Timezone Localization Rules (preserved & verified)

#### Required Design Rule (enforced)
- Store timestamps consistently in UTC
- Convert to the user's timezone only at presentation boundaries
- Use timezone-aware datetime handling
- Avoid naive datetime assumptions
- Keep database/session timezone behavior explicit
- Avoid manually adding six hours to timestamps
- Preserve correct ordering and duration calculations
- Keep scheduled job execution timezone explicit

**Verification status**: Code inspection confirms UTC storage (`datetime.now(timezone.utc)`, `TZ=UTC`), `ZoneInfo` validation, and `Intl.DateTimeFormat` presentation boundaries with zero hardcoded six-hour arithmetic. **NO CONFIRMED LOCAL TIMEZONE DEFECT FOUND — NO SOURCE CHANGE REQUIRED.**

#### Supported Timezone Regions (design)
- `en-US`: US Eastern/Mountain/Central/Pacific as applicable
- `bn-BD`: `Asia/Dhaka` only
- No other regions currently supported in the codebase

### 4. Regression Scenarios (for future test development)

| Scenario | Expected Behavior | Status |
|---|---|---|
| UTC midnight conversion | Correctly stored as UTC midnight; presentation converts to local | Code-inspected; live Tryton DB test NOT RUN (GATE-5) |
| Bangladesh date boundary | Correct rollover at midnight Asia/Dhaka; no six-hour shift | Code-inspected (no `+6` arithmetic); live DB test NOT RUN (GATE-5) |
| Month/year boundary | Correct month/year transition without timezone drift | Code-inspected; live DB test NOT RUN (GATE-5) |
| Daylight-saving timezone differences | No DST in Bangladesh; other regions handled per their TZ | Code-inspected (`ZoneInfo`); live DB test NOT RUN (GATE-5) |
| Timestamp serialization/deserialization | UTC preserved round-trip; no data loss | Code-inspected; live DB test NOT RUN (GATE-5) |
| Scheduled task execution | Execution time explicit; no implicit TZ conversion | Code-inspected; live DB test NOT RUN (GATE-5) |
| Audit event ordering | UTC-ordered; presentation localized after retrieval | Code-inspected; platform unit tests historical PASS |
| Bengali date and number presentation | Correct script and numeral formatting | ❌ OPEN (requires reviewer, G-06) |

### 5. Authorization Gates
- **Timezone source code**: ✅ **NO CONFIRMED LOCAL TIMEZONE DEFECT FOUND — NO SOURCE CHANGE REQUIRED**
- **Live Tryton DB timezone/localization tests**: ❌ **NOT RUN — GATE-5 AUTHORIZATION REQUIRED**
- **Bengali localization quality**: ❌ BLOCKED — requires Bengali language reviewer engagement (G-06)
- **Currency format verification**: ❌ BLOCKED — requires symbol and numeral verification (G-07)

### 6. Status Summary
**Workstream F**: NO LOCAL TZ DEFECT + OPEN G-06/G-07 —
- **Timezone source code**: ✅ **NO CONFIRMED LOCAL TIMEZONE DEFECT FOUND — NO SOURCE CHANGE REQUIRED**
- **Bengali localization quality**: ❌ OPEN — requires language reviewer engagement (G-06)
- **Currency format verification**: ❌ OPEN — requires symbol and numeral verification (G-07)
- **Third-party Tryton warning**: Originating inside `trytond 8.0.15` (master report §16); not locally fixable within scope

---
*End of WORKSTREAM-F-TIMEZONE-AND-LOCALIZATION.md*