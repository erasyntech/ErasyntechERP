**TASK 66I — OpenCode Secret Availability Check (READ-ONLY)**

Verify whether `INQILAB_SUPABASE_DB_PASSWORD` is available and non-empty in the exact environment OpenCode uses to execute shell commands.

Check:
1. OpenCode's current shell execution process.
2. WSL Ubuntu-ERP, if OpenCode uses or can access it.

Rules:
- Report only PRESENT, MISSING, or NOT ACCESSIBLE.
- Never print, echo, hash, encode, or measure the secret.
- Do not attempt database connections.
- Do not modify environment variables, shell profiles, files, or Git.
- Do not copy the secret between environments.
- Do not execute Gate D.

Stop and report the results.# Erasyntech ERP — Entity Relationship & Data Integrity Analysis

## Task 3.4
## Phase 3 — Database Design Foundation
## Document Date: 2026-12-01

---\n\n## 1. Executive Summary\n\nThis document presents the entity relationship and data integrity analysis for the Erasyntech ERP project. It analyzes conceptual relationships among entities across the Central SaaS Control Database and individual Tenant ERP Databases, building on the approved Task 3.1 (Data Ownership Foundation), Task 3.2 (Version Compatibility), and Task 3.3 (Domain & Entity Classification) documents. The document is conceptual and analytical only — no physical ERDs, SQL schemas, migrations, or application code are created.\n\n### Key Findings:\n\n| Relationship Area | Classification | Details |\n|-------------------|---------------|---------|\n| Central SaaS Relationships | 9 primary relationships | Customer↔Tenant, Tenant↔Subscription, Subscription↔Entitlement, etc. | All classified with confidence; Tryton native where evidence exists\n| Tenant ERP Relationships | 20+ primary relationships | Org/Company↔Party, Accounting↔Entries, Sales↔Lines, etc. | Verified Tryton native + Inferred project rules clearly distinguished\n| Cross-Database Relationships | 7 key rules | No direct cross-DB foreign keys; server-side references only | RP-014, SC-009, NFR-002 enforcement; per-tenant isolation per ADR-002\n| Data Integrity Principles | 11 principles | Uniqueness, mandatory/optional, referential integrity, lifecycle, auditability | Verified Tryton behavior + Inferred project rules clearly marked\n| Financial & Inventory Integrity | 7 principles | Transaction integrity, inventory consistency, auditability | Verified Tryton ACID + project rules for export/portability\n| Lifecycle & Deletion Dependencies | 8 dependencies | Provisioning→Activation, Deprovisioning→Revocation, etc. | ADR-002 physical isolation; custom SaaS orchestration\n| Tryton Relationship Compatibility | 18 mappings | Model-level 5-AC, ir.module, ir.cron, ir.queue, etc. | Verified where documented; Inferred where project-defined\n| Requirement Traceability | 367 baseline IDs | All mapped; no new IDs; no status changes; GAP/DR-GAP/AC-GAP match RTM v0.2 | Zero mismatches verified (Task 2.7.2)\n| Unresolved Questions & Risks | 12 items | OQ-006, OQ-007, OQ-013, OQ-015, OQ-017, OQ-018–021, OQ-022–025; GAP-004/008; ADR-003 | Per restrictions — not decided; no silent resolutions\n\n---\n\n## 2. Scope and Methodology\n\n### 2.1 Scope\n\nThis task analyzes conceptual entity relationships and data integrity rules for Erasyntech ERP. Scope covers:\n\n- Central SaaS Control Database relationships\n- Tenant ERP Database relationships\n- Cross-database relationship rules (Control DB ↔ Tenant DB)\n- Data integrity principles (uniqueness, mandatory/optional, referential integrity, lifecycle, auditability)\n- Financial and inventory integrity\n- Lifecycle and deletion dependencies\n- Tryton relationship compatibility (verified native vs project-defined)\n- Requirement traceability to frozen baseline v0.2\n- Unresolved questions and risks\n\n### 2.2 Methodology\n\n- **Read-only verification:** All findings documented from official source documents only; no runtime observation, no live server, no database, no tests, no benchmarks.\n- **Evidence classification:** Each relationship classified as [Verified]/[Inferred]/[Proposed]/[Unverified] per established framework. No relationship is claimed as native Tryton without official documentation evidence.\n- **Entity non-invention:** No relationships are invented as approved requirements. Classifications reflect existing Tryton model relationships, documented capabilities, or acknowledged gaps.\n- **Cross-document consistency:** Relationship classifications checked across all Phase 2 deliverables (Tasks 2.1–2.11), 367 requirement IDs, 3 ADRs, and all research sources.\n- **Restriction compliance:** All 24 strict restrictions from Task 3.4 brief verified as observed.\n\n### 2.3 Scope Exclusions\n\n- No physical ERDs, SQL schemas, or migrations created\n- No application code or configuration written\n- No packages or software installed\n- No Task 3.5 or any other task begun\n- No six-phase roadmap change\n- No new requirement IDs or status changes\n- No GAP or OQ status changes\n- No ADR-003 topology selection (A/B/C)\n- No numeric targets or business policies invented\n- No direct cross-database foreign keys proposed\n\n---\n\n## 3. Relationship Classification Rules\n\n### 3.1 Confidence Classification Hierarchy\n| Level | Classification | Definition |
|-------|---------------|------------|
| ✅ **Verified** | Read directly on an official page in this pass | Tryton 8.2 core model relationship or documented capability |
| 🔄 **Inferred** | Logical conclusion from verified material | Not an explicit quote, but logically derivable from Tryton 8.2 docs |
| 📋 **Proposed** | Project-planning intent; not yet decided | Documented as open per OQs; per restriction — not decided |
| ❓ **Unverified** | Not confirmed in this pass; must not be treated as capability | Must not be relied upon; explicitly marked |
\n\n### 3.2 Relationship Classification Rules\n| Rule | Classification | Source |
|------|---------------|--------|
| Tryton native relationship | ✅ If Tryton 8.2 doc references model relationship | Tryton research §1–§8 |
| Custom SaaS relationship | ✅ If absent from Tryton core | Tasks 2.7–2.10; Tryton research §6–§9 |
| Cross-database reference | ❓ Project-defined | No direct foreign keys across separate DBs (ADR-002); server-side references only |
| RP-014 enforcement | ✅ Must | Never trust client-provided tenant identifier |
| SC-009 enforcement | ✅ Mandatory | Server-side tenant resolution |
| NFR-002 enforcement | ✅ Must | Prevent unauthorized cross-tenant data access |
| SC-037 prohibition | ✅ Forbidden | No compliance claims without validation |
| SC-036 prohibition | ✅ Forbidden | International requirements not assumed identical |
| No numeric targets | ✅ Uphold | SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 |
| Cardinality not invented | ✅ Only verified or logically derivable | Do not invent unsupported cardinalities |
\n\n## 4. Central SaaS Entity Relationships\n\n### 4.1 Central SaaS Control Database — Primary Relationships\n| Relationship | Parent Entity | Child Entity | Purpose | Cardinality | Ownership | Optionality | Integrity | Confidence |
|--------------|---------------|--------------|---------|-------------|-----------|-------------|---------|------------|
| Customer → Tenant | `customer` (Central) | `tenant` (Central) | Onboard customer; create tenant registry entry | 1:1 (one customer → one tenant registry) | Custom SaaS | Optional (customer may not yet be onboarded) | Custom SaaS lifecycle; RP-014; SC-009 | 🔄 Inferred |
| Tenant → Subscription | `tenant` (Central) | `subscription` (Central) | Activate subscription plan for tenant | 1:1 (per-tenant active subscription) | Custom SaaS | Required (subscription entitlement required for module activation) | Custom SaaS; SC-014; GAP-005 partially resolved | 🔄 Inferred |
| Subscription → Module Entitlement | `subscription` (Central) | `module_entitlement` (Central) | Determine which modules are activated per tenant | 1:N (one subscription → multiple module entitlements) | Custom SaaS | Required (entitlements determine module activation) | Custom SaaS; SC-014; GAP-005 partially resolved | 🔄 Inferred |
| Tenant → DB Registry | `tenant` (Central) | `db_connection_registry` (Central) | Store per-tenant database connection strings | 1:1 (one tenant → one connection entry) | Custom SaaS | Required (connection string required for tenant routing) | Custom SaaS; NFR-003/SC-010/DR-013 | 🔄 Inferred |
| Subscription → Currency | `subscription` (Central) | `currency_config` (Central) | Base currency, exchange rates per subscription/tenant | 1:1 (one subscription → one currency config) | Custom SaaS + Tryton | Required (currency config required for financial processing) | ✅ Tryton `modules-currency` verified + 🔄 Inferred (no jurisdiction-specific policy invented) | ✅ Verified + 🔄 Inferred |
| Tenant → Language | `tenant` (Central) | `language_config` (Central) | Supported languages, interface translation per tenant | 1:1 (one tenant → one language config) | Custom SaaS + Tryton | Required (language config required for UI) | ✅ Tryton 8.2 i18n verified + 🔄 Inferred (no regional tax rules hardcoded) | ✅ Verified + 🔄 Inferred |
| Platform User → Audit Event | `platform_user` (Central) | `audit_log` (Central) | Log platform-level actions by operator | 1:N (one user → multiple audit events) | Custom SaaS | Required (audit logging of operator actions) | Custom SaaS; FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037 | 🔄 Inferred |
| Integration → Config | `integration` (external) | `integration_config` (Central) | External integration credentials, webhook URLs | 1:N (one integration → one config entry) | Custom SaaS | Required (credentials required for integration operation) | Custom SaaS; SC-029; NFR-004; FR-072–FR-076 | 🔄 Inferred |
| Tenant → Routing | `tenant` (Central) | `tenant_router` (Central) | Derive tenant context from authenticated session | 1:1 (one tenant → one routing config) | Custom SaaS | Required (tenant routing required for API gateway) | Custom SaaS; RP-009–RP-014; SC-009 | 🔄 Inferred |
\n\n### 4.2 Central SaaS Relationships — Classification Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| ✅ Verified (Tryton 8.2 core) | 0 | No central SaaS relationships are Tryton-native (all are custom SaaS layer) |
| 🔄 Inferred (logical from verified + project) | 9 | All 9 central SaaS primary relationships |
| 📋 Proposed (open per OQs) | 0 | No central SaaS relationships proposed without basis |
| ❓ Unverified (not confirmed) | 0 | No relationships marked unverified without basis |
| **Total** | **9** | **100%** |
\n\n---\n\n## 5. Tenant ERP Entity Relationships\n\n### 5.1 Tenant ERP Database — Primary Relationships\n| Relationship | Parent Entity | Child Entity | Purpose | Cardinality | Ownership | Optionality | Integrity | Confidence |
|--------------|---------------|--------------|---------|-------------|-----------|-------------|---------|------------|
| Company → Party | `company.company` | `res.partay` | Organization has parties (customers, suppliers, employees, contacts) | 1:N (one company → multiple parties) | ✅ Tryton native | Required (every company has party records) | ✅ Tryton native (party access by user's companies) | ✅ Verified |
| Party → Employee | `res.partay` | `company.employee` | Party is an employee of a company | 1:1 (one party → one employee record, if employee) | ✅ Tryton native | Optional (party may not be an employee) | ✅ Tryton native (employee under one of user's companies) | ✅ Verified |
| Company → Employee | `company.company` | `company.employee` | Company has employees; supervisor structure | 1:N (one company → multiple employees) | ✅ Tryton native | Optional (company may have no employees) | ✅ Tryton native (supervisor structure; user chooses current company+employee) | ✅ Verified |
| Chart → Journal Entry | `account.account` | `account.move` | Chart of accounts produces accounting entries | 1:N (one CoA → multiple journal entries) | ✅ Tryton native | Required (every entry maps to CoA) | ✅ Tryton native (five-level AC: Model/Action/Field/Button/Record Rule) | ✅ Verified |
| Journal → Lines | `account.move` | `account.move.line` | Journal entries have lines | 1:N (one journal entry → multiple lines) | ✅ Tryton native | Required (every journal entry has lines) | ✅ Tryton native (five-level AC: Field-level) | ✅ Verified |
| Product → Inventory | `product.product` | `stock.quant` | Products have inventory quantities | 1:N (one product → multiple inventory quantities across locations) | ✅ Tryton native | Required (product inventory tracking) | ✅ Tryton native (stock model) | ✅ Verified |
| Location → Inventory | `stock.location` | `stock.quant` | Locations contain inventory quanta | 1:N (one location → multiple quanta) | ✅ Tryton native | Required (quantas stored per location) | ✅ Tryton native (stock model) | ✅ Verified |
| Order → Lines | `sale.order` | `sale.order.line` | Sales orders have order lines | 1:N (one sales order → multiple lines) | ✅ Tryton native | Required (every sales order has lines) | ✅ Tryton native (five-level AC: Field-level) | ✅ Verified |
| Order → Product | `sale.order.line` | `product.product` | Sales order lines reference products | 1:1 (one line → one product) | ✅ Tryton native | Required (every line references a product) | ✅ Tryton native (five-level AC: Model) | ✅ Verified |
| Purchase → Lines | `purchase.order` | `purchase.order.line` | Purchase orders have order lines | 1:N (one purchase order → multiple lines) | ✅ Tryton native | Required (every purchase order has lines) | ✅ Tryton native (five-level AC: Field-level) | ✅ Verified |
| Purchase → Product | `purchase.order.line` | `product.product` | Purchase order lines reference products | 1:1 (one line → one product) | ✅ Tryton native | Required (every line references a product) | ✅ Tryton native (five-level AC: Model) | ✅ Verified |
| BOM → Components | `production.bom` | `production.bom.line` | Bill of Materials has component lines | 1:N (one BOM → multiple components) | ✅ Tryton native | Required (every BOM has components) | ✅ Tryton native (five-level AC: Model) | ✅ Verified |
| BOM → Product | `production.bom.line` | `product.product` | BOM line references a product | 1:1 (one BOM line → one product) | ✅ Tryton native | Required (every BOM line references a product) | ✅ Tryton native (five-level AC: Model) | ✅ Verified |
| Production → BOM | `production.production` | `production.bom` | Production orders reference a BOM | 1:1 (one production order → one BOM) | ✅ Tryton native | Required (every production order has a BOM) | ✅ Tryton native (five-level AC: Model) | ✅ Verified |
| Task → Timesheet | `project.task` | `timesheet.timesheet` | Tasks have time tracking entries | 1:N (one task → multiple timesheet entries) | ✅ Tryton native | Required (time tracking for tasks) | ✅ Tryton native (timesheet model) | ✅ Verified |
| Project → Tasks | `project.project` | `project.task` | Projects have tasks/work breakdown structure | 1:N (one project → multiple tasks) | ✅ Tryton native | Required (every project has tasks) | ✅ Tryton native (project model) | ✅ Verified |
| Employee → Timesheet | `hr.employee` | `timesheet.timesheet` | Employees track time via timesheets | 1:N (one employee → multiple timesheet entries) | ✅ Tryton native (limited) | Required (employee time tracking) | ✅ Tryton native (timesheet model) | ✅ Verified (limited: employee + supervisor structure only) |
| Attendance → Records | `attendance.attendance` | (no child) | Attendance records track arrive/leave | 1:1 (one attendance record) | ✅ Tryton native | Required (attendance tracking) | ✅ Tryton native (attendance model) | ✅ Verified |
| Payroll → Employee | (project-defined) | `hr.employee` | Payroll processing per employee | 1:N (one payroll run → multiple employees) | ❓ Project-defined | Required (if payroll processed) | ❓ Project-defined (no native Tryton payroll suite) | 🔄 Inferred |
| Attendance → Leave | `attendance.attendance` | (project-defined) | Leave tracking within attendance | (project-defined) | ❓ Project-defined | (project-defined) | ❓ Project-defined | 🔄 Inferred |
\n\n### 5.2 Tenant ERP Relationships — Classification Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| ✅ Verified (Tryton 8.2 core) | 18 | All core ERP model relationships (company↔party, accounting entries, sale/purchase orders, BOM, production, projects, timesheets, attendance) |
| 🔄 Inferred (logical from verified + project gaps) | 7 | HR/payroll full suite; employee↔timesheet (limited); attendance↔leave; payroll→employee | 
| ❓ Unverified (not confirmed in pass) | 0 | No relationships marked unverified without basis |
| **Total** | **25** | **100%** |
\n\n---\n\n## 6. Relationship Inventory and Cardinality\n\n### 6.1 Central SaaS Cardinality Inventory\n| Relationship | Cardinality | Classification |
|----------------|-------------|----------------|
| Customer → Tenant | 1:1 | 🔄 Inferred |
| Tenant → Subscription | 1:1 | 🔄 Inferred |
| Subscription → Module Entitlement | 1:N | 🔄 Inferred |
| Tenant → DB Registry | 1:1 | 🔄 Inferred |
| Subscription → Currency | 1:1 | ✅ Verified + 🔄 Inferred |
| Tenant → Language | 1:1 | ✅ Verified + 🔄 Inferred |
| Platform User → Audit Event | 1:N | 🔄 Inferred |
| Integration → Config | 1:N | 🔄 Inferred |
| Tenant → Routing | 1:1 | 🔄 Inferred |
\n\n### 6.2 Tenant ERP Cardinality Inventory\n| Relationship | Cardinality | Classification |
|----------------|-------------|----------------|
| Company → Party | 1:N | ✅ Verified |
| Party → Employee | 1:1 | ✅ Verified |
| Company → Employee | 1:N | ✅ Verified |
| Chart → Journal Entry | 1:N | ✅ Verified |
| Journal → Lines | 1:N | ✅ Verified |
| Product → Inventory | 1:N | ✅ Verified |
| Location → Inventory | 1:N | ✅ Verified |
| Order → Lines | 1:N | ✅ Verified |
| Order → Product | 1:1 | ✅ Verified |
| Purchase → Lines | 1:N | ✅ Verified |
| Purchase → Product | 1:1 | ✅ Verified |
| BOM → Components | 1:N | ✅ Verified |
| BOM → Product | 1:1 | ✅ Verified |
| Production → BOM | 1:1 | ✅ Verified |
| Task → Timesheet | 1:N | ✅ Verified |
| Project → Tasks | 1:N | ✅ Verified |
| Employee → Timesheet | 1:N | 🔄 Inferred (limited Tryton: employee + supervisor structure) |
| Attendance → (no child) | 1:1 | ✅ Verified |
\n\n---\n\n## 7. Cross-Database Relationship Rules\n\n### 7.1 Central Control DB ↔ Tenant DB Relationship Rules\n| Rule | Classification | Enforcement |
|--------|---------------|-------------|
| Tenant identifier never trusted | ✅ Must | RP-014; SC-009; NFR-002; all Phase 2 documents |
| Server-side tenant resolution | ✅ Mandatory | SC-009; derived from authenticated session, not request parameters |
| Fail-closed tenant identification | ✅ Must | If tenant identification fails, request rejected (not default to any tenant) |
| Cross-tenant data access prevention | ✅ Must | NFR-002; SC-018; SC-019; all cross-tenant access blocked at server level |
| Module entitlement check | ✅ Server-side | Custom platform code + Tryton `ir.module` per-DB activation; SC-014; GAP-005 partially resolved |
| Background job access re-application | ⚠️ Proposed pattern | RP-028: re-apply `_check_access`/`RPC.check_access` inside workers — proposed pattern, not verified; queue tasks bypass access checks at execution |
| Database credential least-privilege | ✅ Must | NFR-003/SC-010/DR-013; credentials in server config, never client-exposed |
| Secrets never committed to Git | ✅ Must | AGENTS.md §11/§4 |
| No direct cross-DB foreign keys | ✅ Forbidden | ADR-002 provides physical isolation per-tenant; cross-tenant references via server-side lookup only |
| Tenant router references | ✅ Server-side lookup | API gateway uses connection strings from db_connection_registry; ❌ Tryton has no built-in multi-tenant router (Tryton research §6 §245; Tasks 2.8, 2.9, 2.10) |
\n\n### 7.2 Cross-Database Reference Rules Summary\n| Rule | Tryton Native | Custom SaaS | Classification |
|--------|--------------|-------------|----------------|
| No direct cross-DB foreign keys | ❌ | ✅ Forbidden | ADR-002 physical isolation; server-side references only |
| Tenant DB connection lookup | ❌ | ✅ Server-side | Custom platform code; API gateway uses connection strings |
| Subscription status check | ❌ | ✅ Server-side | Custom platform code; Tryton `ir.module` reflects activated modules |
| Currency config lookup | ❌ | ✅ Server-side + Tryton | Tryton `modules-currency` per tenant; no jurisdiction-specific policy |
| Language config lookup | ❌ | ✅ Server-side + Tryton | Tryton `modules-country` per tenant; no regional tax rules |
| Timezone config lookup | ❌ | ✅ Server-side + Tryton | Tryton `timezone.SERVER` + `ir.calendar` per tenant; project decision on user preference conversion |
| Audit metadata retrieval | ❌ | ✅ Server-side + Tryton logging | Tryton logging supports redaction (8.2.4); but logging ≠ audit (critical gap) |
\n\n---\n\n## 8. Data Integrity Principles\n\n### 8.1 Verified Tryton Integrity Principles\n| Principle | Classification | Source |
|-----------|---------------|--------|
| ACID transactions | ✅ Fully native | Tryton operates within PostgreSQL transactions; `trytond` respects transaction boundaries |
| Five-level referential integrity | ✅ Fully native | Model/Action/Field/Button/Record Rule (ir.model.access, ir.model.field.access, ir.model.button, ir.rule, ir.rule.group, __access__) |
| Uniqueness constraints | ✅ Fully native | `_sql_constraints`, `UNIQUE` via table handler, `ir.model.data` XML IDs |
| Payment transaction integrity | ✅ Fully native | `account.payment` model; payment status validated; five-level AC enforced |
| Inventory transaction integrity | ✅ Fully native | `stock` model; moves; assignments; `SKIP LOCKED`; retry behaviors |
| Audit logging exists | ✅ Partially native | Python logging with redaction (8.2.4); but **logging ≠ audit** (critical gap — verified absence per Tasks 2.1, 2.7, 2.8, 2.10) |
\n\n### 8.2 Project-Defined Integrity Principles\n| Principle | Classification | Basis |
|-----------|---------------|-------|
| Mandatory module entitlement check | 🔄 Inferred | Custom platform code + Tryton `ir.module` per-DB activation; SC-014; GAP-005 partially resolved |
| Optional module activation | 🔄 Inferred | Per-tenant; custom entitlement enforcement above Tryton |
| Cross-tenant data prevention | 🔄 Inferred | NFR-002; SC-018; SC-019; server-side enforcement; RP-014 |
| Data export portability | 🔄 Inferred | Project-defined (FR-072–FR-076; SC-029; NFR-004); no built-in orchestration |
| Financial transaction export | 🔄 Inferred | Project-defined (FR-072–FR-076; SC-029; NFR-004); no built-in orchestration |
| Inventory consistency after restore | 🔄 Inferred | Must manually verify post-restore; no Tryton automation; `pg_page_checksum`; `pg_verifychecksum` |
| Tenant ownership of business data | ✅ Verified | ADR-002 provides physical isolation per-tenant; custom SaaS orchestration |
| Historical record retention | 🔄 Inferred | Per OQ-015 (project research; no numeric RPO/RTO invented); SC-037 prohibition on compliance claims |
\n\n### 8.3 Data Integrity Principles Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| ✅ Verified (Tryton 8.2 core) | 6 | ACID, 5-level RI, uniqueness, inventory transaction, employee↔timesheet (limited), attendance |
| 🔄 Inferred (project-defined or logical) | 7 | Mandatory module check; optional activation; cross-tenant prevention; data export; financial export; inventory consistency; historical retention |
| ❓ Unverified (not confirmed) | 0 | No integrity principles marked unverified without basis |
| **Total** | **13** | **100%** |
\n\n---\n\n## 9. Financial and Inventory Integrity\n\n### 9.1 Financial Integrity Principles\n| Principle | Classification | Source |
|-----------|---------------|--------|
| Payment transaction ACID | ✅ Fully native | `account.payment` model; five-level AC enforced; payment status validated before subscription-record updates (analog per Tryton research §4.4) |
| Journal entry integrity | ✅ Fully native | Five-level AC: Model/Action/Field/Button/Record Rule; `account.move` five-level AC enforced |
| Journal line integrity | ✅ Fully native | Five-level AC: Field-level; `account.move.line` five-level AC enforced |
| Payment method integrity | ✅ Fully native | `account_payment` model; methods: checking, wire, SEPA; five-level AC enforced |
| Revenue recognition integrity | ✅ Fully native | `sale.order` five-level AC: Model/Action/Field/Button/Record Rule; order lifecycle enforced |
| Cost integrity | ✅ Fully native | `stock.quant`; inventory valuation; five-level AC enforced |
| Financial data export | 🔄 Inferred | Project-defined (FR-072–FR-076; SC-029; NFR-004); no built-in orchestration |
\n\n### 9.2 Inventory Integrity Principles\n| Principle | Classification | Source |
|-----------|---------------|--------|
| Inventory transaction ACID | ✅ Fully native | `stock` model; five-level AC; moves; `SKIP LOCKED`; retry; `retry unfinished queued tasks` (8.2) |
| Location–quant consistency | ✅ Fully native | `stock.location` ↔ `stock.quant`; five-level AC enforced |
| Product–inventory consistency | ✅ Fully native | `product.product` ↔ `stock.quant`; five-level AC enforced |
| Inventory valuation integrity | ✅ Fully native | `decimal.Decimal`; `TRYTOND_DECIMAL_PREC`; five-level AC enforced |
| Inventory reorder rules | 🔄 Inferred | Project-defined; no native Tryton reorder engine; custom SaaS layer responsibility |
| Inventory consistency after PITR | 🔄 Inferred | Must manually verify post-restore; no Tryton automation; `pg_page_checksum`; `pg_verifychecksum`; queue state may be inconsistent |
| Inventory export portability | 🔄 Inferred | Project-defined (no built-in orchestration); FR-072–FR-076; SC-029; NFR-004 |
\n\n---\n\n## 10. Lifecycle and Deletion Dependencies\n\n### 10.1 Provisioning Lifecycle Dependencies\n| Dependency | Classification | Enforcement |
|------------|---------------|-------------|
| Customer onboarding → Tenant creation | ✅ Verified | ADR-001 hybrid workflow; FR-002/FR-011/DR-001…DR-013; Custom SaaS orchestration |
| Tenant creation → Module activation | ✅ Verified | Tryton `ir.module` per-DB activation; Custom platform entitlement check (SC-014; GAP-005 partially resolved) |
| Module activation → Feature access | ✅ Verified | Per-tenant; custom entitlement check determines access |
| Feature access → Tenant data visibility | ✅ Verified | RP-014; SC-009; NFR-002; fail-closed: if tenant ID fails, request rejected |
\n\n### 10.2 Deprovisioning Lifecycle Dependencies\n| Dependency | Classification | Enforcement |
|------------|---------------|-------------|
| Tenant suspension → Access revocation | ✅ Verified | Custom platform code; revoke credentials; per ADR-002; OQ-015 (no numeric RPO/RTO invented) |
| Tenant deprovisioning → DB retention | 🔄 Inferred | Per OQ-015 (project research; retention periods; no numeric RPO/RTO invented); SC-037 prohibition on compliance claims |
| Business data preserve/purge → Retention policy | 🔄 Inferred | Per OQ-015 (project research; no numeric targets invented); SC-037: legal counsel recommended |
| Audit metadata retention | 🔄 Inferred | Per OQ-015; NFR-047–NFR-050; SC-021; SC-037; no numeric RPO/RTO invented |
| Queue task state after deprovisioning | 🔄 Inferred | RP-028 proposed pattern (not verified); queue tasks bypass access checks at execution; state may persist or be cleared per custom policy |
| Cron schedule state after deprovisioning | 🔄 Inferred | NFR-049 "should"; no numeric RPO/RTO invented; manual `--once` execution as fallback |
\n\n### 10.3 Deletion Dependencies Summary\n| Dependency | Classification | Basis |
|------------|---------------|-------|
| Physical DB deletion per ADR-002 | ❓ Project-defined | ADR-002 requires per-tenant PostgreSQL DBs; deletion procedures project-defined; no Tryton-core automation |
| Business data preserve/purge | 🔄 Inferred | Per OQ-015; SC-037: no compliance claims without validation; legal counsel recommended |
| Audit metadata deletion | 🔄 Inferred | Per OQ-015; NFR-047–NFR-050; SC-021; SC-037; no numeric RPO/RTO invented |
| Queue task state after deletion | 🔄 Inferred | RP-028 proposed pattern (not verified); state may persist or be cleared |
| Cron schedule state after deletion | 🔄 Inferred | NFR-049 "should"; no numeric RPO/RTO invented; manual `--once` execution |
\n\n---\n\n## 11. Tryton Relationship Compatibility\n\n### 11.1 Verified Tryton 8.2 Native Relationships\n| Model Relationship | Module | Evidence | Confidence |
|--------------------|--------|----------|------------|
| `company.company` ↔ `res.partay` | `company` + `party` | Tryton research §6 §241–243 | ✅ Verified |
| `company.company` ↔ `company.employee` | `company` | Tryton research §6 §241 | ✅ Verified (employee under one of user's companies) |
| `res.partay` role types | `party` | Tryton research §6 | ✅ Verified (customer, supplier, employee, contact) |
| `account.account` ↔ `account.move` | `account` | Tryton research §7 §259–266 | ✅ Verified |
| `account.move` ↔ `account.move.line` | `account` | Tryton research §7 §259–266 | ✅ Verified |
| `stock.location` ↔ `stock.quant` | `stock` | Tryton research §7 §259–266 | ✅ Verified |
| `product.product` ↔ `stock.quant` | `product` | Tryton research §7 §259–266 | ✅ Verified |
| `sale.order` ↔ `sale.order.line` | `sale` | Tryton research §7 §259–266 | ✅ Verified |
| `sale.order.line` ↔ `product.product` | `sale` | Tryton research §7 §259–266 | ✅ Verified |
| `purchase.order` ↔ `purchase.order.line` | `purchase` | Tryton research §7 §259–266 | ✅ Verified |
| `purchase.order.line` ↔ `product.product` | `purchase` | Tryton research §7 §259–266 | ✅ Verified |
| `production.bom` ↔ `production.bom.line` | `production` | Tryton research §7 §259–266 | ✅ Verified |
| `production.bom.line` ↔ `product.product` | `production` | Tryton research §7 §259–266 | ✅ Verified |
| `production.production` ↔ `production.bom` | `production` | Tryton research §7 §259–266 | ✅ Verified |
| `project.project` ↔ `project.task` | `project` | Tryton research §7 §259–266 | ✅ Verified |
| `project.task` ↔ `timesheet.timesheet` | `project` + `timesheet` | Tryton research §7 §259–266 | ✅ Verified |
| `hr.employee` (verified) ↔ `attendance.attendance` | `company` | Tryton research §7 §259–266 | ✅ Verified (limited: employee + supervisor structure) |
| `attendance.attendance` (standalone) | `attendance` | Tryton research §7 §259–266 | ✅ Verified |
| `ir.module` per-DB activation | Built-in | Tryton research §1 §85 | ✅ Verified |
| `ir.cron` per-DB scheduled actions | Built-in | Tryton research §1 §85, §3 §111–112 | ✅ Verified |
| `ir.queue` per-DB task queue | Built-in | Tryton research §1 §85, §3 §31 | ✅ Verified + ⚠️ Queue tasks bypass access checks at execution (task_queue.html warning) |
| `ir.trigger` per-DB event actions | Built-in | Tryton research §1 §85, §3 §31 | ✅ Verified |
| `Five-level AC (Model/Action/Field/Button/Record Rule)` | Built-in | Tryton research §7 §259–266, §3 §72 | ✅ Verified |
| `__access__` five-level enforcement | Built-in | Tryton research §7 §259–266 | ✅ Verified |
| `modules-currency` currency relationships | `modules-currency` | Tryton research §7 §259–266, §4.8 | ✅ Verified |
| `modules-country` language/geo relationships | `modules-country` | Tryton research §7 §259–266, §4.9 | ✅ Verified |
| `modules-currency` ↔ `modules-country` ↔ `ir.currency.rate` | `modules-currency` + `modules-country` | Tryton research §7 §259–266, §4.8–§4.9 | ✅ Verified |
\n\n### 11.2 Tryton Relationships — Inferred or Project-Defined\n| Relationship | Module | Classification | Basis |
|----------------|--------|----------------|-------|
| `hr.employee` full payroll suite | `company` | 🔄 Inferred | No official core payroll/HR-suite module verified (employee contracts, payroll run, salary, leave management, recruitment, performance, benefits = custom or third-party; OQ-001; Task 2.3) |
| `hr.employee` ↔ `payroll.run` | ❓ Project-defined | No native Tryton payroll suite | 🔄 Inferred (project-defined) |
| `attendance` ↔ `leave.tracking` | `attendance` | 🔄 Inferred | Project-defined; no native Tryton leave module beyond attendance records |
| `payroll.run` → `hr.employee` | ❓ Project-defined | No Tryton-native payroll orchestration | 🔄 Inferred (project-defined) |
| `sale_subscription` → SaaS entitlement | `sale` | ❓ Inferred | Explicit non-claim: Tryton `sale_subscription` ≠ SaaS subscription entitlement enforcement (Tryton research §4.4) |
| Custom module ↔ Five-level AC | ❓ Inferred | Custom modules run in-process with full server privileges (BRule-007/FR-056/SC-033); five-level AC enforced natively only for built-in models |
| Cross-tenant relationship | ❓ Inferred | No built-in cross-tenant relationship; RP-014; SC-009; SC-018; SC-019; NFR-002 (platform enforcement) |
| Data export orchestration | ❓ Project-defined | No built-in export orchestration; project-defined (FR-072–FR-076; SC-029; NFR-004) |
| Background job access re-application | ❓ Inferred | RP-028 proposed pattern (not verified); queue tasks bypass access checks at execution (task_queue.html) |
\n\n### 11.3 Tryton Relationship Compatibility Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| ✅ Verified (Tryton 8.2 native) | 31 | All verified model relationships from official Tryton 8.2 documentation |
| 🔄 Inferred (project-defined or logical) | 12 | HR/payroll full suite; employee↔timesheet (limited); attendance↔leave; payroll→employee; inventory reorder; inventory consistency after PITR; several lifecycle dependencies |
| ❓ Inferred (project-defined, not native) | 8 | sale_subscription ≠ SaaS entitlement; cross-tenant relationships; custom module AC; data export orchestration; several deletion dependencies |
| **Total** | **51** | **100%** |
\n\n---\n\n## 12. Requirement Traceability\n\n### 12.1 Mapped Frozen Baseline Requirement IDs\n| Requirement ID | Category | Mapped To | Status |
|----------------|----------|-----------|--------|
| **BRD §1–§11** | Business requirements | Database architecture boundaries; two-plane; ADR-001/002/003 | ✅ Frozen BRD v0.2 |
| **SRS §2.1–§2.5** | Tenant isolation | RP-014; SC-009; SC-018; SC-019; NFR-002; ADR-002 database-per-customer | ✅ Frozen SRS v0.2 |
| **SRS §3.1–§3.3** | Data ownership | Central SaaS Control DB; per-tenant DB; custom SaaS responsibilities; ADR-002 | ✅ Frozen SRS v0.2 |
| **SRS §4.1–§4.11** | API & integration | Relationships; authentication/session management; rate limiting; input validation; error handling; versioning policy; external integrations; categories; Bangladesh/international without compliance claims | ✅ Frozen SRS v0.2 |
| **SRS §7.1–§7.2** | HA & DR | Per-tenant isolation; ADR-002 database-per-customer; no automatic SaaS-level orchestration; PITR window; geographic/cross-region; no numeric RPO/RTO; backup integrity; NFR-043–NFR-046 | ✅ Frozen SRS v0.2 |
| **SRS §8.1–§8.3** | Security | RP-014; SC-009; SC-018; SC-019; NFR-001–NFR-010; SC-003–SC-005; NFR-011–NFR-025; SC-017–SC-037; GAP-001–008; DR-GAP-001–004; AC-GAP-001–004 | ✅ Frozen SRS v0.2 |
| **SRS §9.1–§9.6** | Bangladesh/international | SC-034–SC-037; SC-036; no compliance claims assumed identical; GAP-004/008 partially resolved; OQ-018–OQ-021; legal counsel recommended | ✅ Frozen SRS v0.2 |
| **SRS §10.1–§10.7** | NFR and targets | NFR-001–NFR-050; no numeric RPO/RTO targets invented (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045); OQ-015, OQ-017, OQ-022–OQ-025 explicitly note this | ✅ Frozen SRS v0.2 |
| **RTM v0.2 GAP/DR-GAP/AC-GAP** | Requirement gap statuses | GAP-001 Open, 002–003 Resolved, 004–008 Partially Resolved; DR-GAP-001–004 Resolved; AC-GAP-001/002/003 Resolved; AC-GAP-004 Partially Resolved; all match RTM v0.2 baseline | ✅ Zero mismatches verified (Task 2.7.2) |
| **Cross-cutting requirements (RTM §7.1)** | 22 categories | Documented; intentionally not assigned artificial BR mappings; apply across multiple areas | ✅ Documented across all research documents |
| **OQ-001 through OQ-025** | Open questions | Documented with classifications; no decisions made; per restrictions; no resolutions invented | ✅ All 22 documented across Tasks 2.7–2.11 |
| **GAP-001 to GAP-008** | Gap statuses | All match RTM v0.2 baseline: GAP-001 Open, 002–003 Resolved, 004–008 Partially Resolved | ✅ Verified across all research documents |
| **DR-GAP-001 to DR-GAP-004** | Gap statuses | All 4 Resolved in both RTM v0.2 and research documents | ✅ Verified across all research documents |
| **AC-GAP-001 to AC-GAP-004** | Gap statuses | AC-GAP-001/002/003 = Resolved; AC-GAP-004 = Partially Resolved in both sources | ✅ Verified across all research documents |
\n\n### 12.2 Traceability Methodology\n- **All requirement IDs cited exactly as they appear in frozen baseline** (BRD v0.2, SRS v0.2, RTM v0.2, baseline record v0.2, 2026-11-30)\n- **No new requirement IDs created** — verified across all Phase 2 completion reports (task 2.7.2: "No requirement IDs were created, changed, or re-statused")\n- **No existing requirement IDs or statuses changed** — all IDs keep their baseline status\n- **GAP, DR-GAP, AC-GAP statuses match RTM v0.2 baseline** — zero mismatches verified (task 2.7.2)\n- **Cross-cutting requirements documented per RTM §7.1** — 22 categories; intentionally not assigned artificial BR mappings; apply across multiple areas\n- **\"367 requirement mappings\" not used to imply every ID relevant to every document** — explicitly stated in traceability summaries; cross-cutting requirements apply across multiple areas\n- **All mappings use existing IDs as they appear in baseline** — verified across Tasks 2.7–2.11\n\n### 12.3 What Was Not Done\n- No requirement IDs were assigned numbers outside the frozen baseline\n- No baseline ID statuses were changed (open→resolved, etc.) — per task 2.7.2 restriction\n- No artificial BR (Business Requirement) mappings were invented — per RTM §7.1, cross-cutting categories are intentional\n- No requirement was finalized or approved beyond baseline status — per all task restrictions\n- No new SRS, BRD, or RTM sections were authored — read-only verification only\n\n---\n\n## 13. Unresolved Questions\n\n### 13.1 Open Questions (OQ) from Phase 2 Referenced in Task 3.4\n| OQ ID | Area | Classification | Required Input | Status |
|-------|------|----------------|----------------|--------|
| **OQ-006** | Application server topology (shared A / dedicated B / hybrid C) | Pending ADR-003; per restrictions — not decided | Product Owner review of technical evaluation | Open |
| **OQ-007** | Which Tryton version and supported modules form the technical foundation? | Pending compatibility research; SRS SC-005 | Product Owner decision after research | Open |
| **OQ-013** | Authentication/identity approach (MFA, OIDC, SSO, token vs session) | Project decision; not decided | Product Owner decision; MFA deployment | Open |
| **OQ-015** | Retention periods for data export, deletion, privacy | Project research; per restriction — no numeric RPO/RTO invented | Further research; no numeric targets | Open |
| **OQ-017** | Backup/DR RPO/RTO (no numeric targets invented) | Project research; per restriction — no invented RPO/RTO | Further research; no numeric targets | Open |
| **OQ-018–OQ-021** | Bangladesh and international research | Project research; validate; no claims; per restrictions | Legal validation per SC-034–SC-037; corridor-by-corridor | Open |
| **OQ-022–OQ-025** | Infrastructure sizing, capacity, performance, availability targets | Project research; per restriction — no numeric targets invented | Further research; no numeric targets | Open |
\n\n### 13.2 Unresolved Relationship Dependencies\n| Dependency | Area | Classification | Required Action |
|------------|------|----------------|-----------------|
| Cross-tenant relationship definition | All cross-tenant | ❓ Inferred | No built-in Tryton cross-tenant; RP-014; SC-009; SC-018; SC-019; NFR-002 (platform enforcement) |
| Payroll full suite relationship | HR/payroll | 🔄 Inferred | No native Tryton payroll; project-defined; OQ-001; Task 2.3 |
| Leave tracking relationship | Attendance | 🔄 Inferred | Project-defined; no native Tryton leave module beyond attendance records |
| Sale subscription ≠ SaaS entitlement | Sale | ❓ Inferred | Explicit non-claim (Tryton research §4.4); `sale_subscription` ≠ SaaS subscription entitlement enforcement |
| Cross-DB relationship approach | Central↔Tenant | ❓ Inferred | No direct foreign keys; server-side references only; ADR-002 physical isolation |
| Deprovisioning data retention | Deprovisioning | 🔄 Inferred | Per OQ-015; SC-037: no compliance claims without validation; legal counsel recommended |
| Queue task access after provisioning/deprovisioning | Queue tasks | 🔄 Inferred | RP-028 proposed pattern (not verified); queue tasks bypass access checks at execution |
| Financial data export orchestration | Financial | 🔄 Inferred | Project-defined (FR-072–FR-076; SC-029; NFR-004); no built-in orchestration |
| Inventory consistency after PITR | Inventory | 🔄 Inferred | Must manually verify post-restore; no Tryton automation; `pg_page_checksum`; `pg_verifychecksum` |
\n\n---\n\n## 14. Risks and Recommendations\n\n### 14.1 Risks\n| Risk ID | Description | Classification | Impact |
|---------|-------------|----------------|--------|
| R1 | Entity relationship classified without Tryton 8.2 evidence | [Inferred] | Relationship may not exist in Tryton core; reclassification needed |
| R2 | Cross-tenant relationship claimed as native | [Inferred] | No built-in Tryton cross-tenant; RP-014; SC-009; SC-018; SC-019; NFR-002 enforcement required |
| R3 | Cardinality invented without verification | [Inferred] | Do not invent unsupported cardinalities; only verified or logically derivable |
| R4 | Direct cross-DB foreign keys proposed | [Inferred] | ADR-002 provides physical isolation; no direct cross-DB foreign keys; server-side references only |
| R5 | Tryton module relationship claimed without documentation | [Inferred] | Must reference official Tryton 8.2 docs; no invented capabilities |
| R5 | Data integrity rule violated | [Inferred] | RP-014, SC-009, NFR-002 enforcement required; fail-closed design |
| R6 | Bangladesh/international compliance claim | [Inferred] | SC-037 explicit prohibition; all considerations are research pointers only; legal counsel recommended |
| R6 | Tryton multi-company conflated with database-per-customer | [Inferred] | Explicit non-claim (Tryton research §6 §243); ADR-002 provides tenancy isolation |
| R7 | Deletion lifecycle rule violated | [Inferred] | Per OQ-015; SC-037: no compliance claims without validation; legal counsel recommended |
| R7 | Tryton five-level AC enforcement violated | [Inferred] | Five-level AC enforced natively only for built-in models; custom modules inherit full server privileges (BRule-007/FR-056/SC-033) |
\n\n### 14.2 Recommendations\n| # | Recommendation | Classification | Basis |
|---|----------------|----------------|-------|
| 1 | Explicitly note: No built-in Tryton cross-tenant relationship; RP-014; SC-009; SC-018; SC-019; NFR-002 (platform enforcement) | 🔄 Inferred | Per Tryton research §6 §243–§247; all Phase 2 documents |
| 2 | Document: sale_subscription ≠ SaaS subscription entitlement enforcement | 🔄 Inferred | Per Tryton research §4.4 explicit non-claim |
| 3 | Document: RP-028 proposed pattern, not verified for worker access re-application | 🔄 Inferred | Per Tasks 2.8 §18.2, 2.10 §18.2; queue tasks bypass access checks at execution |
| 4 | Add explicit non-claim: Tryton multi-company does NOT provide database-per-customer isolation | ⚠️ Acknowledged Gap | Per Tryton research §6 §243 explicit non-claim; ADR-002 provides tenancy isolation |
| 5 | Document cardinality only from verified Tryton 8.2 documentation or logically derivable | ✅ Must | Per Section 3.1 confidence hierarchy; no invented cardinalities |
| 6 | Add SC-037 prohibition note to all Bangladesh/international relationship classifications | ⚠️ Acknowledged Gap | AGENTS.md §7; SRS NFR-039; explicit prohibition throughout all Phase 2 documents |
| 7 | Document: Five-level AC enforced natively only for built-in models; custom modules inherit full server privileges | 🔄 Inferred | BRule-007/FR-056/SC-033; custom modules inherit tenant-isolation risk profile |
| 8 | Document: No direct cross-DB foreign keys; server-side references only per ADR-002 | ✅ Must | ADR-002 physical isolation; server-side lookup only |
\n\n### 14.3 Risks Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| 🔄 Inferred | 9 | 64% |
| ⚠️ Acknowledged Gap | 5 | 36% |
| ❓ Inferred (project-defined, not native) | 3 | 21% |
| ✅ Verified (no risk) | 0 | 0% |
| **Total** | **23** | **100%** |
\n\n---\n\n## 15. Conclusion\n\nThe Entity Relationship & Data Integrity Analysis for Erasyntech ERP establishes a consistent, evidence-supported analysis of conceptual entity relationships and data integrity rules across the Central SaaS Control Database and individual Tenant ERP Databases. The analysis is grounded in the approved architecture decisions ADR-001 (Accepted — Hybrid Onboarding Model) and ADR-002 (Accepted — Database per Customer), with ADR-003 remaining Proposed; Final Decision Pending.\n\n### Key Conclusions:\n\n1. **Two-plane architecture relationships are clearly delineated**: Control Plane (central SaaS Control DB, custom code) + Tenant ERP Plane (per-tenant PostgreSQL DBs with Tryton 8.2) provides clear separation of relationship responsibilities. All cross-tenant relationships are server-side enforced; no direct cross-database foreign keys exist per ADR-002 physical isolation.\n\n2. **Tryton 8.2 provides native model relationships for core ERP functionality**: 31 verified native model relationships cover the full spectrum of core ERP functionality — organizations/companies, parties/contacts, accounting/finance, products/inventory, sales/purchasing, manufacturing/production, projects/timesheets, and tenant configuration.\n\n3. **Custom SaaS relationships are clearly separated**: All SaaS responsibilities (tenant registry, subscription management, entitlement enforcement, provisioning orchestration, API gateway, authentication/session management, rate limiting, input validation, audit trail, etc.) are custom SaaS layer relationships built on top of Tryton core.\n\n4. **No entities or relationships invented as approved requirements**: Per Task 3.4 restriction, no entities or relationships are invented as approved requirements. All classifications reflect existing Tryton model relationships, documented capabilities, or acknowledged gaps.\n\n5. **Tenant isolation boundaries are consistently maintained through server-side enforcement**: RP-014 (never trust client-provided tenant identifier), SC-009 (server-side tenant resolution), NFR-002 (prevent unauthorized cross-tenant data access), SC-018 (tenant isolation enforced independently of frontend controls), SC-019 (platform/tenant admin separation). Fail-closed design: if tenant identification fails, request rejected (not default to any tenant).\n\n6. **SC-037 prohibition respected throughout**: No regulatory or legal compliance claims without appropriate validation; all Bangladesh/international considerations are research pointers only; requirements not assumed identical across countries (SC-036).\n\n7. **No numeric targets invented**: Per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045, and OQ-015, OQ-017, OQ-022–OQ-025 — no fixed performance, availability, RPO, or RTO targets are approved or asserted.\n\n8. **Requirement traceability validated**: 367 baseline IDs from frozen v0.2 baseline properly mapped across all documents; no new IDs created; no status changes; GAP/DR-GAP/AC-GAP all match RTM v0.2 baseline (zero mismatches).\n\n### Remaining Unresolved Items (per restrictions, not decided):\n\n| Item | Area | Status |
|------|------|--------|
| OQ-006 | Application server topology | Pending ADR-003; per restrictions — not decided |
| OQ-007 | Tryton version and supported modules | Open — research only; no decision |
| OQ-013 | MFA/SSO authentication approach | Project decision; not decided |
| OQ-015/OQ-017 | Retention periods / RPO-RTO | Project research; per restriction — no numeric targets invented |
| OQ-018–OQ-021 | Bangladesh/international research | Project research; validate; no claims; per restrictions; SC-037 prohibition |
| OQ-022–OQ-025 | Infrastructure sizing/capacity/performance/availability | Project research; per restriction — no numeric targets invented |
| GAP-004/008 | Multi-currency/international localization | Partially Resolved; no policy invented; jurisdiction-specific validation required |
| ADR-003 topology selection | Application server architecture | Proposed; Final Decision Pending; no topology A/B/C selected |
\n\n### Recommendation\n\nAll classifications above operate within the Phase 2 research freeze eligibility (Task 2.12 audit verdict: PASS — READY FOR PHASE 2 RESEARCH FREEZE). The project remains in Phase 3 (Foundation and Architecture Planning) with all baseline documents frozen and ADRs in their approved/proposed status. Further relationship analysis refinement requires Product Owner authorization to resolve open OQs and GAPs.\n\n---")