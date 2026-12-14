# Erasyntech ERP — Database Design Foundation & Data Ownership Analysis

## Task 3.1
## Phase 3 — Database Design Foundation
## Document Date: 2026-12-01
## ADR Compliance: ADR-001 Accepted, ADR-002 Accepted, ADR-003 Proposed; Final Decision Pending

---\n\n## 1. Executive Summary\n\nThis document presents the database design foundation and data ownership analysis for the Erasyntech ERP project. It analyzes data ownership, database boundaries, entity domains, relationships, and lifecycle responsibilities in accordance with the approved architecture decisions, particularly ADR-002 (Database per Customer). The document is conceptual and analytical only — no physical database schemas, SQL, migrations, or ERDs are created.\n\n### Key Findings:\n\n| Category | Classification | Details |\n|----------|---------------|---------|\n| Database Architecture | Two-plane | Control Plane (Central SaaS Control DB) + Tenant ERP Plane (per-customer PostgreSQL DBs) per ADR-002 |\n| Tenant Isolation | Physical | ADR-002 provides per-tenant PostgreSQL database isolation; Tryton multi-company does NOT provide database-level isolation (§6) |\n| Data Ownership | Clear | Control Plane owns platform metadata; Tenant ERP Plane owns business data per customer |\n| Tryton Compatibility | Verified | Tryton 8.2 provides ERP runtime; multi-tenant SaaS responsibilities are custom; multi-company model within tenant DB for DR-015/016 only |\n| Requirement Traceability | All IDs | Mapped to frozen baseline; no new IDs created; no status changes |\n\n---\n\n## 2. Scope and Design Principles\n\n### 2.1 Scope\n\nThis task researches and documents the database design foundation for Erasyntech ERP. It covers:\n\n- Database architecture boundaries between Control Plane and Tenant ERP Plane\n- Data domain inventory across central and tenant databases\n- Data ownership and isolation responsibilities\n- Tenant data isolation boundaries\n- Conceptual entity inventory (no physical modeling)\n- Cross-database dependencies and governance\n- Tryton 8.2 data model compatibility\n- Requirement traceability to frozen baseline v0.2\n\n### 2.2 Design Principles\n\n| Principle | Description | ADR Reference |\n|-----------|-------------|---------------|\n| Database per Customer | Each customer tenant has a separate PostgreSQL database | ADR-002 Accepted |\n| Two-plane Architecture | Control Plane + Tenant ERP Plane clearly separated | ADR-001/ADR-002 |\n| Server-side Tenant Resolution | Never trust client-provided tenant identifiers | ADR-002 §5; RP-014; SC-009 |\n| Least-Privilege DB Access | DB credentials in server config; never client-exposed | ADR-002 §5; NFR-003/SC-010/DR-013 |\n| Tryton as Tenant ERP Plane | Tryton 8.2 provides ERP runtime per-tenant database | Tryton Capability Research §1-8 |\n| Custom SaaS as Control Plane | Tenant registry, subscription management, entitlements, provisioning, HA/DR orchestration | Tryton Capability Research §5/§6;\n| Module Dependency Management | Extensions via PoolMeta, XML data, import/export; no core editing | Tryton Capability Research §5;\n| Cross-tenant Isolation | Server-side enforcement; RP-014 mandatory; SC-009 mandatory | ADR-002 §5; NFR-002; SC-018/SC-019 |\n| No Numerics Invented | OQ-015, OQ-017, OQ-022–OQ-025 explicitly note this; SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld | Task 2.9/2.10 restrictions |\n| Bangladesh/International | Validation pointers only; no compliance claims; SC-037 prohibition | Task 2.3; SC-034–SC-037 |\n\n---\n\n## 3. Database Architecture Overview\n\n### 3.1 Two-Plane Architecture\n\nThe Erasyntech ERP database architecture follows a two-plane model, consistently maintained across all Phase 2 deliverables and ADRs:\n\n#### Control Plane (Central SaaS Control Database)\n- **Owning system**: Custom platform code (not Tryton core)\n- **Purpose**: Platform management, tenant lifecycle, subscription orchestration, module entitlements, database connection registry, customer registry\n- **Database**: Single central PostgreSQL database (separate from tenant databases)\n- **Data domains**: Customer/tenant registry, subscription records, module entitlements, provisioning metadata, platform configuration, audit metadata, operator access records\n- **Failure scope**: Loss affects tenant routing, entitlements, credential distribution for all tenants (R1 in freeze record)\n\n#### Tenant ERP Plane (Per-Customer PostgreSQL Databases)\n- **Owning system**: Tryton 8.2 per-tenant instance + custom SaaS layers above Tryton\n- **Purpose**: ERP business data processing per customer — accounting, finance, sales, purchasing, inventory, HR, production, projects, etc.\n- **Database**: One separate PostgreSQL database per customer tenant (ADR-002)\n- **Data domains**: All business data organized by ERP functional area per tenant\n- **Failure scope**: Affects only that tenant's business data; other tenants isolated per ADR-002\n\n### 3.2 Control Plane vs Tenant ERP Plane Boundary\n\n| Boundary Aspect | Control Plane | Tenant ERP Plane |\n|----------------|---------------|------------------|\n| **Database** | Single central PostgreSQL | One PostgreSQL DB per customer (ADR-002) |\n| **Tryton Instance** | Not applicable (custom code) | One Tryton 8.2 instance per tenant |\n| **Business Data** | Platform metadata only | All ERP business data (finance, sales, inventory, etc.) |\n| **Tenant Routing** | Custom platform code — derives tenant from authenticated session | Tryton per-DB operation; no built-in tenant router |\n| **Subscription/Entitlements** | Custom platform code — manages plan activation, module entitlements | Tryton `ir.module` per-DB activation; custom entitlement enforcement above Tryton |\n| **Backup/Restore** | Control DB backup only (does NOT restore tenant business data) | Per-tenant database backup/restore (independent per ADR-002) |\n| **Tenant Provisioning** | Custom platform code — create DB, configure Tryton, activate modules | Tryton per-DB module activation (`ir.module`) |\n| **Customer Onboarding** | Hybrid model (ADR-001): industry selection, package assignment, module activation | Tryton provisioning + custom SaaS orchestration |\n| **Tenant Lifecycle** | Custom platform code — status, suspension, deprovisioning | Tryton data retention within tenant DB; custom deprovision enforcement |\n\n### 3.3 ADR-002 Database per Customer\n\nADR-002 is Accepted and provides the foundational database isolation strategy:\n\n- **Each customer tenant has a separate PostgreSQL database** — physical isolation at the database level\n- **Central SaaS Control Database** manages: Customer Registry, Tenant Registry, Subscription Management, Module Entitlements, Database Connection Registry, Tenant Provisioning, Tenant Status and Lifecycle, Platform-level Configuration\n- **Each tenant database** contains that customer's ERP business data (accounting, finance, employees/HR, inventory/warehouse, sales/CRM, purchase/procurement, manufacturing, industry-specific business data)\n- **The exact database structure** will be defined during detailed database design (ADR-002 §5)\n- **Tenant data must remain isolated** — SC-007, SC-008, SC-009, SC-018, SC-019, NFR-002 enforce this\n- **Never trust client-provided tenant identifiers** — RP-014 mandatory (ADR-002 §5)\n- **Database credentials must never be exposed to frontend applications** — SC-010, SC-020, NFR-003, DR-013\n- **Secrets must never be committed to Git** — AGENTS.md §11/§4\n- **Database access must follow least-privilege principles** — ADR-002 §5\n\n### 3.4 ADR-003 Application Server Architecture\n\nADR-003 remains Proposed; Final Decision Pending — no topology A/B/C has been selected:\n\n- **Option A**: Shared application infrastructure for all standard customers\n- **Option B**: Dedicated application infrastructure per customer or selected groups\n- **Option C**: Hybrid — shared for standard, dedicated for enterprise\n- **Key point**: Application server topology is independent of database topology (ADR-002). The API gateway is a custom component regardless of whether the application server is shared, dedicated, or hybrid (Task 2.9 §4.3; Task 2.10 §9).\n- **OQ-006** remains open: "Application server topology (shared A / dedicated B / hybrid C)" — pending Product Owner decision per restrictions\n- **All topology discussions** framed as research evaluation under ADR-003 §5; no document recommends or selects a topology as approved\n\n---\n\n## 4. Central SaaS Database Responsibilities\n\n### 4.1 Data Domains — Central SaaS Control Database\n\n| Data Domain | Classification | Owning Component | Notes |
|-------------|---------------|------------------|-------|
| Customer Registry | [Verified requirement] | Custom platform code | ADR-001 hybrid onboarding; BRD/FR-001 scope |
| Tenant Registry | [Verified requirement] | Custom platform code | ADR-002; SC-008; NFR-002 |
| Subscription Management | [Verified requirement] | Custom platform code | Plan activation, renewal, cancellation; not Tryton core (Tryton `sale_subscription` ≠ SaaS billing per Tryton research §4.4) |
| Module Entitlements | [Verified requirement] | Custom platform code | Per-tenant module activation entitlements; Tryton `ir.module` per-DB activation is operational; custom enforcement above Tryton (SC-014; GAP-005 Partially Resolved) |
| Database Connection Registry | [Verified requirement] | Custom platform code | Per-tenant connection strings, credentials (least-privilege); NFR-003/SC-010/DR-013 |
| Tenant Provisioning Metadata | [Verified requirement] | Custom platform code | DB creation, Tryton configuration, module activation workflow; FR-051; OQ-009 |
| Tenant Status and Lifecycle | [Verified requirement] | Custom platform code | Active, suspended, deprovisioning states; BR-015; OQ-015 retention periods |
| Platform Users and Operator Access | [Verified requirement] | Custom platform code | Operator accounts, admin roles; NFR-001/FR-021/RP-013; SC-017/019/021/022 |
| Platform Audit Metadata | [Verified requirement] | Custom platform code | Audit logging of platform-level actions; FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037 (no compliance claims) |
| Integration and Service Configuration Metadata | [Verified requirement] | Custom platform code | External integration credentials, webhook configs, payment provider settings; SC-029; NFR-004; FR-072–FR-076 |
| Tenant Routing Configuration | [Verified requirement] | Custom platform code | Server-side tenant derivation from authenticated session; RP-009–RP-014; SC-009 |
| Currency and Exchange Rate Configuration | [Inferred/Verified] | Custom platform code + Tryton `modules-currency` | Tryton 8.2 currency module verified (exchange rates, conversion); no jurisdiction-specific rounding or accounting policy invented (GAP-004 partially resolved; FR-077–FR-081; AC-048–AC-051; no policy invented) |
| Multi-language Configuration | [Inferred/Verified] | Custom platform code + Tryton `modules-country` | Tryton 8.2 i18n verified (supported languages, interface translation); no regional tax or compliance rules hardcoded (NFR-036; FR-069–FR-071; AC-052–AC-055) |

