# ERASYNTECH-MFA-OWNER-POLICY-DECISIONS

**Task:** `ERASYNTECH-MFA-FINAL-CLOSURE-03` (Task C)  
**Date:** 2026-12-27  
**Mode:** Owner-Approved MFA Reset & Break-Glass Policy (`ERASYNTECH-MFA-FINAL-ALL-PASS-01`)

---

## Decision C1 — `platform_operator` MFA Reset Scope

**Status:** **`APPROVED`** (Owner approved 2026-12-27)

### Current Behavior (Fail-Closed Default)
`platform_operator` **cannot** reset:
- `super_admin`
- another `platform_operator`
- any CMS platform role (`cms_author`, `cms_editor`, `cms_reviewer`, `cms_publisher`)
- any cross-tenant account (`actor_tenant_id not in target_tenant_ids`)
- itself (`self_reset_forbidden`)

`platform_operator` **can** currently reset non-peer tenant-scoped accounts (`tenant_admin`, `inqilab_manager`, `inqilab_read_only`, `erp_operator`, `read_only_viewer`, `customer_user`) **within the operator's active tenant context**.

### Security Implications
- Keeping `cms_*` forbidden preserves `SEC-01` isolation between tenant-scoped ERP roles and platform CMS roles ([platform_permissions.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/platform_permissions.py)).
- Allowing `platform_operator` to reset `cms_*` accounts would widen blast radius from tenant operations into public website publishing governance.

### Operational Implications
- If a `cms_author`, `cms_editor`, `cms_reviewer`, or `cms_publisher` loses both TOTP and recovery codes, a **separate MFA-verified `super_admin`** must perform the reset.

### Recommended Fail-Closed Policy
- **Keep current behavior:** `platform_operator` remains forbidden from resetting `cms_*`, `super_admin`, and peer `platform_operator` accounts.

### Exact Code Locations Affected If Future Policy Change Is Approved
- [bff/erasyntech_bff/mfa.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/mfa.py): `_PLATFORM_OPERATOR_FORBIDDEN_TARGETS` and `authorize_mfa_reset(...)`.
- [bff/tests/test_oq013_totp_mfa.py](file:///d:/Erasyntech-ERP/bff/tests/test_oq013_totp_mfa.py): `test_mfa_reset_governance_matrix`.

---

## Decision C2 — `tenant_admin` MFA Reset Scope

**Status:** **`APPROVED`** (Owner approved 2026-12-27) — Enforced as explicit positive allowlist `_TENANT_ADMIN_ALLOWED_TARGETS` in [bff/erasyntech_bff/mfa.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/mfa.py).

### Current Behavior (Fail-Closed Default)
`tenant_admin` **can** reset the following target roles **only when `actor_tenant_id in target_tenant_ids` and `actor_subject != target_subject`**:

| Target Role | Currently Allowed for `tenant_admin`? | Genuinely Tenant-Scoped? | Risk Assessment |
|---|---|---|---|
| `inqilab_manager` | YES | YES | Low (within same tenant; forces re-enrollment + revokes sessions) |
| `inqilab_read_only` | YES | YES | Low |
| `erp_operator` | YES | YES | Low |
| `read_only_viewer` | YES | YES | Low |
| `customer_user` | YES | YES | Low |
| `super_admin` | **NO** (`403`) | NO (Platform) | Critical — properly blocked |
| `tenant_admin` | **NO** (`403`) | Peer Admin | High — properly blocked (prevents peer takeover) |
| `platform_operator` | **NO** (`403`) | Platform Ops | High — properly blocked |
| `cms_author`, `cms_editor`, `cms_reviewer`, `cms_publisher` | **NO** (`403`) | NO (Platform CMS) | High — properly blocked (`SEC-01`) |

### Cross-Tenant & Peer-Role Risks
- Cross-tenant reset is blocked (`actor_tenant_id not in target_tenant_ids` -> `cross_tenant_forbidden`).
- Peer-role (`tenant_admin` -> `tenant_admin`) and upward (`tenant_admin` -> `super_admin`/`platform_operator`) resets are blocked (`target_role_forbidden`).
- Self-reset is blocked (`self_reset_forbidden`).

### Recommended Allowlist
- **Explicitly approve the current allowlist:** `{inqilab_manager, inqilab_read_only, erp_operator, read_only_viewer, customer_user}` (same tenant only, never self).
- **Preserve requirement:** Privileged break-glass resets (`super_admin`, `tenant_admin`, `platform_operator`, `cms_*`) must be performed by a **separate MFA-verified `super_admin`**.
- **Required code location if changed:** [bff/erasyntech_bff/mfa.py](file:///d:/Erasyntech-ERP/bff/erasyntech_bff/mfa.py) (`_TENANT_ADMIN_FORBIDDEN_TARGETS` or convert to explicit allowlist `_TENANT_ADMIN_ALLOWED_TARGETS`).

---

## Dual `super_admin` Break-Glass Confirmation

**Status:** **`APPROVED`** (Owner approved 2026-12-27) — Production break-glass requires at least two independent `super_admin` accounts and offline recovery backup. (Provisioning/verification in Production remains a separate authorized operational step.)
