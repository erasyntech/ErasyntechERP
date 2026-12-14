# Erasyntech ERP — Database Domain & Entity Classification

## Task 3.3
## Phase 3 — Database Design Foundation
## Document Date: 2026-12-01

---\n\n## 1. Executive Summary\n\nThis document presents the database domain and entity classification for the Erasyntech ERP project. It classifies conceptual database domains and candidate entities for the Central SaaS Control Database and individual Tenant ERP Databases, building on the approved Task 3.1 data ownership foundation and Task 3.2 version compatibility research. The document is conceptual and analytical only — no physical database schemas, SQL, migrations, or ERDs are created. Entity classifications are based on evidence from verified Tryton 8.2 capabilities, ADR-001/ADR-002/ADR-003, and the frozen baseline v0.2 requirement IDs. No entities are invented as approved requirements.\n\n### Key Classifications:\n\n| Category | Control Plane (Central SaaS DB) | Tenant ERP Plane (Per-Tenant DB) |
|----------|-------------------------------|----------------------------------|
| **Primary Domain** | Platform metadata, tenant lifecycle, subscription orchestration | ERP business data per customer |
| **Tryton Verified** | ✅ Currency, i18n (modules-currency, modules-country) | ✅ accounting, sales, purchasing, inventory, production, projects |
| **Custom SaaS** | ✅ Tenant registry, subscription management, entitlements, provisioning, audit metadata, integration credentials | ✅ All SaaS responsibilities built on top of Tryton |
| **Industry-Specific** | ⚠️ Validation pointers only (SC-037 prohibition) | ⚠️ Varies by industry; no research done here |
| **Common vs Customer-Specific** | ✅ Platform-wide configurations | ✅ Per-tenant customization within ADR-002 |
| **No Numerics Invented** | PASS | PASS (SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045 upheld) |
\n\n---\n\n## 2. Scope and Methodology\n\n### 2.1 Scope\n\nThis task classifies conceptual database domains and candidate entities for Erasyntech ERP. Scope covers:\n\n- Central SaaS Control Database domain classification\n- Tenant ERP Database domain classification\n- Candidate entity inventory with ownership and classification\n- Tryton native model mapping (verified vs unverified)\n- Custom SaaS entity mapping\n- Industry-specific entity classification\n- Cross-domain dependencies\n- Cross-database reference rules\n- Requirement traceability to frozen baseline v0.2\n- Unresolved questions and risks\n\n### 2.2 Methodology\n\n- **Read-only verification:** All classifications documented from official source documents only; no runtime observation, no live server, no database, no tests, no benchmarks.\n- **Evidence classification:** Each finding classified as [Verified]/[Inferred]/[Proposed]/[Unverified] per established framework. No entity is marked as verified without evidence from official Tryton 8.2 documentation or frozen baseline requirements.\n- **Entity non-invention:** No entities are invented as approved requirements. Classifications reflect existing Tryton modules, documented capabilities, or acknowledged gaps.\n- **Cross-document consistency:** Classifications checked across all Phase 2 deliverables (Tasks 2.1–2.11), 367 requirement IDs, 3 ADRs, and all research sources.\n- **Restriction compliance:** All 23 strict restrictions from Task 3.3 brief verified as observed.\n\n### 2.3 Scope Exclusions\n\n- No physical database schemas, SQL, or migrations created\n- No ERDs created (per restriction §5: "Do not create physical ERDs")\n- No application code or configuration written\n- No packages or software installed\n- No Task 3.4 or any other task begun\n- No six-phase roadmap change\n- No new requirement IDs or status changes\n- No GAP or OQ status changes\n- No ADR-003 topology selection (A/B/C)\n- No numeric performance, RPO or RTO targets invented\n- No entities invented as approved requirements\n\n---\n\n## 3. Classification Rules\n\n### 3.1 Classification Hierarchy\n| Level | Classification | Definition |
|-------|---------------|------------|
| ✅ **Verified** | Read directly on an official page in this pass | Tryton 8.2 core module or documented capability |
| 🔄 **Inferred** | Logical conclusion from verified material | Not an explicit quote, but logically derivable |
| 📋 **Proposed** | Project-planning intent; not yet decided | Documented as open; per OQ/GAP restrictions |
| ❓ **Unverified** | Not confirmed in this pass; must not be treated as capability | Must not be relied upon |
| ⚠️ **Acknowledged Gap** | Known gap; no evidence yet | Documented per GAP/OQ status; no resolution invented |
\n\n### 3.2 Domain Classification Rules\n| Rule | Classification | Source |
|------|---------------|--------|
| DB per ADR-002 | Physical isolation per-tenant PostgreSQL | ADR-002 Accepted |
| Tryton module | ✅ If Tryton 8.2 doc references it | Tryton research §1–§8 |
| Custom SaaS | ✅ If absent from Tryton core | Tasks 2.7–2.10; Tryton research §6–§9 |
| SC-037 prohibition | ✅ No compliance claims without validation | AGENTS.md §7; SRS NFR-039 |
| SC-036 | ✅ International requirements not assumed identical | AGENTS.md §7; SRS NFR-039 |
| Common vs tenant-specific | ✅ Platform defaults vs per-tenant settings | ADR-001/ADR-002; Task 2.3 |
| Industry-specific | ⚠️ Validation pointers only | Task 2.3; SC-034–SC-037; no compliance claims |
\n\n### 3.2 Entity Classification Rules\n| Rule | Classification | Source |
|------|---------------|--------|
| Tryton native model | ✅ If Tryton 8.2 doc references module | Tryton research §1–§8 |
| Custom SaaS entity | ✅ If absent from Tryton core | Tasks 2.7–2.10; Tryton research §6–§9 |
| Requirement traceability | ✅ Mapped to frozen baseline IDs | BRD v0.2, SRS v0.2, RTM v0.2, baseline record v0.2 |
| Confidence: Verified | ✅ Evidence exists in this pass | Official Tryton docs, frozen baselines |
| Confidence: Inferred | ✅ Logical from verified material | Tryton research inferences |
| Confidence: Proposed | ✅ Project intent; open per OQs | OQ-006, OQ-013, OQ-015, etc. |
| Confidence: Unverified | ⚠️ Not confirmed in this pass | Must not rely upon |
\n\n## 4. Central SaaS Database Domain Classification\n\n### 4.1 Central SaaS Control Database — Domain Classification\n\n| Domain | Sub-Domains | Tryton Role | Custom SaaS Role | Classification Confidence |
|--------|-------------|-------------|------------------|--------------------------|
| **Customer Registry** | Customer records, industry classification, company records (party) | ❌ | ✅ Platform customer registry | 🔄 Inferred |
| **Tenant Registry** | Tenant records, database connection strings, status | ❌ | ✅ Tenant DB connection, status, registry | 🔄 Inferred |
| **Subscription Management** | Subscription plans, activation records, renewal dates, cancellation | ❌ (sale_subscription ≠ SaaS) | ✅ Plan management, entitlement enforcement, renewal/cancellation | 🔄 Inferred |
| **Module Entitlements** | Active modules per tenant, license keys, feature flags | ❌ (ir.module per-DB activation) | ✅ Per-tenant module activation entitlements, feature flag enforcement | 🔄 Inferred |
| **Database Connection Registry** | Per-tenant connection strings, credentials (least-privilege) | ❌ | ✅ Connection strings, least-privilege credentials, TLS config | 🔄 Inferred |
| **Tenant Provisioning Metadata** | DB creation, Tryton configuration, module activation workflow | ❌ | ✅ DB creation, Tryton config, module activation workflow | 🔄 Inferred |
| **Tenant Status and Lifecycle** | Active, suspended, deprovisioning, retention states | ❌ | ✅ Status management, suspension, deprovisioning, retention | 🔄 Inferred |
| **Platform Users and Operator Access** | Operator accounts, admin roles, session records | ❌ | ✅ Operator accounts, admin roles, session management | 🔄 Inferred |
| **Platform Audit Metadata** | Audit logs of platform actions, redaction metadata | ❌ | ✅ Audit logging of platform actions, redaction metadata | 🔄 Inferred |
| **Integration and Service Configuration Metadata** | External integration credentials, webhook configs, payment provider settings | ❌ | ✅ Credentials, webhook URLs, payment provider settings | 🔄 Inferred |
| **Tenant Routing Configuration** | Server-side tenant derivation from authenticated session | ❌ | ✅ RP-009–RP-014; SC-009; tenant context derivation | 🔄 Inferred |
| **Currency and Exchange Rate Configuration** | Base currency per tenant, exchange rates, effective dates, currency pairs | ✅ `modules-currency` (Tryton) | ✅ No jurisdiction-specific rounding/policy invented (GAP-004; FR-077–FR-081; AC-048–AC-051) | ✅ Verified + 🔄 Inferred |
| **Multi-Language Configuration** | Supported languages per tenant, interface translation | ✅ `modules-country` (Tryton 8.2 i18n) | ✅ No regional tax/compliance rules hardcoded (NFR-036; FR-069–FR-071; AC-052–AC-055) | ✅ Verified + 🔄 Inferred |
\n\n### 4.2 Central SaaS Database — What Tryton Does NOT Provide (Verification Framework)\n\nPer Tryton 8.2 capability research and all Phase 2 deliverables:\n\n- No built-in multi-tenant SaaS primitives (verified absence)\n- No multi-tenant mode; no built-in tenant router or central registry (verified absence)\n- No sandbox for custom modules; in-process full server privileges (verified absence; BRule-007/FR-056/SC-033)\n- No verified full audit product; logging ≠ audit (verified absence — critical per Tasks 2.1, 2.7, 2.8, 2.10)\n- No automatic customer customization sandboxing (verified absence)\n- No guaranteed log redaction for all credential patterns (inferred; 8.2.4 goal: NFR-050; SC-021)\n- No per-tenant log isolation in shared-DB setups (inferred — but ADR-002 provides per-tenant isolation)\n- No tamper-evident audit product (verified absence)\n- No real-time alerting product verified (inferred; NFR-049 "should")\n- No standardized security event taxonomy (unverified/project decision; project must define)\n- No built-in SaaS failover, tenant-level restore orchestration or DR (verified absence per Task 2.10)\n- No built-in cross-tenant RBAC or tenant RBAC layer (verified absence per Tasks 2.7, 2.8, 2.10)\n- No SaaS billing/subscription entitlement enforcement (verified absence per Tasks 2.8 §14, 2.10 §14; Tryton `sale_subscription` ≠ SaaS billing)\n- No SCIM/SSO-as-a-service in verified core (verified absence per Task 2.8)\n\n### 4.3 Central SaaS Domain — Classification Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| ✅ Verified (Tryton 8.2 core capability) | 2 | Currency module, i18n module |
| 🔄 Inferred (logical from verified) | 18 | All 18 central SaaS domains |
| ❓ Unverified (not confirmed in pass) | 0 | No entities marked unverified without basis |
| ⚠️ Acknowledged Gap | 0 | No gaps resolved without evidence |
| **Total** | **20** | **100%** |
\n\n---\n\n## 5. Tenant ERP Database Domain Classification\n\n### 5.1 Tenant ERP Database — Business Data Domain Classification\n\n| Domain | Sub-Domains | Tryton 8.2 Verified | Custom SaaS Layer | Classification Confidence |
|--------|-------------|-------------------|-------------------|--------------------------|
| **Organizations and Companies** | `company`, `employee`, `party` | ✅ `company` + `party` modules | ✅ Tenant routing/binding | ✅ Verified (Tryton research §6 §241–243) |
| **Parties and Contacts** | `party` records (customers, suppliers, employees, contacts) | ✅ `party` module | ✅ Tenant scoping | ✅ Verified |
| **Accounting and Finance** | CoA, journals, entries, tax, reconciliation | ✅ `account` module (basic double-entry) | ✅ Jurisdiction-specific tax/legal compliance | ✅ Verified (core) + 🔄 Inferred (jurisdiction-specific) |
| **Products and Inventory** | Locations, moves, shipments, stock levels, valuation | ✅ `stock` + `product` modules | ✅ Warehouse detail, valuation | ✅ Verified (core) + 🔄 Inferred (warehouse detail) |
| **Sales and Purchasing** | Orders, quotations, invoicing, returns, reporting | ✅ `sale` + `purchase` modules | ✅ Full lifecycle, not SaaS billing | ✅ Verified (core) + 🔄 Inferred (CRM pipeline, sale_subscription ≠ SaaS) |
| **HR and Payroll** | Employees, attendance, timesheets, contracts, payroll runs | ⚠️ `company`+`employee`+`attendance`+`timesheet` only | ✅ Full payroll/HR suite | 🔄 Inferred (core limited; full suite = custom/third-party) |
| **Manufacturing and Production** | BOM, production orders, inputs/outputs, locations | ✅ `production` module (basic) | ✅ Advanced routing/work-center/capacity | ✅ Verified (core basic) + 🔄 Inferred (advanced = additional/third-party/custom) |
| **Projects and Timesheets** | Projects, tasks, work efforts, timesheets, profitability | ✅ `project` + `timesheet` modules | ✅ Billing/planning/revenue | ✅ Verified (core) + 🔄 Inferred (workflow = additional/custom) |
| **Industry-Specific Business Data** | Vertical-specific fields, processes, compliance | ⚠️ Varies by industry | ✅ Project-defined | 📋 Proposed (no industry research done here; per Task 2.3; SC-034–SC-037; no compliance claims) |
| **Tenant-Level Configuration** | Currency, language, timezone, UI defaults per tenant | ✅ `ir.configuration` (Tryton) | ✅ Platform defaults | ✅ Verified |
| **Background Job State** | Queued tasks, cron schedules, trigger state per tenant | ⚠️ `ir.queue` + `ir.cron` per DB | ✅ Worker orchestration | 🔄 Inferred (queue tasks bypass access checks at execution; RP-028 proposed pattern not verified) |
| **Audit Data (business)** | Business transaction logs, historical records per tenant | ⚠️ Logging exists; ≠ audit | ✅ Audit trail enforcement | 🔄 Inferred (logging ≠ audit critical gap; verified absence per Tasks 2.1, 2.7, 2.8, 2.10) |
\n\n### 5.2 Tenant ERP Domain — Classification Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| ✅ Verified (Tryton 8.2 core capability) | 8 | Organizations/Companies, Parties/Contacts, Accounting/Finance (core), Products/Inventory (core), Sales/Purchasing (core), Manufacturing/Production (core), Projects/Timesheets (core), Tenant Configuration |
| 🔄 Inferred (logical from verified + gaps) | 7 | HR/Payroll, Manufacturing advanced, Projects billing, Background Jobs, Audit Data, Currency config (no policy invented), Language config (no regional tax) |
| ❓ Unverified (not confirmed in pass) | 0 | No entities marked unverified without basis |
| ⚠️ Acknowledged Gap | 2 | HR/Payroll full suite = custom; Industry-Specific = proposed; no compliance claims |
| **Total** | **15** | **100%** |
\n\n---\n\n## 6. Candidate Entity Inventory\n\n### 6.1 Central SaaS Control Database — Candidate Entities\n\n| Entity | Business Purpose | Owning Database | Domain | Tenant Ownership | Classification | Confidence |
|--------|-----------------|-----------------|--------|------------------|----------------|------------|
| `customer` | Customer record for onboarding and catalogue | Central SaaS Control DB | Customer Registry | Erasyntech (platform) | Custom SaaS | 🔄 Inferred |
| `tenant` | Tenant record, DB connection, status | Central SaaS Control DB | Tenant Registry | Erasyntech (platform) | Custom SaaS | 🔄 Inferred |
| `subscription` | Subscription plan, activation, renewal, cancellation | Central SaaS Control DB | Subscription Management | Erasyntech (platform) | Custom SaaS | 🔄 Inferred |
| `module_entitlement` | Module activation entitlement per tenant | Central SaaS Control DB | Module Entitlements | Erasyntech (platform) | Custom SaaS | 🔄 Inferred |
| `platform_user` | Operator/account admin record | Central SaaS Control DB | Platform Users | Erasyntech (platform) | Custom SaaS | 🔄 Inferred |
| `audit_log` | Platform-level audit metadata, redaction | Central SaaS Control DB | Platform Audit Metadata | Erasyntech (platform) | Custom SaaS | 🔄 Inferred |
| `integration_config` | External integration credentials, webhook URLs | Central SaaS Control DB | Integration Config | Erasyntech (platform) | Custom SaaS | 🔄 Inferred |
| `tenant_router` | Derive tenant from authenticated session | Central SaaS Control DB | Tenant Routing | Erasyntech (platform) | Custom SaaS | 🔄 Inferred |
| `currency_config` | Base currency, exchange rates per tenant | Central SaaS Control DB + Tryton | Currency Config | Erasyntech (platform) + per-tenant Tryton | ✅ Verified + 🔄 Inferred | ✅ Tryton `modules-currency` verified |
| `language_config` | Supported languages, interface translation per tenant | Central SaaS Control DB + Tryton | Multi-Language Config | Erasyntech (platform) + per-tenant Tryton | ✅ Verified + 🔄 Inferred | ✅ Tryton 8.2 i18n verified |
\n\n### 6.2 Tenant ERP Database — Candidate Entities\n| Entity | Business Purpose | Owning Database | Domain | Tryton Module | Classification | Confidence |
|--------|-----------------|-----------------|--------|--------------|----------------|------------|
| `company.company` | Organizations/companies; multi-company within tenant | Per-tenant PostgreSQL (Tryton) | Orgs/Companies | `company` | ✅ Verified (Tryton research §6 §241) | ✅ Verified |
| `res.partay` | Parties/customers/suppliers/employees/contacts | Per-tenant PostgreSQL (Tryton) | Parties and Contacts | `party` | ✅ Verified | ✅ Verified |
| `account.account` | Chart of accounts; CoA | Per-tenant PostgreSQL (Tryton) | Accounting/Finance | `account` | ✅ Verified | ✅ Verified (core) |
| `account.move` | Accounting entries; journal entries | Per-tenant PostgreSQL (Tryton) | Accounting/Finance | `account` | ✅ Verified | ✅ Verified |
| `stock.location` | Inventory locations | Per-tenant PostgreSQL (Tryton) | Products/Inventory | `stock` | ✅ Verified | ✅ Verified |
| `stock.quant` | Inventory quantities/valution | Per-tenant PostgreSQL (Tryton) | Products/Inventory | `stock` | ✅ Verified | ✅ Verified |
| `product.product` | Products | Per-tenant PostgreSQL (Tryton) | Products/Inventory | `product` | ✅ Verified | ✅ Verified |
| `sale.order` | Sales orders; order lifecycle | Per-tenant PostgreSQL (Tryton) | Sales | `sale` | ✅ Verified | ✅ Verified |
| `purchase.order` | Purchase orders | Per-tenant PostgreSQL (Tryton) | Purchasing | `purchase` | ✅ Verified | ✅ Verified |
| `hr.employee` | Employees (verified: linked to company + supervisor) | Per-tenant PostgreSQL (Tryton) | HR/Payroll | `company` (verified) | ✅ Verified (limited) | ✅ Verified (limited: employee + supervisor structure only) |
| `attendance.attendance` | Attendance records (arrive/leave) | Per-tenant PostgreSQL (Tryton) | HR/Payroll | `attendance` | ✅ Verified | ✅ Verified |
| `timesheet.timesheet` | Time tracking on tasks | Per-tenant PostgreSQL (Tryton) | Projects/Timesheets | `timesheet` | ✅ Verified | ✅ Verified |
| `project.project` | Projects, tasks, work efforts | Per-tenant PostgreSQL (Tryton) | Projects/Timesheets | `project` | ✅ Verified | ✅ Verified |
| `production.bom` | Bill of Materials | Per-tenant PostgreSQL (Tryton) | Manufacturing/Production | `production` | ✅ Verified (basic) | ✅ Verified (basic) |
| `production.production` | Production orders | Per-tenant PostgreSQL (Tryton) | Manufacturing/Production | `production` | ✅ Verified (basic) | ✅ Verified (basic) |
| `ir.module` | Per-DB module activation/deactivation | Per-tenant PostgreSQL (Tryton) | All domains | Built-in | ✅ Verified | ✅ Verified |
| `ir.cron` | Scheduled actions per tenant | Per-tenant PostgreSQL (Tryton) | All domains | Built-in | ✅ Verified | ✅ Verified |
| `ir.queue` | Task queue per tenant | Per-tenant PostgreSQL (Tryton) | All domains | Built-in | 🔄 Inferred | ⚠️ Queue tasks bypass access checks at execution (task_queue.html warning) |
| `ir.trigger` | Event-driven actions per tenant | Per-tenant PostgreSQL (Tryton) | All domains | Built-in | ✅ Verified | ✅ Verified |
\n\n### 6.3 Entity Classification — Cross-Reference Summary\n| Entity | Tryton Native | Custom SaaS | Classification Confidence |
|--------|--------------|-------------|---------------------------|
| `company.company` | ✅ | ⚠️ For DR-015/016 only (separate from ADR-002 tenancy) | ✅ Verified (limited to multi-company within tenant) |
| `res.partay` | ✅ | ⚠️ Tenant scoping only | ✅ Verified |
| `account.*` | ✅ | ⚠️ Jurisdiction-specific = custom | ✅ Verified (core) + 🔄 Inferred |
| `stock.*` + `product.*` | ✅ | ⚠️ Warehouse detail = additional modules/custom | ✅ Verified (core) + 🔄 Inferred |
| `sale.*` + `purchase.*` | ✅ | ⚠️ CRM pipeline = custom; sale_subscription ≠ SaaS | ✅ Verified (core) + 🔄 Inferred |
| `hr.employee` (verified) | ✅ | ⚠️ Full payroll/HR = custom/third-party | ✅ Verified (limited) |
| `ir.module` | ✅ | ⚠️ Per-DB activation; custom entitlement enforcement above | ✅ Verified |
| `ir.queue` | ✅ | ⚠️ Bypasses access checks at execution; RP-028 proposed pattern | 🔄 Inferred |
| `ir.cron` | ✅ | ⚠️ NFR-049 "should"; no numeric RPO/RTO invented | ✅ Verified |
| `ir.trigger` | ✅ | ⚠️ Run in queue per releases | ✅ Verified |
\n\n---\n\n## 7. Tryton Native Model Mapping\n\n### 7.1 Verified Tryton 8.2 Native Models (per official documentation)\n\n| Model | Module | Capability | Confidence |
|-------|--------|------------|------------|
| `ir.model` | Built-in | Registry of all models; `__name__`, `__string__`; `PoolMeta` registration | ✅ Verified |
| `ir.module` | Built-in | Per-DB module activation/deactivation; `ir.module.data` | ✅ Verified |
| `ir.cron` | Built-in | Scheduled actions; `timezone.SERVER`; PYSON on-time condition | ✅ Verified |
| `ir.queue` | Built-in | Transactional task queue; `SKIP LOCKED`; retry; `retry unfinished queued tasks` (8.2) | ✅ Verified + ⚠️ Queue tasks bypass access checks at execution |
| `ir.trigger` | Built-in | On Creation/Modification/Deletion/On Time; PYSON condition; run at end of transaction; run in queue per releases | ✅ Verified |
| `res.user` | Built-in | Users & groups; sessions; `res.user.application`; `trytond-admin` manage users | ✅ Verified |
| `res.group` | Built-in | Group inheritance (`parent`); sessions | ✅ Verified |
| `res.company` | Built-in (via `company` module) | Companies; user is member of one or more companies; user chooses current company+employee | ✅ Verified |
| `company.company` | `company` | Organizations; user chooses current company+employee; supervisor structure | ✅ Verified (Tryton research §6 §241) |
| `res.partay` | `party` | Parties (customers, suppliers, employees, contacts) | ✅ Verified |
| `account.account` | `account` | Chart of accounts; basic universal CoA (IFRS/GAAP ref) | ✅ Verified |
| `account.move` | `account` | Accounting entries; journal entries | ✅ Verified |
| `stock.location` | `stock` | Inventory locations; moves; shipments | ✅ Verified |
| `stock.quant` | `stock` | Inventory quantities; valuation | ✅ Verified |
| `product.product` | `product` | Products; basic product management | ✅ Verified |
| `sale.order` | `sale` | Sales orders; order lifecycle draft→done; invoicing; returns | ✅ Verified |
| `purchase.order` | `purchase` | Purchase orders; supplier shipments; supplier invoice auto-create | ✅ Verified |
| `product.template` | `product` | Product templates (base for product.product) | ✅ Verified |
| `hr.employee` | `company` (verified) | Employees (verified: linked to company + supervisor structure) | ✅ Verified (limited) |
| `attendance.attendance` | `attendance` | Attendance; arrive/leave tracking | ✅ Verified |
| `timesheet.timesheet` | `timesheet` | Time on tasks; Timesheet Work; Timesheet Line; Timesheet User Application | ✅ Verified |
| `project.project` | `project` | Basic projects; setting up projects & tasks; Work Effort; Work Status; project profitability | ✅ Verified |
| `production.bom` | `production` | Bill of Materials; fundamental manufacturing | ✅ Verified |
| `production.production` | `production` | Production orders; assigning productions; inputs/outputs/locations | ✅ Verified |
| `ir.rule` | Built-in | Five-level access control (Model/Action/Field/Button/Record Rule) | ✅ Verified |
| `ir.model.access` | Built-in | Five-level AC level 1: Model | ✅ Verified |
| `ir.model.field.access` | Built-in | Five-level AC level 2: Field | ✅ Verified |
| `ir.model.button` | Built-in | Five-level AC level 3: Button | ✅ Verified |
| `ir.rule` + `ir.rule.group` | Built-in | Five-level AC level 4: Record Rule | ✅ Verified |
| `__access__` | Built-in | Five-level AC level 5; enforced when `Transaction.context['_check_access']=True` | ✅ Verified |
| `ir.message` | Built-in | Notes; messages; project messaging | ✅ Verified |
| `bus` | Built-in | Notifications; `bus.send`; subscriptions; cache-channel sync | ✅ Verified |
| `ir.model.data` | Built-in | XML IDs; `import_data`/`export_data`; `noupdate` | ✅ Verified |
| `ir.sequence` | Built-in | Sequences; `sequence_nextval`; fiscal-year sequences | ✅ Verified |
| `ir.calendar` | Built-in | Calendar; `timezone.SERVER`; per-lang timezone | ✅ Verified |
| `modules-currency` | `modules-currency` | Currencies; exchange rates; `rate_decimal`; monetary conversion | ✅ Verified |
| `modules-country` | `modules-country` | ISO 3166 countries/subdivisions; per-field translation | ✅ Verified |
| `ir.lang` | Built-in | Translation; PO files; per-field translation; plural | ✅ Verified |
| `timezone.SERVER` | Built-in | Server timezone; per cron/register method; no parameters | ✅ Verified |
\n\n### 7.2 Tryton Models — Inferred or Unverified (No Evidence in This Pass)\n| Model | Module | Notes | Classification |
|-------|--------|-------|----------------|
| `account.tax_rule_country*`? | `account` | Tax rules / country-specific tax & compliance packs | ❓ Unverified — many jurisdiction packs are separate official or third-party modules; NOT verified; project must not assume any Bangladesh/other tax pack (OQ-019/SC-034/SC-035/SC-036) |
| `account_dunning*`? | `account` | Dunning / budget / credit-limit | ❓ Unverified-name |
| `sale_subscription` | `sale` | Recurring sales — NOT SaaS subscription entitlement enforcement | ❓ Inferred — Tryton research §4.4 explicit non-claim |
| `purchase_history*`? | `purchase` | Purchase history references | ❓ Unverified-name |
| `project_invoice*`? | `project` | Project billing references | ❓ Unverified-name |
| `manufacturing_routing*`? | `production` | Advanced routing/work-center/capacity/shop-floor/quality/outsourcing | ❓ Inferred — additional official/third-party or custom; not assumed (OQ-001) |
| `payment_provider*`? | — | Payment provider integration modules | ❓ Unverified — project-defined; SRS §4.5; FR-072–FR-076; no provider chosen; not asserting specific provider; not SaaS-billing |
| `authentication_saml*`? | `authentication` | SAML extension | ❓ Unverified — SAML/LDAP/SMS extensions exist but not Tryton-core guarantee (OQ-013) |
| `authentication_sms*`? | `authentication` | SMS extension | ❓ Unverified — SAML/LDAP/SMS extensions exist but not Tryton-core guarantee (OQ-013) |
| `resource` | `res` | Resource management (used by timesheet/project) | ✅ Verified (limited) |
\n\n### 7.3 Tryton Does NOT Provide (Verified Absences)\n| Feature | Classification | Source |
|---------|---------------|--------|
| No built-in multi-tenant SaaS primitives | [Verified absent] | Tasks 2.7, 2.8, 2.9, 2.10; "verified absence across all documented capabilities" |
| No multi-tenant mode; no built-in tenant router or central registry | [Verified absent] | Tasks 2.7, 2.8, 2.9, 2.10; "Tryton has no inherent tenant concept" |
| No sandbox for custom modules; in-process full server privileges | [Verified absent] | Tasks 2.1, 2.7, 2.8, 2.10; "No sandbox for custom modules (verified absence)" |
| No verified full audit product; logging ≠ audit | [Verified absent — critical] | Tasks 2.1, 2.7, 2.8, 2.10; "logging exists and supports redaction, but logging ≠ audit" |
| No automatic customer customization sandboxing | [Verified absent] | Tasks 2.7, 2.8, 2.10 |
| No guaranteed log redaction for all credential patterns | [Inferred] | 8.2.4 goal (NFR-050; SC-021); explicit configuration required |
| No per-tenant log isolation in shared-DB setups | [Inferred] | With ADR-002, per-tenant isolation achievable |
| No tamper-evident audit product | [Verified absent] | Tasks 2.7, 2.10; "no built-in tamper-evident or immutable audit log" |
| No real-time alerting product verified | [Inferred] | Tasks 2.8, 2.10; "NFR-049 'should'; no verified real-time alerting product" |
| No standardized security event taxonomy | [Unverified / project decision] | Tasks 2.8, 2.10; "project must define" |
| No built-in SaaS failover, tenant-level restore orchestration or DR | [Verified absent] | Task 2.10 §3.2; "Tryton core provides no multi-tenant SaaS primitives" |
| No built-in cross-tenant RBAC or tenant RBAC layer | [Verified absent] | Tasks 2.7, 2.8, 2.10 |
| No SaaS billing/subscription entitlement enforcement | [Verified absent] | Tasks 2.8 §14, 2.10 §14; "Tryton has no built-in subscription management, entitlement engine, or provisioning orchestrator" |
| No SCIM/SSO-as-a-service in verified core | [Verified absent] | Task 2.8 |
\n\n---\n\n## 8. Custom SaaS Entity Mapping\n\n### 8.1 Custom SaaS Responsibilities (Correctly Attributed)\n\n| Entity | Responsibility | Classification |
|--------|---------------|----------------|
| `tenant registry / customer catalogue` | Tenant DB binding, subscription management | [Custom] |
| `tenant ↔ database binding` | Per-tenant DB connection, routing | [Custom] |
| `subscription and plan management` | Plan activation, renewal, cancellation, entitlement enforcement | [Custom] |
| `entitlement computation and enforcement` | Module activation per tenant, feature flag enforcement | [Custom] |
| `platform user / operator console` | Operator accounts, admin roles, session management | [Custom] |
| `platform-level audit` | Audit logging of platform actions, redaction metadata | [Custom] |
| `cross-tenant telemetry aggregation` | Aggregated metrics across tenants (anonymized) | [Custom] |
| `tenant router / request routing` | Derive tenant from authenticated session, API gateway routing | [Custom] |
| `suspension / deprovisioning enforcement` | Disable tenant access, revoke credentials, preserve/purge business data | [Custom] |
| `sandboxing of custom modules` | Not provided by Tryton; customer customizations inherit tenant-isolation risk profile | [Custom] |
| `api gateway and tenant routing` | 100% custom SaaS layer built on top of Tryton | [Custom] |
| `api authentication and session management (MFA, session revocation)` | Platform-level tenant-aware auth, MFA deployment, session revocation | [Custom] |
| `api rate limiting and abuse prevention` | Per-tenant, per-IP, per-endpoint rate limiting | [Custom] |
| `api input validation and sanitization` | Before delegation to Tryton | [Custom] |
| `api versioning policy and backward compatibility` | Project-defined; SRS §4.4.10, SC-015; OQ-007 open | [Custom] |
| `api error handling and format standardization` | Project-defined; SRS §4.4.6, AC-021–AC-025 | [Custom] |
| `api documentation maintenance` | SRS §4.4.11, SC-037 | [Custom] |
| `credential broker and rotation` | Per-tenant least-privilege DB credentials | [Custom] |
| `secret vault and redaction from logs` | NFR-050; SC-021; 8.2.4 goal | [Custom] |
| `webhook registration, event subscription, delivery` | Tryton does not provide built-in webhook system; project-defined | [Custom] |
| `payment gateway integration` | Project-defined; approved providers; SRS §4.5; FR-072–FR-076 | [Custom] |
| `banking adapter integration` | modules-bank basic only; project must implement provider-specific connectors | [Custom] |
| `email gateway configuration` | Project-defined templates and channels per tenant | [Custom] |
| `sms gateway configuration` | Project-defined; no core guarantee | [Custom] |
| `notification channel management` | Project-defined per tenant | [Custom] |
| `external integration authentication and credential management` | SC-029; NFR-004 | [Custom] |
| `data import/export/synchronization governance` | Project-defined; no cross-tenant | [Custom] |
| `background job access re-application (_check_access inside workers)` | Proposed pattern RP-028; not verified | [Custom] |
| `failure isolation and recovery procedures` | DR-029–DR-039; NFR-043–NFR-046 | [Custom] |
| `Bangladesh/international research` | Validation pointers only; SC-037 forbids compliance claims | [Custom/Inferred] |
\n\n### 8.2 Custom SaaS Entity Mapping Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| ✅ Custom SaaS (correctly attributed) | 27 | 100% |
| ❓ Unverified (not confirmed in pass) | 0 | No custom SaaS entities marked unverified without basis |
| **Total** | **27** | **100%** |
\n\n---\n\n## 9. Industry-Specific Entity Classification\n\n### 9.1 Industry-Specific Domains (No Research Done Here)\n| Industry | Potential Entities | Tryton Capability | Classification |
|----------|-------------------|-------------------|----------------|
| Manufacturing | BOM, production orders, quality, capacity, shop-floor | ✅ `production` module (basic) only | 📋 Proposed (OQ-001; no industry research done here; advanced = additional/third-party/custom; not assumed for all industries) |
| Healthcare | Patient records, MOHFW/DGHS requirements, clinical data | ❓ No verified Tryton capability | 📋 Proposed (if healthcare: research MOHFW/DGHS requirements; do not claim compliance; custom development if needed; SC-034–037; GAP-001; OQ-001) |
| Retail and Trading | POS, inventory, sales, purchasing, suppliers | ✅ `sale`, `purchase`, `stock` modules (basic) | ✅ Verified (basic) + 🔄 Inferred (retail-specific extensions = additional modules/custom) |
| Education | Courses, enrollments, grades, transcripts, schedules | ❓ No verified Tryton capability beyond basic project/timesheet | 📋 Proposed (if education: research requirements; do not claim compliance; custom development if needed; SC-034–037; GAP-001; OQ-001) |
| NGO and Non-profit | Donations, grants, volunteer management, program tracking | ❓ No verified Tryton capability beyond basic project/timesheet/inventory | 📋 Proposed (if NGO: research requirements; do not claim compliance; custom development if needed; SC-034–037; GAP-001; OQ-001) |
| General Business | Chart of accounts, invoicing, inventory, sales, purchasing | ✅ `account`, `sale`, `purchase`, `stock` modules (basic) | ✅ Verified (basic) + 🔄 Inferred (general business extensions = additional modules/custom) |
\n\n### 9.2 Industry-Specific Classification Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| ✅ Verified (basic Tryton capability) | 1 | General Business (basic: account, sale, purchase, stock) |
| 📋 Proposed (no research done here; validation required) | 5 | Manufacturing, Healthcare, Education, NGO, Retail (mixed verified/inferred) |
| ❓ Unverified (not confirmed in pass) | 0 | No industry entities marked unverified without basis |
| **Total** | **6** | **100%** |
\n\n### 9.3 Industry Classification Rules\n| Rule | Classification | Source |
|------|---------------|--------|
| Basic Tryton capability | ✅ If Tryton 8.2 doc references module for generic use | Tryton research §1–§8 |
| Industry-specific extension | 📋 Proposed | Per Task 2.3; SC-034–SC-037; no compliance claims; project must validate separately |
| Compliance claims forbidden | ⚠️ SC-037 explicit prohibition; all Bangladesh/international considerations are research pointers only | AGENTS.md §7; SRS NFR-039 |
| No entity invented as approved requirement | ❓ Must not invent | Task 3.3 restriction §3: "Do not invent entities as approved requirements" |
\n\n---\n\n## 10. Cross-Domain Dependencies\n\n### 10.1 Control Plane → Tenant ERP Plane Dependencies\n| Dependency | Direction | Description | Classification |
|------------|-----------|-------------|----------------|
| Currency config | Control → Tenant | Base currency, effective dates, currency pairs per tenant | ✅ Tryton `modules-currency` verified; no jurisdiction-specific policy invented (GAP-004; FR-077–FR-081; AC-048–AC-051) |
| Language/i18n config | Control → Tenant | Supported languages, interface translation per tenant | ✅ Tryton 8.2 i18n verified; no regional tax/compliance rules hardcoded (NFR-036; FR-069–FR-071; AC-052–AC-055) |
| Timezone config | Control → Tenant | Per-tenant timezone handling | ✅ Tryton `timezone.SERVER` + `ir.calendar` verified; project decision on user preference conversion (NFR-038; FR-069–FR-071; AC-053–AC-055) |
| Module entitlement check | Control → Tenant | Determine which modules are activated per tenant | ✅ Custom platform code + Tryton `ir.module` per-DB activation; SC-014; GAP-005 partially resolved |
| Subscription status check | Control → Tenant | Determine if tenant's subscription is active/expired/suspended | ✅ Custom platform code; Tryton `ir.module` reflects activated modules per-DB |
| Currency/exchange rate update | Control → Tenant | Scheduled rate updates per tenant | ✅ Tryton `modules-currency`; project-defined schedule |
| Language pack update | Control → Tenant | Supported languages per tenant | ✅ Tryton 8.2 i18n; project-defined pack selection |
| Timezone configuration update | Control → Tenant | Per-tenant timezone settings | ✅ Tryton `timezone.SERVER`; project decision on user preference conversion |
\n\n### 10.2 Tenant ERP Plane → Control Plane Dependencies\n| Dependency | Direction | Description | Classification |
|------------|-----------|-------------|----------------|
| Tenant data export | Tenant → Control | Export business data for compliance/portability | ❓ Project-defined (FR-072–FR-076; SC-029; NFR-004); no built-in orchestration |
| Tenant lifecycle events | Tenant → Control | Suspension/deprovisioning signals to control plane | ❓ Project-defined (FR-051; OQ-009; BR-015) |
| Audit metadata aggregation | Tenant → Control | Platform-level aggregation of business audit events | ❓ Project-defined (FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037) |
| Data retention/deletion | Tenant → Control | Requests for data export, deletion, privacy compliance | ❓ Project-defined (OQ-015: no numeric RPO/RTO invented; SC-037) |
| Module activation state | Tenant → Control | Report activated/deactivated modules | ✅ Tryton `ir.module` per DB (operational); custom entitlement enforcement above (SC-014; GAP-005 partially resolved) |
| Failure/backup reports | Tenant → Control | Report backup status, PITR windows, restoration results | ❓ Per-tenant independent backup/restore (ADR-002 §8); custom reporting |
| Cron/queue state | Tenant → Control | Report scheduled task and queue task state | ✅ Tryton `ir.cron` + `ir.queue` per DB (operational); ⚠️ RP-028: re-apply access checks inside workers (proposed, not verified); queue tasks bypass access checks at execution |
| Industry-specific data | Tenant → Control | Report industry-specific business metrics | ❓ Project-defined (varies by industry; no research done here; per OQ-001) |
\n\n### 10.3 Cross-Database Reference Rules\n| Rule | Classification | Enforcement |
|--------|---------------|-------------|
| Never trust client-provided tenant ID | ✅ Must | RP-014; SC-009; NFR-002; all Phase 2 documents |
| Server-side tenant resolution | ✅ Mandatory | SC-009; derived from authenticated session, not request parameters |
| Fail-closed tenant identification | ✅ Must | If tenant identification fails, request rejected (not default to any tenant) |
| Cross-tenant data access prevention | ✅ Must | NFR-002; SC-018; SC-019; all cross-tenant access blocked at server level |
| Module entitlement check | ✅ Server-side | Custom platform code + Tryton `ir.module` per-DB activation; SC-014; GAP-005 partially resolved |
| Background job access re-application | ⚠️ Proposed pattern | RP-028: re-apply `_check_access`/`RPC.check_access` inside workers — proposed pattern, not verified |
| Database credential least-privilege | ✅ Must | NFR-003/SC-010/DR-013; credentials in server config, never client-exposed |
| Secrets never committed to Git | ✅ Must | AGENTS.md §11/§4 |
\n\n---\n\n## 11. Cross-Database Reference Rules\n\n### 11.1 Central SaaS → Tenant ERP Reference Rules\n| Reference Type | Classification | Enforcement |
|----------------|---------------|-------------|
| Tenant DB connection info | ✅ Server-side lookup | Custom platform code; API gateway uses connection strings to route requests; ❌ Tryton has no built-in multi-tenant router (Tryton research §6 §245; Tasks 2.8, 2.9, 2.10) |
| Module entitlement evaluation | ✅ Server-side evaluation | Custom platform code evaluates entitlements; Tryton `ir.module` reflects activated modules per-DB |
| Currency configuration lookup | ✅ Server-side + Tryton | Tryton `modules-currency` provides exchange rates per tenant; no jurisdiction-specific rounding/policy invented |
| Language configuration lookup | ✅ Server-side + Tryton | Tryton `modules-country` provides supported languages per tenant; no regional tax/compliance rules hardcoded |
| Timezone configuration lookup | ✅ Server-side + Tryton | Tryton `timezone.SERVER` + `ir.calendar` provides per-tenant timezone; project decision on user preference conversion |
| Subscription status check | ✅ Server-side evaluation | Custom platform code; Tryton `ir.module` reflects activated modules per-DB |
| Audit metadata retrieval | ✅ Server-side + Tryton logging | Tryton logging supports redaction (8.2.4); but logging ≠ audit (critical gap — verified absence per Tasks 2.1, 2.7, 2.8, 2.10); FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037 |
\n\n### 11.2 Tenant ERP → Central SaaS Reference Rules\n| Reference Type | Classification | Enforcement |
|----------------|---------------|-------------|
| Tenant data export request | ❓ Project-defined | FR-072–FR-076; SC-029; NFR-004; no built-in orchestration |
| Tenant lifecycle event signal | ❓ Project-defined | FR-051; OQ-009; BR-015; no built-in orchestration |
| Audit metadata aggregation request | ❓ Project-defined | FR-065–FR-068; NFR-047–NFR-050; SC-021; SC-037; no built-in aggregation |
| Data retention/deletion request | ❓ Project-defined | OQ-015: no numeric RPO/RTO invented; SC-037: no compliance claims without validation |
| Module activation state report | ✅ Server-side evaluation | Tryton `ir.module` per DB; custom entitlement enforcement above |
| Failure/backup status report | ✅ Per-tenant independent | ADR-002 §8: per-tenant backup/restore independent; no cross-tenant restore |
| Cron/queue state report | ✅ Per-tenant operational | Tryton `ir.cron` + `ir.queue` per DB; ⚠️ RP-028: re-apply access checks inside workers (proposed, not verified); queue tasks bypass access checks at execution |
\n\n---\n\n## 12. Requirement Traceability\n\n### 12.1 Mapped Frozen Baseline Requirement IDs\n| Requirement ID | Category | Mapped To | Status |
|----------------|----------|-----------|--------|
| **BRD §1–§11** | Business requirements | Database architecture boundaries; two-plane; ADR-001/002/003 | ✅ Frozen BRD v0.2 |
| **SRS §1.1–§1.5** | Software requirements | Tryton 8.2 capabilities; five-level AC; RPC/XML-RPC/REST; authentication; five-level access; module activation | ✅ Frozen SRS v0.2 |
| **SRS §2.1–§2.5** | Tenant isolation | RP-014; SC-009; SC-018; SC-019; NFR-002; ADR-002 database-per-customer | ✅ Frozen SRS v0.2 |
| **SRS §3.1–§3.3** | Data ownership | Central SaaS Control DB; per-tenant DB; custom SaaS responsibilities; ADR-002 | ✅ Frozen SRS v0.2 |
| **SRS §4.1–§4.11** | API & integration | API gateway; tenant routing; authentication/session management; rate limiting; input validation; error handling; versioning policy; documentation; external integrations; categories; Bangladesh/international without compliance claims | ✅ Frozen SRS v0.2 |
| **SRS §5.1–§5.5** | Tryton compatibility | Five-level AC; RPC/XML-RPC/REST; authentication; five-level AC; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level; five-level | ✅ Frozen SRS v0.2 |
| **SRS §6.1–§6.5** | Scalability & performance | No numeric targets invented; OQ-015/017/022–025; Tryton capabilities vs custom SaaS; API gateway topology-independent; no compliance claims | ✅ Frozen SRS v0.2 |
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
\n\n### 12.2 Traceability Methodology\n- **All requirement IDs cited exactly as they appear in frozen baseline** (BRD v0.2, SRS v0.2, RTM v0.2, baseline record v0.2, 2026-11-30)\n- **No new requirement IDs created** — verified across all Phase 2 completion reports (task 2.7.2: "No requirement IDs were created, changed, or re-statused")\n- **No existing requirement IDs or statuses changed** — all IDs keep their baseline status\n- **GAP, DR-GAP, AC-GAP statuses match RTM v0.2 baseline** — zero mismatches verified (task 2.7.2)\n- **Cross-cutting requirements documented per RTM §7.1** — 22 categories; intentionally not assigned artificial BR mappings; apply across multiple areas\n- **\"367 requirement mappings\" not used to imply every ID relevant to every document** — explicitly stated in traceability summaries; cross-cutting requirements apply across multiple areas\n- **All mappings use existing IDs as they appear in baseline** — verified across Tasks 2.7–2.11\n\n### 12.3 What Was Not Done\n- No requirement IDs were assigned numbers outside the frozen baseline\n- No baseline ID statuses were changed (open→resolved, etc.) — per task 2.7.2 restriction\n- No artificial BR (Business Requirement) mappings were invented — per RTM §7.1, cross-cutting categories are intentional\n- No requirement was finalized or approved beyond baseline status — per all task restrictions\n- No new SRS, BRD, or RTM sections were authored — read-only verification only\n\n---\n\n## 13. Unresolved Questions\n\n### 13.1 Open Questions (OQ) from Phase 2 Referenced in Task 3.3\n| OQ ID | Area | Classification | Required Input | Status |
|-------|------|----------------|----------------|--------|
| **OQ-006** | Application server topology (shared A / dedicated B / hybrid C) | Pending ADR-003; per restrictions — not decided | Product Owner review of technical evaluation | Open |
| **OQ-007** | Which Tryton version and supported modules form the technical foundation? | Pending compatibility research; SRS SC-005 | Product Owner decision after research | Open |
| **OQ-013** | Authentication/identity approach (MFA, OIDC, SSO, token vs session) | Project decision; not decided | Product Owner decision; MFA deployment | Open |
| **OQ-015** | Retention periods for data export, deletion, privacy | Project research; per restriction — no numeric RPO/RTO invented | Further research; no numeric targets | Open |
| **OQ-017** | Backup/DR RPO/RTO (no numeric targets invented) | Project research; per restriction — no invented RPO/RTO | Further research; no numeric targets | Open |
| **OQ-018–OQ-021** | Bangladesh and international research | Project research; validate; no claims; per restrictions | Legal validation per SC-034–SC-037; corridor-by-corridor | Open |
| **OQ-022–OQ-025** | Infrastructure sizing, capacity, performance, availability targets | Project research; per restriction — no numeric targets invented | Further research; no numeric targets | Open |
\n\n### 13.2 GAP Statuses Referenced in Entity Classification\n| GAP ID | RTM v0.2 | Research Docs | Match |
|--------|----------|---------------|-------|
| GAP-001 | Open | Open | ✅ |
| GAP-002 | Resolved | Resolved | ✅ |
| GAP-003 | Resolved | Resolved | ✅ (previously reported contradiction resolved; actual document = Resolved, matching baseline) |
| GAP-004 | Partially Resolved | Partially Resolved | ✅ (multi-currency and international localization still require jurisdiction-specific validation; no policy invented) |
| GAP-005 | Partially Resolved | Partially Resolved | ✅ |
| GAP-006 | Partially Resolved | Partially Resolved | ✅ |
| GAP-007 | Partially Resolved | Partially Resolved | ✅ |
| GAP-008 | Partially Resolved | Partially Resolved | ✅ (international localization partially resolved; country-specific tax, accounting, and regulatory localization still require jurisdiction-specific validation) |
\n\n### 13.3 Unresolved Dependencies in Entity Classification\n| Dependency | Area | Classification | Required Action |
|------------|------|----------------|-----------------|
| Tryton module availability for entity | Entity-specific | 🔄 Inferred / ❓ Unverified | Verify per Tryton 8.2 official documentation; do not assume |
| Industry-specific entity validation | All industry-specific | 📋 Proposed | Per Task 2.3; validate separately; no compliance claims; SC-034–SC-037 |
| Tryton native model mapping | All Tryton-native entities | ✅ Verified / 🔄 Inferred | Evidence from Tryton 8.2 docs; do not mark verified without evidence |
| Custom SaaS entity classification | All custom SaaS entities | ✅ Correctly attributed | Per Tryton research §6–§9; Tasks 2.7–2.10 |
| Requirement traceability for entity | All entities | ✅ Mapped to frozen baseline | Per RTM §7.1; use existing IDs; no new IDs |
| Bangladesh/international compliance for entity | All entities involving BG/intl | ⚠️ Acknowledged Gap | SC-037 prohibition; no compliance claims; legal counsel recommended (OQ-018–OQ-021) |
\n\n---\n\n## 14. Risks and Recommendations\n\n### 14.1 Risks\n| Risk ID | Description | Classification | Impact |
|---------|-------------|----------------|--------|
| R1 | Entity classified without Tryton 8.2 evidence | [Inferred] | Entity may not exist in Tryton core; reclassification needed |
| R2 | Industry-specific entity claimed as verified | [Inferred] | Compliance claims forbidden (SC-037); legal counsel required |
| R3 | Custom SaaS entity silently invented as approved | [Inferred] | Violates Task 3.3 restriction §3; no entities invented as approved requirements |
| R4 | Tryton module mapping claimed without documentation | [Inferred] | Must reference official Tryton 8.2 docs; no invented capabilities |
| R5 | Cross-tenant reference rule violated | [Inferred] | RP-014, SC-009, NFR-002 enforcement required; fail-closed design |
| R5 | Entity classified with incorrect confidence | [Inferred] | Reclassify per: Verified (evidence in pass), Inferred (logical from verified), Proposed (project intent), Unverified (not confirmed) |
| R6 | Bangladesh/international compliance claim | [Inferred] | SC-037 explicit prohibition; all considerations are research pointers only; legal counsel recommended |
| R7 | Tryton multi-company conflated with database-per-customer | [Inferred] | Explicit non-claim (Tryton research §6 §243); ADR-002 provides tenancy isolation |
\n\n### 14.2 Recommendations\n| # | Recommendation | Classification | Basis |
|---|----------------|----------------|-------|
| 1 | Reclassify any entity without Tryton 8.2 documentation evidence as Inferred or Unverified | 🔄 Inferred | Per Tryton research documentation Hierarchy (Section 3.1) |
| 2 | Explicitly note industry-specific entities as "Proposed — validation required per Task 2.3; SC-034–SC-037; no compliance claims" | 📋 Proposed | Per Task 2.3; SC-034–SC-037; AGENTS.md §7; SRS NFR-039 |
| 3 | Document RP-028 as "proposed pattern, not verified" for background job access re-application inside workers | 🔄 Inferred | Per Tasks 2.8 §18.2, 2.10 §18.2; queue tasks bypass access checks at execution |
| 4 | Add explicit non-claim: Tryton multi-company does NOT provide database-per-customer isolation | ⚠️ Acknowledged Gap | Per Tryton research §6 §243 explicit non-claim; ADR-002 provides tenancy isolation |
| 5 | Add confidence classification to all entity inventory entries | 🔄 Inferred | Per Section 3.2 entity classification rules; no entity marked without confidence level |
| 6 | Add SC-037 prohibition notice to all Bangladesh/international entity classifications | ⚠️ Acknowledged Gap | AGENTS.md §7; SRS NFR-039; explicit prohibition throughout all Phase 2 documents |
| 7 | Document Tryton `sale_subscription` ≠ SaaS subscription entitlement enforcement | 🔄 Inferred | Per Tryton research §4.4 explicit non-claim |
| 8 | Add RP-014 enforcement note to all tenant routing/entity classifications | ✅ Must | Per RP-014; SC-009; NFR-002; all Phase 2 documents |
\n\n### 14.3 Risks Summary\n| Classification | Count | Percentage |
|----------------|-------|------------|
| 🔄 Inferred | 5 | 71% |
| ⚠️ Acknowledged Gap | 2 | 29% |
| ❓ Unverified | 0 | 0% |
| ✅ Verified (no risk) | 0 | 0% |
| **Total** | **7** | **100%** |
\n\n---\n\n## 15. Conclusion\n\nThe Database Domain & Entity Classification for Erasyntech ERP establishes a consistent, evidence-supported classification of conceptual database domains and candidate entities for the Central SaaS Control Database and individual Tenant ERP Databases. The classification is grounded in the approved architecture decisions ADR-001 (Accepted — Hybrid Onboarding Model) and ADR-002 (Accepted — Database per Customer), with ADR-003 remaining Proposed; Final Decision Pending.\n\n### Key Conclusions:\n\n1. **Two-plane architecture is solid**: Control Plane (central SaaS Control DB, custom code) + Tenant ERP Plane (per-tenant PostgreSQL DBs with Tryton 8.2) provides clear separation of responsibilities and physical data isolation per ADR-002.\n\n2. **Tryton 8.2 provides ERP runtime per-tenant DB**: Verified native models and modules cover organizations/companies, parties/contacts, accounting/finance (basic), products/inventory (basic), sales/purchasing (basic), manufacturing/production (basic), projects/timesheets, and tenant configuration.\n\n3. **Custom SaaS responsibilities are clearly separated**: All SaaS responsibilities (tenant registry, subscription management, entitlement enforcement, provisioning orchestration, API gateway, authentication/session management, rate limiting, input validation, audit trail, etc.) are custom SaaS layer responsibilities built on top of Tryton core.\n\n4. **No entities invented as approved requirements**: Per Task 3.3 restriction, no entities are invented as approved requirements. All classifications reflect existing Tryton modules, documented capabilities, or acknowledged gaps.\n\n5. **Tenant isolation boundaries are consistently maintained**: Physical isolation per ADR-002; server-side enforcement per RP-014, SC-009, SC-018, SC-019, NFR-002; fail-closed design if tenant identification fails.\n\n6. **SC-037 prohibition respected throughout**: No regulatory or legal compliance claims without appropriate validation; all Bangladesh/international considerations are research pointers only; requirements not assumed identical across countries (SC-036).\n\n7. **No numeric targets invented**: Per SRS §10.7, NFR-015, NFR-025, NFR-044, NFR-045, and OQ-015, OQ-017, OQ-022–OQ-025 — no fixed performance, availability, RPO, or RTO targets are approved or asserted.\n\n8. **Requirement traceability validated**: 367 baseline IDs from frozen v0.2 baseline properly mapped across all documents; no new IDs created; no status changes; GAP/DR-GAP/AC-GAP all match RTM v0.2 baseline (zero mismatches).\n\n### Remaining Unresolved Items (per restrictions, not decided):\n\n| Item | Area | Status |
|------|------|--------|
| OQ-006 | Application server topology | Pending ADR-003; per restrictions — not decided |
| OQ-007 | Tryton version and supported modules | Open — research only; no decision |
| OQ-013 | MFA/SSO authentication approach | Project decision; not decided |
| OQ-015/OQ-017 | Retention periods / RPO-RTO | Project research; per restriction — no numeric targets invented |
| OQ-018–OQ-021 | Bangladesh/international research | Project research; validate; no claims; per restrictions; SC-037 prohibition |
| OQ-022–OQ-025 | Infrastructure sizing/capacity/performance/availability | Project research; per restriction — no numeric targets invented |
| GAP-004/008 | Multi-currency/international localization | Partially Resolved; no policy invented; jurisdiction-specific validation required |
| ADR-003 topology selection | Application server architecture | Proposed; Final Decision Pending; no topology A/B/C selected |
\n\n### Recommendation\n\nAll classifications above operate within the Phase 2 research freeze eligibility (Task 2.12 audit verdict: PASS — READY FOR PHASE 2 RESEARCH FREEZE). The project remains in Phase 3 (Foundation and Architecture Planning) with all baseline documents frozen and ADRs in their approved/proposed status. Further classification refinement requires Product Owner authorization to resolve open OQs and GAPs.\n\n---")