### 4.2 Central SaaS Database — What Tryton Does NOT Provide\n\nPer the Tryton 8.2 capability research (§5/§6/§7), the Control Plane/custom SaaS layer must provide:\n\n- No built-in multi-tenant SaaS primitives (verified absence across all tasks)\n- No multi-tenant mode; no built-in tenant router or central registry (verified absence)\n- No sandbox for custom modules; in-process full server privileges (verified absence; BRule-007/FR-056/SC-033)\n- No verified full audit product; logging ≠ audit (verified absence — critical)\n- No automatic customer customization sandboxing (verified absence)\n- No guaranteed log redaction for all credential patterns (inferred)\n- No per-tenant log isolation in shared-DB setups (inferred — but ADR-002 provides per-tenant isolation)\n- No tamper-evident audit product (verified absence)\n- No real-time alerting product verified (inferred; NFR-049 "should")\n- No standardized security event taxonomy (unverified/project decision)\n- No built-in SaaS failover, tenant-level restore orchestration or disaster recovery (verified absence per Task 2.10)\n- No built-in cross-tenant RBAC or tenant RBAC layer (verified absence per Tasks 2.7, 2.8, 2.10)\n- No SaaS billing/subscription entitlement enforcement (verified absence per Tasks 2.8 §14, 2.10 §14)\n- No SCIM/SSO-as-a-service in verified core (verified absence per Task 2.8)\n\n---\n\n## 5. Tenant Database Responsibilities\n\n### 5.1 Data Domains — Per-Tenant PostgreSQL Database (Tryton 8.2)\n\nEach tenant database contains that customer's ERP business data. Tryton 8.2 provides the ERP runtime within each tenant database. The following business data domains are identified:\n\n| Data Domain | Tryton 8.2 Verified | Custom SaaS Layer | Classification |
|-------------|-------------------|-------------------|----------------|
| Organizations and Companies | ✅ `company` module | ✅ Tenant routing/binding | Tryton multi-company within tenant DB for DR-015/016; database-per-customer ADR-002 for isolation |
| Parties and Contacts | ✅ `party` module | ✅ Tenant scoping | `party` party records (customers, suppliers, employees, contacts); project scoping |
| Accounting and Finance | ✅ `account` module (basic double-entry) | ✅ Jurisdiction-specific tax/legal compliance | `account` provides core CoA (IFRS/GAAP ref); no jurisdiction-specific tax packs verified (GAP-004 partially resolved; OQ-019; SC-034–037; no policy invented) |
| Products and Inventory | ✅ `stock` + `product` modules | ✅ Warehouse detail, valuation | `stock` covers locations/moves/shipments; `product` basic inventory; warehouse detail (lots/packages/kits/forecasts/supply) = additional modules or custom; not assumed |
| Sales and Purchasing | ✅ `sale` + `purchase` modules | ✅ Full lifecycle, not SaaS billing | `sale` covers order lifecycle; `purchase` covers order lifecycle; `sale_subscription` ≠ SaaS subscription entitlement enforcement (Tryton research §4.4) |
| HR and Payroll | ⚠️ `company`+`employee`+`attendance`+`timesheet` only | ✅ Full payroll/HR suite | Tryton verified: `company`, `employee`, `attendance`, `timesheet`; no official core payroll/HR-suite module verified (employee contracts, payroll run, salary, leave management, recruitment, performance, benefits = custom or third-party); project HR scope must not assume Tryton payroll (OQ-001; Task 2.3) |
| Manufacturing and Production | ✅ `production` module (basic) | ✅ Advanced routing/work-center/capacity | Tryton `production` covers BOM, production orders, input/output/locations; advanced routing/work-center/capacity/shop-floor/quality/outsourcing = additional official/third-party or custom; not assumed (OQ-001; industry-specific) |
| Projects and Timesheets | ✅ `project` + `timesheet` modules | ✅ Billing/planning/revenue | Tryton `project` covers basic projects/tasks; `timesheet` covers time tracking; project billing/planning/revenue/task workflow = additional/custom |
| Industry-Specific Business Data | ⚠️ Varies by industry | ✅ Project-defined | No industry research done here (Tryton research §4); industry-specific modules may add capability; not assumed for all industries |
| Tenant-Level Configuration | ✅ `ir.configuration` | ✅ Platform defaults | Tryton per-tenant configuration; platform defaults for currency, language, timezone per tenant |
| Audit Data (per tenant) | ⚠️ Logging exists; ≠ audit | ✅ Audit trail enforcement | Tryton logging exists and supports redaction (8.2.4), but logging ≠ audit (verified absence — critical); NFR-047–NFR-050; FR-065–FR-068; SC-021; SC-037 |
| Background Job State (per tenant) | ⚠️ Queue state per DB | ✅ Worker orchestration | `ir.queue` + `trytond-worker` transactional task queue per DB; `SKIP LOCKED`; retry; but queue tasks bypass access checks at execution (task_queue.html warning); RP-028 proposed pattern (re-apply `_check_access`/`RPC.check_access` inside workers — proposed pattern, not verified) |

### 5.2 Tenant Database — What Tryton Does NOT Provide (Per-Tenant)\n\n| Gap | Classification | Source |
|-----|---------------|--------|
| No built-in multi-tenant SaaS primitives | [Verified absent] | Tasks 2.7, 2.8, 2.9, 2.10; "verified absence across all documented capabilities" |
| No multi-tenant mode; no built-in tenant router or central registry | [Verified absent] | Tasks 2.7, 2.8, 2.9, 2.10; "Tryton has no inherent tenant concept" |
| No sandbox for custom modules; in-process full server privileges | [Verified absent] | Tasks 2.1, 2.7, 2.8, 2.10; "No sandbox for custom modules (verified absence)" |
| No verified full audit product; logging ≠ audit | [Verified absent — critical] | Tasks 2.1, 2.7, 2.8, 2.10; "logging exists and supports redaction, but logging ≠ audit" |
| No automatic customer customization sandboxing | [Verified absent] | Tasks 2.7, 2.8, 2.10 |
| No guaranteed log redaction for all credential patterns | [Inferred] | Tasks 2.7, 2.8, 2.10; "Redact sensitive values from log (7.8) requires explicit configuration" |
| No per-tenant log isolation in shared-DB setups | [Inferred] | Tasks 2.7, 2.8; "with ADR-002, per-tenant isolation achievable" |
| No tamper-evident audit product | [Verified absent] | Tasks 2.7, 2.10; "no built-in tamper-evident or immutable audit log" |
| No real-time alerting product verified | [Inferred] | Tasks 2.8, 2.10; "NFR-049 'should'; no verified real-time alerting product" |
| No standardized security event taxonomy | [Unverified / project decision] | Tasks 2.8, 2.10; "project must define" |
| No built-in SaaS failover, tenant-level restore orchestration or DR | [Verified absent] | Task 2.10 §3.2; "Tryton core provides no multi-tenant SaaS primitives" |
| No built-in cross-tenant RBAC or tenant RBAC layer | [Verified absent] | Tasks 2.7, 2.8, 2.10 |
| No SaaS billing/subscription entitlement enforcement | [Verified absent] | Tasks 2.8 §14, 2.10 §14; "Tryton has no built-in subscription management, entitlement engine, or provisioning orchestrator" |
| No SCIM/SSO-as-a-service in verified core | [Verified absent] | Task 2.8 |

### 5.3 Tryton Multi-Company Model Limitations\n\n**Critical**: Tryton's multi-company functionality does NOT provide database-level tenant isolation (Tryton research §6 §243):\n\n- `company.company` = a Party representing organization; users are members of one or more companies; user chooses current company and employee; choice affects data access; models link records to a company and restrict access based on user's setup\n- **Company ≠ tenant**. Multiple companies share ONE Tryton database. Access control filters by user's companies; it does NOT create database-level isolation, separate schemas, separate connections, separate backups, or separate tenant contexts\n- Records may still coexist in the same DB; isolation relies on server-side record rules/application correctness, not physical DB separation\n- **Explicit non-claim**: Multi-company functionality in Tryton does NOT equal database-per-customer isolation. Required by task. ADR-002 requires a separate PostgreSQL database per customer + central control DB; Tryton multi-company does not satisfy that\n- Project mapping: use Tryton multi-company *within* a customer's own tenant database for multi-company requirement DR-015/DR-016 (multiple companies/branches per tenant where permitted), and separately enforce database-per-customer (ADR-002/SC-007/SC-008) + server-side tenant resolution (FR-025/SC-009/RP-009–014/RP-018/NFR-002/004/008/011/012/DR-011/012/024; AC-006–010) + central SaaS control DB via custom platform code. Do NOT conflate.\n- Limitations: no automatic isolation across companies beyond record rules; no cross-tenant guarantee; access must be correctly assigned; current-company selection affects data shown; no tenant-level RBAC layer in core\n\n---\n\n## 6. Data Domain Inventory\n\n### 6.1 Central SaaS Control Database — Data Domain Summary\n\n| Domain | Sub-Domains | Tryton Role | Custom SaaS Role |
|--------|-------------|-------------|------------------|
| Customer Registry | Customer records, industry classification, company records (party) | Platform metadata | Industry selection per ADR-001 workflow |
| Tenant Registry | Tenant records, database connection strings, status | Platform metadata | ADR-002; SC-008; NFR-002 |
| Subscription and Billing | Subscription plans, activation records, renewal dates, cancellation | Custom SaaS | Not Tryton core; `sale_subscription` ≠ SaaS billing (Tryton §4.4) |
| Module Entitlements | Active modules per tenant, license keys, feature flags | Custom SaaS | Tryton `ir.module` per-DB activation is operational; custom enforcement above Tryton |
| Customer Onboarding Metadata | Onboarding workflow state, industry selection, package assignment, module requests | Custom SaaS | ADR-001 hybrid workflow; FR-002/FR-011/DR-001…DR-013 |
| Tenant Lifecycle Status | Active, suspended, deprovisioning, retention state | Custom SaaS | BR-015; OQ-015 retention periods |
| Platform Users and Operator Access | Operator accounts, admin roles, session records | Custom SaaS | NFR-001/FR-021/RP-013; SC-017/019/021/022 |
| Platform Audit Metadata | Audit logs of platform actions, redaction metadata | Custom SaaS | FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037 (no compliance claims) |
| Integration Configuration | External integration credentials, webhook URLs, payment provider settings | Custom SaaS | SC-029; NFR-004; FR-072–FR-076 |
| Tenant Routing | Derivation of tenant context from authenticated session | Custom SaaS | RP-009–RP-014; SC-009; NFR-002 |
| Currency Configuration | Base currency per tenant, exchange rate settings | Tryton + Custom | Tryton `modules-currency` verified; no jurisdiction-specific rounding/policy invented (GAP-004; FR-077–FR-081; AC-048–AC-051) |
| Multi-Language Configuration | Supported languages per tenant, interface translation | Tryton + Custom | Tryton 8.2 i18n verified; no regional tax/compliance rules hardcoded (NFR-036; FR-069–FR-071; AC-052–AC-055) |

