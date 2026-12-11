# Official Tryton Capability Research — Erasyntech ERP

**Project:** Erasyntech ERP
**Phase:** Phase 2 — Task 2.1 (Research & documentation only)
**Document type:** Official-source capability research (not a design, not an approval, not a decision on ADR-003)
**Research snapshot date:** 2026-11-30
**Primary researched Tryton version/series:** **Tryton 8.2** (server `trytond` 8.2; official docs at `https://docs.tryton.org/8.2/`); latest patch observed **8.2.4 (2026-11-26)**. LTS major observed **8.0** (8.0.0, 2026-04-20).
**Sources policy:** official Tryton sources only — `tryton.org`, `docs.tryton.org`, `code.tryton.org`, PyPI/npm references *as linked from official pages*. No third-party blogs, no invented capabilities. **Does not decide ADR-003; does not modify any Phase 1 frozen document; no installation; no development; no industry research; no database design.**

> Legend used throughout: **[Verified]** = read directly on an official page in this pass. **[Inferred]** = logical conclusion from verified material, not an explicit quote. **[Unverified]** = not confirmed in this pass; must not be treated as capability. **[Custom]** = would require custom Tryton module or third-party module; not an official core capability. **[N/A]** = not provided by Tryton core.
> Requirement references (FR/NFR/DR/RP/AC/SC/OQ/BR/GAP) refer to frozen Phase 1 baseline `planning/requirements/…` (v0.2, Initial Draft Frozen Baseline); they are cross-references only, not changes.

---

## 0. Official sources inspected

- `https://www.tryton.org/download` (Get Tryton; architecture; release lifecycle; distributions; third-party modules; signed source)
- `https://docs.tryton.org/8.2/` (Tryton 8.2 documentation index; Operational/Referential/Administration modules; clients; REST client)
- `https://docs.tryton.org/8.2/server/index.html` (Tryton Server: model layer, view layer, development process, contents)
- `https://docs.tryton.org/8.2/server/topics/index.html`
- `https://docs.tryton.org/8.2/server/topics/modules/index.html` (module structure; `tryton.cfg`; `__init__.py`; XML; `register`; `register_mixin`; `depends`; `extras_depend`; `include_dirs`; `test_include_dirs`; server ships only `ir`,`res`)
- `https://docs.tryton.org/8.2/server/topics/models/index.html` (models; fields; active-record; `Pool`; table generation)
- `https://docs.tryton.org/8.2/server/topics/access_rights.html` (**5 levels**: Model / Actions / Field / Button / Record Rule; groups; `_check_access`; `root`; Button Rule; global/default record rules; search filtering; `ModelAccessProxy` noted in releases)
- `https://docs.tryton.org/8.2/server/topics/views/index.html`, `…/views/extension.html` (view types; XPath view inheritance; `inherit`; `domain`)
- `https://docs.tryton.org/8.2/server/topics/actions.html`, `…/wizard.html`, `…/reports/index.html`
- `https://docs.tryton.org/8.2/server/topics/translation.html`
- `https://docs.tryton.org/8.2/server/topics/domain.html`, `…/pyson.html`
- `https://docs.tryton.org/8.2/server/topics/cron.html` (scheduler `ir.cron`; `timezone.SERVER`; register method on `ir.cron`)
- `https://docs.tryton.org/8.2/server/topics/task_queue.html` (`ir.queue`; `__queue__`; `trytond-worker`; queue keys; **no access-right verification during task execution** warning)
- `https://docs.tryton.org/8.2/server/topics/triggers.html` (`ir.trigger`; On Creation/Modification/Deletion/On Time; PYSON condition; run at end of transaction; run in queue per releases)
- `https://docs.tryton.org/8.2/server/topics/rpc.html` (**JSON-RPC 1.0 & XML-RPC**; `<db>/rpc/`; `common.db.login/logout`; **Basic** & **Session** auth; `rpc` suffix 8.0; `ModelAccessProxy` 8.2)
- `https://docs.tryton.org/8.2/server/topics/backend_types.html` (supported SQL types; PostgreSQL types; UTC datetimes; `decimal.Decimal`; JSON)
- `https://docs.tryton.org/8.2/server/topics/bus.html`, `…/notification-email`, `…/user-application.html`, `…/user_errors_warnings.html`, `…/url_routing.html`, `…/backend-gis`
- `https://docs.tryton.org/8.2/server/topics/testing.html` (functional doctests via **proteus**; `ModuleTestCase`; `with_transaction`; `unittest` discover; `DB_NAME`; `TRYTOND_CONFIG`; `DB_CACHE`; `test_include_dirs`; `trytond.tests` entry point; `Make DBTestCase public` 8.2)
- `https://docs.tryton.org/8.2/migration.html` (manual **before/after** per series; **cannot skip more than 2 series ending `.0`**; perform all skipped actions; 8.2 specifics; argon2; Psycopg 3; etc.)
- `https://docs.tryton.org/8.2/server/releases.html` (version history; e.g., 8.2.x patches; **8.0.0 adds REST API**; security hardening notes; `argon2`; `administrator` flag replacing admin group; `trytond-admin`)
- `https://docs.tryton.org/8.2/modules-company/design.html` (**Company Module**: Company/Party; **Employee**; **User**; **multi-company**: user linked to ≥1 companies + employees; **current company & employee**; company-linked records & restricted access; "Platform roles shall not automatically grant unrestricted access" analog; no DB-per-company)
- `https://docs.tryton.org/8.2/modules-account/index.html`, `…/modules-account-invoice`, `…/modules-account-payment`, `…/modules-account-statement`, `…/modules-account-stock`, `…/modules-analytic`
- `https://docs.tryton.org/8.2/modules-attendance/index.html`, `…/modules-timesheet`, `…/modules-company`
- `https://docs.tryton.org/8.2/modules-stock/index.html`, `…/modules-sale`, `…/modules-purchase`, `…/modules-production`, `…/modules-project`
- `https://docs.tryton.org/8.2/modules-currency/index.html`, `…/modules-country`, `…/modules-party`, `…/modules-product`
- `https://docs.tryton.org/8.2/modules-user-role/index.html`, `…/modules-res`, `…/modules-ir`, `…/authentication.html`, `…/modules-authentication-saml`, `…/modules-authentication-sms`, `…/modules-ldap-authentication`
- `https://docs.tryton.org/8.2/client-desktop/index.html`, `…/client-library` (**proteus**), `…/client-rest` (**tryton-naiad** REST client), `…/backend-gis`, `…/modules-gis`
- `https://code.tryton.org/` (official source repository index) — **see §11 limitation: bot-protection blocked automated retrieval in this pass**; official per-module source is referenced by docs as `https://code.tryton.org/tryton/-/blob/branch/8.2/modules/<module>/…` and repository `https://code.tryton.org/tryton`.

---

## 1. Current and LTS Tryton versions, release lifecycle and support policy

**[Verified]** From `https://www.tryton.org/download`:

- Tryton is **100% open source**, released **by series** (same major + minor version numbers) **every 6 months**.
- Support: series supported **1 year**; **new major versions get Long Term Support of 5 years** ("…except for new major which has long term support of 5 years").
- **Current version** and **Long term support** builds are published (server, desktop client, web client `tryton-sao`, `proteus` console client, `tryton-naiad` REST client); **Docker** image updated weekly; **pip** packages on PyPI (`trytond`, `tryton`, `trytond_<module>`); **signed** source archives (`signify`, per-series keys); OS distributions (third-party volunteers; may lag).
- Relevant version in this research: **Tryton 8.2** (docs `…/8.2/`; source branch `8.2`). **[Verified]** `https://docs.tryton.org/8.2/server/releases.html` latest **8.2.4 (2026-11-26)**; series list includes **8.0.0 (2026-04-20)**, 7.8, 7.6, 7.4, 7.2, 7.0, 6.x, … back to 1.0.0.
- **Current = 8.2; LTS major = 8.0** (8.0.0 2026-04-20, LTS 5 years per policy). **[Inferred]** The project must choose **exact supported Tryton/Python/PostgreSQL versions after compatibility research** (already required by SRS SC-005 / OQ-007; not decided here). **8.0.0 release notes: support Python 3.14; remove Python 3.9** (on 8.0); **8.2 current**. **[Unverified]** exact end-of-support dates per series are not published in the inspected pages; only the policy (1 year / 5 years LTS) is.
- **Database access restricted to same series** ("Limit access to database from the same series", 7.6) — **[Inferred]** upgrade DB and server together; do not run mixed series against one DB. **[Unverified]** no explicit minimum PostgreSQL version stated in inspected official pages; PostgreSQL is the required DB; **Psycopg 3** (8.0); testing also supports SQLite per release notes, **but project standard is PostgreSQL** (ADR-002/SC-003) and SQLite is not a production tenant DB here.
- **Phase-1 implication (no change made):** SRS SC-001 Tryton; SC-003 PostgreSQL; **SC-005 versions pending**; **SC-015/ADR-003 application server NOT finalized**; **ADR-003 remains Proposed**; this research does not select shared/dedicated/hybrid or LTS-vs-current.

