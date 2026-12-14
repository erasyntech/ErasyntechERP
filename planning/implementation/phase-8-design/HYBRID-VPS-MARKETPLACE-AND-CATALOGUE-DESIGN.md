# Hybrid VPS Marketplace, Catalogue, Configurator & Quotation Specification

**Status:** DESIGN ONLY — No implementation, no database migrations, no real VPS provisioning, no payment gateway integration.  
**Phase 8 Implementation:** NOT AUTHORIZED.  
**Design Date:** 2026-12-12  

---

## 1. Hybrid VPS Marketplace Architecture (Proposed Design)

### 1.1 Approved Direction vs. Existing Baseline
- **Existing Implemented Behavior:** No VPS catalogue, configurator, or quotation backend exists in `bff/` or `platform/`. `frontend/` has `PublicShell`, `AppShell`, `AuthContext`, and `Custom Solutions` (`/services`).
- **Existing Approved Architecture:** Database-per-tenant (ADR-002), Central Control Database (CCD), BFF as sole API boundary, no payment gateway configured (`G-05`).
- **Proposed Hybrid VPS Model:**
  1. **Standard VPS Packages:** CMS-editable `VPSProduct` + versioned `VPSPlanVersion` items rendered dynamically on `/vps`, `/vps/compare`, and `/vps/plans/[slug]`.
  2. **Custom VPS Configurator:** Guided client configurator starting from a standard package or custom baseline, validated against `VPSConfigurationOption` rules.
  3. **Quotation-Based Custom VPS Sales:** All custom configurations (and standard package requests if self-serve checkout is disabled) enter a formal 10-stage Quotation & Approval workflow.
  4. **Client Service Request & Subscription Management:** Clients track requests, review/accept/reject quotations, and view active `ServiceSubscription` records (with provisioning authorization & activation strictly **DESIGN ONLY**).

---

## 2. Standard VPS Product Catalogue (Proposed Design)

### 2.1 Configurable Package Attributes (`VPSProduct` / `VPSPlanVersion`)
Every standard VPS package is managed in the CMS / Admin VPS Package Manager (never hardcoded in React components) and exposes:
- **Compute & Storage:** `vcpu_count`, `ram_gb`, `storage_gb`, `storage_type` (`NVMe` | `SSD`)
- **Network:** `bandwidth_mbps` (or port speed), `monthly_traffic_tb` (or unmetered policy)
- **Platform & Placement:** `supported_os_ids` (e.g., Ubuntu LTS, Debian, Rocky Linux), `region_ids` (data center region choices)
- **Resilience & Operations:** `backup_policy` (None / Daily Snapshot / Daily + Offsite), `management_tier` (`MANAGED` | `UNMANAGED`), `support_level` (`STANDARD` | `BUSINESS` | `PRIORITY_24X7`)
- **Commercial:** `billing_cycles` (`MONTHLY` | `ANNUAL`), `setup_charge_rule`, `optional_addon_ids` (e.g., managed firewall, monitoring, extra snapshots, dedicated IP)

### 2.2 Package Revisions & Pricing History
- Editing a published package's technical specs or pricing rules **creates a new immutable `VPSPlanVersion`** (`version_number` incremented, `effective_from`, `effective_to`).
- Existing `Quotation` and `ServiceSubscription` records remain pinned to the exact `plan_version_id` under which they were quoted/confirmed—preventing retroactive spec or price drift.
- Every pricing or spec revision is recorded in `AuditEvent` with `actor_id`, `change_reason`, and before/after diff.

---

## 3. Custom VPS Configurator Workflow (Proposed Design)

### 3.1 Client Configuration Steps
1. **Baseline Selection:** Choose a Standard VPS package to customize, or start a Custom Configuration.
2. **Compute & Storage:** Select `vCPU`, `RAM (GB)`, and `SSD/NVMe Storage (GB)` within admin-configured `VPSConfigurationOption` bounds and step increments.
3. **Operating System:** Select from approved OS templates.
4. **Region Preference:** Select preferred data center region (marked as *Preference — confirmed during technical feasibility review*).
5. **Bandwidth & Backups:** Specify bandwidth/monthly traffic tier and backup retention frequency.
6. **Management Tier:** Choose `Managed` (OS patching, monitoring, incident response) or `Unmanaged` (root/SSH infrastructure only).
7. **Security, Monitoring & Support Add-ons:** Toggle optional `VPSAddon` items (DDoS protection, WAF/firewall, 24/7 monitoring, dedicated IP, priority SLA).
8. **Review & Submit for Quotation:** Review configuration summary + disclaimer, complete quotation request form, and submit.

### 3.2 Mandatory Configurator Guardrails
- **No Unverified Availability Promises:** Never display live hypervisor/rack stock counts or promise instant activation.
- **No Invented Real-Time Server Pricing:** Do not fabricate live vendor/cloud spot prices.
- **Indicative Estimate vs. Approved Quotation:** Any estimate shown in the configurator is labeled *"Indicative Estimate — Not a Binding Offer"* and is computed strictly from admin-approved `VPSConfigurationOption` / `VPSAddon` rules.

---

## 4. Quotation and Client Workflow (Proposed Design)