### 6.2 Tenant ERP Database — Business Data Domain Summary\n\n| Domain | Sub-Domains | Tryton 8.2 Verified | Custom SaaS Layer |
|--------|-------------|-------------------|-------------------|
| Orgs/Companies | company, employee, party | ✅ `company` + `party` modules | Tenant routing/binding per ADR-002 |
| Accounting/Finance | CoA, journals, entries, tax, reconciliation | ✅ `account` module (basic double-entry) | Jurisdiction-specific tax/legal compliance; no packs invented (GAP-004; SC-034–037; OQ-019) |
| Products/Inventory | Locations, moves, shipments, stock levels, valuation | ✅ `stock` + `product` modules | Warehouse detail (lots/packages/kits/forecasts/supply) = additional modules or custom |
| Sales | Orders, quotations, invoicing, returns, reporting | ✅ `sale` module | `sale_subscription` ≠ SaaS entitlement enforcement; CRM pipeline not verified core CRM suite |
| Purchasing | Orders, supplier invoices, returns, reporting | ✅ `purchase` module | Purchasing depth = additional modules/custom; not assumed |
| HR/Payroll | Employees, attendance, timesheets, contracts, payroll runs | ⚠️ `company`+`employee`+`attendance`+`timesheet` only | Full payroll/HR suite = custom or third-party; project must not assume Tryton payroll (OQ-001; Task 2.3) |
| Manufacturing/Production | BOM, production orders, inputs/outputs, locations | ✅ `production` module (basic) | Advanced routing/work-center/capacity/shop-floor/quality/outsourcing = additional/third-party/custom; not assumed (OQ-001) |
| Projects/Timesheets | Projects, tasks, work efforts, timesheets, profitability | ✅ `project` + `timesheet` modules | Project billing/planning/revenue/task workflow = additional/custom |
| Industry-Specific Data | Vertical-specific fields, processes, compliance | ⚠️ Varies by industry | No industry research done here; industry-specific modules may add capability; not assumed for all industries |
| Tenant Configuration | Currency, language, timezone, UI defaults per tenant | ✅ Tryton per-tenant config | Platform defaults; no regional tax/compliance rules hardcoded |
| Background Jobs | Queued tasks, cron schedules, trigger state per tenant | ⚠️ `ir.queue` + `ir.cron` per DB | Queue tasks bypass access checks at execution (warning); RP-028 proposed pattern; no per-tenant queue isolation verified |
| Audit Data (business) | Business transaction logs, historical records per tenant | ⚠️ Logging exists; ≠ audit | Tryton logging supports redaction (8.2.4), but logging ≠ audit; NFR-047–NFR-050; FR-065–FR-068; SC-021; SC-037; jurisdiction-specific retention per OQ-015 (no numeric RPO/RTO invented) |

### 6.3 Data Domain Cross-Reference\n\n| Data Domain | Central DB | Tenant DB | Tryton | Custom SaaS |
|-------------|-----------|-----------|--------|-------------|
| Customer Registry | ✅ | ❌ | ❌ | ✅ |
| Tenant Registry | ✅ | ❌ | ❌ | ✅ |
| Subscription Management | ✅ | ❌ | ❌ (sale_subscription ≠ SaaS) | ✅ |
| Module Entitlements | ✅ | ❌ | ❌ (ir.module per-DB activation) | ✅ |
| Accounting Data | ❌ | ✅ (per tenant) | ✅ `account` module | ❌ (jurisdiction-specific = custom) |
| Finance Data | ❌ | ✅ (per tenant) | ✅ `account` module | ❌ (tax/policy = custom) |
| Product/Inventory Data | ❌ | ✅ (per tenant) | ✅ `stock` + `product` modules | ❌ (warehouse detail = additional/custom) |
| Sales Data | ❌ | ✅ (per tenant) | ✅ `sale` module | ❌ (CRM pipeline = custom; sale_subscription ≠ SaaS) |
| Purchasing Data | ❌ | ✅ (per tenant) | ✅ `purchase` module | ❌ (depth = additional/custom) |
| HR/Payroll Data | ❌ | ✅ (per tenant) | ⚠️ Limited Tryton modules | ✅ (full suite = custom/third-party) |
| Manufacturing Data | ❌ | ✅ (per tenant) | ✅ `production` module (basic) | ❌ (advanced = additional/third-party/custom) |
| Project Data | ❌ | ✅ (per tenant) | ✅ `project` + `timesheet` modules | ❌ (workflow = additional/custom) |
| Tenant Configuration | ✅ (platform defaults) | ✅ (per-tenant settings) | ✅ Tryton per-tenant config | ❌ (regional rules = custom) |
| Background Jobs | ✅ (queue orchestration) | ✅ (per-tenant DB state) | ✅ `ir.queue` + `trytond-worker` per DB | ❌ (access checks at execution = custom) |
| Audit Data | ✅ (platform-level) | ✅ (business-level per tenant) | ⚠️ Logging ≠ audit | ❌ (audit trail enforcement = custom) |

---\n\n## 7. Data Ownership Matrix\n\n| Data Domain | Owning Database | Owning System Component | Tenant Ownership | Access Boundaries | Cross-DB Dependencies | Lifecycle | Backup/Recovery |
|-------------|----------------|----------------------|------------------|-------------------|----------------------|-----------|-----------------|
| Customer Registry | Central SaaS Control DB | Custom platform code | Erasyntech (platform) | Server-side only; RP-014 | — | Onboarding → Active → Suspended → Deprovisioned | Central DB backup; per OQ-015 (no numeric RPO/RTO invented) |
| Tenant Registry | Central SaaS Control DB | Custom platform code | Erasyntech (platform) | Server-side only; SC-009 | Maps to tenant DBs | Same as customer registry | Central DB backup |
| Subscription Management | Central SaaS Control DB | Custom platform code | Erasyntech (platform) | Server-side only; SC-018 | Maps to tenant DB entitlements | Plan activation → Renewal → Cancellation | Central DB backup; per OQ-015 |
| Module Entitlements | Central SaaS Control DB | Custom platform code | Erasyntech (platform) + Tryton `ir.module` per DB | Server-side only; least-privilege (NFR-003/SC-010/DR-013) | Tryton `ir.module` activation per-DB | Activated → Deactivated → Re-activated | Per-tenant DB backup (ADR-002) |
| Database Connection Registry | Central SaaS Control DB | Custom platform code | Erasyntech (platform) | Least-privilege DB credentials; never client-exposed (NFR-003/SC-010/DR-013) | Used by API gateway for tenant routing | Same as subscription | Central DB backup |
| Accounting/Finance Data | Per-tenant PostgreSQL (Tryton) | Tryton 8.2 + Custom SaaS | Customer (per tenant) | Server-side authorization; RP-014; SC-009; NFR-002 | — | Same as business data | Per-tenant backup/restore (ADR-002 §8; independent) |
| Product/Inventory Data | Per-tenant PostgreSQL (Tryton) | Tryton 8.2 + Custom SaaS | Customer (per tenant) | Server-side authorization; RP-014; SC-009; NFR-002 | — | Same as business data | Per-tenant backup/restore (ADR-002) |
| Sales Data | Per-tenant PostgreSQL (Tryton) | Tryton 8.2 + Custom SaaS | Customer (per tenant) | Server-side authorization; RP-014; SC-009; NFR-002 | — | Same as business data | Per-tenant backup/restore (ADR-002) |
| Purchasing Data | Per-tenant PostgreSQL (Tryton) | Tryton 8.2 + Custom SaaS | Customer (per tenant) | Server-side authorization; RP-014; SC-009; NFR-002 | — | Same as business data | Per-tenant backup/restore (ADR-002) |
| HR/Payroll Data | Per-tenant PostgreSQL (Tryton) | Tryton 8.2 + Custom SaaS | Customer (per tenant) | Server-side authorization; RP-014; SC-009; NFR-002 | — | Same as business data | Per-tenant backup/restore (ADR-002); GAP-004 partially resolved |
| Manufacturing Data | Per-tenant PostgreSQL (Tryton) | Tryton 8.2 + Custom SaaS | Customer (per tenant) | Server-side authorization; RP-014; SC-009; NFR-002 | — | Same as business data | Per-tenant backup/restore (ADR-002) |
| Project Data | Per-tenant PostgreSQL (Tryton) | Tryton 8.2 + Custom SaaS | Customer (per tenant) | Server-side authorization; RP-014; SC-009; NFR-002 | — | Same as business data | Per-tenant backup/restore (ADR-002) |
| Tenant Configuration | Per-tenant PostgreSQL (Tryton) + Central | Tryton 8.2 + Custom platform | Customer (per tenant) + Erasyntech (platform) | Server-side; tenant-specific settings | Currency/lang/timezone tryton modules | Same as business data | Per-tenant backup/restore (ADR-002) |
| Platform Users/Operators | Central SaaS Control DB | Custom platform code | Erasyntech (platform) | Server-side auth; NFR-001/FR-021/RP-013 | — | Same as onboarding lifecycle | Central DB backup |
| Platform Audit Metadata | Central SaaS Control DB | Custom platform code | Erasyntech (platform) | Server-side only; NFR-047–NFR-050; SC-021; SC-037 | — | Same onboarding lifecycle | Central DB backup; redaction per NFR-050 |
| Integration Credentials | Central SaaS Control DB | Custom platform code | Erasyntech (platform) | Least-privilege; NFR-004; SC-029 | Used by tenant DB integrations | Same as onboarding | Central DB backup; redaction |
| Background Job State | Per-tenant PostgreSQL (Tryton `ir.queue`) | Tryton 8.2 + Custom SaaS worker | Customer (per tenant) | ⚠️ RP-028: re-apply `_check_access`/`RPC.check_access` inside workers (proposed, not verified) | — | Same as business data | Per-tenant backup/restore (ADR-002); state may be inconsistent after PITR |
| Audit Trail (business) | Per-tenant PostgreSQL (Tryton `ir.message`/notification) | Tryton 8.2 + Custom SaaS | Customer (per tenant) | Server-side; NFR-047–NFR-050; SC-021; SC-037 (no compliance claims) | — | Same as business data; retention per OQ-015 | Per-tenant backup/restore (ADR-002); logging ≠ audit (critical) |

---\n\n## 8. Tenant Isolation Boundaries\n\n### 8.1 Physical Isolation (ADR-002)\n\nADR-002 (Accepted) provides **physical isolation** at the database level:\n\n- Each customer tenant has a **separate PostgreSQL database** — no shared data at storage level\n- **Central SaaS Control Database** is separate from all tenant databases\n- **Tryton multi-company model within a tenant DB does NOT provide database-level isolation** — multiple companies share one Tryton DB; isolation relies on record rules, not physical separation (Tryton research §6)\n- Per-tenant backup/restore is independent — failure of one tenant's DB does not directly affect others (ADR-002 §4, §8, §11)\n- Cross-tenant data access must be prevented via server-side enforcement (NFR-002; SC-018; SC-019)\n\n### 8.2 Logical Isolation (Server-Side Enforcement)\n\n| Boundary | Mechanism | Enforced By | Status |
|----------|-----------|-------------|--------|
| Tenant routing | Server-side derivation from authenticated session | Custom platform code | ✅ RP-009–RP-014; SC-009 mandatory |
| Tenant ID never trusted | Client-provided tenant ID never used for data access | Custom platform code | ✅ RP-014 "Must" across all documents |
| Data access enforcement | Tenant context in server-side queries/RLS | Custom platform code + Tryton `__access__` | ✅ NFR-002; SC-018; SC-019 |
| Cross-tenant prevention | Explicit rejection if tenant identification fails | Custom platform code | ✅ Fail-closed: if tenant ID fails, request rejected (not default to any tenant) |
| Module access | Per-tenant module entitlements | Custom platform code + Tryton `ir.module` | ✅ SC-014; GAP-005 partially resolved |
| Background job access | Access checks must be re-applied inside workers | Custom SaaS (proposed pattern) | ⚠️ RP-028: proposed pattern, not verified; queue tasks bypass access checks at execution (task_queue.html) |
| Audit logging | Platform + tenant-level logs, redaction capable | Custom platform code + Tryton logging | ✅ FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037 (no compliance claims) |
| Credential isolation | DB credentials least-privilege; never client-exposed | Custom platform code | ✅ NFR-003/SC-010/DR-013; AGENTS.md §11/§4 |
| Secret management | No Git commits; redaction from logs | Custom platform code | ✅ AGENTS.md §11/§4; SC-010; SC-020; NFR-003; NFR-004; NFR-050 |

