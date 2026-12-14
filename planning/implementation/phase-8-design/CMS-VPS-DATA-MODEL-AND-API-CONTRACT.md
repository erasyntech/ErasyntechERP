# CMS & Hybrid VPS Data Model and API Contract Design

**Status:** DESIGN ONLY — No database migrations, no SQL schemas, no backend API implementation.  
**Phase 8 Implementation:** NOT AUTHORIZED.  
**Design Date:** 2026-12-12  

---

## 1. Entity & Relationship Specification (17 Proposed Entities)

*All entities below are **Proposed Design** residing in the Central SaaS Control Database (or a dedicated control-plane schema), never inside per-tenant ERP databases unless explicitly scoped in a future ADR.*

| # | Entity | Purpose | Important Attributes | Relationships | Ownership | Lifecycle | Access Rules |
|---|---|---|---|---|---|---|---|
| 1 | `CMSPage` | Logical public/portal page | `id`, `page_type`, `slug`, `status`, `version` (optimistic lock), `current_revision_id`, `published_revision_id`, `scheduled_publish_at`, `scheduled_unpublish_at`, `created_by` | 1:N `ContentRevision`, 1:N `PublishingWorkflow` | Platform CMS | `DRAFT -> IN_REVIEW -> APPROVED -> PUBLISHED -> ARCHIVED` | Public: `PUBLISHED` only; CMS Staff: role-scoped |
| 2 | `ContentRevision` | Immutable snapshot of page blocks | `id`, `page_id`, `revision_number`, `restored_from_revision_id` (nullable), `blocks_json`, `change_summary`, `created_by`, `created_at` | N:1 `CMSPage`, 1:N `ContentTranslation` | Platform CMS | Immutable once created | Admin/CMS Staff; Preview token holders |
| 3 | `ContentTranslation` | Locale-specific copy & SEO (`en-US`, `bn-BD`) | `id`, `revision_id`, `locale`, `title`, `excerpt`, `blocks_localized_json`, `seo_title`, `seo_description`, `og_image_asset_id`, `completeness_pct`, `translation_status` | N:1 `ContentRevision`, N:1 `MediaAsset` | Platform CMS | `MISSING -> IN_PROGRESS -> COMPLETE -> VERIFIED` | Public: `PUBLISHED` parent only; CMS Staff: edit |
| 4 | `NavigationMenu` | Header/footer/help nav trees | `id`, `location`, `items_json`, `status`, `version`, `updated_by`, `updated_at` | Links to `CMSPage` | Platform CMS | `DRAFT -> PUBLISHED -> ARCHIVED` | Public: `PUBLISHED`; Editor/Publisher: write |
| 5 | `MediaAsset` | Uploaded images/PDFs & scan metadata | `id`, `filename_safe`, `mime_type`, `byte_size`, `sha256`, `width`, `height`, `storage_key`, `alt_text_en`, `alt_text_bn`, `scan_status`, `visibility`, `uploaded_by` | Referenced by `ContentTranslation`, `VPSProduct` | Platform CMS | `PENDING -> CLEAN | QUARANTINED` | `PUBLIC` + `CLEAN`: public; `ADMIN_ONLY`: auth proxy |
| 6 | `PublishingWorkflow` | Immutable workflow transition log | `id`, `entity_type`, `entity_id`, `revision_id`, `from_state`, `to_state`, `actor_id`, `actor_role`, `decision_note`, `created_at` | N:1 `CMSPage` / `NavigationMenu` | Platform Audit | Append-only | CMS Staff read; system write |
| 7 | `VPSProduct` | Standard VPS product family | `id`, `slug`, `name_en`, `name_bn`, `summary_en`, `summary_bn`, `display_order`, `is_featured`, `status`, `version` (optimistic lock), `active_version_id` | 1:N `VPSPlanVersion` | Platform Product | `DRAFT -> PUBLISHED -> RETIRED` | Public: `PUBLISHED`; Product Mgr: write |
| 8 | `VPSPlanVersion` | Immutable versioned specs & pricing rules | `id`, `product_id`, `version_number`, `vcpu`, `ram_gb`, `storage_gb`, `storage_type`, `bandwidth_mbps`, `traffic_tb`, `os_ids`, `region_ids`, `backup_policy`, `management_tier`, `support_level`, `billing_cycles`, `pricing_rule_json`, `effective_from`, `effective_to` | N:1 `VPSProduct`, M:N `VPSAddon` | Platform Product | Immutable once `PUBLISHED` | Public: active `PUBLISHED` summary; Admin: full |
| 9 | `VPSConfigurationOption` | Allowed bounds & rules for custom builder | `id`, `option_type` (`cpu`\|`ram`\|`storage`\|`os`\|`region`\|`bandwidth`\|`backup`), `min_val`, `max_val`, `step_val`, `allowed_values_json`, `compatibility_rules_json`, `indicative_unit_rule`, `is_active` | Referenced by `VPSConfiguration` | Platform Product | `ACTIVE -> INACTIVE` | Public: active rules (without internal cost); Admin: write |
| 10 | `VPSAddon` | Optional security/monitoring/backup add-on | `id`, `code`, `name_en`, `name_bn`, `category`, `charge_type` (`RECURRING`\|`ONE_TIME`), `pricing_rule_json`, `is_active` | M:N `VPSPlanVersion`, `Quotation` | Platform Product | `ACTIVE -> INACTIVE` | Public: active add-ons; Finance/Product: write |
| 11 | `VPSRequest` | Client request for standard or custom VPS | `id`, `request_ref`, `customer_id` (mandatory), `tenant_id` (nullable for pre-ERP prospects), `submitted_by_user_id`, `request_type` (`STANDARD`\|`CUSTOM`), `status`, `version` (optimistic lock), `workload_summary`, `preferred_billing_cycle`, `cancellation_reason`, `created_at` | 1:1 `VPSConfiguration`, 1:N `Quotation` | Client + Platform Sales | `SUBMITTED -> REQUIREMENT_REVIEW -> FEASIBILITY_REVIEW -> QUOTED -> CLOSED/CANCELLED` | Client: own `session.customer_id` only; Staff: assigned/admin |
| 12 | `VPSConfiguration` | Captured hardware/OS/service parameters | `id`, `request_id`, `base_plan_version_id` (nullable), `vcpu`, `ram_gb`, `storage_gb`, `storage_type`, `os_code`, `region_preference`, `bandwidth_mbps`, `traffic_tb`, `backup_policy`, `management_tier`, `support_level`, `addon_ids_json`, `indicative_estimate_snapshot` | 1:1 `VPSRequest`, N:1 `VPSPlanVersion` | Client + Platform Sales | Immutable after submission (changes create new revision/request) | Client: own `customer_id` only; Staff: review |
| 13 | `Quotation` | Formal commercial offer for a `VPSRequest` | `id`, `quote_ref`, `request_id`, `customer_id` (mandatory), `current_revision_id`, `status`, `version` (optimistic lock), `currency` (`BDT`\|`USD`), `valid_until`, `approved_by`, `approved_at`, `sent_at`, `rejected_by`, `rejected_at`, `rejection_reason_code` | N:1 `VPSRequest`, 1:N `QuotationRevision`, 0:1 `ClientAcceptance` | Platform Sales/Finance | `DRAFT -> INTERNAL_APPROVAL -> SENT -> ACCEPTED\|REJECTED\|EXPIRED\|CANCELLED` | Client: own `SENT`/`ACCEPTED` quotes (no internal cost); Staff: role-scoped |
| 14 | `QuotationRevision` | Versioned itemized quotation pricing | `id`, `quotation_id`, `revision_number`, `line_items_json`, `internal_cost_estimate` (admin-only), `erasyntech_service_charge`, `managed_service_charge`, `addon_charges`, `one_time_setup_charge`, `recurring_amount`, `billing_cycle`, `tax_rate_pct`, `tax_amount`, `total_due`, `notes_for_client`, `created_by`, `created_at` | N:1 `Quotation` | Platform Sales/Finance | Immutable once `SENT` | Client: external fields only when `SENT`+; Finance/Sales: full |
| 15 | `ClientAcceptance` | Immutable legal/commercial acceptance proof | `id`, `quotation_id`, `quotation_revision_id`, `accepted_by_user_id`, `accepted_at`, `terms_version`, `consent_text_snapshot`, `ip_address_masked`, `user_agent` | 1:1 `Quotation`, N:1 `QuotationRevision` | Platform Audit/Legal | Immutable append-only | Client: own receipt read; Admin/Auditor: read |
| 16 | `ServiceSubscription` | Confirmed VPS service subscription record | `id`, `subscription_ref`, `customer_id` (mandatory), `tenant_id` (nullable until ERP/VPS tenant linked), `quotation_id`, `plan_version_id`, `billing_cycle`, `recurring_amount`, `currency`, `status` (`PENDING_PROVISIONING_AUTH`\|`PROVISIONING_AUTHORIZED`\|`ACTIVE`\|`SUSPENDED`\|`CANCELLED`), `next_billing_date` | N:1 `Quotation`, N:1 `VPSPlanVersion` | Platform Billing/Ops | `PENDING_PROVISIONING_AUTH -> ...` (provisioning **DESIGN ONLY**) | Client: own `session.customer_id` read; Ops/Admin: lifecycle |
| 17 | `AuditEvent` | Central immutable security & business audit | `id`, `event_type`, `actor_id`, `actor_role`, `elevation_id`, `entity_type`, `entity_id`, `customer_id`, `tenant_id`, `outcome`, `diff_summary_json`, `ip_masked`, `created_at` | Cross-cutting | Platform Security | Append-only (7-year retention) | Super Admin / Auditor read-only; no update/delete |