**Unresolved:** exact supported Tryton/Python/PostgreSQL versions for Erasyntech (OQ-007); exact EOL dates; whether to standardize on **8.0 LTS** vs **8.2 current**; exact PostgreSQL version/PostGIS requirements; production packaging (Docker vs pip vs WSL2-dev) — **not decided here**; **ADR-003 not decided**.

---

## 2. Three-tier architecture; server/client/database responsibilities

**[Verified]** `https://www.tryton.org/download`: *"Tryton has a **Three-tier architecture**… an **application server** which connects to a **PostgreSQL** database, a **web or desktop client** for the presentation and a set of **server modules** for the **business logic**."*

### Tier responsibilities

**Presentation tier (client)** **[Verified]**
- **Desktop Client** (`tryton`, cross-platform; connect to multiple servers; LTS builds) and **web client** (`tryton-sao`; SAO routes; `trytond` can serve web; "add routes for sao custom in base router" 8.2; "support mounting application under a prefix" 8.0; CORS; basic-auth for user application 8.0). Separate **user applications** (e.g., Timesheet) **[Verified]**. **Console client `proteus`** (scripting; also used for tests/migration scripts) **[Verified]**. **REST client `tryton-naiad`** **[Verified]**.
- Client is presentation only; **server-side authorization is enforced regardless of client** (see §7; `_check_access`; access rights; record rules; "Changing a client-provided tenant identifier cannot bypass server-side tenant authorization" analog; **NFR-001/FR-021/RP-013**). Removing inaccessible relation/field entries from views is a UX convenience, **not** security.

**Application/business-logic tier (`trytond` server)** **[Verified]**
- Single Python app server; **models** (`Model`/`ModelSQL`/`ModelView`/`ModelStorage`…), **modules**, **wizards**, **reports**, **actions**, **views**, **RPC** (`<db>/rpc/`, JSON-RPC/XML-RPC; REST 8.0), **scheduler `ir.cron`**, **transactional task queue + `trytond-worker`**, **triggers**, **bus/notifications**, **translation**, **access rights**, **sequences**, **report conversion**, **URL routing**, **user applications**. **Two-phase commit** support (4.0); **transactional queue**; server `trytond` + `trytond-worker` + `trytond-cron`(scheduler within server)/`trytond-admin` (setup/upgrade/`trytond-console`). 
- Server ships only **`ir`** + **`res`** builtin modules; everything else is an activatable module **[Verified]**.
- **ADR-003 relevance (no decision):** Tryton's three-tier split does **not** itself answer Erasyntech's *application server topology* (shared vs dedicated vs hybrid **[ADR-003 Proposed]**) nor *database topology*. **[Inferred]** Tryton supports running the app server separately from DB and supports multiple databases; it does **not** impose shared/dedicated/hybrid app deployment. **ADR-003 must remain Proposed; not decided here.**

**Data tier (PostgreSQL)** **[Verified]**
- **PostgreSQL** is the required RDBMS; Tryton **generates table definitions** from models; **controlled schema migration**; per-database configuration; **database-per-tenant is a Tryton capability at the operational level** (separate PostgreSQL databases, each a Tryton instance; `common.db.*`, `trytond-admin` per DB, hostname/db listing; `<db>/rpc/`) **but Tryton has NO built-in cross-database tenant router / central control DB / automatic provisioning** (see §6, §10). 
- SQL types mapping per `backend_types.html` (BOOL/INT/NUMERIC/VARCHAR/TEXT/TIMESTAMP/DATE/TIME/INTERVAL/BLOB/JSON; **`decimal.Decimal`**; **UTC datetimes without tz**). **Credentials** in server config, never client-exposed (**NFR-003/SC-010/DR-013**). **Least-privilege DB accounts** (ADR-002). 

**[Inferred]** Erasyntech's required **Central SaaS Control Database + per-customer Tenant Database** (ADR-002/SC-007/SC-008; FR-002/FR-011/DR-001…DR-013) is a **composition**: run one Tryton database **per customer** for business data, plus a **separate central control DB** managed by **custom platform code** (Tryton itself doesn't provide it). 

**Unresolved:** exact Tryton process topology (`trytond`, `trytond-worker`, `trytond-cron`, `trytond-admin`, DB count/connection pooling, WSGI mounting) pending **ADR-003** & capacity research (OQ-008/OQ-009/OQ-012/OQ-024); **no claim of shared/dedicated/hybrid**.

---

## 3. Core framework capabilities

**[Verified]** (`trytond` 8.2; `server/topics/*`, `server/ref/*`, release notes)