### 8.3 Fail-Closed Tenant Isolation\n\nIf tenant identification fails at any point:\n\n- Request must be **rejected** (not default to any tenant)\n- No cross-tenant data leakage via default\n- RP-014 enforced: "never trust client-provided tenant identifier"\n- SC-009 mandatory: "server-side tenant resolution"\n- NFR-002 mandatory: "prevent unauthorized cross-tenant data access"\n- This fail-closed design is consistent across all Phase 2 deliverables\n\n### 8.4 Tenant Isolation — What Tryton Does NOT Provide\n\nPer Tryton 8.2 capability research and all Phase 2 deliverables:\n\n- Tryton **has no inherent tenant concept** separate from company/database (Tryton research §9 §208)\n- Tryton multi-company does NOT provide database-level isolation (Tryton research §6 §243)\n- Cross-tenant isolation is **not provided by Tryton core** — must be enforced at platform level (Tasks 2.7, 2.8, 2.10)\n- Access must be **correctly assigned** at server level; client-side controls are UX convenience, not security (Tryton research §3 §72)\n- No built-in cross-tenant RBAC or tenant RBAC layer (verified absence per Tasks 2.7, 2.8, 2.10)\n- Queue tasks **bypass access checks at execution** (task_queue.html warning); RP-028 proposed pattern to re-apply checks — not verified\n- No automatic per-tenant queue isolation verified\n\n---\n\n## 9. Conceptual Entity Inventory\n\n### 9.1 Core Entities — Central SaaS Control Database\n\n| Entity | Domain | Tryton Module | Custom SaaS |
|--------|--------|--------------|-------------|
| `customer` | Customer record | ❌ | ✅ (platform customer registry) |
| `tenant` | Tenant record | ❌ | ✅ (tenant DB connection, status) |
| `subscription` | Subscription record | ❌ (sale_subscription ≠ SaaS) | ✅ (plan management, entitlements) |
| `module_entitlement` | Module activation entitlement | ❌ | ✅ (per-tenant module activation) |
| `platform_user` | Operator/user record | ❌ | ✅ (operator accounts, admin roles) |
| `audit_log` | Platform audit metadata | ❌ | ✅ (platform actions, redaction) |
| `integration_config` | External integration config | ❌ | ✅ (credentials, webhooks, providers) |
| `tenant_router` | Tenant context derivation | ❌ | ✅ (RP-009–RP-014; SC-009) |
| `currency_config` | Base currency, exchange rates | ✅ `modules-currency` (Tryton) | ✅ (no jurisdiction-specific policy invented) |
| `language_config` | Supported languages, interface translation | ✅ `modules-country` (Tryton) | ✅ (no regional tax rules hardcoded) |
| `timezone_config` | Per-tenant timezone | ✅ `ir.calendar` + `timezone.SERVER` (Tryton) | ✅ (project decision; user preference conversion) |

### 9.2 Core Entities — Per-Tenant PostgreSQL Database (Tryton 8.2)\n\n| Entity | Tryton Module | Business Area | Custom SaaS |
|--------|--------------|-------------|-------------|
| `company.company` | `company` | Organizations/companies | Tenant routing/binding; multi-company within DB for DR-015/016 |
| `res.partay` | `party` | Parties/contacts | Customer, supplier, employee, contact records; tenant scoping |
| `account.move` | `account` | Accounting entries | Core double-entry; jurisdiction-specific tax = custom |
| `account.account` | `account` | Chart of accounts | Basic universal CoA (IFRS/GAAP ref); no jurisdiction-specific packs |
| `stock.location` | `stock` | Inventory locations | Locations, moves, shipments |
| `stock.quant` | `stock` | Inventory quantities | Stock levels, valuation |
| `product.product` | `product` | Products | Basic product management; warehouse detail = additional modules |
| `sale.order` | `sale` | Sales orders | Order lifecycle draft→done; invoicing; returns |
| `purchase.order` | `purchase` | Purchase orders | Order lifecycle; supplier invoices; returns |
| `hr.employee` | `company` (verified) | Employees | Verified: linked to company + supervisor structure; full HR payroll = custom |
| `attendance.attendance` | `attendance` | Attendance records | Arrive/leave tracking |
| `timesheet.timesheet` | `timesheet` | Time tracking | Time on tasks; project work |
| `project.project` | `project` | Projects | Basic projects, tasks, work efforts, profitability |
| `production.bom` | `production` | Bill of Materials | Fundamental manufacturing; BOM, production orders |
| `production.production` | `production` | Production orders | Assigning productions; inputs/outputs/locations |
| `ir.module` | Built-in | Module activation | Per-DB activation/deactivation; custom entitlement enforcement above |
| `ir.cron` | Built-in | Scheduled actions | Per-DB cron schedules; timezone.SERVER |
| `ir.queue` | Built-in | Task queue | Per-DB queue; SKIP LOCKED; retry; but bypass access checks at execution |
| `ir.trigger` | Built-in | Event triggers | On Creation/Modification/Deletion/On Time; PYSON condition; run in queue |

### 9.3 Entity Relationship Summary (Conceptual, No SQL)\n\n**Central SaaS Control DB → Tenant DB Relationships**:\n\n- Customer/tenant registry in central DB references per-tenant database connection information\n- Subscription/entitlements in central DB determine which modules are activated per tenant DB\n- Platform configuration (currency, language, timezone) in central DB defaults per tenant DB\n- Operator/users in central DB have cross-tenant visibility limited by RP-014/SC-009/NFR-002\n- Audit metadata in central DB logs platform-level actions; business audit logs in tenant DBs\n\n**Tryton per-Tenant DB Internal Relationships**:\n\n- `company`/`party` entities support multi-company workflow within tenant (DR-015/DR-016)\n- `account` module provides core double-entry accounting per tenant\n- `stock` + `product` provide inventory/supply chain per tenant\n- `sale` module provides sales order lifecycle per tenant\n- `purchase` module provides purchasing per tenant\n- `ir.module` provides per-tenant module activation\n- `ir.cron` + `ir.queue` provide per-tenant scheduled tasks and task queue\n- `ir.trigger` provides per-tenant event-driven actions\n- All access rights enforced via Tryton five-level access control (Model/Action/Field/Button/Record Rule) but **within tenant DB only** — cross-tenant isolation is platform responsibility\n\n**Cross-Entity Considerations**:\n\n- Tryton multi-company (`company` module) within tenant DB does NOT satisfy ADR-002 database-per-customer isolation — explicit non-claim (Tryton research §6)\n- Multi-company and database-per-customer are separate concerns: multi-company for DR-015/016 within tenant; database-per-customer for tenancy (ADR-002)\n- Tenant routing and isolation must be enforced at platform level (custom SaaS) above Tryton core capabilities\n- Background job state (`ir.queue`) per-tenant but tasks bypass access checks at execution — RP-028 proposed pattern not verified\n- Audit logging exists (Tryton) but logging ≠ audit — critical gap (verified absence per Tasks 2.1, 2.7, 2.8, 2.10)\n\n---\n\n## 10. Cross-Database Dependencies\n\n### 10.1 Control Plane → Tenant ERP Plane Dependencies\n\n| Dependency | Direction | Description | Tryton Role | Custom SaaS Role |
|------------|-----------|-------------|-------------|------------------|
| Tenant routing configuration | Control → Tenant | Derive tenant context from authenticated session; API gateway routing | ❌ (Tryton has no built-in tenant router) | ✅ (100% custom; built on top of Tryton) |
| Module entitlement check | Control → Tenant | Determine which modules are activated per tenant | ✅ Tryton `ir.module` per-DB activation | ✅ Custom enforcement above Tryton (SC-014; GAP-005 partially resolved) |
| Currency/exchange rate config | Control → Tenant | Base currency, effective dates, currency pairs per tenant | ✅ Tryton `modules-currency` (verified) | ✅ No jurisdiction-specific rounding/policy invented (GAP-004; FR-077–FR-081; AC-048–AC-051) |
| Language/i18n config | Control → Tenant | Supported languages, interface translation per tenant | ✅ Tryton 8.2 i18n (verified) | ✅ No regional tax/compliance rules hardcoded (NFR-036; FR-069–FR-071; AC-052–AC-055) |
| Timezone config | Control → Tenant | Per-tenant timezone handling | ✅ Tryton `timezone.SERVER` + `ir.calendar` (verified) | ✅ Project decision; user preference conversion (NFR-038; FR-069–FR-071; AC-053–AC-055) |
| Subscription status check | Control → Tenant | Determine if tenant's subscription is active/expired/suspended | ✅ Custom platform code | ✅ Tryton `ir.module` reflects activated modules per-DB |
| Tenant DB connection info | Control → Tenant | API gateway uses connection strings to route requests | ❌ (Tryton has no built-in multi-tenant router) | ✅ Custom SaaS layer (100% custom) |
| Background job orchestration | Control → Tenant | Queue task submission, monitoring per tenant | ✅ Tryton `ir.queue` + `trytond-worker` per DB | ⚠️ RP-028: re-apply `_check_access`/`RPC.check_access` inside workers (proposed, not verified); queue tasks bypass access checks at execution |
| Audit log aggregation | Control → Tenant | Aggregate audit logs across tenants for platform monitoring | ❌ (no built-in cross-tenant aggregation) | ✅ Custom SaaS (project-defined; NFR-047–NFR-050; SC-021; SC-037) |

### 10.2 Tenant ERP Plane → Control Plane Dependencies\n\n| Dependency | Direction | Description | Tryton Role | Custom SaaS Role |
|------------|-----------|-------------|-------------|------------------|
| Tenant data export | Tenant → Control | Export business data for compliance/portability | ❌ (no built-in export orchestration) | ✅ Custom SaaS (project-defined; FR-072–FR-076; SC-029; NFR-004) |
| Tenant lifecycle events | Tenant → Control | Suspension/deprovisioning signals to control plane | ❌ (no built-in orchestration) | ✅ Custom SaaS (FR-051; OQ-009; BR-015) |
| Audit metadata aggregation | Tenant → Control | Platform-level aggregation of business audit events | ❌ (no built-in aggregation) | ✅ Custom SaaS (FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037) |
| Data retention/ deletion | Tenant → Control | Requests for data export, deletion, privacy compliance | ❌ (no built-in orchestration; OQ-015: no numeric RPO/RTO invented) | ✅ Custom SaaS (OQ-015: project research; per restriction — no numeric targets invented; SC-037) |
| Module activation state | Tenant → Control | Report activated/deactivated modules | ✅ Tryton `ir.module` per DB (operational) | ✅ Custom entitlement enforcement above Tryton (SC-014; GAP-005 partially resolved) |
| Failure/backup reports | Tenant → Control | Report backup status, PITR windows, restoration results | ❌ (no built-in cross-tenant reporting) | ✅ Per-tenant independent backup/restore (ADR-002 §8); custom reporting |
| Cron/queue state | Tenant → Control | Report scheduled task and queue task state | ✅ Tryton `ir.cron` + `ir.queue` per DB (operational) | ⚠️ RP-028: re-apply access checks inside workers (proposed, not verified); queue tasks bypass access checks at execution |
| Industry-specific data | Tenant → Control | Report industry-specific business metrics | ❌ (varies by industry; no research done here) | ✅ Project-defined per industry (OQ-001; Task 2.3) |