### 1.1 Pre-Tenant VPS Prospect Ownership (`PRE-TENANT`)
- `customer_id` (UUID in Central Control DB, created at `/portal/register`) is **mandatory** on `VPSRequest`, `Quotation`, and `ServiceSubscription`.
- `tenant_id` is **nullable** only for pre-ERP VPS prospects without an ERP tenant database.
- When a prospect converts to an ERP tenant, the Central Control DB links `tenant_id` to their existing `customer_id`, preserving all historical `VPSRequest`/`Quotation`/`ClientAcceptance` ownership.
- **Authorization Invariant:** All `/api/v1/portal/vps/*` routes authorize strictly by `session.customer_id` (never by `tenant_id`, and never trusting client-supplied `customer_id`).

---

## 2. BFF API Contract Design (Proposed Design)

*All endpoints sit behind the existing BFF (`bffFetch` in `frontend/src/lib/bff-client.ts` with `credentials: "include"` and `X-CSRF-Token` for state-changing requests). Customer routes derive `customer_id` strictly from the verified server session—never from request bodies.*

### 2.0 Standard Envelopes, DTOs, Idempotency & Optimistic Locking (`SEC-04`, `SEC-05`, `API-STD`)
- **Pagination & Filtering (`PaginatedResponse<T>`):** `{ items: T[], total: number, offset: number, limit: number }` (default `limit=25`, max `limit=100`); `sort` restricted to per-endpoint allowlists; `filter` fields validated via Pydantic.
- **Standard Error (`BffApiError`):** `{ error: string, message: string, correlation_id: string, field_errors?: [{ field: string, message: string }] }`. Standard codes: `400`/`422` (validation), `401` (unauthenticated), `403` (forbidden), `404` (not found / cross-customer IDOR mask), `409` (stale `version` or `Idempotency-Key` conflict), `415` (disallowed MIME), `503` (dependency unavailable).
- **Explicit Response DTOs (Never serialize ORM models/raw dicts):**
  - `PublicCMSPageDTO`: `slug`, `locale`, `title`, `excerpt`, `blocks`, `seo_title`, `seo_description`, `og_image_url`, `published_at`, `fallback_locale_used`.
  - `ClientVPSRequestDTO` & `ClientQuotationDTO`: client-safe fields only; **explicitly excludes** `internal_cost_estimate`, internal margin, supplier cost, and internal feasibility notes.
  - `AdminQuotationDTO` & `InternalPricingDTO`: restricted to `VPS_TECH_REVIEWER`, `VPS_QUOTER`, `FINANCE_APPROVER`, `SUPER_ADMIN`.