### 4.1 10-Stage Lifecycle
```
1. Client Request (SUBMITTED)
   → 2. Requirement Review (REQUIREMENT_REVIEW)
   → 3. Technical Feasibility Review (FEASIBILITY_REVIEW)
   → 4. Quotation Draft (QUOTATION_DRAFT)
   → 5. Internal Approval (INTERNAL_APPROVAL)
   → 6. Quotation Sent (QUOTATION_SENT)
   → 7. Client Acceptance / Rejection (ACCEPTED | REJECTED | EXPIRED)
   → 8. Order Confirmation (ORDER_CONFIRMED)
   → 9. Provisioning Authorization (PROVISIONING_AUTHORIZED — DESIGN ONLY)
   → 10. Service Activation (ACTIVE — DESIGN ONLY)
```

### 4.2 Lifecycle Controls & Rules
- **Quotation Expiry:** Every `Quotation` has an explicit `valid_until` timestamp (default e.g. 14 days, configurable via `VPS-OD-02`). Expired quotations cannot be accepted; client may request a re-quote.
- **Revision History & Optimistic Locking (`SEC-05`):** Modifying a sent quotation creates a new `QuotationRevision` (`revision_number = 1, 2, ...`), marks prior revisions `SUPERSEDED`, and preserves full diff history. `VPSRequest`, `VPSProduct`, and `Quotation` enforce optimistic-locking `version` checks (`409 Conflict` on stale updates).
- **Idempotency & Pre-Tenant Ownership (`SEC-05`, `PRE-TENANT`):** `POST /api/v1/portal/vps/requests` and `POST /api/v1/portal/vps/quotations/{id}/accept` require an `Idempotency-Key` header. `customer_id` is mandatory and derived from the server session; `tenant_id` is nullable for pre-ERP VPS prospects. Client endpoints return `ClientQuotationDTO` / `ClientVPSRequestDTO`, which strip `internal_cost_estimate` and internal margins (`SEC-04`).
- **Currency & Tax Fields:** Quotations specify `currency` (`BDT` | `USD`), `subtotal_recurring`, `subtotal_one_time`, `tax_rate_pct`, `tax_amount`, `discount_amount`, and `total_due`. Tax rules remain configurable (never hardcoded to a single jurisdiction).
- **One-Time & Recurring Charges:** Clearly separates `one_time_setup_charge` from `recurring_amount` (`MONTHLY` or `ANNUAL` billing cycle).
- **Client Acceptance Evidence (`ClientAcceptance`):** Records `accepted_by_user_id`, `accepted_at` (UTC), `quotation_revision_id`, `terms_version`, `consent_text_snapshot`, `ip_address` (masked/logged per privacy policy), and `user_agent` as immutable acceptance proof.
- **Approval Permissions:**
  - `Quotation Draft` -> `Internal Approval` requires `VPS_QUOTER` / `SALES_OPERATOR`; `Internal Approval` -> `Quotation Sent` requires `QUOTATION_APPROVER` / `FINANCE_ADMIN` (or `SUPER_ADMIN`) when value/discount exceeds threshold.
  - `Provisioning Authorization` (design-only gate) requires `Order Confirmation` + `PROVISIONING_APPROVER` sign-off.
- **Cancellation & Rejection Reasons:** Both client rejection and internal cancellation require a structured `reason_code` + optional free-text note, logged in `AuditEvent`.

---

## 5. Flexible Pricing Framework (Proposed Design)

All pricing components are modeled as separate, configurable line-item rules—**no selling prices are invented or hardcoded**:

| Component | Charge Type | Purpose |
|---|---|---|
| `infrastructure_cost_estimate` | Internal only (hidden from client) | Estimated underlying compute/storage/network cost for margin & feasibility review |
| `erasyntech_service_charge` | Recurring (Monthly / Annual) | Base platform & service fee |
| `managed_service_charge` | Recurring (Monthly / Annual) | Applied when `management_tier = MANAGED` |
| `backup_addon_charge` | Recurring (Monthly / Annual) | Snapshot/offsite backup storage & retention |
| `monitoring_security_charge` | Recurring (Monthly / Annual) | Monitoring, firewall, or compliance add-ons |
| `one_time_setup_charge` | One-Time | Initial OS/hardening/onboarding setup fee |
| `tax_and_adjustments` | Configurable | Regional VAT/tax rate & approved manual discount |

- **Pricing Change Audit:** Any change to base rules, add-on rates, or quotation margins requires internal approval and writes an immutable `AuditEvent`.

---

## 6. Decisions Requiring Project Owner Approval (OPEN)

| ID | Decision | Options | Status |
|---|---|---|---|
| `VPS-OD-01` | Standard package checkout mode | Quotation-only for all VPS vs. direct order confirmation for standard packages (without payment gateway) | **OPEN** |
| `VPS-OD-02` | Quotation default validity window | 7 days vs. 14 days vs. 30 days | **OPEN** |
| `VPS-OD-03` | Dual-approval threshold | Require `FINANCE_APPROVER` sign-off on all quotations vs. only above a configured BDT/USD threshold or discount % | **OPEN** |
| `VPS-OD-04` | Annual billing discount rule | Configurable % discount per `VPSPlanVersion` vs. global catalogue rule | **OPEN** |