**Model layer**
- **Models** = Python classes subclassing `Model`; `ModelSQL` (table-backed), `ModelView`, `ModelStorage`, `ModelSingleton`, `ModelSQL`-on-`table_query` (read-only by default 7.0; materialized 7.8), **Pool** + **`PoolMeta`**, **`register()`**/**`register_mixin()`**, `__name__`, `__string__`, `__slots__`, `__access__`, `ModelAccessProxy` (8.2), **active-record** API (`create/read/write/delete/copy/search/search_read/search_count/estimated_count`, `save`, `BrowseList`, `Model.__name__s__`), `ModelStorage` **`bulk_create/bulk_delete/bulk_save/bulk_func`** (8.2), **`on_write/on_delete/on_modification/check_modification/preprocess_values/compute fields`**, **`notify_user`**, **`ResourceAccessMixin`** (`last_user/last_modification`, `create_uid/create_date/write_uid/write_date`, `timestamp` 8.0), **`UnionMixin`/`MatchMixin`/`SequenceOrdered`/`TreeMixin`/`Dict`/`MultiValueMixin`**, **history** (`restore_history`, history revisions, `ModelSQL` historization), **sequences** (`ir.sequence`, `sequence_nextval`, substitutions, fiscal-year sequences in accounting), **ModelView.parse_view**, **`view_attributes`**, **`on_change`/`on_change_with`/`fields.depends`**, **default values**, **PYSON**-driven `states`/`domain`/`readonly`, **`model fields` & `ir.model`/`ir.model.field`**, translatable fields, **`Decimal`** monetary, **UTC `datetime`**, **full-text search** (`FullText`, `unaccent`, `similarity`), `Many2One/One2Many/Many2Many/One2One/Reference`, **`Function`/`Compute`** fields (SQL expression; no-getter SQL 8.0), **`Dict`**, **`MultiSelection`**, **`Binary`/`Filestore`**, **`Json`**.
- **Domains** + **domain inversion** + `child_of/parent_of`, `where`, `EXISTS`, `EXCLUDE`, `sql_constraints`, **`_sql_constraints`**, **`ModelSQL` indexes** (declarative, partial, GIN/`btree_gin`, concurrent, `EXCLUDE`), DB-level **`UNIQUE`/`FOREIGN KEY`/`CHECK`** via table handler; **`noupdate` XML**, **`ir.model.data` XML IDs**, **`import_data`/`export_data`**, **CSV**, **`format_*`/`Lang`** number/date/currency/timezone formatting, **timezone** handling (`ir.calendar`, `timezone.SERVER`, per-lang), **`Decimal` precision `TRYTOND_DECIMAL_PREC`**.
- **PYSON** expression language (server-evaluated; safe; no `safe_eval`; used in views, domains, triggers, defaults, states; `PYSON.If/Eval/...`; plural translations; **restricted Genshi** for reports 8.2).

**View layer** **[Verified]**
- **Views** defined in XML; types incl. **tree/list, form, board, calendar, graph, …**; **`ir.ui.view`**; **nested & applied view inheritance**; **XPath extension** (`<data><xpath expr=… position=before|after|replace|inside|replace_attributes/></data>`; `inherit`; conditional `domain`; "apply view inheritance to all matching elements"; `test_include_dirs`; `parse_view`; `view_attributes`; `view_get`; `fields_get`; readonly/creatable/deletable; `editable` tree; etc.). **Customer-specific custom fields/views** are feasible via modules; **no built-in low-code tenant UI builder in core** **[Unverified/N/A]**.

**Actions & wizards** **[Verified]**
- **Actions** (`ir.action`, window actions, keyword, groups; `ActionKeyword`; `ModelStorage` keyword; etc.); **Wizards** (`Wizard`, `StateView`, `StateTransition`, `StateReport`, `StateAction`, model-less wizards restricted to administrators 8.2; wizard session bound to creating user 8.2; readonly wizard; `check read access of wizard records`; `wizard session`; groups/write checks).

**Reports** **[Verified]**
- **Report** definitions; **`ir.action.report`**; **Genshi/relatorio** templates; **ODT/HTML/…** output; **report conversion** (`report convert` command; `weasyprint`; `soffice`; `report convert` escaping/timeout/retry; `MJML→HTML` 8.0; plain/TXT; protocol restrictions `http(s)` for weasyprint 8.2); **translation** + plural; `notify`, `get_email`; **`REST`/naiad `client.report`**; **`__access__`/read checks on report records**; **`noupdate`**. *(Exact official output-format list beyond what's quoted: [Unverified]; do not assume.)*

**Extensibility / module system** **[Verified]** — see §5.

**Notifications, messaging, automation** **[Verified]**
- **`ir.message`**, **notes**, **attachments**, **chat** (7.6), **bus** (`Notification`, `Notify`, channels; `bus.send`; subscriptions; cache-channel sync; `notification-email`; **`notify_user`**; user **notifications** with read state 8.0/7.8; **`notification email`**; inbound email `modules-inbound-email`; `modules-notification-email`; `document-incoming`).
- **Scheduled Actions `ir.cron`**; **transactional Task Queue `ir.queue` + `trytond-worker`**; **Triggers `ir.trigger`**; (queue **no access-right check at execution** — **[Inferred]** callers must pre-authorize; relevant to security). 
- **`ir.trigger`** events incl. on-time condition change; PYSON condition; **trigger run in queue** (releases).

**Translation / localization** **[Verified]**
- `ir.translation`; PO; **translatable fields**; per-field language; **plural**; derivative/exceptional-parent languages; language management `ir.lang`; `set_lang`; `msg_gettext/msg_ngettext`; translated `Selection`; `modules-country` (ISO 3166); **`company` language/timezone**; **`currency`** (`modules-currency`); `modules-customs`, `modules-incoterm`, `modules-country`. **Not** a complete regional-tax/compliance pack per country **[N/A/Unverified]** (see §4.8, §10).

**Other core** **[Verified]** XML data + RNG schema; `ir.*` registry; **caching**; **distributed cache channels**; **two-phase commit**; **`trytond-admin`/`trytond-console`**; **`trytond-worker`**; `trytond.proteus`; `proteus`; **GIS** backend (`trytond_gis`); **`ModelSQL` materialization**; **FullText**; **`res`/`ir`**; **filestore**; **`ir.model.button` rules**; **`__setup__`/`__post_setup__`**; **`Pool` routers** (8.2); **`register_authentication_service`**; **custom `trytond` backends**; **`hatch-tryton`** module build; **`cookiecutter`** module template (referenced). 

**Phase-1 implication (no change):** strong match to FR (modular, RBAC, workflows, reporting, notifications, audit, localization, integration hooks); **multi-tenant SaaS control, subscription/entitlements, tenant provisioning, cross-tenant isolation, industry packages, customer customization governance = custom/third-party**, not core. 

**Unresolved:** exact field-type list per module; official output formats per report; whether low-code tenant customization is intended **[not in core]**; capacity/performance (OQ-022/023/024; NFR-011..020). 

---

## 4. Official modules relevant to requested areas

> Official module names; **[Verified]** pages fetched this pass unless marked otherwise. **Tryton 8.2.** Official full module inventory lives in the **source repo `code.tryton.org/tryton` (modules/…)** and PyPI `trytond_*`; the docs landing page lists a curated Operational/Referential/Administration subset; **a complete exhaustive list was not retrievable here** (`code.tryton.org` bot-protection, no `/8.2/modules` index page) — **do not invent modules; confirm exact availability/name per module in official source before relying on it.** Several `*` entries below are **named in official release notes/docs but their individual page wasn't fetched → [Unverified-name]**. 

### 4.1 Accounting and finance
**[Verified]**
- `account` — **Financial Accounting**: **basic double-entry accounting**; **chart of accounts** templates incl. **basic universal CoA (IFRS/GAAP ref)**; balance sheet; income statement; fiscal year; periods; journals; journal entries; **reconciliation**; write-off; **aged balances**; **general ledger**; **account party**; **deferrals**; **tax** (tax line/group/rule/code; **tax rule**); **account move template**; period close; fiscal-year close; opening balance. `https://docs.tryton.org/8.2/modules-account/`
- `account_invoice` — **customer & supplier invoices**; **payment terms**; **payment status**; **invoice sequences per fiscal year**; cancellation; **credit notes**; correction; `account_invoice_stock`, `account_invoice_line_standalone`*… `https://docs.tryton.org/8.2/modules-account-invoice/`
- `account_payment` — **receivable/payable payments**; **payment journal/group**; order to pay/receive; electronic/bank-order/check; **payment clearing** (`account_payment_clearing`); `account_payment_sepa`*, `account_payment_sepa_cfonb`*; **payment status validated before subscription-record updates** analog **[not Tryton subscription; project requirement AC-047]**. `https://docs.tryton.org/8.2/modules-account-payment/`
- `account_statement` — **book bank statements / cash daybooks**; line groups; journal; **CSV import**; reconciliation support. `https://docs.tryton.org/8.2/modules-account-statement/`
- `account_stock`*, `account_product`*, `account_stock_anglo_saxon`*, `account_stock_continental`*, `account_stock_landed_cost`*, `account_stock_lot`* — stock↔accounting integration / valuation **[Unverified-name; official `account`+`stock` integration modules; confirm in source]**.
- `account_tax_rule_country`*, `account_tax_non_deductible`*, `account_tax_cash`*, `account_es`*, `account_de_*`*, `account_fr`*, … — **tax rules / country-specific tax & compliance packs** **[Unverified-name; many jurisdiction packs are separate official or third-party modules; NOT verified; project must not assume any Bangladesh/other tax pack — see OQ-019/SC-034/SC-035/SC-036]**.
- `analytic` / `analytic_account`*, `analytic_invoice`*, `analytic_purchase`*, `analytic_sale`*, `analytic_stock`*, `analytic_budget`* — **Analytic Accounting** ("analyze your accounts") **[`analytic` page referenced; submodules Unverified-name]**. `https://docs.tryton.org/8.2/analytic.html#index-analytic-accounting`
- `account_dunning`*, `account_dunning_email`*, `account_dunning_letter`*, `account_budget`*, `account_credit_limit`*, `account_invoice_defer`* — **dunning / budget / credit-limit** **[Unverified-name]**.
- `bank` — **Banking**: banks & accounts **[Verified via docs index]**. `https://docs.tryton.org/8.2/modules-bank/`
- `company` + `currency` + `account` provide **base currency per company**, **multi-currency**, exchange rates; see §4.8.
**Project relevance:** FR-041, FR-077–FR-081, DR-041/DR-062, AC-018/038/048–051, NFR-037/039, SC-034–036, GAP-004 (Partially Resolved; accounting research remains — no exchange-rate/rounding/tax policy invented).
**[Inferred]** Tryton `account*` covers **core double-entry**, but **jurisdiction-specific tax/legal compliance, e-invoicing per country, Bangladesh-specific requirements, payroll** are **not** guaranteed by core; need separate official/third-party modules or **custom** work + **legal validation** (SC-034/035/037; OQ-019/021; **not done here**).

### 4.2 HR and attendance
**[Verified]**
- `company` — **Company Module**: `company.company`, **`company.employee`** (employee party employed by a company; **supervisor** structure; users linked to employees; current company+employee). `https://docs.tryton.org/8.2/modules-company/design.html`
- `attendance` — **Attendance**: track **arrive/leave**; **Attendance**, **Attendance Period**, **Attendance Sheet**. `https://docs.tryton.org/8.2/modules-attendance/`
- `timesheet` — **Timesheet**: track time on tasks; **Timesheet Work**; **Timesheet Line**; **Timesheet User Application**. `https://docs.tryton.org/8.2/modules-timesheet/`
- `resource` — **Resource**: manage resources (used by timesheet/project) **[docs index Administration]**. `https://docs.tryton.org/8.2/server/modules/res/` (+ `modules-resource`)
**[Unverified/N/A]** **No official core payroll/HR-suite module verified** (employee contracts, payroll run, salary, leave management, recruitment, performance, benefits). **[Inferred]** HR beyond employee records + attendance + timesheet = **custom or third-party**; project HR scope must not assume Tryton payroll. 
**Project relevance:** FR-042, AC-039; **not** claiming HR completeness.

### 4.3 Inventory and warehouse
**[Verified]**
- `stock` — **Stock**: **locations**, **moves**, **shipments** (in/out/internal), **assign**, stock levels, **inventory/correction**, **stock periods**, **cost price**, **valuation**, delivered to/from customers/suppliers, internal moves; **Location Lead Time**; inventory reporting (`Inventory`, `Inventory Moves`, `Inventory Daily`, `Inventory Turnover`, `Product Quantities by Warehouse`, `Product Quantities by Warehouse Move`, `Cost Price Revision`); `stock` API `stock quantities`. `https://docs.tryton.org/8.2/modules-stock/`
- `stock_*` (names referenced; **[Unverified-name]**): `stock_lot`, `stock_lot_sled`, `stock_split`, `stock_quantity_issue`, `stock_shipment_measurements`, `stock_package`, `stock_package_shipping`, `stock_picking`, `stock_forecast`, `stock_supply`, `stock_supply_day`, `stock_supply_forecast`, `stock_supply_production`, `stock_location_move`, `stock_location_sequence`, `stock_inventory_location`, `stock_assign_manual`, `stock_secondary_unit`, `stock_product_location`, `stock_average_cost`, `stock_account`, `stock_shipment_cost`, `stock_shipment_cost_weight`, `stock_consignment`, `stock_shipping_point`, `stock_ethanol`, `stock_family`, `stock_four_wheeler`, … (official `stock*` family; **confirm individual modules in source**).
- `product` — **Product** (+ `product_attribute`, `product_classification`, `product_image`, `product_kit`, `product_measurements`, `product_price_list`, `product_price_list_dates`, `product_price_list_parent`, `product_cost_fifo`, `product_cost_history`, `product_cost_warehouse`, `product_code`, `product_image_attribute`, `product_supplier`, `product_manual`, `product_tree`, `product_internal`, `product_customer`, …) **[`product` Verified; `product_*` Unverified-name]**. `https://docs.tryton.org/8.2/modules-product/`
**Project relevance:** FR-043, AC-040, DR-010/DR-043; **warehouse detail (lots/packages/kits/forecasts/supply) = additional official modules or custom; not assumed.**

### 4.4 Sales and CRM
**[Verified]**
- `sale` — **Sale**: sale order lifecycle **draft→done**; quotation; shipping; **invoicing**; shipment & invoice exception handling; cancellation; **returns**; sales data/reporting; `sale_reporting`. `https://docs.tryton.org/8.2/modules-sale/`
- `sale_*` (names referenced; **[Unverified-name]**): `sale_credit_limit`, `sale_discount`, `sale_extra`, `sale_gift_card`, `sale_history`, `sale_invoice_grouping`, `sale_opportunity`, `sale_payment`, `sale_point`, `sale_price_list`, `sale_product_customer`, `sale_product_quantity`, `sale_promotion`, `sale_promotion_coupon`, `sale_quotation`, `sale_rental`, `sale_secondary_unit`, `sale_shipment_cost`, `sale_shipment_grouping`, `sale_smtp`, `sale_stock`, `sale_stock_quantity`, `sale_subscription`, `sale_supply`, `sale_supply_drop_shipment`, …
- `sale_point` — **Sale Point / POS** **[docs index Operational]**. `https://docs.tryton.org/8.2/sale_point.html`
- `sale_subscription` — **recurring sale subscriptions** **[docs index Operational]** — **NOT** SaaS billing/subscription entitlements. `https://docs.tryton.org/8.2/sale_subscription.html`
- `sale_opportunity`* / `marketing`* / `marketing_automation`* — **CRM-ish opportunity / marketing** **[Unverified-name; `marketing` Verified via docs index "Communicates with your customers"; no standalone `crm` verified]**. `https://docs.tryton.org/8.2/marketing.html`
- `commission` — **Commission** (sales agents) **[docs index]**. `https://docs.tryton.org/8.2/commission.html`
- `party` — **Party** (customers/suppliers/employees/contacts/addresses/identifiers/VAT) **[Verified via `company` + docs index]**. `https://docs.tryton.org/8.2/modules-party/`
- `account` + `sale` + `account_invoice` provide **customer invoicing**; CRM pipeline not a verified core CRM suite. 
**[Inferred]** Project **FR-044 sales + customer management** maps to `sale`+`party`(+`sale_*`); **no standalone CRM verified**; deeper CRM = third-party/custom. **`sale_subscription` ≠ SaaS subscription billing; no entitlement enforcement.** **Project relevance:** FR-044, AC-041; FR-039/FR-036–040 **subscription** requirements are **project-level, not Tryton core**.

### 4.5 Purchasing
**[Verified]**
- `purchase` — **Purchase**: purchase order **draft→done**; supplier shipments; **supplier invoice** auto-create; shipment/invoice exception handling; cancellation; **returns**; **product supplier** (bulk price); purchase reporting. `https://docs.tryton.org/8.2/modules-purchase/`
- `purchase_*` (names referenced; **[Unverified-name]**): `purchase_amendment`, `purchase_blanket_agreement`, `purchase_history`, `purchase_invoice_line_standalone`, `purchase_price_list`, `purchase_request`, `purchase_request_quotation`, `purchase_requisition`, `purchase_secondary_unit`, `purchase_shipment_cost`, `purchase_stock`, `purchase_stock_quantity`, `purchase_supply`, `purchase_supply_drop_shipment`, …
**Project relevance:** FR-045, AC-042; purchasing depth = additional modules/custom; **not assumed.**

### 4.6 Production / manufacturing
**[Verified]**
- `production` — **Production**: fundamental manufacturing; **Bill of Material (BOM)**; **production orders**; **assigning productions**; inputs/outputs; locations. `https://docs.tryton.org/8.2/modules-production/`
- `production_*` (names referenced; **[Unverified-name]**): `production_routing`, `production_work`, `production_work_timesheet`, `production_quality`, `production_outsourcing`, `production_ethanol`, … **[Inferred]** advanced routing/work-center/capacity/shop-floor/quality/outsourcing = additional official/third-party or custom; **not assumed**.
**Project relevance:** manufacturing industry module (project FR-049/050/051; industry-specific, OQ-001; **not assumed for all industries**; **no industry research done here**).

### 4.7 Projects and timesheets
**[Verified]**
- `project` — **Project**: basic projects; **setting up projects & tasks**; **Work Effort**; **Work Status**; **project profitability**; `resource`. `https://docs.tryton.org/8.2/modules-project/`
- `project_*` (names referenced; **[Unverified-name]**): `project_invoice`, `project_plan`, `project_revenue`, `project_timesheet`, `project_task`, `project_work`, … **[Inferred]** project billing/planning/revenue/task workflow = additional/custom.
- `timesheet` — see §4.2; **`timesheet_work`, `timesheet_line`, timesheet user application**; **`project_timesheet`***; **`web`-based "Chronos" add-on** (optional browser timesheet; `tryton.org/download#chronos`; not a core requirement). 
- `resource` — manage resources. 
**Project relevance:** projects/timesheets not in Phase-1 core-mandatory list; industry/optional.

### 4.8 Currency and localization
**[Verified]**
- `currency` — **Currency**: define currencies; **exchange rates**; **scheduled rate updates**; **load/update**; `rate_decimal`; **Monetary field**; `trytond` `Decimal`; **currency conversion**. `https://docs.tryton.org/8.2/modules-currency/`
- `company` — **per-company** context; current company; **base currency** lives on company/accounting config; **[Inferred base currency per company; exact accounting-currency rules in `account`; not asserting rounding policy]**.
- `country` — **ISO 3166 countries/subdivisions**. `https://docs.tryton.org/8.2/modules-country/`
- `language`/`ir.lang`, `translation`, per-field translation, **`modules-country`**, `modules-customs`, `modules-incoterm`, `account_tax_rule_country`*; **timezone** handling; `ir.calendar`. **No `modules-currency` exchange-rate *policy*; no rounding rule; no accounting treatment invented.** 
- `modules-*` country/tax packs (`account_es`, `account_de_*`, `account_fr`, `account_be`, `account_it`, …) **[Unverified-name; some removed in 8.0 migration e.g. `account_es_sii`, `account_de_skr03`, `account_es`]; NOT verified; **no Bangladesh pack verified**; project SC-034/035/036/037; OQ-018/019/020/021; **GAP-004 remains Partially Resolved; no exchange-rate/rounding/accounting policy invented.**
**Project relevance:** FR-077–FR-081, FR-069–FR-071, FR-010/015, NFR-036–040, DR-040–DR-042/DR-062, AC-031/052–055, **BR-010/BR-011/BR-015**, SC-035 (Bangladesh eval), SC-036; **multi-currency + multi-language + regional localization need validation; no regional tax hardcoding (AGENTS §7).**

### 4.9 User roles and access control
**[Verified]**
- `res` — **users & groups**; **administrator flag** (8.2 replaces admin group); `res.user`; `res.group`; **group inheritance (`parent`)**; sessions; `res.user.application`; `trytond-admin` manage users; `reset_password`. `https://docs.tryton.org/8.2/server/modules/res/`
- `user_role` — **User Role**: assign **roles** (a Role = set of groups) to users; **role overrides existing groups**; **time-bounded roles**; alternative to direct groups. `https://docs.tryton.org/8.2/modules-user-role/`
- `authentication` — **extends authentication mechanism**; combining methods; `register_authentication_service`. `https://docs.tryton.org/8.2/authentication.html`
- `authentication_saml` — **SAML**; `authentication_sms` — **SMS**; `ldap_authentication` — **LDAP**; basic auth for user application (8.0); session `common.db.login/logout`. `https://docs.tryton.org/8.2/modules-authentication-saml/`, `…/modules-authentication-sms`, `…/modules-ldap-authentication`
- `ir` access-rights records (see §7): `ir.model.access`, `ir.model.field.access`, `ir.action` groups, `ir.model.button`(+rules), `ir.rule.group`, `ir.rule`, **`__access__`**; `company` user/company/employee; `ir.user` preferences.
**[N/A/inferred]** Tryton has **no built-in multi-tenant "tenant" concept** separate from company/database; **cross-tenant isolation & tenant-scoped roles are not core** (see §6, §7, §10). **No SCIM/SSO-as-a-service in verified core; SAML/LDAP/SMS extensions exist.** 
**Project relevance:** FR-016–025, RP-001–RP-030, NFR-001/009, DR-044–DR-049, AC-011–015/028, SC-017/019/021/022, **GAP-003 (workflow perms; Partially Resolved→Resolved w/ AC-056–060; permissions RP-019/020; separation RP-021)**; **project RBAC across tenants = custom on top.**

---

## 5. Module dependency and extension architecture

**[Verified]** `…/server/topics/modules/index.html`; releases; `modules-company`; view extension; `PoolMeta`:

- **Modules** = directory in `trytond/modules` (or installed `trytond_<name>`); **must be a Python package `__init__.py`** + **`tryton.cfg`** `[tryton]`; **`version`** (X.Y.* must match server major.minor; module versioning independent); **`depends`** (one-per-line required modules); **`extras_depend`** (optional deps); **`include_dirs`** (+`test_include_dirs`); **`xml`** ordered; **`[register]`/`[register <module>]`** (`model`/`wizard`/`report`); **`[register_mixin]`**; **Python files define models; XML data files**; **RELAX NG** schema (`tryton.rng`/`.rnc`); **`noupdate`**, **`depends` XML attr**, **`search`**, **`ref`**, `eval`, `path`, `grouped`, `language`, `noupdate`, `menuitem`, `groups`.
- **Server ships only `ir`,`res`.** All ERP capability = **activatable modules**. **Dependency resolution/activation**; `trytond-admin --activate-dependencies`; `activate_modules`; **upgrade** modules; `ir.module`; `ir.model.data`. **"If you skip a series, all actions between must be performed"; cannot skip >2 series ending `.0`; manual before/after migration steps.** 
- **Extension mechanisms (official, no fork required):**
  1. **`PoolMeta`** to **extend/override any model** (add fields, `__setup__`, `__post_setup__`, methods, `register_mixin`; `__access__`); 
  2. **field & view XPath inheritance** (`ir.ui.view.inherit`, conditional `domain`, `replace_attributes`, nested, `test_include_dirs`); 
  3. **mixins**; 
  4. **action/keyword & group** extension; 
  5. **cron/queue registration** (`extend ir.cron selection`; `__queue__`); 
  6. **trigger registration** (`ir.trigger` + PYSON); 
  7. **RPC decorator**, **URL routing**, **`register_authentication_service`**, **user application**; 
  8. **custom reports/translations**; 
  9. **`Pool` router** (8.2); **`trytond.tests` entry point** for test extension; **custom DB backend** (apply mixin via config). 
  These are **framework extension points**, consistent with **FR-053–FR-057**, **SC-014**, **BR-012**, **GAP-005**, ADR-001, **BRule-007**. **[Inferred]** customization must be via modules, not editing core; project **customer-specific customization governance + security + stability isolation = custom policy** (not Tryton-enforced across tenants); **FR-056/FR-057** still need project enforcement.
- **Limitations:** dependencies must be declared; version match server series; **extending can break on upgrade**; no automatic semantic compatibility guarantee; **no sandboxing of custom modules** (modules run in-process with full server privileges) **[Inferred from official model; not a quoted security guarantee]** → **customer customizations must not compromise platform stability/isolation (BRule-007/FR-056/SC-033/034; not provided by Tryton automatically).** **Queue tasks bypass access checks** (§3) **[Verified warning]**. **`noupdate`** interactions; `__access__` scope. **ADR-001 hybrid onboarding & industry packages = project layer on top.**

**Unresolved:** exact upgrade testing strategy; per-customer customization model; sandboxing; dependency pinning for a SaaS multi-tenant product. 

---

## 6. Multi-company functionality and its limitations

**[Verified]** `https://docs.tryton.org/8.2/modules-company/design.html` (+ `modules-company` usage):

- `company.company` = a **Party** representing organization; users are members of **one or more** companies; user **chooses current company and employee**; choice **affects data access**; models **link records to a company** and **restrict access based on user's setup**. `company.employee` under one of the user's companies; supervisor structure. **Company-specific configuration.** Users can view **list of employees for all companies** for which they have rights. 
- **Company ≠ tenant.** **Multiple companies share ONE Tryton database.** Access control filters by user's companies; it does **NOT** create **database-level isolation**, **separate schemas**, **separate connections**, **separate backups**, **separate lifecycles**, or **separate tenant contexts**. **Records may still coexist in the same DB; isolation relies on server-side record rules/application correctness, not physical DB separation.** 

> **Explicit non-claim:** **Multi-company functionality in Tryton does NOT equal database-per-customer isolation.** (Required by task.) ADR-002 requires a **separate PostgreSQL database per customer** + **central control DB**; Tryton multi-company does **not** satisfy that; **cross-tenant isolation is not provided by Tryton core.**

**[Verified]** Tryton does support **multiple separate databases** (`<db>/rpc`, `common.db`, `trytond-admin` per DB, `list database`, hostname config, mounting; "Limit access to database from the same series") → database-per-customer is **operationally possible**, but **[N/A in core]** there is **no built-in tenant router/provisioning/central registry**. 

**[Inferred] project mapping:** use Tryton **multi-company** *within* a customer's own tenant database for **multi-company** requirement **DR-015/DR-016** (multiple companies/branches per tenant where permitted), **and separately** enforce **database-per-customer** (ADR-002/SC-007/SC-008) + **server-side tenant resolution** (FR-025/SC-009/RP-009–014/RP-018/NFR-002/004/008/011/012/DR-011/012/024; AC-006–010) + **central SaaS control DB** (SC-008/DR-001…/ADR-002) via **custom platform code**. **Do NOT conflate.**

**Limitations:** no automatic isolation across companies beyond record rules; **no cross-tenant guarantee**; access must be correctly assigned; current-company selection affects data shown; **no tenant-level RBAC layer in core.** 

**Unresolved:** how Erasyntech will implement tenant router + provisioning + entitlements + central control DB (custom); ADR-003; whether multi-company will be exposed per tenant. **Not decided.**

---

## 7. Security and access-control capabilities

**[Verified]** `…/server/topics/access_rights.html`; `modules-res`; `user-role`; `authentication*`; release notes 8.2.4/8.2.0/8.0/7.8/7.6/7.4/7.2/7.0/6.x; **not a complete security audit**:

**Five levels of access rights** (based on user's **group** membership; violation ⇒ error; enforced when `Transaction.context['_check_access']=True`, default `RPC.check_access`; **not** for `root`; `ModelAccessProxy` 8.2):
1. **Model** — `ir.model.access` per model+group `read/write/create/delete`; mapped to `ModelStorage` methods + `search` read; **if no record for a model, access granted to all**; inaccessible relation fields removed from views. **(Note default-open per-model! relevant to least-privilege.)** 
2. **Actions** — `ir.action.groups`; wizard also checks model read (+write if no groups). 
3. **Field** — `ir.model.field.access` per field read/write; inaccessible fields removed; **readonly** (8.2 "enforce readonly on field when checking access"; `editable` state 8.2; `active` inactive record ⇒ readonly 6.4); **forbidden fields cannot be set as preferences** (8.2.4); **access rights on selection field strings** (8.2.4); **access check on field in search order/domain & export**. 
4. **Button** — `ir.model.button` per group; else fall back to model `write`; model `read` always; readonly if no access; **Button Rule** (multi-user confirmation; reset on another button; `multiple`); **button states checked when testing access** (8.0); **wizard** session restricted to creating user; **only administrators execute wizards without models/groups** (8.2.2). 
5. **Record Rule** — `ir.rule.group` + `ir.rule` **domain**; permission type; user-group scope; **global** (always enforce) vs **default** flags; matching; **no matching rule ⇒ allowed**; **filter `search()` results**; rules re-checked after modification; `__access__`. 

**Users / groups / roles** **[Verified]**: `res.user`; `res.group`; **group inheritance**; **`administrator` flag** (8.2; `trytond-admin` manage any user 8.2; root); `user_role` roles (set of groups; override; time-bounded); **platform vs tenant separation is NOT inherent**; **principle of least privilege** documented but **model default-open** means explicit configuration needed. 

**Authentication / session** **[Verified]**: `common.db.login/logout`; **Basic**; **Session** (Base64 user:id:session); **login/logout cookie** (8.0); **`_check_access`**; **`register_authentication_service`**; **`authentication`/`authentication_saml`/`authentication_sms`/`ldap_authentication`**; combining methods; **session expiration**; **`Restrict sessions to the client's IP address`** (7.8); **clear sessions on password change**; **brute-force/LoginAttempt rate limit (429)**; **trusted device brute-force protection**; **`trytond-admin` reset admin password**; `reset_password`; `basic auth` user app. **MFA/2FA not a verified core guarantee** (SRS NFR-010/FR-019 "should"); SAML/SMS/LDAP extensions; **no built-in OIDC/SSO verified**. 

**Password security** **[Verified]**: hashed; **argon2** (6.2 default; **7.6 replace passlib→pwdlib; `pbkdf2_sha512`/`scrypt` no longer supported, enable argon2 + re-hash**); **no reading password hash / no searching on password hash / no reading reset-password / no setting forbidden fields; prevent reset-password search** (8.2.4; `Prevent read of user password hash` CVE-2016-1241 4.2); `trytond-admin` admin password; **`administrator` flag.** **No password-policy requirement verified in core; `remove entropy check`; `remove password constraint`** **[Unverified/N/A]**. 

**Data-layer security** **[Verified/inferred]**: `_check_access`; `RPC.check_access`; server-side; **no trusting client-supplied tenant** (project + Tryton context); **`__access__`**; `noupdate`; **export checks**; `ModelAccessProxy`; **DB credentials in server config, not client**; **least-privilege DB role**; **`noupdate`**; **`ir.model.data`**. **Queue tasks: no access-right verification during execution** **[Verified warning]**. **Cron `timezone.SERVER`;** scheduler methods **no parameter; class method**; **`ir.cron`**; `log`; `notify`. 

**Gaps / not claimed:** no built-in **cross-tenant** isolation; no built-in **tenant RBAC**; no verified **full audit-logging product** (security-sensitive ops recorded via `ir.message`/`notification`/project; **FR-065–068 audit requirements are project-level; not asserting Tryton provides complete audit**); no verified **encryption-at-rest** guarantee in core (**NFR-005/DR-025** project responsibility + DB); no verified **regulatory compliance** (**SC-037**); no automatic **customer customization sandboxing**; no verified **GDPR/CCPA/Bangladesh** pack. **ADR-002 tenant-DB-isolation + project controls required.** 

**Phase-1 implication (no change):** maps to FR-016–025, NFR-001/003/004/006/007/008/009/010, RP-001–RP-030, DR-012/013/024/025/026/027/028/044–049, AC-006–015/028, SC-009/010/017/018/019/020/021/022, **BR-006/BR-007**, but **tenant isolation + full audit + SaaS RBAC must be added.** **Not a security certification.**

**Unresolved:** exact production auth/SSO/MFA choice (OQ-013); secrets/DB-credential management (OQ-014; **not committing secrets**; AGENTS §4/§11; note project has no `.env` committed); session policy details; encryption at rest; audit completeness; custom module security review; **not decided.**

---

## 8. API, integration and automation capabilities

**[Verified]** `…/rpc.html`, `…/client-rest`, `…/url_routing`, `…/user_application`, `…/bus`, `…/cron`, `…/task_queue`, `…/triggers`, `modules-inbound-email`, `modules-notification-email`, `modules-document-incoming`, `modules-edocument`, `modules-incoterm`, `modules-customs`, `modules-carrier`, `modules-bank`, `modules-account-payment*`, `authentication*`, releases:

**RPC**
- **JSON-RPC 1.0** and **XML-RPC**; URL `<db>/rpc/`; **`rpc` suffix** (8.0); `common.db.login`/`common.db.logout`; **Basic** + **Session** authorization; `LoginException`; **`@RPC` decorator** (+timeout; `check_access`; `ModelAccessProxy`); **JSON-RPC/XML-RPC both**; **compressed RPC responses**; request size limit; `trytond` errors; `X-Forwarded`. **Proteus** uses this. 

**REST API** **[Verified]** (added **8.0**; `…/client-rest`; `tryton-naiad`; releases 8.0/8.2): REST endpoints; `client.store/search/action/report`; actions; reports; **API keys** (`NAIAD_KEY`); **basic auth for user application**; `rpc`/REST; **route test case**. **No exhaustive REST path list quoted here; check official `naiad` docs/`trytond` 8.2 REST for full surface; [exact REST schema Unverified].** 

**Official clients** **[Verified]**: `tryton` desktop; `tryton-sao` web; **`proteus`** scripting; **`tryton-naiad`** REST; `tryton-chronos`. 

**Integration mechanisms** **[Verified]**
- **Custom modules** + `PoolMeta`; **XML data**; **import/export CSV**; **`import_data`/`export_data`**; **`res.user.application`**; **URL routing**; **custom RPC**; **REST**; **webhooks? `[Unverified; not asserted]`**; **`notification email`**; **inbound email**; **`modules-document-incoming`**; **`modules-edocument`**; **`modules-customs`**; **`modules-carrier`**; **`modules-incoterm`**; **`modules-bank`**; **payment provider integration `account_payment*`/`account_payment_sepa*`** (verified `account_payment`; **SEPA submodules [Unverified-name]; NOT asserting specific provider; project payment provider undecided**; **not** SaaS-billing). **`modules-inbound-email`, `modules-notification-email`.** **GIS.** **`trytond` filestore.** 
- **`ir.cron` scheduled actions**; **`ir.queue` async + `trytond-worker`**; **`ir.trigger`**; **`notify`/bus**; **`ir.message`**; **two-phase commit**; **retry** behaviors in releases (DB operational retry; queue retry; `retry unfinished queued tasks` 8.2; `retry sending email`; `retry on temporary failure`; `report convert retry`; **but queue no access check**). **Payment callbacks/webhooks `[not asserted]`; project FR-072–076/FR-4.5 requirements remain.** 

**Automation** **[Verified]**: `ir.cron`; task queue; triggers; `on_change`/`compute`; `notify_user`; `ir.trigger` on-time; `sale`/`purchase`/`account_invoice` automatic related-doc creation; **`sale_subscription`** (recurring sales, not SaaS); **`account cron` rate updates (`modules-currency` scheduled rate updates)**; **notification cron**; `trytond-worker`. 

**Project relevance:** FR-018/019 (password recovery / MFA — MFA not core-verified), FR-048/062–068 notifications/audit (notifications yes; **complete audit no**), FR-072–076 integrations, FR-077–081 currency, FR-054 workflow (triggers/queue + custom; **GAP-003 workflow config = project; AC-056–060; Tryton `ir.trigger`/workflow not a complete configurable approvals product verified**), FR-011 provisioning (custom), FR-039 subscription (custom), **SC-029/030/031**, **§4.4/§4.5 external interfaces**, **ADR-001/002**. **No integration capability invented; no provider chosen; no ADR-003.**

**Unresolved:** full REST surface; webhook support; exact payment-provider adapters; SSO; queue isolation/access; rate limiting at gateway; versioning policy (SRS §4.4 requires documented API versioning — **project responsibility, not Tryton-core-verified**); **not decided.**

---

## 9. Testing, migration and upgrade capabilities

**[Verified]** `…/server/topics/testing.html`, `…/migration.html`, `…/server/releases.html`, `…/server/topics/modules`, `trytond-admin` refs, release notes:

**Testing** **[Verified]**
- **Functional tests**: Python **doctests** using **`proteus`**; scenario tests; **route test case**; XML view/SVG tests ("test all XML view and SVG icon files are used"). 
- **Unit tests**: **`trytond.tests.test_tryton.ModuleTestCase`** (`module=…`; bundled module checks; **must `del ModuleTestCase`**); **`@with_transaction()`**; `setup`/`teardown`; **`DBTestCase` public** (8.2); **extending trytond tests** via `trytond.tests` entry point `register`; `test_include_dirs`; **`python3 -m unittest`**; **discover**: `trytond.tests`, `trytond.modules`, `trytond.modules.my_module.tests`; `assert*` helpers; **`ModuleTestCase` `extras`**. 
- **Database for tests**: runs against configured backend; **`DB_NAME`** (else random); **`TRYTOND_CONFIG`**; **recreates DB**; **`DB_CACHE`** dump/restore cache; test DB templates; `test_include_dirs`; `DBTestCase`. **`test_network` skipping.** 
- **Phase-1 implication:** **NFR-028 automated tests**, **SC-004**, AGENTS §9; **not a claim tests exist for Erasyntech; no tests run here.** 

**Migration / upgrade** **[Verified]** `…/migration.html`
- Upgrading **between series**; **manual actions before AND after** (`trytond-admin`, SQL, `trytond-console`, module removal, data fixes); **if skip series, perform all intervening actions**; **cannot skip more than 2 series ending `.0`**; per-series notes (8.2/8.0/7.8/7.6/7.4/7.2/7.0/6.0); **match DB access to same series**; `trytond-admin` module update/activate; **schema migration controlled**; `ModuleTestCase`. **8.2 specifics** incl. root/admin user migration, `administrator` flag, `ir_queue` cleanup, reconciliation date; **argon2 re-hash**; **Psycopg 3**; `trytond-admin` reset-password/`validate`. 
- **Module upgrades**: `trytond-admin` update; `noupdate`; `ir.model.data`; always-sync XML (7.6); controlled; module version series match; **custom modules must be tested each upgrade** **[Inferred].** 
- **Phase-1 implication:** **SC-004**, **NFR-030/DR-037**, **DR-034–DR-038**, **AC-024/025**, ADR-002 independent tenant backup/restore, **NFR-041–046**, **project must add per-tenant migration orchestration + rollback + testing (not Tryton core).** **No migration executed here.** 

**Backup/recovery** **[Verified/inferred]**: Tryton **PostgreSQL**; ADR-002 independent per-tenant backup/restoration; NFR-041–046/DR-034–038/AC-024; **no built-in tenant backup scheduler in core verified; project responsibility.** 

**Unresolved:** exact CI test matrix; test data; per-tenant migration tooling; rollback strategy; version pinning; upgrade cadence; LTS-vs-current choice (OQ-007); **not decided.**

---

## 10. Features requiring custom development or third-party modules

Tryton 8.2 core + official `trytond_*` modules cover a lot; the following are **NOT** verified official core and must be **custom modules (`PoolMeta`, module system §5) and/or third-party modules** (and may need **legal validation**). **Distinction:** **"not in verified official set shown here" ≠ "proven absent from every official/3rd-party module"**; full enumeration blocked (§11). **No capability invented; no third-party module named as fact.**

**Likely custom / third-party for Erasyntech (mapped to Phase-1; not implemented; not researching industry here):**

1. **Multi-tenant SaaS control plane** — **Central SaaS Control Database**; **customer/tenant registry & lifecycle**; **server-side tenant resolution/routing**; **automated per-customer database provisioning**; **tenant onboarding (ADR-001 Hybrid)**; **module entitlements/subscription enforcement**; **subscription billing**; **plan upgrades/downgrades**; **usage metering**; **SaaS admin console**; **cross-tenant isolation hardening**; **tenant backup/restore orchestration**; **per-tenant migration orchestration**; **central vs tenant RBAC separation**. **[NOT Tryton core; FR-001–015/FR-036–040/DR-001–013/SC-007–012/RP-009–018/ADR-001/ADR-002; NOT satisfied by multi-company §6.]** 
2. **Subscription / billing product** — SaaS plans, entitlements, invoices-for-subscription, renewal/expiry/suspension/payment-status sync (**AC-043–047/GAP-002 Resolved but project-level; Tryton `sale_subscription`/`account_*` are not SaaS entitlement billing; no subscription state invented; exact vocab deferred OQ-002**). **[Custom/third-party.]** 
3. **Payment provider integration** — specific provider adapters, secure webhooks, idempotency, reconciliation (SRS §4.4/§4.5; FR-072–076; AC-032–035); `account_payment*` exists but **no provider chosen; no unverified webhook claim**. **[Custom/third-party; not decided.]** 
4. **Full audit trail / security event log** product semantics for **FR-065–068** + **AC-015/028** + SC-021 + DR-023 + RTM cross-cutting; Tryton has messaging/notifications + access control but **not a verified complete compliance audit product**. **[Custom.]** 
5. **Customer-specific customization platform** — tenant-safe custom fields/views/workflows/reports/extensions; **sandboxing**; isolation; permission governance; stability; versioning (**FR-053–057; BR-012; BRule-007; GAP-005; AC-036; SC-014/034; ADR-001**). Tryton provides **module extension (§5)** but **not tenant-safe customer plugin sandboxing**. **[Custom.]** 
6. **Configurable approval workflow product** — **FR-054 + GAP-003 Resolved + AC-056–AC-060 + DR-050–DR-053 + RP-019–022/RP-005**; Tryton `ir.trigger`/buttons/RP authorized approval hooks exist, but a **complete user-configurable workflow-definition/approval-routing/versioning product is not verified core**. **[Custom/third-party; GAP-003 workflow **acceptance** distinct from DR-GAP-002 workflow **data**, both Resolved but project verification pending.]** 
7. **HR & payroll suite** — beyond employee records + attendance + timesheet; **payroll, contracts, leave, recruitment, performance, benefits** (FR-042; not asserting Tryton absence in all repos; **no official payroll verified**). **[Custom/third-party.]** 
8. **Standalone CRM suite** — opportunity pipeline (`sale_opportunity`* unverified), marketing automation (`marketing*` partial), campaigns, lead scoring; `sale`+`party` cover core customer/sales; **no standalone `crm` verified**. **[Custom/third-party.]** 
9. **Manufacturing depth** — advanced routing/work-center/capacity/shop-floor/quality/outsourcing beyond `production` BOM+orders. **[Custom/third-party.]** 
10. **Industry packages & industry-specific modules** — Manufacturing/Education/Retail/NGO/Healthcare/Services/etc.; **common core + industry + customer layers** (ADR-001; **BR-002/BR-004; GAP-001 Open; industry research NOT done in this task**). **[Custom; not asserting official industry modules; OQ-001.]** 
11. **Localization & regulatory compliance per jurisdiction** — **Bangladesh-specific** + international tax/accounting/legal/privacy; **no hardcoding; no claim of compliance** (AGENTS §7; SC-034/035/036/037; **OQ-018/019/020/021; GAP-004 Partially Resolved; GAP-008 Partially Resolved; no policy invented; not researched here**). **[Custom/third-party + legal validation.]** 
12. **Multi-language / translation coverage** — Tryton has translation framework, but **translated content/translators per language** project responsibility (FR-069–071; AC-052–055; GAP-008). 
13. **Multi-currency policy** — Tryton has currency + rates + conversion + base currency, but **exchange-rate sourcing policy, rounding rules, accounting treatment, scheduled-rate sourcing, precision policy** are **not invented** (**GAP-004 Partially Resolved; FR-077–081; DR-062; AC-048–051; OQ-019; no exchange-rate/rounding policy added**). 
14. **High availability / scalability / capacity** — app-server scaling, DB HA, connection pooling, background capacity, tenant sizing (**NFR-011–020; OQ-022–024; ADR-003 not decided; not verified in Tryton core docs inspected**). **[Custom ops; not asserted.]** 
15. **Security hardening for SaaS** — encryption at rest, secrets management, OIDC/SSO choice, MFA policy, session policy, pen-testing, **cross-tenant negative tests** (AC-006–010; NFR-001..010; OQ-013/014; SC-020/022; not Tryton-core-verified). **[Custom.]** 
16. **Accessibility / UX per project standard** — accessible interaction patterns + evaluation (SRS §4.1; NFR-032–035); not researched here. **[Custom QA.]** 
17. **Graphify integration** — project KG tool; **not Tryton core; not installed; not verified; output must be reviewed; not authoritative (SC-032/033; OQ-011; AGENTS §8).** 

**[Verified]** Tryton itself is extensible precisely to add these via modules (§5); **no custom code written; nothing installed.**

---

## 11. Verified vs assumption; limitations; unresolved questions

### 11.1 Verified in this pass
- Official **three-tier** architecture; **PostgreSQL**; app server + client + modules. (`tryton.org/download`)
- **Release lifecycle:** 6-month series; 1-year support; **new-major LTS 5 years**; **current 8.2** (8.2.4); **LTS 8.0**; signed source; Docker/pip/distributions; source repo `code.tryton.org/tryton`. (`tryton.org/download`, `docs…/8.2/server/releases.html`)
- **Modules:** structure/`tryton.cfg`/`depends`/`extras_depend`/`include_dirs`/`register`/`register_mixin`/XML; **`ir`,`res` only builtin**; official module names in §4 (verified subset; `*` unverified-name). 
- **Models/fields/PYSON/domains/views/XPath/actions/wizards/reports/translation/sequences/history**; **active record**; **Pool**. 
- **Access rights 5 levels** + groups + roles + admin + `_check_access` + `__access__` + `ModelAccessProxy` + `noupdate` + argon2 + session/basic + brute-force + 8.2.4 hardening. (`…/access_rights`, `modules-res`, `user-role`, releases)
- **Multi-company** semantics + **not DB isolation**. (`modules-company`)
- **RPC JSON-RPC/XML-RPC**, session/basic, `proteus`, **REST (8.0) + `tryton-naiad`**, URL routing, user apps. 
- **Notifications/bus/email**, **`ir.cron`**, **task queue + worker** (**no access check at execution** warning), **triggers**. 
- **Testing** (`ModuleTestCase`, `with_transaction`, proteus doctests, unittest, `DB_NAME/TRYTOND_CONFIG/DB_CACHE`, `test_include_dirs`, `trytond.tests`, `DBTestCase`). 
- **Migration** per-series before/after; **cannot skip >2 `.0` series**; same-series DB; controlled module upgrade; argon2; Psycopg 3. 
- **ADR-001 Accepted**; **ADR-002 Accepted**; **ADR-003 Proposed**; Phase-1 **v0.2 Initial Draft Frozen Baseline** unchanged. 

### 11.2 Inferred (not explicit quotes; reasoning from verified material)
- DB-per-customer + central control DB achievable by composition; **multi-company ≠ tenant isolation**; **not** automatic provisioning. 
- Custom modules can implement SaaS control plane + subscription + audit + workflow + customization; **not sandboxed across tenants.** 
- Extending core upgrades risk; version pinning; testing. 
- No verified full CRM/payroll/compliance guarantee; **absence-in-this-pass ≠ absence-anywhere.**

### 11.3 Limitations discovered
- **`code.tryton.org` source index blocked** (Anubis bot protection) in this automated pass; **no exhaustive `/8.2/modules` index page**; full module list not retrieved; **official per-module source referenced but not all read.** 
- **No installed/runtime verification** (no Tryton install per restrictions; **no tests run**; **no DB**); capabilities are **documentation-level**, not behavior-verified in this environment. 
- Some module names **[Unverified-name]**; exact per-module features/output formats/version availability must be confirmed in **official `code.tryton.org/tryton` source + per-module docs** before relying. 
- **No invented capabilities; no invented subscription state; no invented tax/rounding/exchange-rate policy; no invented industry content.** 

### 11.4 Unresolved questions (require later official verification / project decision; not resolved here)
- **OQ-007** exact Tryton/Python/PostgreSQL versions; **8.0 LTS vs 8.2 current**; exact EOL dates; min PostgreSQL/PostGIS. 
- **OQ-008/OQ-009/OQ-012/OQ-024** SaaS control ↔ tenant integration; app-server/background/DB topology; **ADR-003 (Proposed; NOT decided)**; capacity/HA; connection pooling. 
- **OQ-013/OQ-014** auth/SSO/MFA; secrets/DB-credentials; session policy; encryption at rest. **(No secrets committed; no `.env`.)** 
- **OQ-019/OQ-021; SC-034/035/036/037** jurisdiction tax/accounting/legal; **Bangladesh**; **no compliance claim**; **GAP-004/GAP-008 Partially Resolved**; no policy invented. 
- **OQ-001** industry scope; **GAP-001 Open**; **no industry research done.** 
- **OQ-002** subscription plans/pricing/billing + **exact subscription-state vocabulary incl. cancellation/termination deferred**; no SaaS billing assumed. 
- **OQ-005; FR-072–076; §4.4/§4.5** which integrations essential; provider choice; REST full surface; webhooks; API versioning (project responsibility). 
- **OQ-004; FR-053–057; GAP-005; AC-036** customization boundaries/sandboxing. 
- Full official module inventory; **unverified-name** modules; per-module 8.2 availability. 
- Performance/security **not** verified at runtime; no testing executed. 

---

## 12. Phase-1 cross-reference (no changes made)

- **ADR-001 (Accepted):** Hybrid onboarding — Tryton module/industry-package layering + custom SaaS onboarding; not changed. 
- **ADR-002 (Accepted):** Database per customer + central control DB — Tryton multi-DB + custom control plane; **multi-company ≠ isolation**; not changed. 
- **ADR-003 (Proposed):** Application server architecture — **NOT decided**; Tryton three-tier ≠ project topology choice; not changed. 
- Frozen Phase-1 **v0.2 Initial Draft (Frozen Baseline)** BRD/SRS/RTM unchanged; **no requirement/mapping/gap/AC change**; **no formal approval**; `scripts/validate_requirements.py` not re-run as a gate here and **not modified**; **367 IDs / 0 / 0** baseline per `REQUIREMENTS-BASELINE-RECORD.md`. 
- **No Phase 2 development/industry research/database design; no installation; no other project files changed.**

---

## 13. Official source list (all `tryton.org` / `docs.tryton.org` / `code.tryton.org`; no third-party content relied on)

Inspected sources below. Entries ending in `*` denote **module-name patterns for [Unverified-name] modules referenced in official docs/release notes but whose individual page was not fetched** in this pass — official domain only, **not** asserted as confirmed URLs/capabilities; confirm in official source.

1. `https://www.tryton.org/download`
2. `https://docs.tryton.org/8.2/`
3. `https://docs.tryton.org/8.2/server/index.html`
4. `https://docs.tryton.org/8.2/server/topics/index.html`
5. `https://docs.tryton.org/8.2/server/topics/modules/index.html`
6. `https://docs.tryton.org/8.2/server/topics/models/index.html`
7. `https://docs.tryton.org/8.2/server/topics/access_rights.html`
8. `https://docs.tryton.org/8.2/server/topics/views/index.html`
9. `https://docs.tryton.org/8.2/server/topics/views/extension.html`
10. `https://docs.tryton.org/8.2/server/topics/actions.html`
11. `https://docs.tryton.org/8.2/server/topics/wizard.html`
12. `https://docs.tryton.org/8.2/server/topics/reports/index.html`
13. `https://docs.tryton.org/8.2/server/topics/translation.html`
14. `https://docs.tryton.org/8.2/server/topics/domain.html`
15. `https://docs.tryton.org/8.2/server/topics/pyson.html`
16. `https://docs.tryton.org/8.2/server/topics/cron.html`
17. `https://docs.tryton.org/8.2/server/topics/task_queue.html`
18. `https://docs.tryton.org/8.2/server/topics/triggers.html`
19. `https://docs.tryton.org/8.2/server/topics/rpc.html`
20. `https://docs.tryton.org/8.2/server/topics/backend_types.html`
21. `https://docs.tryton.org/8.2/server/topics/bus.html`
22. `https://docs.tryton.org/8.2/server/topics/user_application.html`
23. `https://docs.tryton.org/8.2/server/topics/user_errors_warnings.html`
24. `https://docs.tryton.org/8.2/server/topics/url_routing.html`
25. `https://docs.tryton.org/8.2/server/topics/testing.html`
26. `https://docs.tryton.org/8.2/migration.html`
27. `https://docs.tryton.org/8.2/server/releases.html`
28. `https://docs.tryton.org/8.2/modules-company/design.html` (+ `…/modules-company` usage)
29. `https://docs.tryton.org/8.2/modules-account/`, `…/modules-account-invoice`, `…/modules-account-payment`, `…/modules-account-statement`, `…/modules-account-stock`, `…/modules-analytic`, `…/modules-bank`
30. `https://docs.tryton.org/8.2/modules-attendance/`, `…/modules-timesheet`, `…/modules-company`, `…/modules-resource`, `…/server/modules/res/`
31. `https://docs.tryton.org/8.2/modules-stock/`, `…/modules-sale`, `…/modules-purchase`, `…/modules-production`, `…/modules-project`, `…/modules-product`, `…/modules-party`
32. `https://docs.tryton.org/8.2/modules-currency/`, `…/modules-country`, `…/modules-customs`, `…/modules-incoterm`, `…/modules-carrier`, `…/modules-edocument`
33. `https://docs.tryton.org/8.2/modules-user-role/`, `…/modules-ir`, `…/modules-res`, `…/authentication.html`, `…/modules-authentication-saml`, `…/modules-authentication-sms`, `…/modules-ldap-authentication`
34. `https://docs.tryton.org/8.2/client-desktop/index.html`, `…/client-library`, `…/client-rest`, `…/backend-gis`, `…/modules-gis`
35. `https://docs.tryton.org/8.2/sale_point.html`, `…/sale_subscription.html`, `…/sale_rental.html`, `…/commission.html`, `…/marketing.html`, `…/modules-inbound-email`, `…/modules-notification-email`, `…/modules-document-incoming`
36. `https://code.tryton.org/`, `https://code.tryton.org/tryton`, `https://code.tryton.org/tryton/-/blob/branch/8.2/…` (official source; **bot-protected in this pass**); `https://www.tryton.org/download#packages` (PyPI `trytond`, `tryton`, `trytond_<module>`; `tryton-sao` npm); `https://discuss.tryton.org/c/third-party-modules` (official curated **third-party** list; **not relied on as fact**).

---

## 14. Confirmation

- **Only output created:** `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`. 
- **No other files changed; no requirement docs/ADRs/AGENTS/README/Phase-1 frozen baseline modified; no archived backup modified; no installation; no application code; no Phase 2 work; no industry research; no database design; no ADR-003 decision; no formal approval; no freeze changes.** 
- Research is **official-source, version-tagged (Tryton 8.2; LTS 8.0), verified-vs-inferred, with limitations & unresolved questions; nothing invented.**