- **Idempotency (`Idempotency-Key`):** Required UUIDv4 header on `POST /api/v1/portal/vps/requests` and `POST /api/v1/portal/vps/quotations/{id}/accept`. Key scope `(actor_id, endpoint, idempotency_key)` retained for `24 hours`; exact replay returns the stored response; payload mismatch returns `409 Conflict`.
- **Optimistic Locking (`version`):** All `PUT`/`PATCH` and workflow transitions on `CMSPage`, `VPSProduct`, `VPSRequest`, and `Quotation` require `expected_version`; mismatch returns `409 Conflict`.

### 2.1 Public Delivery Endpoints (No Auth; Published Only)
- `GET /api/v1/public/cms/pages/{slug}?locale=en-US|bn-BD` — Returns `PUBLISHED` page (`PublicCMSPageDTO`) + active `ContentTranslation` (with `en-US` fallback flag if `bn-BD` incomplete).
- `GET /api/v1/public/cms/status/{slug}` — Lightweight authoritative publication/revocation status (`{ slug, published: boolean, revoked: boolean }`, `Cache-Control: no-store`) checked by Next.js `proxy.ts` (`SEC-06`) before serving ISR/CDN-cached HTML; fails closed (`503`) if unreachable.
- `GET /api/v1/public/cms/navigation?location=public_header&locale=...` — Returns `PUBLISHED` navigation tree.
- `GET /api/v1/public/vps/catalogue?locale=...&currency=BDT|USD` — Returns `PUBLISHED` `VPSProduct` + active `VPSPlanVersion` specs and indicative rules.
- `GET /api/v1/public/vps/options?locale=...` — Returns active `VPSConfigurationOption` bounds and `VPSAddon` list.