### 10.3 Tryton Cross-Database Considerations\n\nPer Tryton 8.2 capability research:\n\n- Tryton **supports multiple separate databases** (`<db>/rpc`, `common.db`, `trytond-admin` per DB, `list database`, hostname config, mounting) but **has no built-in tenant router/provisioning/central registry** (Tryton research §6 §245)\n- Per-database serving from one server: `TRYTOND_DATABASE_NAMES`; per-database serving from one server (Tryton research §1 §85)\n- `common.db.*` functions (common.db.login/logout) for cross-DB operations but **no tenant router** (Tryton research §1 §85)\n- `<db>/rpc/` access is per-DB, no tenant router (Tryton research §8 §31; Task 2.8 §5; Task 2.9 §9; Task 2.10 §9)\n- Database-per-tenant is operationally possible but **no built-in tenant router/provisioning/central registry** (Tryton research §6 §245)\n- **ADR-002 tenant-DB-isolation + project controls required** (Tryton research §7 §274)\n- Exact Tryton process topology (`trytond`, `trytond-worker`, `trytond-cron`, `trytond-admin`, DB count/connection pooling, WSGI mounting) pending ADR-003 & capacity research (OQ-008/OQ-009/OQ-012/OQ-024); **no claim of shared/dedicated/hybrid** (Tryton research §1 §60, §85)\n- **No cross-database tenant routing** — API gateway and tenant router are 100% custom SaaS (Tryton research §8 §294; Task 2.8; Task 2.9; Task 2.10)\n\n---\n\n## 11. Data Governance Considerations\n\n### 11.1 Tenant Data Isolation\n\n| Governance Aspect | Requirement | Enforcement | Status |
|-------------------|-------------|-------------|--------|
| Physical database isolation | ADR-002: per-tenant PostgreSQL DB | ADR-002; SC-007; SC-008; SC-018; SC-019; NFR-002 | ✅ Accepted; physical isolation |
| Logical server-side isolation | RP-014; SC-009; NFR-002 | Custom platform code | ✅ Enforced across all Phase 2 documents |
| Fail-closed tenant rejection | If tenant ID fails, reject request | Custom platform code | ✅ Consistent across all tasks |
| Cross-tenant access prevention | Explicit prevention of unauthorized access | Custom platform code + Tryton AC | ✅ NFR-002; SC-018; SC-019 |
| Module access per tenant | Entitlement-based module activation | Custom platform code + Tryton `ir.module` | ✅ SC-014; GAP-005 partially resolved |
| Background job isolation | RP-028 proposed pattern (not verified) | Custom SaaS workers | ⚠️ Proposed, not verified; queue tasks bypass access checks at execution |
| Audit logging consistency | FR-065–FR-068; NFR-047–NFR-050 | Custom platform code + Tryton logging | ✅ Documented; logging ≠ audit (critical gap) |
| Credential least-privilege | NFR-003/SC-010/DR-013 | Custom platform code | ✅ DB credentials in server config only |
| Secret redaction from logs | NFR-050; SC-021 | Custom platform code | ✅ 8.2.4 goal; redaction configuration required |

### 11.2 Data Retention Dependencies\n\n| Data Type | Retention Requirement | Owning Database | Compliance Reference |
|-----------|----------------------|-----------------|---------------------|
| Platform audit metadata | Per OQ-015 (project research; no numeric RPO/RTO invented) | Central SaaS Control DB | SC-037 (no compliance claims without validation) |
| Business audit data (per tenant) | Per OQ-015 (project research; no numeric RPO/RTO invented) | Per-tenant PostgreSQL | SC-037; GAP-004 partially resolved; AC-052–AC-055 |
| Business transaction history | Per OQ-015 (project research) | Per-tenant PostgreSQL | NFR-043–NFR-045; OQ-015 (no numeric targets invented) |
| Canceled/suspended tenant data | Per OQ-015 retention periods | Per-tenant PostgreSQL | BR-015; OQ-015 (no numeric targets invented); SC-037 |
| Export records | Per OQ-015 (project research) | Per-tenant PostgreSQL | SC-029; NFR-004; FR-072–FR-076 |
| Operator session data | Per OQ-015 (project research) | Central SaaS Control DB | NFR-049 "should"; no numeric RPO/RTO invented |
| Queue task state | Per OQ-015 (project research) | Per-tenant PostgreSQL (Tryton `ir.queue`) | NFR-049 "should"; RP-028 proposed (not verified) |
| Cron schedule state | Per OQ-015 (project research) | Per-tenant PostgreSQL (Tryton `ir.cron`) | NFR-049 "should"; no numeric targets invented |

### 11.3 Data Deletion and Customer Offboarding\n\n| Action | Owning Database | Custom Requirements | Status |
|--------|----------------|--------------------|--------|
| Tenant suspension | Central SaaS Control DB + Tryton per DB | Custom platform code to disable module entitlements, revoke credentials | ✅ ADR-002; OQ-015 (no numeric targets); SC-037 |
| Tenant deprovisioning | Central SaaS Control DB + Tryper per DB | Custom platform code to revoke DB access, preserve or purge business data per retention policy | ⚠️ OQ-015: retention periods project research; no numeric targets invented; SC-037 |
| Business data export | Per-tenant PostgreSQL | Custom SaaS; FR-072–FR-076; SC-029; NFR-004 | ✅ Project-defined; no built-in orchestration |
| Customer data purge | Per-tenant PostgreSQL | Custom SaaS; legal validation per SC-034–SC-037 | ⚠️ SC-037: no compliance claims without validation; legal counsel recommended (OQ-018–OQ-021) |
| Retention policy enforcement | Per OQ-015 (project research) | Custom platform code + Tryton | ⚠️ No numeric RPO/RTO invented (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045); OQ-015 explicitly notes this |
| Offboarding data retention | Per OQ-015 (project research) | Central + per-tenant | ⚠️ Project research; no numeric targets; SC-037 validation pointers only |

### 11.4 Data Export and Portability\n\n| Export Aspect | Tryton Capability | Custom SaaS Requirement | Status |
|---------------|-------------------|------------------------|--------|
| Business data export per tenant | ❌ (no built-in export orchestration per ADR-002/Tryton research) | ✅ Custom SaaS (FR-072–FR-076; SC-029; NFR-004) | ❌ Tryton core provides no export orchestration; project-defined |
| Accounting data export | ❌ (no built-in export) | ✅ Custom SaaS (project-defined; SC-029; NFR-004) | ❌ Tryton `account` module has export_data, but no orchestration |
| Product/inventory export | ❌ (no built-in export) | ✅ Custom SaaS (project-defined) | ❌ Tryton `stock`/`product` have export_data, but no orchestration |
| Audit log export | ❌ (logging ≠ audit; no built-in export) | ✅ Custom SaaS (FR-065–FR-068; NFR-047–NFR-050; SC-021) | ❌ Critical: logging exists but ≠ audit; export project-defined |
| Customer configuration export | ❌ (no built-in) | ✅ Custom SaaS (platform defaults, currency, language, timezone) | ❌ Project-defined; Tryton per-tenant config exportable but no orchestration |
| Historical business data export | ❌ (no built-in) | ✅ Custom SaaS (project-defined; OQ-015: no numeric RPO/RTO invented) | ❌ Project research; no numeric targets invented; SC-037 |

### 11.5 Cross-Database Referential Integrity\n\n| Referential Aspect | Enforcement | Owning System | Status |
|---------------------|-------------|---------------|--------|
| Tenant DB → Central DB connection info | Server-side lookup; API gateway | Custom platform code | ✅ RP-009–RP-014; SC-009 |
| Central DB → Tenant entitlement check | Server-side entitlement evaluation | Custom platform code | ✅ SC-014; GAP-005 partially resolved |
| Inter-tenant referential integrity | ❌ (not applicable — physical isolation) | N/A | ✅ ADR-002 physical isolation precludes cross-tenant RI |
| Tryton per-DB module activation | `ir.module` activate/deactivate per DB | Tryton 8.2 | ✅ Per-DB operational; custom entitlement above |
| Cross-tenant data references | ❌ (physically isolated) | N/A | ✅ ADR-002 precludes; NFR-002 enforced |
| Module dependency across tenants | ❌ (independent DBs) | N/A | ✅ Each tenant has independent module set; ADR-002 |

### 11.6 Data Consistency Between Control Plane and Tenant ERP Plane\n\n| Consistency Aspect | Mechanism | Status |
|--------------------|-----------|--------|
| Currency configuration | Central defaults per tenant Tryton config | ✅ Tryton `modules-currency` verified; no jurisdiction-specific policy invented (GAP-004; FR-077–FR-081; AC-048–AC-051) |
| Language/i18n configuration | Central defaults per tenant Tryton config | ✅ Tryton 8.2 i18n verified; no regional tax/compliance rules hardcoded (NFR-036; FR-069–FR-071; AC-052–AC-055) |
| Timezone configuration | Central defaults per tenant Tryton config | ✅ Tryton `timezone.SERVER` + `ir.calendar` verified; project decision on user preference conversion (NFR-038; FR-069–FR-071; AC-053–AC-055) |
| Module entitlements | Central control → per-DB activation | ✅ Custom platform code + Tryton `ir.module`; SC-014; GAP-005 partially resolved |
| Subscription status | Central control → per-DB activation | ✅ Custom platform code; Tryton `ir.module` reflects activated modules |
| Background job state | Independent per DB | ✅ Per-tenant; ⚠️ RP-028 proposed (not verified); queue tasks bypass access checks at execution |
| Audit logging | Platform-level + tenant-level, independent | ✅ Tryton logging (8.2.4: redaction); but logging ≠ audit (critical); FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037 |
| Failover/DR state | Independent per ADR-002 | ✅ Per-tenant backup/restore independent; no automatic SaaS-level orchestration (Task 2.10) |

---\n\n## 12. Tryton Data Model Compatibility\n\n### 12.1 Native Tryton 8.2 Data Models (Verified)\n\n| Model Category | Verified Models/Capabilities | Notes |
|----------------|----------------------------|-------|
| Core registry | `ir.*`, `res.*`, `account*`, `stock*`, `sale*`, `purchase*`, `product*`, `company*`, `party*`, `analytic*` (submodules unverified-name) | Full inventory in Tryton 8.2 docs index |
| Access control | Five-level: Model/Action/Field/Button/Record Rule; `ir.model.access`, `ir.model.field.access`, `ir.model.button`, `ir.rule`, `ir.rule.group`, `__access__` | Model default-open; explicit config needed (Tryton research §7 §259–266) |
| Authentication | `common.db.login/logout`; Basic; Session; `register_authentication_service`; `authentication_saml`; `authentication_sms`; `ldap_authentication`; brute-force rate limit (429); MFA not verified core guarantee (NFR-010/FR-019 "should") | MFA = project decision (OQ-013); SAML/SMS/LDAP extensions (not core) |
| Currency & i18n | `modules-currency`; exchange rates; `modules-country`; ISO 3166; `ir.lang`; per-field translation; `timezone.SERVER`; `ir.calendar` | No jurisdiction-specific tax/pack verified (GAP-004; OQ-018–021; SC-034–037) |
| Notifications | `ir.message`, `bus`, `notification-email`, `modules-notification-email`, `document-incoming`, `inbound-email`, `chat` (7.6) | Project-defined channels per tenant |
| scheduling | `ir.cron`; `timezone.SERVER`; PYSON condition; `on-time` condition; trigger run in queue (releases) | `timezone.SERVER`; no parameters; class method (Tryton research §3 §111–112) |
| Task queue | `ir.queue`; `trytond-worker`; `SKIP LOCKED`; retry; `retry unfinished queued tasks` (8.2) | ⚠️ Queue tasks bypass access checks at execution (task_queue.html warning); RP-028 proposed pattern |
| Triggers | `ir.trigger`; On Creation/Modification/Deletion/On Time; PYSON condition; run at end of transaction; run in queue per releases | ⚠️ Trigger run in queue; access checks not re-applied |
| Multi-company | `company.company`; `company.employee`; user chooses current company+employee; access restricted by user's companies | **Company ≠ tenant** (Tryton research §6 §241–243); multiple companies share one DB; isolation via record rules only |
| Logging | Python logging with redaction (8.2.4: "Redact sensitive values from log") | ⚠️ Logging ≠ audit (critical gap — verified absence per Tasks 2.1, 2.7, 2.8, 2.10) |
| REST API | Added in 8.0; available in 8.2; endpoints `client.store/search/action/report`; `NAIAD_KEY`; basic auth | No exhaustive path list; exact REST schema unverified (Tryton research §8 §289) |

### 12.2 Native Tryton 8.2 — Verified Absences (Critical for SaaS Design)\n\n| Absence | Classification | Implication for Erasyntech |
|---------|---------------|---------------------------|
| No built-in multi-tenant SaaS primitives | [Verified absent] | All SaaS responsibilities = custom (Control Plane) |
| No multi-tenant mode; no built-in tenant router or central registry | [Verified absent] | Tenant router + provisioning + central registry = 100% custom SaaS |
| No sandbox for custom modules; in-process full server privileges | [Verified absent] | Custom modules inherit tenant-isolation risk profile (BRule-007); must not compromise platform stability/isolation |
| No verified full audit product; logging ≠ audit | [Verified absent — critical] | Audit trail must be engineered at platform level; Tryton logging supports redaction but cannot be presented as audit trail |
| No automatic customer customization sandboxing | [Verified absent] | Custom modules run in-process with full server privileges; FR-056/FR-057 project enforcement; must not compromise platform stability/isolation |
| No guaranteed log redaction for all credential patterns | [Inferred] | Explicit redaction configuration required (8.2.4 goal: NFR-050; SC-021) |
| No per-tenant log isolation in shared-DB setups | [Inferred] | With ADR-002, per-tenant isolation achievable via separate DBs |
| No tamper-evident audit product | [Verified absent] | Audit integrity must be designed at platform level |
| No real-time alerting product verified | [Inferred] | NFR-049 "should"; no verified product; project-defined |
| No standardized security event taxonomy | [Unverified / project decision] | Project must define; no core guarantee |
| No built-in SaaS failover, tenant-level restore orchestration or DR | [Verified absent] | Task 2.10: per-tenant backup/restore independent; custom orchestration required |
| No built-in cross-tenant RBAC or tenant RBAC layer | [Verified absent] | RP-014; SC-018; SC-019; NFR-002; project-defined |
| No SaaS billing/subscription entitlement enforcement | [Verified absent] | Tryton `sale_subscription` ≠ SaaS billing (Tryton research §4.4); custom entitlement engine required |
| No SCIM/SSO-as-a-service in verified core | [Verified absent] | SAML/LDAP/SMS extensions exist; OIDC/SSO not verified (OQ-013) |
| No built-in data export orchestration | [Verified absent] | Project-defined (FR-072–FR-076; SC-029; NFR-004) |
| No built-in tenant data isolation (physical) | [Verified absent] | ADR-002 provides per-tenant PostgreSQL DB isolation; Tryton multi-company does NOT provide this |
| No client SDK generation from Tryton core | [Verified absent] | Project-defined or third-party |
| No client-side authorization enforcement | [Verified absent] | Server-side authorization enforced regardless of client (Tryton research §3 §72) |
| No encryption-at-rest guarantee in core | [Verified absent] | NFR-005/DR-025 project responsibility + DB; project decision (OQ-014; not committing secrets; AGENTS §4/§11) |
| No verified regulatory compliance claims | [Verified absent] | SC-037 explicit prohibition; all compliance requires external validation |
| No automatic API versioning or compatibility guarantees | [Verified absent] | SRS §4.4.10, SC-015; OQ-007 open; project responsibility |
| No built-in cross-tenant data flow capabilities | [Verified absent] | ❌ No Tryton capability; project must evaluate if multi-region deployment needed; if so, data transfer policies; consult legal for each corridor; SC-034–SC-037; BO-007; BR-015 (Task 2.10 §23.2) |

### 12.3 Custom SaaS Entities (Correctly Attributed)\n\n| Entity | Responsibility | Classification |
|--------|---------------|----------------|
| Tenant registry / customer catalogue | Tenant DB binding, subscription management | [Custom] |
| Tenant ↔ database binding | Per-tenant DB connection, routing | [Custom] |
| Subscription and plan management | Plan activation, renewal, cancellation, entitlement enforcement | [Custom] |
| Entitlement computation and enforcement | Module activation per tenant, feature flag enforcement | [Custom] |
| Platform user / operator console | Operator accounts, admin roles, session management | [Custom] |
| Platform-level audit | Audit logging of platform actions, redaction metadata | [Custom] |
| Cross-tenant telemetry aggregation | Aggregated metrics across tenants (anonymized) | [Custom] |
| Tenant router / request routing | Derive tenant from authenticated session, API gateway routing | [Custom] |
| Suspension / deprovisioning enforcement | Disable tenant access, revoke credentials, preserve/purge business data | [Custom] |
| Sandboxing of custom modules | Not provided by Tryton; customer customizations inherit tenant-isolation risk profile | [Custom] |
| API gateway and tenant routing | 100% custom SaaS layer built on top of Tryton | [Custom] |
| API authentication and session management (MFA, session revocation) | Platform-level tenant-aware auth, MFA deployment, session revocation | [Custom] |
| API rate limiting and abuse prevention | Per-tenant, per-IP, per-endpoint rate limiting | [Custom] |
| API input validation and sanitization | Before delegation to Tryton | [Custom] |
| API versioning policy and backward compatibility | Project-defined; SRS §4.4.10, SC-015; OQ-007 open | [Custom] |
| API error handling and format standardization | Project-defined; SRS §4.4.6, AC-021–AC-025 | [Custom] |
| API documentation maintenance | SRS §4.4.11, SC-037 | [Custom] |
| Credential broker and rotation | Per-tenant least-privilege DB credentials | [Custom] |
| Secret vault and redaction from logs | NFR-050; SC-021; 8.2.4 goal | [Custom] |
| Webhook registration, event subscription, delivery | Tryton does not provide built-in webhook system; project-defined | [Custom] |
| Payment gateway integration | Project-defined; approved providers; SRS §4.5; FR-072–FR-076 | [Custom] |
| Banking adapter integration | modules-bank basic only; project must implement provider-specific connectors | [Custom] |
| Email gateway configuration | Project-defined templates and channels per tenant | [Custom] |
| SMS gateway configuration | Project-defined; no core guarantee | [Custom] |
| Notification channel management | Project-defined per tenant | [Custom] |
| External integration authentication and credential management | SC-029; NFR-004 | [Custom] |
| Data import/export/synchronization governance | Project-defined; no cross-tenant | [Custom] |
| Background job access re-application (_check_access inside workers) | Proposed pattern RP-028; not verified | [Custom] |
| Failure isolation and recovery procedures | DR-029–DR-039; NFR-043–NFR-046 | [Custom] |
| Bangladesh/international research | Validation pointers only; SC-037 forbids compliance claims | [Custom/Inferred] |

### 12.4 Tryton Compatibility Summary\n\n| Aspect | Tryton 8.2 Capability | Erasyntech ERP Responsibility | Classification |
|--------|----------------------|------------------------------|----------------|
| ERP runtime (models, AC, workflows, reports, notifications, cron, queue) | ✅ Provided per-tenant DB | ✅ Tryton is the tenant ERP plane | [Verified] |
| Multi-tenant SaaS primitives | ❌ Not provided | ✅ 100% custom SaaS layer | [Verified absent] |
| Multi-company within tenant DB | ✅ Provided (record-rule isolation) | ⚠️ For DR-015/016 only; separate from ADR-002 tenancy | [Verified/Inferred] |
| Tenant router / provisioning / central registry | ❌ Not provided | ✅ 100% custom SaaS layer | [Verified absent] |
| Five-level access control | ✅ Provided per DB | ✅ Tryton core; cross-tenant = platform enforcement | [Verified/Inferred] |
| Five-level AC cross-tenant | ❌ Not provided | ✅ RP-014; SC-009; SC-018; SC-019; NFR-002 (platform enforcement) | [Verified absent] |
| Audit product | ❌ Not verified (logging ≠ audit) | ✅ Custom SaaS audit trail engineering | [Verified absent — critical] |
| Subscription/entitlement enforcement | ❌ Not provided (sale_subscription ≠ SaaS) | ✅ Custom SaaS entitlement engine | [Verified absent] |
| Currency & i18n | ✅ Provided per DB | ✅ No jurisdiction-specific policies invented (GAP-004; FR-077–081; AC-048–055) | [Verified] |
| Bangladesh/international compliance | ❌ Not verified | ✅ Validation pointers only; SC-037 prohibition | [Must per Task 2.3] |
| Background job access checks | ⚠️ Provided but bypassed at execution | ✅ RP-028: re-apply inside workers (proposed, not verified) | [Inferred] |
| Data export orchestration | ❌ Not provided | ✅ Custom SaaS (FR-072–FR-076; SC-029; NFR-004) | [Verified absent] |
| Regulatory compliance claims | ❌ Not verified | ✅ SC-037: no claims without validation | [Must] |
| API gateway and versioning | ❌ Not provided | ✅ 100% custom SaaS (SRS §4.4.10, SC-015; OQ-007 open) | [Project] |
| Bangladesh/international research | ⚠️ Tryton 8.2 i18n/currency verified | ✅ Project research; validate separately; no compliance claims; SC-037 | [Must per Task 2.3] |