### 2.2 Customer Portal Endpoints (Authenticated Client; Tenant/Customer Isolated)
- `POST /api/v1/portal/vps/requests` — Validate configuration against `VPSConfigurationOption`, create `VPSRequest` (`SUBMITTED`) + `VPSConfiguration`.
- `GET /api/v1/portal/vps/requests` — Paginated list of client's own `VPSRequest` records.
- `GET /api/v1/portal/vps/requests/{id}` — Request detail + linked `VPSConfiguration` + summary of sent quotations.
- `POST /api/v1/portal/vps/requests/{id}/cancel` — Client cancels request before acceptance (requires `reason_code`).
- `GET /api/v1/portal/vps/quotations/{id}` — Returns `SENT`/`ACCEPTED`/`EXPIRED` quotation (explicitly strips `internal_cost_estimate`).
- `POST /api/v1/portal/vps/quotations/{id}/accept` — Validates not expired, records `ClientAcceptance` (consent + terms + masked IP), transitions to `ACCEPTED` -> `ORDER_CONFIRMED`.
- `POST /api/v1/portal/vps/quotations/{id}/reject` — Records `reason_code` + note, transitions to `REJECTED`.
- `GET /api/v1/portal/vps/subscriptions` — Client's `ServiceSubscription` overview.

### 2.3 Admin & CMS Endpoints (Authenticated Staff + `PlatformPermission` RBAC + MFA)
- **Admin Proxy Session Check (`SEC-02`):** `GET /api/v1/admin/session?scope=cms|vps|security|superadmin` — Validates session, `mfa_verified=true`, and route-group `PlatformPermission`; returns `401` / `403` / `200` (`{ authorized, role, permissions, mfa_verified }`).
- **CMS:** `GET/POST/PUT /api/v1/admin/cms/pages`, `POST /api/v1/admin/cms/pages/{id}/submit-review`, `POST /api/v1/admin/cms/pages/{id}/approve`, `POST /api/v1/admin/cms/pages/{id}/publish` (triggers Next.js ISR revalidation), `POST /api/v1/admin/cms/pages/{id}/archive`, `POST /api/v1/admin/cms/pages/{id}/emergency-unpublish` (mandatory `reason`), `POST /api/v1/admin/cms/pages/{id}/restore-revision` (creates new `DRAFT`), `POST /api/v1/admin/cms/pages/{id}/preview-token`, `POST /api/v1/admin/cms/preview/exchange`, `DELETE /api/v1/admin/cms/pages/{id}/preview-token`.
- **Navigation, Media & Localization:** `GET/PUT /api/v1/admin/cms/navigation`, `POST /api/v1/admin/cms/media/upload-url`, `GET /api/v1/admin/cms/localization/completeness`.
- **VPS Catalogue & Rules:** `GET/POST/PUT /api/v1/admin/vps/products`, `POST /api/v1/admin/vps/products/{id}/versions`, `GET/PUT /api/v1/admin/vps/options`, `GET/POST/PUT /api/v1/admin/vps/addons`.
- **Requests & Quotations:** `GET /api/v1/admin/vps/requests`, `POST /api/v1/admin/vps/requests/{id}/transition` (`REQUIREMENT_REVIEW` / `FEASIBILITY_REVIEW`), `POST /api/v1/admin/vps/quotations`, `POST /api/v1/admin/vps/quotations/{id}/revisions`, `POST /api/v1/admin/vps/quotations/{id}/approve`, `POST /api/v1/admin/vps/quotations/{id}/send`.
- **Audit:** `GET /api/v1/admin/audit` (read-only, paginated, masked PII).