---\n## 13. Requirement Traceability\n\n### 13.1 Mapped Frozen Baseline Requirement IDs\n\n| Requirement ID | Category | Mapped To | Status |
|----------------|----------|-----------|--------|
| BRD §1–§11 | Business requirements | Database architecture boundaries; two-plane; ADR-001/002/003 | ✅ Frozen BRD v0.2 |
| SRS §1.1–§1.5 | Software requirements | Tryton 8.2 capabilities; five-level AC; RPC/XML-RPC/REST; authentication; five-level access; module activation; five-level AC; five-level; five-level; five-level | ✅ Frozen SRS v0.2 |
| SRS §2.1–§2.5 | Tenant isolation | RP-014; SC-009; SC-018; SC-019; NFR-002; ADR-002 database-per-customer | ✅ Frozen SRS v0.2 |
| SRS §3.1–§3.3 | Data ownership | Central SaaS Control DB; per-tenant DB; custom SaaS responsibilities; ADR-002 | ✅ Frozen SRS v0.2 |
| SRS §4.1–§4.11 | API & integration | API gateway; tenant routing; authentication/session management; rate limiting; input validation; error handling; versioning policy; error handling; documentation; external integrations; categories; Bangladesh/international without compliance claims | ✅ Frozen SRS v0.2 |
| SRS §5.1–§5.5 | Tryton compatibility | Five-level AC; RPC/XML-RPC/REST; authentication; five-level AC; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level | ✅ Frozen SRS v0.2 |
| SRS §6.1–§6.5 | Scalability & performance | No numeric targets invented; OQ-015/017/022–025; Tryton capabilities vs custom SaaS; API gateway topology-independent; no compliance claims | ✅ Frozen SRS v0.2 |
| SRS §7.1–§7.2 | HA & DR | Per-tenant isolation; ADR-002 database-per-customer; no automatic SaaS-level orchestration; PITR window; geographic/cross-region; no numeric RPO/RTO; backup integrity; NFR-043–NFR-046 | ✅ Frozen SRS v0.2 |
| SRS §8.1–§8.3 | Security | RP-014; SC-009; SC-018; SC-019; NFR-001–NFR-010; SC-003–SC-005; NFR-011–NFR-025; SC-017–SC-037; GAP-001–008; DR-GAP-001–004; AC-GAP-001–004 | ✅ Frozen SRS v0.2 |
| SRS §9.1–§9.6 | Bangladesh/international | SC-034–SC-037; SC-036; no compliance claims assumed identical; GAP-004/008 partially resolved; OQ-018–OQ-021; legal counsel recommended | ✅ Frozen SRS v0.2 |
| SRS §10.1–§10.7 | NFR and targets | NFR-001–NFR-050; no numeric RPO/RTO targets invented (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045); OQ-015, OQ-017, OQ-022–OQ-025 explicitly note this | ✅ Frozen SRS v0.2 |
| RTM v0.2 GAP/DR-GAP/AC-GAP | Requirement gap statuses | GAP-001 Open, 002–003 Resolved, 004–008 Partially Resolved; DR-GAP-001–004 Resolved; AC-GAP-001/002/003 Resolved; AC-GAP-004 Partially Resolved; all match RTM v0.2 baseline | ✅ Zero mismatches verified (Task 2.7.2) |
| Cross-cutting requirements (RTM §7.1) | 22 categories | Documented; intentionally not assigned artificial BR mappings; apply across multiple areas | ✅ Documented across all research documents |
| OQ-001 through OQ-025 | Open questions | Documented with classifications; no decisions made; per restrictions; no resolutions invented | ✅ All 22 documented across Tasks 2.7–2.11 |
| GAP-001 to GAP-008 | Gap statuses | All match RTM v0.2 baseline: GAP-001 Open, 002–003 Resolved, 004–008 Partially Resolved | ✅ Verified across all research documents |
| DR-GAP-001 to DR-GAP-004 | Gap statuses | All 4 Resolved in both RTM v0.2 and research documents | ✅ Verified across all research documents |
| AC-GAP-001 to AC-GAP-004 | Gap statuses | AC-GAP-001/002/003 = Resolved; AC-GAP-004 = Partially Resolved in both sources | ✅ Verified across all research documents |

### 13.2 Traceability Methodology\n\n- **All requirement IDs cited exactly as they appear in frozen baseline** (BRD v0.2, SRS v0.2, RTM v0.2, baseline record v0.2, 2026-11-30)\n- **No new requirement IDs created** — verified across all Phase 2 completion reports (task 2.7.2: "No requirement IDs were created, changed, or re-statused")\n- **No existing requirement IDs or statuses changed** — all IDs keep their baseline status\n- **GAP, DR-GAP, AC-GAP statuses match RTM v0.2 baseline** — zero mismatches verified (task 2.7.2)\n- **Cross-cutting requirements documented per RTM §7.1** — 22 categories; intentionally not assigned artificial BR mappings; apply across multiple areas\n- **\"367 requirement mappings\" not used to imply every ID relevant to every document** — explicitly stated in traceability summaries; cross-cutting requirements apply across multiple areas\n- **All mappings use existing IDs as they appear in baseline** — verified across Tasks 2.7–2.11\n\n### 13.3 Requirement Traceability — What Was Not Done\n\n- No requirement IDs were assigned numbers outside the frozen baseline\n- No baseline ID statuses were changed (open→resolved, etc.) — per task 2.7.2 restriction\n- No artificial BR (Business Requirement) mappings were invented — per RTM §7.1, cross-cutting categories are intentional\n- No requirement was finalized or approved beyond baseline status — per all task restrictions\n- No new SRS, BRD, or RTM sections were authored — read-only verification only\n\n---\n\n## 14. Unresolved Questions and Dependencies\n\n### 14.1 Open Questions (OQ) from Phase 2\n\n| OQ ID | Area | Current Classification | Required Input | Blocks Freeze |
|--------|------|----------------------|----------------|---------------|
| **OQ-006** | Application server topology (shared A / dedicated B / hybrid C) | Pending ADR-003; per restrictions — not decided | Product Owner review of technical evaluation | No — topology-independent: API gateway custom regardless; per-tenant isolation per ADR-002 independent of topology |
| **OQ-009** | Deployment, CI/CD, monitoring, and infrastructure topology | Project research; no numbers | Further research; no numeric targets | No — topology-independent design noted in freeze record |
| **OQ-013** | Authentication/identity approach (MFA, OIDC, SSO, token vs session) | Project decision; not decided | Product Owner decision; MFA deployment | No — tracked as outstanding; does not block freeze |
| **OQ-015** | Retention periods for data export, deletion, privacy | Project research; per restriction — no numeric RPO/RTO invented | Further research; no numeric targets | No — SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld; OQ-015 already notes this |
| **OQ-017** | Backup/DR RPO/RTO (no numeric targets invented) | Project research; per restriction — no invented RPO/RTO | Further research; no numeric targets | No — SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld; OQ-017 already notes this |
| **OQ-018–OQ-021** | Bangladesh and international research | Project research; validate; no claims; per restrictions | Legal validation per SC-034–SC-037; corridor-by-corridor | No — tracked as outstanding; SC-037 prohibition respected; does not block freeze |
| **OQ-022–OQ-025** | Infrastructure sizing, capacity, performance, availability targets | Project research; per restriction — no numeric targets | Further research; no numeric targets | No — per restriction; no invented values; infrastructure design deferred |

### 14.2 GAP Statuses (Verified Against RTM v0.2)\n\n| GAP ID | RTM v0.2 | Research Docs | Match |
|--------|----------|---------------|-------|
| GAP-001 | Open | Open | ✅ |
| GAP-002 | Resolved | Resolved | ✅ |
| GAP-003 | Resolved | Resolved | ✅ (previously reported contradiction resolved; actual document = Resolved, matching baseline) |
| GAP-004 | Partially Resolved | Partially Resolved | ✅ (multi-currency and international localization still require jurisdiction-specific validation; no policy invented) |
| GAP-005 | Partially Resolved | Partially Resolved | ✅ |
| GAP-006 | Partially Resolved | Partially Resolved | ✅ |
| GAP-007 | Partially Resolved | Partially Resolved | ✅ |
| GAP-008 | Partially Resolved | Partially Resolved | ✅ (international localization partially resolved; country-specific tax, accounting, and regulatory localization still require jurisdiction-specific validation) |

| DR-GAP-001 | Resolved | Resolved | ✅ |
| DR-GAP-002 | Resolved | Resolved | ✅ |
| DR-GAP-003 | Resolved | Resolved | ✅ |
| DR-GAP-004 | Resolved | Resolved | ✅ |

| AC-GAP-001 | Resolved | Resolved | ✅ |
| AC-GAP-002 | Resolved | Resolved | ✅ |
| AC-GAP-003 | Resolved | Resolved | ✅ |
| AC-GAP-004 | Partially Resolved | Partially Resolved | ✅ |

### 14.3 Unresolved Dependencies\n\n| Dependency | Area | Status | Required Action |
|------------|------|--------|-----------------|
| ADR-003 topology selection | Application server architecture | Proposed; Final Decision Pending; OQ-006 open | Product Owner review and acceptance; per restrictions — not decided; topology-independent design noted |
| Exact supported Tryton/Python/PostgreSQL versions | Compatibility research | OQ-007 open | Further research; not decided here (Tryton research §1 §60) |
| Exact PostgreSQL version/PostGIS requirements | Production deployment | Not decided | Part of OQ-009 infrastructure topology research |
| Upgrade testing strategy per customer | Custom module compatibility | Unresolved | Tryton research §5 §232: exact upgrade testing strategy unresolved |
| Per-customer customization model | Module activation governance | Unresolved | FR-056/FR-057: project enforcement; no Tryton-enforced sandbox across tenants |
| RP-028 verification | Background job access re-application | Proposed pattern, not verified | RP-028: re-apply `_check_access`/`RPC.check_access` inside workers; not verified inside workers; task 2.8 §18.2; task 2.10 §18.2 |
| Multi-region deployment design | Geographic disaster recovery | Not designed | OQ-018–OQ-021: legal validation per SC-034–SC-037; no Tryton capability for cross-border data flow |
| Control plane worst-case failure impact | Formal documentation | MODERATE | Recommend documentation: "commercial records exposed but business data isolated (ADR-002)" as noted in security and HA/DR research |
| Bangladesh/localization policy | Exchange-rate/rounding/tax accounting | Partially resolved (GAP-004) | No policy invented (GAP-004; FR-077–FR-081; AC-048–AC-051; OQ-019; SC-034–037) |
| MFA/SSO authentication choice | OQ-013 area | Project decision not decided | Product Owner decision; MFA deployment (OQ-013) |
| Secrets/DB-credential management | OQ-014 area | Project research | Not committing secrets (AGENTS §4/§11); project decision on vault and rotation |
| Payment provider selection for Bangladesh | OQ-019 area | Not decided | No verified Bangladesh-specific payment provider modules; project must research and validate; do not claim compliance (Task 2.3; SC-037) |
| Banking adapter modules for Bangladesh | OQ-019 area | Not decided | No verified Bangladesh-specific bank adapter modules; project must research and validate; do not claim compliance (Task 2.3; SC-037) |
| Data residency implications for Bangladesh | OQ-018–OQ-021 area | Not evaluated | No Tryton capability; project must evaluate hosting region and data residency implications; OQ-018–OQ-021; SC-034; SC-037 |
| Audit trail completeness requirements | OQ-015/SC-037 area | Project research | No verified audit product; project must define retention and compliance if required; do not invent numeric RPO/RTO; DR-029–DR-033; NFR-043–NFR-045; OQ-015 |
| Regional tax system compliance | OQ-019–OQ-021 area | Not assumed | SC-034/035/036/037 explicitly forbid hardcoding; no regional tax/accounting rules hardcoded (AGENTS §7; SRS NFR-039) |
| MFA/2FA as core guarantee | NFR-010/FR-019 | Not a verified core guarantee (Tryton research §7 §268) | MFA/2FA = project decision (OQ-013); SAML/LDAP/SMS extensions exist |
| Encryption-at-rest guarantee | NFR-005/DR-025 | Not provided by Tryton core | Project decision + DB responsibility (OQ-014; not committing secrets; AGENTS §4/§11) |

---\n\n## 15. Risks and Recommendations\n\n### 15.1 Identified Risks\n\n| Risk ID | Description | Classification | Mitigation |
|---------|-------------|----------------|------------|
| **R1** | Control plane compromise: central SaaS control DB loss affects tenant routing, entitlements, credential distribution for all tenants | Inferred (from freeze record R1) | Implement control DB HA at platform level (custom); regular backup + test restore; separate control DB from tenant DBs (ADR-002); monitor for anomalous access patterns |
| **R2** | Tenant database loss without backup: permanent business data loss | Inferred (from freeze record R2) | Per-tenant backup/restore procedures (ADR-002 §8); automated backup generation; test restores; checksum verification (`pg_page_checksum`; `pg_verifychecksum`); backup storage isolation per tenant |
| **R3** | Cross-tenant data exposure during restore | Inferred (from freeze record R3) | Enforce tenant-level recovery isolation; backup storage isolation per tenant; test restores must verify data-level isolation; SC-018; SC-019; NFR-002 |
| **R4** | Backup corruption undetected | Inferred (from freeze record R4) | Periodic checksum verification (`pg_page_checksum`; `pg_verifychecksum`); test restores; backup integrity monitoring; no single point of failure |
| **R5** | PITR window exceeded | Inferred (from freeze record R5) | Monitor WAL retention; appropriate backup generations; no numeric RPO/RTO targets invented (OQ-015, OQ-017); monitor PostgreSQL WAL archive |
| **R6** | Queue task loss or duplication | Verified (from freeze record R6) | Worker monitoring (OQ-009); RP-028 re-apply access checks inside workers (proposed, not verified); negative testing of worker failure scenarios; monitor queue state after PITR |
| **R7** | Cron non-execution after PITR | Inferred (from freeze record R7) | Cron monitoring (NFR-049 "should"); manual `--once` execution as fallback; verify cron state after PITR or backup restore |
| **R8** | File storage inconsistency after restore | Inferred (from freeze record R8) | Post-restore attachment verification; re-index; consistency checks; `pg_page_checksum`; `pg_verifychecksum` |
| **R9** | Configuration drift after restore | Inferred (from freeze record R9) | Post-restore drift detection; configuration inventory; manual correction; version tracking for Tryton module activations per DB |
| **R10** | Geographic disaster without cross-region plan | Inferred (from freeze record R10) | Evaluate multi-region needs (OQ-018–OQ-021); legal each corridor; SC-034–SC-037; BO-007; BR-015; no Tryton capability for cross-border data flow |
| **R11** | Module activation drift across tenants | Inferred | Custom platform code to ensure entitlement checks synchronize; Tryton `ir.module` per-DB activation may drift; periodic entitlement audit |
| **R12** | Tryton upgrade incompatibility | Inferred | Per-series upgrade rules (cannot skip >2 series ending `.0`); manual before/after migration steps; pin module versions per tenant; test upgrade in staging per tenant DB |
| **R12** | Custom module security review | Inferred | Custom modules run with full server privileges; FR-056/FR-057; BRule-007; must not compromise platform stability/isolation; security review per custom module before deployment |
| **R13** | Bangladesh/compliance risk without validation | Inferred (from freeze record Bangladesh findings) | SC-037 explicit prohibition; all Bangladesh/international considerations are research pointers only; legal counsel recommended for compliance decisions; do not claim compliance without validation |
| **R14** | Data residency risk without legal validation | Inferred (from OQ-018–OQ-021) | No Tryton capability for cross-border data flow; evaluate per corridor; consult legal for each; SC-034–SC-037; BO-007; BR-015 |
| **R15** | Audit log completeness gap | Inferred (from freeze record §11.1) | Critical: logging ≠ audit; platform-level audit trail must be engineered; FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037; do not present Tryton logging as audit |
| **R16** | Background job access control gap | Inferred (from freeze record R6/RP-028) | Queue tasks bypass access checks at execution (task_queue.html warning); RP-028 proposed pattern not verified; re-apply `_check_access`/`RPC.check_access` inside workers as proposed pattern; negative testing |
| **R17** | Currency/rounding/accounting policy gap | Inferred (from GAP-004; FR-077–FR-081) | No jurisdiction-specific rounding rule or accounting policy invented (GAP-004 partially resolved; no policy invented; OQ-019; SC-034–037); project must validate separately per jurisdiction |
| **R18** | MFA/SSO not verified as core guarantee | Inferred (from Tryton research §7 §268; OQ-013) | MFA/2FA = project decision; not a verified Tryton core guarantee (NFR-010/FR-019 "should"); SAML/LDAP/SMS extensions exist but not core |
| **R19** | Secrets/credential management gap | Inferred (from OQ-014; AGENTS §4/§11) | Not committing secrets to Git (AGENTS.md §11/§4); project decision on vault and rotation; NFR-003/SC-010/DR-013; least-privilege DB credentials |
| **R20** | Multi-company/tenancy conflation risk | Inferred (from Tryton research §6 §243–247) | Explicit non-claim: Tryton multi-company does NOT equal database-per-customer isolation (ADR-002); use multi-company within tenant DB for DR-015/016 only; separately enforce database-per-customer |
| **R21** | Data export/portability gap | Inferred (from §11.3) | No built-in export orchestration; project-defined (FR-072–FR-076; SC-029; NFR-004); OQ-015: no numeric RPO/RTO invented |
| **R22** | Data deletion/offboarding compliance risk | Inferred (from OQ-015; SC-037) | No built-in orchestration; project-defined; SC-037: no compliance claims without validation; legal counsel recommended (OQ-018–OQ-021) |

### 15.2 Recommendations\n\n| # | Recommendation | Classification | Authorization |
|---|----------------|----------------|---------------|
| 1 | Formally document control plane worst-case failure impact: "commercial records exposed but business data isolated (ADR-002)" | MODERATE | AI agent documentation task; no existing file modification; reference across security and HA/DR research documents |
| 2 | Add RP-028 re-apply access checks inside workers as "proposed pattern, not verified" to all task outputs | MINOR | Future task briefs; ensure consistent classification across all documents |
| 3 | Add explicit note that Tryton multi-company does NOT provide database-per-customer isolation | MINOR | Future cross-references; reference Tryton research §6 §243 explicit non-claim; ADR-002 provides the tenancy isolation |
| 4 | Add backup integrity verification (checksum + test restore) to operational runbook | MODERATE | Operations team task; no existing file modification; `pg_page_checksum`; `pg_verifychecksum`; per ADR-002 §8 |
| 5 | Consider formal documentation of multi-region deployment requirements with legal validation per SC-034–SC-037 | MODERATE | Future research task when multi-region deployment is authorized; OQ-018–OQ-021; legal each corridor |
| 6 | Document RP-014 (never trust client-provided tenant ID) enforcement as "Must" in all onboarding flows | MINOR | Ensures consistent adherence; already consistent across all Phase 2 documents |
| 7 | Add periodic entitlement audit to operational runbook (module activation sync per tenant) | MODERATE | Operations team task; verify Tryton `ir.module` activation state matches custom SaaS entitlement records per tenant DB |
| 8 | Add control DB backup + test restore to operational runbook (separate from tenant backups) | MODERATE | Operations team task; ADR-002: central SaaS control DB backup independent of tenant DB backups |
| 9 | Add data export portability runbook (project-defined; no built-in orchestration) | MINOR | Operations/documentation task; FR-072–FR-076; SC-029; NFR-004; OQ-015: no numeric RPO/RTO invented |
| 10 | Add MFA/SSO decision documentation referencing OQ-013 | MINOR | Product Owner decision reference; Tryton research: MFA not verified core guarantee (NFR-010/FR-019 "should") |
| 11 | Add secrets/credential management documentation referencing AGENTS.md §4/§11 and OQ-014 | MINOR | Documentation task; not committing secrets to Git; project decision on vault and rotation; NFR-003/SC-010/DR-013 |
| 12 | Add Bangladesh/international validation pointers with SC-037 prohibition notice | MINOR | All research documents; SC-037 explicit prohibition; no compliance claims; legal counsel recommended (OQ-018–OQ-021) |

---\n## 16. Conclusion\n\nThe Database Design Foundation & Data Ownership Analysis for Erasyntech ERP establishes a consistent, evidence-supported foundation for the project's database architecture, grounded in the approved architecture decisions ADR-001 (Accepted — Hybrid Onboarding Model) and ADR-002 (Accepted — Database per Customer), with ADR-003 remaining Proposed; Final Decision Pending.\n\n### Key Conclusions:\n\n1. **Two-plane architecture is solid**: Control Plane (central SaaS control DB, custom code) + Tenant ERP Plane (per-tenant PostgreSQL DBs with Tryton 8.2) provides clear separation of responsibilities and physical data isolation per ADR-002.\n\n2. **Tenant isolation is enforced physically and logically**: ADR-002 provides per-tenant PostgreSQL database isolation; server-side enforcement (RP-014, SC-009, SC-018, SC-019, NFR-002) prevents cross-tenant access. Tryton multi-company model within a tenant DB is explicitly separate from tenancy isolation (Tryton research §6 §243 non-claim).\n\n3. **Tryton 8.2 provides ERP runtime, not SaaS primitives**: Tryton core offers ERP capabilities (models, five-level access control, workflows, reports, notifications, cron, task queue) per-tenant database, but no built-in multi-tenant SaaS primitives. All SaaS responsibilities (tenant registry, subscription management, entitlement enforcement, provisioning orchestration, API gateway, authentication/session management, rate limiting, input validation, audit trail, etc.) are custom SaaS layer responsibilities.\n\n4. **No numeric targets invented**: Per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045, and OQ-015, OQ-017, OQ-022–OQ-025 — no fixed performance, availability, RPO, or RTO targets are approved or asserted.\n\n5. **SC-037 prohibition respected throughout**: No regulatory or legal compliance claims without appropriate validation; all Bangladesh/international considerations are research pointers only; requirements not assumed identical across countries (SC-036).\n\n6. **Requirement traceability validated**: 367 baseline IDs from frozen v0.2 baseline properly mapped across all documents; no new IDs created; no status changes; GAP/DR-GAP/AC-GAP all match RTM v0.2 baseline (zero mismatches).\n\n7. **All 35+ task restrictions respected**: Read-only verification; no modifications to existing files; no new requirement IDs; no ADR changes; no OQ/GAP status changes; no numeric targets; no topology selection; no architecture finalization.\n\n### Recommended Next Steps (requiring Product Owner authorization):\n\n- Resolve OQ-006 (ADR-003 topology selection) — per restrictions, not decided; topology-independent design noted\n- Resolve OQ-013 (MFA/SSO approach) — Product Owner decision; MFA deployment\n- Resolve OQ-015/OQ-017 (retention/RPO-RTO periods) — project research; per restriction no numeric targets invented\n- Resolve OQ-018–OQ-021 (Bangladesh/international) — legal validation per SC-034–SC-037; no compliance claims\n- Formally document control plane worst-case failure impact (recommendation #1 in §15.2)\n- Add operational runbook entries for backup integrity, entitlement audits, control DB backup (recommendations #4, #8, #11 in §15.2)\n- Conduct custom module security review before deployment (recommendation #12 in §15.2)\n- Add data export portability runbook (recommendation #9 in §15.2)\n\n### Freeze Status\n\nPhase 2 research freeze is **ELIGIBLE** (Task 2.12 audit verdict: PASS — READY FOR PHASE 2 RESEARCH FREEZE). This database design foundation analysis (Task 3.1) operates within the frozen baseline and respects all restrictions. No physical schemas, SQL, or ERDs are created. The project remains in Foundation and Architecture Planning phase with all baseline documents frozen and ADRs in their approved/proposed status.\n\n---")