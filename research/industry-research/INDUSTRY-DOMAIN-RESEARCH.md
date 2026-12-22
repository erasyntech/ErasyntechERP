# Erasyntech ERP — Industry-Domain Research

**Phase:** Phase 2 — Task 2.3: Industry-Specific Research
**Project:** Erasyntech ERP
**Document type:** Research only — **not** a requirements document, **not** scope approval, **not** module planning, **not** an architecture decision
**Research date:** 2026-11-30
**Researcher:** AI research pass (OpenCode agent), evidence tagged per finding

---

## 0. Scope, compliance statement, and method

### 0.1 What this document is

This document researches industry-specific requirements for the **candidate industries** already named in the frozen baseline, and records what is known, what is inferred, what is unverified, and what is proposed for later review. It answers research questions only.

### 0.2 Hard restrictions honored (from task + `AGENTS.md`)

- **Research only.** No ERP implementation, no prototype, no schema, no module design.
- **Frozen baseline untouched.** No changes to `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` (BRD v0.2), `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` (SRS v0.2), `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` (RTM v0.2), `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md`, `planning/vision/PRODUCT-VISION-AND-SCOPE.md`, `AGENTS.md`, or `README.md`. No requirement content was edited, added, re-prioritized, or re-statused.
- **No new requirements and no new IDs.** All IDs cited below (BR-, BO-, FR-, NFR-, DR-, RP-, AC-, SC-, OQ-, GAP-, DR-GAP-, AC-GAP-, BRule-, ADR-) are existing identifiers copied from the frozen documents. Nothing here is a new requirement; "Proposed" findings are research observations for later governed change control (SRS §13.4; RTM §7; SRS §11.2.4), not approved scope.
- **No industry scope approval or finalization.** The candidate industries in §1 are taken verbatim from the frozen documents; this research does **not** approve, finalize, prioritize, or sequence any industry package (BRD §13 open questions OQ-001; RTM GAP-001 remains **Open**; BRule-003; SRS FR-031). Product Owner approval remains **Pending** per `REQUIREMENTS-BASELINE-RECORD.md`.
- **No database design.** No schema, no tables, no keys, no data modeling. Data needs are expressed only as pointers to existing DR-* requirements and research notes.
- **No module planning or development.** "Common / industry-specific / customer-specific" classifications are research findings, **not** module boundaries (SRS §3.18 notes final module boundaries "will be established through detailed research"; AGENTS §5 says inspect existing Tryton functionality first; Tryton capability research in `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` was used read-only as background; nothing here asserts a Tryton module exists for an industry need).
- **No ADR-003 decision.** ADR-003 (Application Server Architecture) remains **Proposed**; nothing in this document bears on it (`decisions/architecture-decisions/ADR-003-application-server-architecture.md`; SC-015; OQ-006). Tenant model references restate already-accepted ADR-001/ADR-002 facts only.
- **No Tryton or Graphify installation; Graphify not run.** No packages installed; no network installs; `graphify-out/` untouched.
- **Six-phase roadmap unchanged.** No phase added, reordered, or re-scoped; current phase remains **Foundation and Architecture Planning** (`AGENTS.md` §13; README §9). This research supports GAP-001 and OQ-001 but does not start development.
- **No legal/compliance claims.** Nothing here asserts regulatory compliance (SC-037; BRD §12 "Verified legal compliance" out of scope; Product Vision §12 "Industry-specific legal compliance claims" out of scope; GAP-008; OQ-018–OQ-021; SC-034–SC-036). Bangladesh findings are research pointers to **official sources**, not legal advice; **legal and regulatory validation is required before implementation**, including review by qualified counsel and the issuing authority, against the current official text at the time of implementation.

### 0.3 Inputs read (all read-only)

- `AGENTS.md`
- `README.md`
- `planning/vision/PRODUCT-VISION-AND-SCOPE.md`
- `planning/requirements/REQUIREMENTS-BASELINE-RECORD.md` (frozen **Version 0.2**; ADR-001 Accepted; ADR-002 Accepted; ADR-003 Proposed; formal PO approval Pending)
- `planning/requirements/BUSINESS-REQUIREMENTS-DOCUMENT.md` (BRD v0.2 frozen)
- `planning/requirements/SOFTWARE-REQUIREMENTS-SPECIFICATION.md` (SRS v0.2 frozen)
- `planning/requirements/REQUIREMENTS-TRACEABILITY-MATRIX.md` (RTM v0.2 frozen)
- Read-only background: `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`, `research/graphify/GRAPHIFY-CAPABILITY-RESEARCH.md`, ADR-001/002/003, existing `research/` layout.

### 0.4 Evidence tiers (required distinction)

Every finding below carries one tag. Tags are applied per finding; a paragraph may contain mixed findings individually tagged.

| Tag | Meaning |
|---|---|
| **[Verified]** | Directly traceable in this pass to (a) exact text in the frozen baseline documents listed in §0.3, or (b) an **official source** (government regulator, standards body, or official standards site) **fetched successfully in this pass**, or (c) a link/name **present on a verified official page**. PDF/act contents linked by an official page are **not** deemed verified unless parsed; see §16. |
| **[Inferred]** | Reasoned from verified facts, general domain knowledge, or structure of the frozen requirements; **not** confirmed against an official source in this pass. Reasonable, but must be validated. |
| **[Unverified]** | Could not be confirmed in this pass (site blocked, no search access, no official text fetched, or only recalled from background knowledge). Not to be relied on until checked against current official sources. |
| **[Proposed]** | A research suggestion for later governed review (e.g., classification tentative, gap to research, validation step). **Not** a requirement, **not** scope, **not** an approved change, **not** a new ID. |

**Verified ≠ approved.** A verified official source confirms what a source says; it does not confirm that Erasyntech ERP will comply, that a capability exists in Tryton, or that Product Owner approval exists.

### 0.5 Source and verification policy

- Preference for **official sources**: national regulators, official acts, official standards bodies, official `.gov.bd` portals, official industry associations, official `tryton.org`/`docs.tryton.org` background already gathered, and primary standards (ISO/IFRS/IPSAS/HL7/GS1/PCI/1EdTech). **No third-party summaries are relied on.**
- Every **[Verified]** web finding in this pass cites the **official URL**. **Exact verification mechanics are recorded in §16.**
- **Web search was unavailable in this environment** (the `websearch` tool returned HTTP 402; rate-limit 429 once). Findings rest on **direct fetching of known official URLs** (`webfetch`) plus frozen-document text. Several official `.gov.bd` sites were **unreachable (transport error) or blocked (HTTP 403)** in this sandbox; those items are marked **[Unverified]** with the official name retained. See §17 (research limitations).
- **PDFs were not parsed** (fetch tool reports unsupported `application/pdf`); official act PDFs are listed by URL but their text was not read in this pass.
- Currency/prices/rates, tax percentages, SRO numbers, and current exemptions are **deliberately not restated**; they change and must be read from the current official source. Example: Bangladesh Bank showed a live FX rate on its page in this pass, but no rate is recorded here because it is time-varying.
- **No invented configuration values** (`AGENTS.md` §9).

### 0.6 Industry naming variants in the frozen documents (not a scope decision)

The same seven industries appear with slightly different labels; no change is proposed:

- **Manufacturing:** `AGENTS.md` §6 / BRD "Manufacturing"; README §5 "Manufacturing and Industrial"; Product Vision §5.2 "Manufacturing and Industrial".
- **Education:** `AGENTS.md` §6 / BRD "Education"; README §5 "Education and Training"; Product Vision "Education and Training"; Product Vision §4.3 lists schools, colleges, universities, training centers, educational service providers.
- **Retail and Trading:** identical in `AGENTS.md`, BRD, README, Product Vision.
- **NGO and Non-profit:** identical; Product Vision §4.2 adds foundations, development organizations, membership-based organizations.
- **Healthcare:** identical; Product Vision §4.4 + §5.2 say healthcare and regulated sectors **require domain-specific research before implementation**; SRS repeats nothing more; **not approved scope here**.
- **Services:** `AGENTS.md` §6 "Services"; BRD/README/Product Vision "Services and Corporate" / "Service and Corporate"; SRS §7.3 lists a **Project Manager** role but does not create a services industry package.
- **General Business:** identical.

---

## 1. Candidate industries identified from the frozen requirements

**[Verified]** The frozen documents name **seven** candidate industries and require separate research per industry; nothing else is added here:

1. **Manufacturing / Manufacturing and Industrial**
2. **Education / Education and Training** (schools, colleges, universities, training centers, educational service providers; institutions served per Product Vision §4.3 + BRD §4.3)
3. **Retail and Trading**
4. **NGO and Non-profit** (foundations, development organizations, membership organizations per Product Vision §4.2)
5. **Healthcare** (flagged in Product Vision §4.4/§5.2 as needing **domain-specific research before implementation**; not approved scope)
6. **Services and Corporate** (a.k.a. Services)
7. **General Business**

**Where this comes from [Verified]:**
- `AGENTS.md` §6 "Industry Coverage" lists exactly these seven as *Initial target industries* and warns "Do not assume all industries have identical workflows."
- `README.md` §5 "Initial Industry Coverage" lists the same seven.
- Product Vision §4 (target customers) + §5.2 (initial industry areas); §4.4 "Additional industries may be introduced after research and business validation"; §12 out-of-scope; §14 open questions (**OQ-001** in SRS §12.1: "Which industries and customer segments should be prioritized for the first release?").
- BRD §6.2 `BR-002` (support multiple industries; research targets = same seven) + `BR-004`; BRD §13 open questions (which industry first; which modules per package; target segments).
- SRS `FR-008` (customer industry selection), `FR-031` (industry packages ↔ eligible modules), `FR-049`–`FR-052` (industry-specific modules), `FR-053`–`FR-057` (customer-specific customization); SRS §3.10 note: **"Detailed industry workflows require separate research."** SRS §9.3: "Optional industry-specific features may be scheduled for later releases."
- RTM `BR-002` (Partially Mapped; industry research needed), `BR-004` (Mapped; detailed requirements/acceptance scenarios remain to be researched), **GAP-001 — Industry-specific Requirements (BR-002, BR-004): Status Open** — this document is the industry research feeding GAP-001; it does **not** close GAP-001.
- Hybrid onboarding (customer selects industry → receives appropriate ERP package; `AGENTS.md` §4; Product Vision §6; **ADR-001**; `SC-013`; `FR-008`; `FR-031`): packaging is later; **nothing here defines an industry package**.

**[Proposed]** Research order in this document follows the order in `AGENTS.md`; **no priority or sequencing decision** is made (OQ-001; BRD §13; BRD §4 objective BO-002; no product-owner approval).

**[Inferred]** Because Bangladesh is the initial business focus (Product Vision §8; BRD BO-007; `SC-035`; `SC-036`; `FR-010`/`FR-015` area; BR-015; NFR-036–NFR-040; OQ-018–OQ-021), Bangladesh applicability is called out per industry in §8 and per industry section; international considerations are in §9. No country is added as a new industry; localization is cross-cutting (BR-015; SC-034–SC-036).

---

## 2. Cross-industry common ERP findings

**[Inferred + Verified]** Across all seven candidate industries, the same **common core processes** recur; the frozen requirements already mandate a reusable common ERP foundation (BR-003; `SC-014`; Product Vision §5.1; SRS §2.2):

**Order-to-cash / sell:** quotation → sales order → fulfillment/shipment → invoicing → collection → returns/credit; customer master; pricing. **[Verified FR-044; AC-041; frozen.]**
**Procure-to-pay:** requisition → purchase order → receipt → supplier invoice → payment; supplier master. **[Verified FR-045; AC-042; frozen.]**
**Inventory / warehouse:** locations/warehouses; receive/issue/transfer; stock on hand; reservation/assignment; physical count/inventory correction; valuation; lots/serials where needed. **[Verified FR-043; AC-040; frozen; Tryton `stock` background.]**
**Accounting / finance:** chart of accounts; double-entry; journals; invoicing; payments; receipts; reconciliation; fiscal years/periods; GL; trial balance; P&L; balance sheet; cash; AP/AR; multi-currency; tax; audit; financial reporting. **[Verified FR-041; AC-038; frozen.]**
**HR / people:** employee records; org structure; attendance/timesheets (common-core-adjacent); note SRS/Prior research flag that **full payroll/HR suite is not guaranteed in Tryton core** **[Verified frozen FR-042; AC-039; Tryton research §4.2/§10.7 (read-only background)]** — still a *common* need, not industry-specific.
**Organization:** companies/branches/departments/business units; multi-company per tenant; org-scoped access. **[Verified FR-026–FR-029; DR-015/DR-016; RP-012; frozen.]**
**Access & security:** authentication; server-side authorization; RBAC; tenant isolation; org scope; module entitlements; audit. **[Verified FR-016–FR-025; RP-001–RP-030; NFR-001–NFR-010; BR-006/BR-007; BRule-005/001; SC-009/SC-018/SC-019; frozen.]**
**Reporting:** authorized reports; filters; dashboards; export; permission-scoped data; management reporting. **[Verified FR-046; FR-058–FR-061; BR-013; AC-019/AC-037; DR-054–DR-057; frozen.]**
**Documents & notifications:** document management; notifications; communications. **[Verified FR-047; FR-048; FR-062–FR-064; frozen.]**
**Audit trail:** security-sensitive admin audit; business transaction history; protected audit records. **[Verified FR-065–FR-068; BRule-006; DR-023; SC-021; frozen.]** Note Tryton background flags full audit product not verified in core; project responsibility.
**Localization & money:** multiple currencies; base currency per tenant; exchange rates w/ effective dates; precision; conversion; no regional hardcoding; timezone-aware; multi-language; configurable formats; configurable tax. **[Verified FR-069–FR-071; FR-077–FR-081; DR-040–DR-042/DR-062; NFR-036–NFR-040; SC-034–SC-036; BR-010/BR-011/BR-015; frozen.]**
**Customization & integration:** custom fields; configurable workflows; customer reports; controlled extensions; external integration management; secure credentials; execution status. **[Verified FR-053–FR-057; FR-072–FR-076; DR-058–DR-061; BR-012/BR-014; SRS §4.5; SC-029–SC-033; frozen.]**
**Workflow/approvals:** configurable workflows; approval routing; separation of duties; traceable decisions. **[Verified FR-054; BR-009; RP-019–RP-022; DR-050–DR-053; AC-056–AC-060; frozen.]**

**[Inferred]** What changes per industry is **not** the common core; it is the **industry layer on top**: extra business objects, rules, workflows, reports, roles, integrations, and regulatory obligations. Industry modules must integrate with common capabilities (`FR-050`), enforce own rules/permissions (`FR-051`), be separately configurable (`FR-049`), be addable later (`FR-052`; `FR-030`–`FR-035` module registry + dependency checks; `BRule-003`; `BRule-004`).

**[Unverified → see prior read-only research]** Tryton core provides building blocks for much of the common core (accounting, invoicing, stock, sale, purchase, production BOM/orders, project/timesheet, currency, multi-company, RBAC) **but not** verified full audit, full payroll, full CRM, tenant isolation, SaaS entitlements, or industry packages — per `research/tryton/TRYTON-CAPABILITY-RESEARCH.md` (read-only background, **not re-verified in this pass**, **not module planning**; Tryton not installed; OQ-007; SC-004/SC-005; SRS §3.18). No Tryton capability claim is made in this document.

---

## 3. Per-industry research

Each industry section covers: business processes; operational workflows; common ERP requirements; industry-specific ERP requirements; reporting requirements; roles and permissions; external integrations; Bangladesh-specific regulatory requirements (where applicable); international considerations; common vs industry-specific vs customer-specific; gaps/assumptions/dependencies/unresolved questions; mapping to existing IDs. Industry process descriptions are **[Inferred]** (general domain knowledge; not separately verified against an official per-industry source in this pass unless a specific official citation is given); official regulatory citations are **[Verified]** only where a source was fetched (§16).

### 3.1 Manufacturing and Industrial

**[Inferred] Business processes.** Product design/engineering handoff; demand capture (sales/forecast); sales & operations planning; materials procurement; material receipt & quality inspection; raw-material stores; production scheduling; **make-to-stock / make-to-order / engineer-to-order**; kitting; production execution; in-process inspection; finished-goods output; scrap/rework; quality control/release; finished-goods warehouse; shipping; invoicing; maintenance; HR; finance close; cost accounting; projects (job shops); compliance. **Production archetypes** (not exhaustive, not scope): discrete, process, batch, job-shop, assemble-to-order, contract manufacturing; plus **Bangladesh RMG/Knitwear** reality: two broad segments — (a) export-oriented **Ready-Made Garments (RMG) / knitwear** with buyer orders and global shipping, and (b) local/retail manufacturing. RMG flow (industry-level, **[Inferred]**; association verified where cited in §8): buyer order/PO → sampling → LC/open account → fabric/trims sourcing → knitting/weaving/dyeing/finishing → cutting → sewing/CMT → finishing/packing → inspection (AQL) → shipping documents → payment.

**[Inferred] Operational workflows.** Procure-to-pay for raw materials; receive→inspect→store→issue→production; BOM-driven material requirements; production order lifecycle (draft→released→in-progress→done; scrap; rework); shop-floor data capture (start/stop, output, downtime); quality check points (incoming/in-process/final); lot/serial traceability; subcontracting/outsourcing (send-out/receive-back); kitting; rework loops; engineering change control; order-to-cash; maintenance work orders; inventory cycle counts; capacity check; shipment.

**[Verified common ERP requirements]** Same common core as §2: procure-to-pay (FR-045; AC-042), order-to-cash (FR-044; AC-041), inventory (FR-043; AC-040), accounting (FR-041; AC-038), HR (FR-042; AC-039), reporting (FR-046; FR-058–061; AC-019/037), documents (FR-047), notifications (FR-048; FR-062–064), audit (FR-065–068), workflows (FR-054; RP-019–022; DR-050–053; AC-056–060), RBAC (FR-021–025; RP-001–030), localization (FR-069–071; FR-077–081; NFR-036–040), multi-currency (FR-077–081; DR-062; AC-048–051; GAP-004), customization (FR-053–057; BR-012), integrations (FR-072–076; BR-014; SRS §4.5; SC-029–033). Project/cost common-adjacent needs map to **SRS §7.3 Project Manager** role and (background) Tryton `project`/`timesheet`, not an industry claim. **[frozen Verified + Inferred mapping]**

**[Proposed] Industry-specific ERP requirements (research findings, not new requirements).** Bill of Materials (multi-level, phantom, alternates); routing/work centers; production orders; work-in-process tracking; material requirements planning (MRP) & capacity; scheduling; shop-floor execution; **OEE**; downtime/scrap/yield; quality management (incoming/in-process/final; inspection plans; AQL); **lot/serial traceability** (forward/backward); rework; subcontracting/outsourcing; kitting; standard/actual **costing** incl. scrap/yield variance; cost rollup; safety stock/reorder; **maintenance management**; engineering change management; make-to-order/ETO; recipe/formula (process); batch management. **RMG-specific (Bangladesh context; industry-level):** style/color/size matrix; fabric & accessories BOM; sample management; **LC/back-to-back LC**; order tracking vs target; CMT vs own-manufacturing; shipment & **packing list / commercial invoice / inspection certificate** packs; AQL inspection; production targets (cutting/sewing/finishing); **compliance/ethics documentation packs** (international buyer standards; §8). These sit in an **industry-specific manufacturing module** layered on common core (`FR-049`–`FR-052`; `FR-050`/`FR-051`; `BR-004`; `BRule-003`; no module boundary designed; no Tryton module asserted; prior read-only Tryton research notes `production` BOM+orders as base and advanced routing/shop-floor/quality/outsourcing as additional/custom, **not re-verified**).

**[Inferred] Reporting requirements.** Production plan vs actual; schedule adherence; on-time-in-full (OTIF); scrap & rework; yield; WIP; inventory & raw-material aging; inventory turn; FG availability; production cost & variance; order status; capacity utilization; downtime; **OEE**; quality metrics (defect rate, first-pass yield, claims); maintenance history; supplier performance; margin per product/order; **compliance/ESG** (energy, water, emissions, waste, safety incidents, worker-hours; RMG compliance packs); regulatory reports. Permissions-scoped; multi-period; export; maps to `FR-046`, `FR-058`–`FR-061`, `BR-013`, `AC-019`, `AC-037`, `DR-054`–`DR-057`, `NFR-011/NFR-014`, no fabricated metric definitions. **[Inferred + Verified mapping]**

**[Inferred + Verified] Roles and permissions.** Common roles (SRS §7.1–7.3; not exhaustive; `RP-006` custom roles; `RP-019/020` approval; `RP-021` separation of duties "should"; `FR-051` industry module own permissions; `FR-034/RP-015–018` module access): **Production Manager** **[SRS §7.3 Verified]**; planner; production supervisor; shop-floor/line operator; machine operator; CNC operator; knitting/weaving/dyeing operator (RMG); cutting operator; sewing operator/CMT; finishing/packing; QC inspector/quality engineer/QA manager; storekeeper/warehouse; maintenance technician; engineer/designer (BOM/ECO author); purchase/buyer; sales; **compliance officer** (RMG/export); ESG/sustainability; accountant/finance; auditor; tenant admin. Industry roles are **suggested role templates**, not approved final role templates (SRS §7.11.6 "Final role templates shall be validated against real business workflows"; `RP-030`). No new IDs.

**[Inferred + Verified] External integrations.** Common integration management (`FR-072`–`FR-076`; `BR-014`; `DR-058`–`DR-061`; `SC-029`–`SC-033`; SRS §4.5; AC-032–035; no provider chosen; **ADR-003 unaffected**). Typical targets (not committed; no availability asserted): CAD/CAM; **MES**; **PLC/SCADA** **[naming Inferred; ISA-95 architecture name, official source not fetched]**; barcode/RFID; label printers; WMS; quality systems; ERP↔MES; suppliers/subcontractors; **EDI**; banking/LC; payments; CRM; carrier/shipping; customs/bonded-warehouse systems; **NBR tax + EFDMS** **[Verified Bangladesh sites §8]**; **BSTI** **[Unverified reachability]**; **BGMEA/BKMEA** **[BGMEA Verified; BKMEA Unverified]**; **Department of Environment (DoE)** reporting **[official name; URL Unverified]**; labor inspection **LIMA/LIMS** **[Verified Bangladesh MOLE pages §8]**; export/buyer compliance portals (buyer-specific; not verified); remittance/FX; e-signature. **No concrete protocol or vendor is selected.**

**[Verified + Unverified] Bangladesh-specific regulatory requirements (where applicable; research pointers, not compliance).**
- **NBR / VAT & tax** **[Verified official site + acts §8]**: registration identifiers (TIN/BIN; NBR shows 13-digit BIN & eBIN; "eBIN/eVAT" https://vat.gov.bd); VAT on manufacturing; VAT & Supplementary Duty; input/output VAT capture; **VDS** & withholding (NBR e-TDS https://etds.gov.bd); periodic VAT returns; **electronic fiscal device (EFDMS)** **[Verified NBR EFDMS page; fiscal-device **requirement** not asserted]**; VAT instruction (official PDF link, not parsed); audit/assessment; advance ruling. Tax rates/exemptions **not restated**; **must verify current NBR text + SROs** (`SC-034`; `GAP-008`; `OQ-019`).
- **Customs** **[Verified Bangladesh Customs §8]**: customs duty & tariff (operative/preferential; first schedule); **bonded warehouse**; import/export procedures; transit/transshipment; **AEO/trusted trader**; **Bangladesh Single Window (BSW)** incl. certificates/licenses/permits from **DOE, DGDA, EPB, DOEX, BNACWC, BEZA, BEPZA** **[Verified news item on customs site]**; duty drawback & export incentives; anti-dumping/countervailing/safeguard; IPR; dangerous goods; SROs; **ASYCUDA WORLD**; **not asserting a manufacturing-specific rule**; verify current customs text.
- **Labor & safety** **[Verified Bangladesh MOLE §8 names/pages; legal text not parsed]**: **Bangladesh Labour Act, 2006** **[official name; statute not fetched]**; factory inspection **DIFE**; **LIMA** inspection app; **LIMS**; **Minimum Wage Board** (garment sector minimum wage gazette seen); **Labour Appeal Tribunal**; **OSH** & **child-labour** policy pages seen; trade-union registration; working-hours/leave; provident/gratuity/welfare **[Inferred; not verified; payroll common-core but regulation not confirmed]**; Bangladesh payroll compliance must be validated (GAP-008; OQ-019; `SC-034`; HR note FR-042; prior Tryton research no verified payroll).
- **Environment** **[official name; URL Unverified]**: Department of Environment; environmental NOC/permit; effluent/emission; **ESG/Green Factory** **[BGMEA sustainability pages Verified; "Green Factory Award" name Verified on MOLE]**; not asserting a specific manufacturing emission threshold.
- **Product standards** **[official name; site Unverified in this pass]**: **BSTI** (Bangladesh Standards and Testing Institution; https://www.bsti.gov.bd **[Unverified reachability]**); standards mark; certification; not asserting a specific product standard.
- **Industry associations** **[BGMEA Verified; BKMEA Unverified]**: BGMEA (https://bgmea.com.bd) — member lists; **compliance statement verified on BGMEA site**: factories assessed per **BSCI, WRAP, SMETA, ICS, Higg index, GTW, RTM, Join Life, ZDHC, Blue Sign, ISO, OCS, GOTS, Oekotex**; **duty-free market access to EU**; ESG data platform; sustainability; **not** a legal requirement by itself. BKMEA (official name; site not reachable) **[Unverified]**. These are **industry compliance expectations**, often buyer-driven; not Bangladesh statutes; not ERP compliance claims.
- **Corporate** **[official name; Unverified]**: company registration (**Registrar of Joint Stock Companies & Firms — RJSC**); business license; trade license; **Bangladesh Investment Development Authority (BIDA)** **[Verified name on customs page link]**; export-processing zone **EPZ/BEPZA/BEZA** **[Verified names on customs BSW note]**; **not** asserting a manufacturing-only rule.
- **Tryton-side note** **[read-only background; not re-verified]**: no verified Bangladesh tax pack in Tryton core; `SC-034/035/036/037`; `OQ-018–021`; no hardcoding.

**[Inferred] International considerations.** Multi-currency + exchange rates + precision (`FR-077`–`FR-081`, `DR-062`, `AC-048`–`AC-051`, `GAP-004`); **no tax hardcoding** (`NFR-039`, `SC-036`, `SC-034`); **incoterms** **[Bangladesh Customs INCOTERMS page Verified]**; HS-code classification **[customs verified]**; country-of-origin; import/export; preferential tariffs; multi-country supply chain; timezone (`NFR-038`, `DR-040`, `AC-053`); language (`NFR-036`, `FR-069`–`FR-071`, `AC-052`; Bangla/English per Product Vision §8 + BR-011); **IFRS vs local GAAP** **[IFRS Foundation Verified §9]**; **RMG buyer requirements vary by buyer/country** (compliance packs; not a single standard); data residency/privacy (see §9); labor standards vary; nothing asserts identical rules across countries (`SC-036`).

**Common vs industry-specific vs customer-specific (this industry).** Common: procure-to-pay, order-to-cash, inventory, accounting, HR, reporting, security, localization (§2). Industry-specific **[Proposed]**: BOM/routing/production/MRP/WIP/OEE/QC/traceability/subcontract/maintenance/costing; RMG style/size/color, LC, shipment-compliance packs; mapped to `FR-049`–`FR-052`, `FR-050/051`, `BR-004`, no new IDs. Customer-specific **[Proposed + Verified mapping]**: custom fields; custom workflows/approvals; custom reports; additional rules; customer-specific integrations; specialized extensions; per-customer configuration (`FR-053`–`FR-057`, `BR-012`, `BRule-007`, `GAP-005`, `OQ-004`, `FR-056` security, `FR-057` controlled mechanisms); RMG **buyer-specific** fields/reports/compliance packs are prime customer-specific candidates.

**Gaps / assumptions / dependencies / unresolved questions.**
- **[Unverified]** No industry-specific statutory ERP requirement set was fetched; manufacturing-statutory detail (labor, environment, OSH, product standards, export) needs official validation (`SC-034`, `GAP-008`, `OQ-019`, `OQ-021`).
- **[Unverified]** Exact Bangladesh tax treatment, exemptions, eFDMS **mandate scope**, EFD/EFDMS device requirements, customs **specifics**, RMG **buyer** contracts, and sector-specific gazettes not verified in pass.
- **[Unverified]** Whether any Tryton official/third-party manufacturing industry module exists (read-only background only; not re-verified; no module planning; `OQ-007`, `SC-004`).
- **[Proposed]** Confirm RMG vs discrete vs process vs batch sub-types with real customers; confirm whether "Manufacturing and Industrial" scope includes RMG/knitwear explicitly (not decided; no scope approval).
- **Dependencies:** common core first (`FR-041`–`FR-048`); industry module depends on common + module registry (`FR-030`–`FR-035`; `BRule-004`); Bangladesh localization pack separate (`GAP-008`; `SC-034/035`); legal validation (`SC-037`); nothing blocks nothing here; **no module boundary decided**.
- **Mapped existing IDs:** BR-002/BR-004/BR-003; FR-043/44/45/46/47/48/49–52/53–57/58–61/65–68/72–76/77–81; NFR-036–040; DR-041/DR-043/DR-054–57/DR-058–61/DR-062; RP-001–030 (+RP-019–022); AC-018/038–042/019/037/048–051/056–060; SC-034–037/SC-014; BRule-003/004/006; **GAP-001/GAP-004/GAP-005/GAP-008; OQ-007/018/019/021; OQ-004**; no new IDs.

### 3.2 Education and Training

**[Verified frozen scope]** Product Vision §4.3: schools, colleges, universities, training centers, educational service providers; also educational institutions generally (`AGENTS.md` §1; README §1). `BR-002` research target "Education." **Nothing here approves an education package.**

**[Inferred] Business processes.** Admissions/registration; enrollment; curriculum & program management; academic scheduling/timetabling; teaching/learning; attendance; assessment & grading; exams; transcripts; certification/diploma issuance; verification; fee billing & collection; scholarships/financial aid; **grants**; HR for staff; payroll (common-core; regulation not verified); library; hostel/residence; procurement; student affairs; alumni; research; **accreditation** reporting; madrasa/school/college/university/training variants; corporate training/CEU. Higher-ed adds research funding, grants, and research admin; schools add guardians, board exams, and local reporting; **Bangladesh** adds NCTB curriculum and board exams (§8).

**[Inferred] Operational workflows.** Admission→enroll→register→schedule→teach→record attendance→grade→exam→finalize results→issue transcript/certificate; fee invoice→pay→reconcile→scholarship offset→refund; course/program creation→approval; room/faculty scheduling; student-record lifecycle; grant apply→approve→disburse→spend→report→close; procure→receive→store→issue; accreditation data collection; exam rescheduling; deferred/dropped/withdrawn handling.

**[Verified common ERP]** Common core §2 (finance for fees/grants; HR; procurement; inventory for campus; reporting; docs; audit; workflows; RBAC; localization; multi-currency; customization; integrations; FR-041–048; FR-021–025; FR-053–057; FR-058–061; FR-072–081; RP-001–030; NFR/DR). Fee billing maps to invoicing (`FR-044`/`AC-041` family); **not** asserting education is exempt from tax in Bangladesh (must check NBR; §8; no compliance claim). **[Verified mapping + Unverified tax]**

**[Proposed] Industry-specific ERP requirements (not new requirements).** **Student Information System (SIS)**; admissions; enrollment; curriculum; academic scheduling; **grading/assessment engine**; exams; attendance; **transcripts**; **certificate/diploma** issuance & verification; **scholarship/financial-aid**; **grant** management (see NGO §3.4 for grant depth; education grants are institution-specific; **no duplication requirement**; common projects/cost + industry layer); staff scheduling; campus services; parent/guardian portal; student portal; research admin; accreditation reporting. **Key distinction [Inferred + Verified-structure]:** ERP common core **does not** include SIS/academic features; SRS lists only common + optional industry modules (`FR-049`–`FR-052`; §3.10 separate research). **LMS is a distinct system; ERP commonly integrates rather than replaces it** (integration standards in §8/§9). Mapping `FR-049`–`FR-052`, `FR-050`, `FR-051`, `BR-004`; no module boundary; no Tryton education module asserted. (Prior read-only Tryton research notes no verified education module; not re-verified.)

**[Inferred] Reporting requirements.** Enrollment/registration; attendance; grades/progression; GPA; retention/dropout; **census/board/UGC** reports; fee revenue & aging; scholarship disbursement; financial aid; grant; staff/HR; procurement; accreditation; assessment outcomes; course capacity; alumni; accessibility/localization reports; permissions-scoped; `FR-046/058–061/BR-013/AC-019/AC-037/DR-054–057`. No specific national return form is asserted.

**[Inferred + Verified] Roles and permissions.** Common SRS roles + custom (`RP-006`): registrar; admissions; **teacher/faculty; lecturer; professor; principal; head teacher; dean; vice-chancellor**; **exam controller**; librarian; **bursar/finance**; HR; procurement; admin; **student**; **parent/guardian**; **alumni**; accreditation/auditor; research admin; corporate-training admin. **Notable separation-of-duties candidate** (`RP-021`, `RP-019/020`, `RP-009/010`, `FR-059`, tenant rules): those who enter grades vs those who finalize/publish results; those who bill fees vs those who approve scholarships; registrar vs finance; **student self-service is scoped read/portal, not admin**. Role templates not approved (SRS §7.11.6); no new IDs. Bangladesh-specific institutional roles **[Inferred + Unverified]**: e.g., names like "Provost," "Controller of Examinations" vary; nothing asserts an official Bangladesh role code. (Verified Bangladesh pages are institutional, not a role standard; §8.)

**[Inferred + Verified] External integrations.** Common (`FR-072–076`, `BR-014`, SRS §4.5, `SC-029–033`, `DR-058–061`). **Learning platforms / LMS:** integration standards **[1EdTech Verified §8]**: **LTI Advantage (Learning Tools Interoperability)**, **OneRoster**, **Edu-API**, **Caliper Analytics**, **QTI (Question & Test Interoperability)**, **Common Cartridge**, **CASE**, **CLR (Comprehensive Learner Record)**, **Open Badges**; **SCORM** **[name; site not fetched]**; LMS examples listed on 1EdTech site **Moodle** **[Verified name on 1EdTech]** + Canvas/Instructure etc **[not independently verified here]**; **Ed-Fi** **[1EdTech states it collaborates with Ed-Fi Alliance; official Ed-Fi site not fetched; Unverified]**. **Credentials:** Parchment, National Student Clearinghouse **[names seen on 1EdTech; not independently verified]**. **Assessment/exam systems**; **payment/fee**; **payroll**; **NBR**; **Bangladesh education-board / UGC / NCTB portals** **[official names; Unverified reachability; not asserting data exchange exists]**; **library**; **notifications**; **SIS↔LMS↔ERP data exchange** (no specific protocol committed). **Not asserting integration availability.**

**[Verified + Unverified] Bangladesh-specific regulatory requirements (where applicable; research pointers, not compliance).**
- **Ministry of Education** (official name; site not fetched) **[Unverified URL]**; **NCTB (National Curriculum and Textbook Board)** **[official name; nctb.gov.bd not reachable in this pass; Unverified content]**; **national curriculum**; textbook approval/distribution; **Bangladesh Education Board** (SSC/Dakhil/HSC/Alim/JSC/PEC results; official name; domain not reachable; **Unverified**); **Bangladesh Madrasa Education Board** **[official name; Unverified]**; **Bangladesh Open University** **[official name; Unverified]**; **National University of Bangladesh** **[official name; Unverified]**; **UGC (University Grants Commission)** https://www.ugc.gov.bd **[Verified reachable; content not extracted in this pass]** — regulation of universities; not asserting specific UGC ERP rules; school registration with the relevant directorate **[Unverified]**.
- **NBR tax** **[Verified §8]**: education-service VAT treatment **must be checked against current NBR VAT SROs/exemption lists** (not asserted); **electric school bus import duty exemption** **[Verified NBR press note on home page]**; **Gift Tax Act 1990** **[Verified name on NBR Income Tax Acts page]**; income-tax treatment of fees/donations/scholarships **must be verified** (Income Tax Act 2023; §8); **not** claiming any exemption. **SC-034/037/035; GAP-008; OQ-019.**
- **Student data privacy:** **no Bangladesh-specific student-data statute verified in this pass** **[Unverified]**; note general digital-security/privacy environment **[names not verified in this pass: e.g., "Digital Security Act 2018," "Cyber Security Act 2023," draft personal-data protection proposals — **Unverified**; must check current official Bangladesh sources + counsel]**; do **not** assume US **FERPA** applies in Bangladesh. (Frozen requirements still require tenant isolation, minimal sensitive data, secure credentials, protected audit, authorized reports, retention review — `NFR-001–NFR-010`, `DR-024–DR-028`, `DR-029–DR-033`, `SC-018/020/021`, `OQ-015`, `OQ-021`.)
- **Procurement** for public institutions **[Unverified]**; **grant/funding** rules vary by funder; **not** asserting. (Public-sector procurement regulation not verified; see NGO §3.4 note on unverified procurement.)
- **Official integrations seen on Bangladesh pages:** myGov **[Verified https://www.mygov.bd]**; NBR **[Verified]**; DGHS e-learning not education-ministry **[do not conflate; healthcare §3.5]**. 

**[Inferred] International considerations.** Multi-language; **Bangladesh Bangla + English** (Product Vision §8; BR-011; NFR-036; FR-069–071; AC-052/053); timezone; localized date/names; regional calendars **[Bangladesh also uses Bengali calendar in practice; **not** asserting a required ERP calendar; NFR-040/OQ-020; Unverified]**; **multi-currency** incl. scholarships/foreign students (`FR-077–081`, `GAP-004`); **no tax hardcoding** (`NFR-039`, `SC-036`); **accreditation bodies vary** (not verified; no specific body named as required); **student-data law varies** (FERPA US **[name; official site not fetched in pass]**, GDPR EU + child-protection extra **[names; not verified official in this pass]**, COPPA for minors **[name; not verified official in this pass]**, local safeguarding); **IFRS for SMEs vs local GAAP vs IPSAS/ASC 958** for private schools/universities/public institutions **[names; §9; not asserting which applies]**; **1EdTech certification** portability (Verified name; not a legal requirement); nothing asserts identical rules (`SC-036`).

**Common vs industry-specific vs customer-specific.** Common: finance/fees, HR, procurement, inventory, reporting, security, localization. Industry **[Proposed]**: SIS/admissions/scheduling/grading/exams/transcripts/certificates/aid/grants/accreditation; LMS interop; mapped `FR-049–052/BR-004`. Customer **[Proposed + mapped]**: per-institution curriculum, custom grade scales, custom reports (accreditation), custom workflows, custom fields, local board formats, custom integrations (`FR-053–057`, `BR-012`, `GAP-005`, `OQ-004`, `FR-055`, `FR-060`); no new IDs. Customer-specific education also includes school-type variants (madrasa, corporate training, etc.) — **not** separate industries.

**Gaps / assumptions / dependencies / unresolved.**
- **[Unverified]** NCTB/Board/UGC official sites not reachable; no national education ERP requirement verified; no Bangladesh student-data law verified; education VAT treatment not asserted.
- **[Unverified]** 1EdTech standards verified by name; **SCORM** and Ed-Fi not fetched; LMS integration availability not committed.
- **[Proposed]** Confirm school vs university vs madrasa vs training-center sub-workflows with real customers; confirm Bangladesh board/UGC reporting needs with official sources (no new IDs).
- **Dependencies:** common core; module registry; Bangladesh localization (`GAP-008`); LMS interop standards; legal/privacy validation (`SC-034`, `SC-037`, `OQ-015/021`); no scope approval.
- **Mapped existing IDs:** BR-002/BR-004; FR-008/044/045/046/047/053–057/058–061/072–076; FR-049–052; NFR-001–010/036–040; DR-024–028/029–033/042/054–057/058–061; RP-001–030; AC-018/019/037/048–051/052–055; SC-014/034–037; **GAP-001/GAP-005/GAP-008; OQ-004/015/018–021**; no new IDs.

### 3.3 Retail and Trading

**[Inferred] Business processes.** Assortment/merchandising; procurement (domestic + **LC/bonded** import for trading); receiving; storage; pricing; **omnichannel selling** (POS/store + online + marketplace); order-to-cash; returns/refunds/exchanges; **replenishment**; cycle/full stocktake; markdown/clearance; **consignment**; settlement; cash handling; **franchise**; **distribution/wholesale B2B**; loyalty; promotions; **trading import/export**; CRM; finance close. Retail archetypes (not scope): brick-and-mortar, e-commerce, omnichannel, wholesale/distributor, importer/trader, franchise, consignment, dark store, kiosk; **not** separate industries.

**[Inferred] Operational workflows.** Buy→receive→stock→price→sell→replenish; POS shift open/close→cash reconciliation; order→pick→pack→ship→invoice→settle; return→restock→refund→credit; promotion setup; stocktake; markdown; transfer between stores; consignment track; LC→receive→sell→settle; franchise order; customer-account sales for trading; duty-paid import→stock; settlement with gateways. 

**[Verified common ERP]** §2 common core incl. sales `FR-044`, purchasing `FR-045`, inventory `FR-043`, accounting `FR-041`, reporting `FR-046/058–061`, workflows `FR-054`, RBAC `FR-021–025`, localization `FR-069–081`, customization `FR-053–057`, integrations `FR-072–076`, audit `FR-065–068`. Retail needs common inventory at scale + sales; **not** asserting depth in Tryton core. (Prior read-only Tryton research lists `sale_point` POS **[Verified background, not re-verified]**, `sale` returns/cancellation **[Verified background]**, `stock` lots/serial **[names Unverified]**, `sale_*` **[Unverified names]**, `account_statement` **[Verified background]**; no retail industry module asserted.)

**[Proposed] Industry-specific ERP requirements (not new requirements).** **POS**; **barcode/GS1**; **real-time inventory**; **price lists/pricing engine**; **promotions/discounts**; **loyalty**; **returns/refunds**; **gift cards**; **cash management + till reconciliation**; **multi-store/multi-warehouse**; **replenishment**; **stocktake**; **omnichannel/e-commerce sync**; **consignment**; **Vendor-Managed Inventory**; **franchise**; **trade promotions**; **kitting**; **serial/lot**; **customer segmentation**; **CRM**; **e-commerce order management**; **last-mile integration**; **B2B trading**; **duty-paid import**; **LC**; **settlement**. Map `FR-049–052`, `FR-050/051`, `BR-004`; no new IDs; no module design; no POS provider chosen.

**[Inferred] Reporting requirements.** Sales by product/store/channel/period; margin & **GMROI**; **sell-through**; **shrinkage/loss-prevention**; stock-on-hand/reorder; inventory aging; inventory turn; **cash reconciliation**; payment/settlement; returns; promotion effectiveness; **P&L per store**; customer; AR aging; trading: import-doc status, **LC utilization**, landed-cost margin, customs status; compliance; permissions-scoped; `FR-046/058–061/BR-013/AC-019/AC-037/DR-054–057`; metric names **[Inferred; no official definition source fetched]**.

**[Inferred + Verified] Roles and permissions.** Common + custom (`RP-006`, `RP-019/020`, `RP-021`, `FR-051`, `RP-015–018`): cashier; store manager; sales; **buyer/merchandiser; category manager**; inventory/storekeeper; stocktake; e-commerce; customer service; **loss prevention**; franchise; trading/export-import; CRM; finance; auditor; **compliance**; tenant admin. Note separation-of-duties candidates: cashier vs manager; PO creation vs receipt vs payment; returns vs refund. Not approved templates; no new IDs. SRS has **Sales Manager, Purchase Manager, Inventory Manager, Finance Manager, Accountant, Auditor** **[SRS §7.3 Verified]**.

**[Inferred + Verified] External integrations.** Common (`FR-072–076`, `BR-014`, SRS §4.5, `SC-029–033`, `DR-058–061`, `AC-032–035`). Typical: **POS hardware**; **barcode/RFID scanners**; **label printers**; **GS1** **[official https://www.gs1.org; site **blocked 403** in this pass; name known; **Unverified content**]** (GTIN/EAN; **no protocol committed**); **e-commerce platforms**; **marketplaces**; **payment gateways + bank settlement**; **Bangladesh payment systems** **[Bangladesh Bank payment-systems page **Verified** §8; specific PSPs named as examples only: e.g. **bKash, Nagad, Rocket** — **common Bangladesh MFS names; **not verified** in this pass; **no integration claimed**]**; **PCI DSS** **[Verified PCI SSC §9; **compliance not claimed**]**; **bank statements/reconciliation** (`account_statement` background; not committed); **customs + NBR eFDMS** **[Verified §8]**; **logistics/carrier**; **WMS**; **EDI** **[UN/EDIFACT / ISO 20022 names; **not verified official in this pass**]**; **loyalty**; **CRM**. No provider/vendor selected.

**[Verified + Unverified] Bangladesh-specific regulatory requirements (where applicable; research pointers, not compliance).**
- **NBR VAT** **[Verified §8]**: retail VAT; TIN/BIN; **electronic fiscal devices / EFDMS** **[Verified NBR; requirement scope not asserted]**; **NBR-enlisted software firms** **[Verified NBR page link]**; VAT instruction (official PDF; not parsed); **must verify current rate/exemptions** (not restated; `SC-034`, `OQ-019`); income tax; TDS/VDS **[e-TDS Verified]**.
- **Customs** **[Verified §8]**: duty; **bonded warehouse**; import/export; **BSW** **[Verified]**; duty drawback; **Bangladesh Single Window**; **not** asserting retail-specific rule.
- **Business registration/licensing** **[official names; Unverified]**: business/trade license; RJSC; BSTI; not asserting.
- **Consumer protection** **[official name; **not verified official in this pass**]**: **Bangladesh Consumer Protection Act, 2009** **[name; **Unverified** official text]**; consumer rights; not claiming. 
- **E-commerce** **[name; **Unverified** official in this pass]**: Bangladesh **E-commerce Rules, 2021** (Ministry of Commerce; **not verified official text in this pass**); not asserting specifics. 
- **Product standards / food safety** **[official names; Unverified]**: **BSTI**; food safety for retail food; **DGDA** for pharmacy retail **[name; §3.5; Unverified reachability]**; not asserting.
- **Bangladesh Bank** **[Verified site §8]**: payment systems; FX; remittance; MFS; **not** asserting retail-specific rule; **no PSP named as approved**.
- **IP** **[official name; Unverified]**: Bangladesh Intellectual Property Office; trademarks; not asserting.
- Careful: no compliance claims (`SC-037`); validate current official text + counsel; `GAP-008`; `OQ-018–021`; `SC-034/035`.

**[Inferred] International considerations.** **GS1** **[name; site blocked; Unverified content]**; **PCI DSS** **[Verified name; compliance not claimed]**; consumer-data privacy (**GDPR** EU **[name; not verified official in this pass]**, **CCPA/CPRA** US **[name; not verified]**, local; §9); **multi-currency + localized tax + per-country invoicing** (`FR-077–081`, `NFR-039`, `SC-036`, `GAP-004`); **cross-border e-commerce**; localized language (`NFR-036`, `FR-069–071`); timezone (`NFR-038`); **payment localization** (methods vary; no provider); **consumer-protection laws vary**; **returns**; no identical rules (`SC-036`).

**Common vs industry-specific vs customer-specific.** Common §2. Industry **[Proposed]**: POS/barcode/pricing/promotions/loyalty/returns/cash/replenishment/omnichannel/consignment/franchise; trading LC/duty-paid/settlement; mapped `FR-049–052/BR-004`. Customer **[Proposed + mapped]**: per-store rules, custom receipts, custom price lists, custom promotions, custom reports, custom POS/print formats, custom integrations, per-brand, trading-specific fields (`FR-053–057`, `BR-012`, `GAP-005`, `OQ-004`, `FR-055/060`); no new IDs.

**Gaps / assumptions / dependencies / unresolved.**
- **[Unverified]** PSP/MFS integration availability; GS1 site blocked; consumer/e-commerce/product-standard statutes not verified; PCI compliance not claimed; trading-specific regulatory packs not verified.
- **[Proposed]** Confirm retail vs wholesale/trading vs e-commerce vs franchise sub-modes; confirm Bangladesh MFS needs with Bangladesh Bank + PSPs (no IDs).
- **Dependencies:** common inventory/sales; POS not assumed in Tryton core; payment provider (SRS §4.5; OQ-005; not chosen); localization `GAP-008`; legal `SC-034/037`.
- **Mapped existing IDs:** BR-002/BR-004/BR-003; FR-021–025/043–048/049–052/053–057/058–061/065–068/072–076/077–081; NFR-001–010/036–040; DR-024–028/054–061/DR-062; RP-001–030; AC-018/019/037/038–051; SC-014/029–036; **GAP-001/GAP-004/GAP-005/GAP-008; OQ-004/005/018–021**; no new IDs.

### 3.4 NGO and Non-profit

**[Verified frozen scope]** Product Vision §4.2: NGOs, non-profit organizations, foundations, development organizations, membership-based organizations; `AGENTS.md` "NGO and Non-profit"; `BR-002`. Nothing here approves an NGO package.

**[Inferred] Business processes.** Mission/program delivery; beneficiary management; **fundraising** (donations, pledges, grants); **donor management**; **grant application + reporting**; **restricted funds**; procurement (often with donor rules); financial management; payroll; **monitoring & evaluation (M&E)**; reporting; volunteer management; membership; advocacy; partnerships; project/program management; asset/inventory; HR; compliance/audit. Highly **project- and grant-centric**; multi-donor; restricted vs unrestricted; donor-specific reporting formats.

**[Inferred] Operational workflows.** Identify grant→apply→approve→fund received→budget→spend→report→close; restricted-fund tracking; donor acknowledgment/receipt; pledge→collect; procure-to-pay (donor-compliant); project deliver→measure impact; volunteer schedule; membership renewal; M&E data collection→analysis→report; audit prep; inbound/outbound remittance for international funding **[Bangladesh Bank FX Verified; specific NGO rule Unverified; §8]**.

**[Verified common ERP]** §2 common core; especially **projects/cost** (common-adjacent; `FR-049`-style project not a frozen industry; SRS §7.3 **Project Manager** **[Verified]**; read-only Tryton `project` background **[not re-verified]**), procure-to-pay (`FR-045`), accounting (`FR-041`), HR (`FR-042`), inventory (`FR-043`), reporting (`FR-046/058–061`), workflows (`FR-054`; RP-019–022), audit (`FR-065–068`; BRule-006), localization, integrations. **Common core alone is typically insufficient; NGO needs an industry layer** **[Inferred + Verified structure FR-049–052]**. **No new requirement.**

**[Proposed] Industry-specific ERP requirements (not new requirements).** **Fund accounting** (restricted/unrestricted; **donor-restricted**; temporary/permanently restricted; grant sub-funds; fund balances); **grant lifecycle** + budget vs actual + compliance; **donor/CRM**; **pledges**; **beneficiary/CRM**; **program/project** reporting; **M&E/impact** metrics; **volunteer**; **membership**; **restricted asset/resource**; donor-specific report templates; **IATI-style transparency** **[IATI name; **not verified official in this pass**; §9]**; remittance; not duplicating common core. Map `FR-049–052`, `FR-050/051`, `BR-004`, `FR-054`, `FR-058–061`; no new IDs. (Distinct from Education grants §3.2; no requirement duplication; `AGENTS.md` §5.)

**[Inferred] Reporting requirements.** **Grant compliance**; **donor reports**; **budget vs actual per fund/program**; restricted-fund balances; procurement; **financial statements per applicable accounting framework**; **donor acknowledgment**; **restricted-spend proof**; impact/**SDG** **[UN SDG name; not verified official in this pass]**; M&E; audit; cash; HR; **not asserting donor-specific form**; `FR-046/058–061/BR-013/AC-019/AC-037/DR-054–057`.

**[Inferred + Verified] Roles and permissions.** Common + custom (`RP-006`, `RP-019/020`, `RP-021`, `RP-009/010`, `FR-051`, `FR-059`, tenant rules): executive director; finance director; accountant; **grant manager**; **fundraising**; **donor relations**; **program officer**; **M&E**; procurement; HR; **volunteer coordinator**; **membership**; **auditor**; **beneficiary** (data subject; typically not an ERP admin); **donor** (external; typically portal/read scope, not tenant admin); compliance. **Separation-of-duties** candidate: fundraising vs finance; grant spend vs grant report; restricted-fund release. Not approved templates; no new IDs. **Sensitive beneficiary data** triggers privacy scoping (see §9; `NFR-001–010`, `DR-024–028`, `OQ-015`, `OQ-021`; `FR-059` report permissions).

**[Inferred + Verified] External integrations.** Common (`FR-072–076`, `BR-014`, SRS §4.5, `SC-029–033`, `DR-058–061`). Typical: donor/CRM; **grant portals**; **payment processors**; **banking + remittance** **[Bangladesh Bank Verified §8; specific NGO rule Unverified]**; payroll; accounting; mailing; **M&E**; donor portals; **IATI** **[name; Unverified]**; website; not asserting availability; no provider chosen.

**[Verified + Unverified] Bangladesh-specific regulatory requirements (where applicable; research pointers, not compliance).**
- **NGO Affairs Bureau (NGOAB)** **[official name; **site not reachable in this pass**; **Unverified** content]**: registration; **NGO Ordinance, 1961** + rules **[official name; **not verified official in this pass**]**; certification; **foreign funding / international donation approval** through NGOAB **[name; **not verified in this pass**]**; not asserting specifics. (Bangladesh NGO registration historically under NGO Ordinance 1961 + NGOAB; **must verify current official text**.)
- **Tax** **[Verified NBR §8 names + Unverified application]**: **Income Tax Act, 2023** **[Verified name + official PDF links §8; content not parsed]**; **possible NGO income-tax exemption** **[**not verified** in this pass; must check current NBR official text; **no exemption asserted**]**; **Gift Tax Act, 1990** **[Verified name on NBR page]**; NBR VAT **[Verified]**; **donation receipt**; not claiming.
- **Bangladesh Bank FX** **[Verified site §8; specific NGO rule Unverified]**: inbound/outbound remittance for NGOs; not asserting; **BFIU** **[Verified]**: **AML/CFT**; STR/SAR/CTR; sanctions lists (UNSC + domestic; **verified links on BFIU**); not asserting NGO-specific obligation; **Money Laundering Prevention Act + Anti-Terrorism Act** **[names on BFIU; not full text parsed]**; `SC-034`; `OQ-021`.
- **Procurement** **[Unverified]**: donor-agency procurement rules; government procurement for grant-funded work; not asserting.
- **Privacy** **[Unverified]**: beneficiary-data rules; no verified Bangladesh beneficiary-data statute in this pass; frozen platform requirements still apply (`NFR-001–010`, `DR-024–033`, `OQ-015`, `OQ-021`, `SC-018/020/021`).
- **Corporate form** **[Unverified]**: trust/foundation/society/cooperative registration; not asserting.

**[Inferred + Verified] International accounting standards comparison (not a choice).** **IPSAS** (International Public Sector Accounting Standards; https://www.ipsas.org **[reachable; content not extracted; name known; not verified content]**) for public-sector/non-profit-ish entities; **FASB ASC 958** (not-for-profit; **name; official site not fetched; Unverified**); **GASB** (US state/local; name; Unverified); **IFRS** **[Verified IFRS Foundation; **no IFRS non-profit standard**; IFRS for SMEs optional for some NGOs]**; local GAAP; **donor-specific rules** (e.g., US **990** **[name; Unverified]**, UK **Charity Commission** **[name; Unverified]**, EU, FATF AML **[Verified FATF link on BFIU]**, donor reporting); **restricted-fund accounting differences**; no claim which applies; no new requirement; `SC-034`, `SC-036`, `OQ-019`, `GAP-008`, `BR-010` (multi-currency for international funding).

**[Inferred] Other international considerations.** Multi-currency restricted funds (`FR-077–081`, `GAP-004`, `AC-048–051`, `DR-062`); language; timezone; data residency/privacy (`OQ-015/021`); international donor rules; **no identical rules** (`SC-036`); no compliance claim (`SC-037`).

**Common vs industry-specific vs customer-specific.** Common §2 + projects. Industry **[Proposed]**: fund accounting/grants/donor/beneficiary/M&E/volunteer/membership/restricted; mapped `FR-049–052/BR-004`. Customer **[Proposed + mapped]**: donor-specific report templates, restricted-fund rules, custom M&E fields/reports, custom workflows, custom integrations, local donor forms (`FR-053–057`, `BR-012`, `GAP-005`, `OQ-004`, `FR-055/060`); no new IDs.

**Gaps / assumptions / dependencies / unresolved.**
- **[Unverified]** NGOAB site not reachable; NGO Ordinance 1961 + rules not verified; NGO income-tax exemption not verified; foreign-funding approval not verified; Bangladesh procurement not verified; no beneficiary-data statute verified.
- **[Unverified]** IPSAS content not extracted; FASB ASC 958/GASB not fetched; IATI not fetched; no accounting framework chosen.
- **[Proposed]** Confirm restricted-fund rules per donor; confirm Bangladesh NGOAB + Bangladesh Bank requirements with official sources + counsel (no IDs).
- **Dependencies:** common core + projects; Bangladesh localization `GAP-008`; legal `SC-034/037`, `OQ-015/018/019/021`; no scope approval.
- **Mapped existing IDs:** BR-002/BR-004; FR-041–048/049–052/053–057/058–061/065–068/072–076/077–081; FR-054; NFR-001–010/036–040; DR-024–033/054–061; RP-001–030; AC-018/019/037; SC-014/034–037; **GAP-001/GAP-005/GAP-008; OQ-004/015/018–021**; no new IDs.

### 3.5 Healthcare

**[Verified frozen scope]** Healthcare is a **candidate industry** (`AGENTS.md`; BRD §6.2; Product Vision §5.2; SRS; RTM; BR-002), **but** Product Vision §4.4 + §5.2 states **"Healthcare and other regulated sectors will require domain-specific research before implementation"**; Product Vision §12 out-of-scope **"Industry-specific legal compliance claims"**; BRD §12 out-of-scope **"Verified legal compliance"**; SRS `SC-034`, `SC-037`. **This section is research only; it does not approve healthcare scope; it makes no compliance claim.** Hospitals, clinics, pharmacies, diagnostic labs, pharmaceutical manufacturers, and insurers are distinct; not separate industries; **not scope.**

**[Inferred] Business processes.** Patient registration; appointment scheduling; registration/front-desk; clinical workflow; order/prescription; diagnostics/lab; imaging; pharmacy; inpatient; referrals; care coordination; **medical records**; billing; **insurance/claims**; **medical procurement**; asset/equipment management; HR; **compliance**; **public-health reporting**; pharmaceutical **manufacturing** (GMP); drug **recall**; clinical trials. Common non-clinical processes (finance, HR, procurement, inventory, assets, reporting) overlap common ERP; **clinical** processes require healthcare-specific handling **[Inferred + Verified structure]**.

**[Inferred + Verified] Common ERP vs healthcare-specific.** **[Verified]** Frozen common ERP does not include clinical modules; healthcare maps to common `FR-041–048` + **optional industry module** `FR-049–052`; no clinical requirement is invented. **[Inferred]** ERP **supplies back-office** (finance, procurement, pharmacy stock, HR, assets, reporting) and typically **integrates** with a **Hospital Information System (HIS)** / **Electronic Medical/Health Record (EMR/EHR)** rather than replacing clinical documentation; boundary is unresolved (no module design; no claim ERP = HIS). (Prior read-only Tryton research notes no verified healthcare industry module; **not re-verified**.)

**[Proposed] Industry-specific ERP requirements (not new requirements; not clinical-certified claims).** Patient admin; appointments; EMR/EHR **integration**; **pharmacy + medication** incl. **lot/serial + expiry**; **controlled substances**; claims/insurance; revenue-cycle support; consent; care coordination; lab/result integration; imaging reference; **pharmaceutical manufacturing GMP** (batch/lot, expiry, recall, **serialization**, release); equipment asset/maintenance; public-health reporting support; clinical-trial finance/ops support; map `FR-049–052`, `FR-050/051`, `BR-004`; no new IDs; no module boundary; **not** asserting clinical safety requirements are satisfied. (Sensitive patient data triggers strictest security/privacy scoping; `FR-059`; `NFR-001–010`; `DR-024–028`; `OQ-015/021`; `SC-018/020/021`.)

**[Inferred] Reporting requirements.** Clinical quality; patient volumes; occupancy; readmission; no-show; wait; **infection/surveillance**; pharmacy inventory/expiry; claims/denials; revenue-cycle; procurement; HR; **public-health**; **vaccination**; accreditation; financial; not asserting specific national return; `FR-046/058–061/BR-013/AC-019/AC-037/DR-054–057`. **Bangladesh verified public-health systems** (§8) suggest real-world reporting needs (DGHS/DHIS2 etc.) but **no ERP compliance is claimed.**

**[Inferred + Verified] Roles and permissions.** Common + custom (`RP-006`, `RP-019/020`, `RP-021`, `RP-009/010`, `FR-051`, `FR-059`, `RP-012/013`, tenant rules; **data-privacy officer** candidate; `RP-024/025` temporary support scoping relevant): physician/doctor; nurse; **pharmacist**; lab technician; radiologist; reception/front-desk; **billing**; **insurance/claims**; hospital admin; **compliance**; quality; procurement; finance; HR; auditor; patient (portal; not admin); researcher; **not asserting Bangladesh-specific official role codes**. Bangladesh pages show institutional roles/registration **[§8 Verified presence; **not** a role standard]**. **Separation of duties** (e.g., clinical vs billing vs admin) is a suggestion, not approved. No new IDs.

**[Inferred + Verified] External integrations.** Common (`FR-072–076`, `BR-014`, SRS §4.5, `SC-029–033`, `DR-058–061`, `AC-032–035`). **Interoperability standards [names; verification per §16]:** **HL7 International** **[Verified https://www.hl7.org]**; **HL7 Version 2, V3, CDA, and FHIR** **[HL7 V2/V3/CDA + FHIR Verified names on HL7 site]**; **HL7 FHIR R5 v5.0.0** **[Verified http://hl7.org/fhir/; resources Patient/Practitioner/CareTeam/Organization/Location, Claim/Coverage/ExplanationOfBenefit, MedicationRequest/Dispense/Administration/Immunization, DiagnosticReport/Specimen/ImagingStudy, CarePlan, Provenance/AuditEvent/Consent; Security; FHIR **terminology services**; not asserting a Bangladesh FHIR IG]**; **DICOM** **[name; not fetched; Unverified official in this pass]**; **ICD-10/ICD-11** **[WHO; **https://icd.who.int** not reachable in this pass; **name known; Unverified content**]**; **SNOMED CT** **[name; not fetched; Unverified]**; **LOINC** **[name; not fetched; Unverified]**; LIS; RIS/PACS; EMR/EHR; pharmacy; insurance/claims; payment; LIMS; notification. **No specific vendor/EHR or connector is committed.**
**Bangladesh verified integrations [frozen-against DGHS page §8; not asserting ERP connectivity or legal mandate]:** **National Digital Health Platform / "Amar Swasthyo"** https://amarswasthyo.mohfw.gov.bd (**Health ID** registration); **e-Appointment** https://eappointment.dghs.gov.bd; **DHIS2** family (https://dhis2.org/who-dq/ name; verified DGHS instances https://centraldhis.mohfw.gov.bd, https://dhis2tracker.dghs.gov.bd, https://communitydhis.mohfw.gov.bd, https://episurveillance.dghs.gov.bd, etc.); **eVLMIS** https://evlmis.dghs.gov.bd; **EPI/e-Tracker** https://epietracker.dghs.gov.bd, **vaxepi** https://vaxepi.gov.bd; **HRIS2** https://hrm.dghs.gov.bd; **facility registry** https://facilityregistry.dghs.gov.bd; **organization registry**, **geo-location registry**, **biometric attendance**, **telemedicine** (16263), **hospital registration/services** (names/links seen); **not asserting a Bangladesh FHIR IG or mandatory ERP interface.**

**[Verified + Unverified] Bangladesh-specific regulatory requirements (where applicable; research pointers, not compliance).**
- **MOHFW** **[Verified https://mohfw.gov.bd]**: Ministry of Health and Family Welfare; sub-depts **DGHS (স্বাস্থ্য সেবা বিভাগ)** https://dghs.gov.bd **[Verified]** + **MEFWD (স্বাস্থ্য শিক্ষা ও পরিবার কল্যাণ বিভাগ)** https://mefwd.gov.bd **[name/link Verified on MOHFW page]**; **national health policy**; **digital health strategy 2023–2027** **[name seen on DGHS]**; **not asserting specific statutory ERP duties**.
- **Hospital & establishment registration** **[name seen on DGHS ("বেসরকারি প্রতিষ্ঠান নিবন্ধন"/"Hospital Services Management"); **not legal text verified**]**; **not claiming**.
- **Professional regulation** **[official names; **not verified content**]**: **Bangladesh Medical & Dental Council (BMDC)** (https://bmdc.org.bd **[fetch blocked 403 in this pass; **Unverified content**]**); **medical & dental practice regulation**; professional registration; **not asserting** ERP duty.
- **Drugs & pharmacy** **[official name; **not reachable**]**: **Bangladesh Drug Administration (DGDA)** (https://www.dgda.gov.bd **[not reachable; **Unverified**]**; also seen on Bangladesh Single Window list **[Verified name on customs page]**); **drug/medicine regulation; pharmaceutical licensing; GMP; pharmacy; controlled substances; national formulary** **[names; not verified official in this pass]**; **not asserting**; **not claiming**. (Read-only customs note confirms **DGDA** as a BSW certificate issuer.)
- **Public-health reporting** **[Verified presence on DGHS; not full legal text]**: **DHIS2** surveillance; **vaccination** (**eVLMIS**, **EPI**); **national programs**; **not asserting a specific statutory ERP return**; `SC-034`, `OQ-021`.
- **Tax** **[Verified NBR §8]**: NBR; **tax treatment of healthcare must be checked** (not asserted; `OQ-019`, `SC-034`); not claiming exemption; NBR **eFDMS** noted.
- **Labor/safety/procurement/asset** **[Verified names §8; not asserting healthcare-specific rule]**; **not** claiming.
- **Data privacy / patient data** **[Unverified]**: **no Bangladesh-specific patient-data statute verified in this pass**; general digital-security environment **[names not verified here]**; **do not assume US HIPAA applies in Bangladesh**; **not claiming**. Frozen platform still requires tenant isolation, secure credentials, protected audit, authorized access, retention review, no unnecessary sensitive logging (`NFR-001–010`, `DR-024–028`, `DR-029–033`, `FR-059`, `FR-065–068`, `SC-018/020/021`, `SC-034`, `OQ-015`, `OQ-021`, `RP-*`); `SC-037`. (Bangladesh National Digital Health Platform existence **[Verified]**; its legal force **not** verified.)

**[Inferred + Unverified] International considerations.** **HIPAA** (US; name; **official site not fetched; Unverified**; **not asserting it applies outside US**); **HITECH** (name; Unverified); **GDPR + eHealth** (EU; name; not verified official in this pass); patient consent; data residency; security; **medical-device regulation** **[names; not verified official in this pass: e.g., FDA **21 CFR Part 820/11**, EU **MDR/IVDR**, **ISO 13485**]**; **pharmaceutical GMP + ICH + GDP + serialization + 21 CFR Part 11** **[names; not verified official in this pass]**; **clinical trials**; **claims/insurance** differences; **multi-currency** (`FR-077–081`, `GAP-004`); **language/calendar** (`NFR-036/040`, `OQ-020`; e.g., Bangladesh context §8); **no identical rules** (`SC-036`); **no compliance claim** (`SC-037`); **IFRS vs local GAAP** for pharma/financial (§9; not asserting). **Healthcare-specific standards listed are [Inferred + Unverified official-source check pending], not approved requirements.**

**Common vs industry-specific vs customer-specific.** Common §2 (esp. procure-to-pay, inventory, accounting, HR, asset-adjacent, reporting, security, audit, localization). Industry **[Proposed]**: patient admin/clinical/pharmacy/claims/HIS-interop/public-health; pharmaceutical GMP; map `FR-049–052/BR-004`. Customer **[Proposed + mapped]**: per-facility workflows, formulary, custom fields/reports, custom claims, custom integrations, payer-specific (`FR-053–057`, `BR-012`, `GAP-005`, `OQ-004`); no new IDs; no clinical claim. **Domain-specific research before implementation** **[Verified Product Vision §4.4/§5.2]**.

**Gaps / assumptions / dependencies / unresolved.** **[Strong]** Healthcare needs domain-specific research + legal validation + clinical/domain stakeholder review (Product Vision; `SC-034/037`, `OQ-018–021`, `GAP-008`, `GAP-001`, `OQ-004/005/015`); **no clinical safety or regulatory compliance is established**; BMDC/DGDA/BSTI/NCTB etc unverified; FHIR IGs not asserted; EMR boundary unresolved; **not scope**. Mapped existing IDs (no new): BR-002/BR-004; FR-041–048/049–052/053–057/058–061/065–068/072–076/077–081; NFR-001–010/036–040; DR-024–033/054–061; RP-001–030; AC-*; SC-014/018/020/021/034–037; OQ-004/005/015/018–021; GAP-001/GAP-005/GAP-008.

### 3.6 Services and Corporate

**[Verified frozen naming]** `AGENTS.md` §6 **"Services"**; BRD/README/Product Vision **"Services and Corporate"**; SRS §7.3 **Project Manager** **[Verified]**; SRS itself does **not** define a separate "services industry package"; `BR-002` research target. Nothing here approves scope.

**[Inferred] Business processes.** Lead→opportunity→quote→contract (SOW)→**project/service delivery**→**time & expense**→**invoicing**→**collection**; **service contracts/retainers/SLA**; **subscription/recurring**; procure-to-pay; HR; **project accounting**; **corporate shared services**; finance close; multi-entity; change orders; case management; field service. **Distinction [Inferred]:** pure services often have **no inventory**; mixed services+goods reuse inventory; **corporate** emphasizes shared services + multi-entity + expense + consolidation; not separate industries; not scope.

**[Inferred] Operational workflows.** Win work→plan→schedule resources→execute (time/expense capture)→review/approve→bill (milestone/time&material/retainer/recurring)→collect; project cost vs budget; change order; case→resolve; expense→approve→reimburse; resource forecast; close.

**[Verified common ERP]** §2 common core; **project/time/expense** common-adjacent; SRS **Project Manager** role; read-only Tryton `project`/`timesheet` background **[not re-verified; `project_*` names Unverified; not in Phase-1 core-mandatory; not asserting project-billing core]**; **recurring billing is not asserted as Tryton core SaaS subscription** (read-only research notes Tryton `sale_subscription` ≠ SaaS billing; `SC-...`; `FR-039` project-level; not re-verified). **No new requirement.**

**[Proposed] Industry-specific ERP requirements (not new requirements).** **Project-based accounting**; **time tracking**; **expense management**; **resource allocation**; **billing rates**; **retainers**; **SOW**; **change orders**; **milestone billing**; **recurring/subscription billing** (services; not SaaS entitlements; no claim); **service contracts/SLA**; **case management**; **field service**; **project profitability/WIP**; **multi-entity consolidation + intercompany** (corporate); **expense policy + approvals**; shared-services; map `FR-049–052`, `FR-050/051`, `BR-004`, `FR-054`, `FR-058–061`; no new IDs. **"Corporate" is not assumed identical to "Services."**

**[Inferred] Reporting requirements.** Project profitability; **utilization**; WIP; backlog; margins; time; expense; **AR aging**; service metrics/SLA; recurring revenue; resource forecast; consolidated corporate reports; per-entity; `FR-046/058–061/BR-013/AC-019/AC-037/DR-054–057`; no fabricated metric source.

**[Inferred + Verified] Roles and permissions.** Common + custom; SRS **Project Manager** **[Verified]**; account manager; consultant; **employee** (time); sales; PMO; finance; **expense approver**; operations; **corporate shared services**; auditor; tenant admin; `RP-006/019/020/021`, `FR-051`, `FR-059`, `RP-009/010`, `RP-012/013`. Not approved; no new IDs.

**[Inferred + Verified] External integrations.** Common (`FR-072–076`, `BR-014`, SRS §4.5, `SC-029–033`, `DR-058–061`). Typical: calendars; time tracking; expense; CRM; e-signature; payment; billing; telephony; knowledge base; field service; **multi-entity consolidation**; not asserting availability; no provider; recurring-billing not asserted as core SaaS. 

**[Verified + Unverified] Bangladesh-specific regulatory requirements (where applicable; research pointers, not compliance).**
- **NBR** **[Verified §8]**: **service VAT** must be checked (not asserted; `OQ-019`, `SC-034`); income tax; **TDS/VDS** **[e-TDS Verified]**; **not claiming**; `GAP-008`.
- **Corporate registration** **[official name; Unverified]**: **RJSC**; company forms; **not asserting**.
- **Labor** **[Verified names §8; not asserting service-specific rule]**; **PPP** **[name; Unverified]**; **professional-service statutes** **[not verified]**; **not claiming**.
- **Data** **[Unverified]**; **multi-entity** rules **[not verified]**. Careful `SC-034/037`.

**[Inferred] International considerations.** **IFRS 15 revenue recognition** **[name; IFRS Foundation Verified; specific IFRS-15 page not fetched; **not** asserting services treatment; §9; `OQ-019`, `GAP-004`, `NFR-039`, `SC-036`]**; ISO 9001 **[name; not verified official in this pass]**; **ITIL** / **PMBOK** **[names; not official-verified; no requirement]**; contract law varies; data privacy; multi-currency (`FR-077–081`); **corporate consolidation**; tax treaties; no identical rules (`SC-036`); no compliance claim (`SC-037`).

**Common vs industry-specific vs customer-specific.** Common §2. Industry **[Proposed]**: project/time/expense/billing/retainers/SLA/service contracts/recurring/case; corporate shared services + consolidation; `FR-049–052/BR-004`. Customer **[Proposed + mapped]**: custom billing rates/terms, custom project templates, custom expense policy, custom reports, custom workflows, custom integrations, per-entity rules (`FR-053–057`, `BR-012`, `GAP-005`, `OQ-004`); no new IDs.

**Gaps / assumptions / dependencies / unresolved.** **[Unverified]** Service VAT + revenue recognition not verified; recurring-billing core not asserted; Tryton `project_*` not verified; Bangladesh corporate/PPP not verified. **[Proposed]** Confirm services-vs-corporate split; confirm recurring vs milestone vs T&M billing with real customers (no IDs). Dependencies common + projects + localization + legal. Mapped IDs: BR-002/BR-004; FR-041–048/049–052/053–057/058–061/072–076/077–081; SRS §7.3 Project Manager; NFR/DR/RP/AC; SC-014/034–036; GAP-001/GAP-004/GAP-008; OQ-004/019; no new IDs.

### 3.7 General Business

**[Verified frozen scope]** "General Business" candidate (`AGENTS.md`, BRD, README, Product Vision); common reusable core; **no industry-specific layer is *required* by the frozen requirements**; but `AGENTS.md` §6 warns **not** to assume identical workflows; `BR-002`; `FR-008`; no package defined. Smallest businesses still need common core + customer-specific customization.

**[Inferred] Business processes.** Procure-to-pay; order-to-cash; hire-to-retire; record-to-report; inventory (optional); services/mixed; approvals; reporting; documents; general admin. No industry-unique process asserted.

**[Verified common ERP]** All §2 common core. Nothing extra industry-specific required. Customer-specific via `FR-053–057`. 

**[Proposed] Industry-specific ERP requirements.** **None required by frozen requirements.** A general-business "package" would simply be common core + optional modules + customer customization; **not** creating anything; `FR-030–035` optional activation; `BRule-003`. (Not finalizing.)

**[Inferred] Reporting requirements.** Standard financial + operational management reports; `FR-046/058–061/BR-013/AC-037`. **[Inferred + Verified roles/integrations]** Standard SRS roles §7.3; common integrations `FR-072–076`. **[Verified + Unverified Bangladesh]** Baseline Bangladesh obligations apply equally: NBR `SC-035`, `SC-034`, `GAP-008`, `OQ-018–021`; company registration + business license + labor + consumer + data **[names; Unverified]**; **no industry-specific Bangladesh rule**; **no compliance claim** (`SC-037`). **[Inferred international]** §9 baseline; no identical rules (`SC-036`). 

**Common vs industry-specific vs customer-specific.** Common §2; **no industry layer**; customer-specific `FR-053–057`, `BR-012`, `GAP-005`, `OQ-004`. **Gaps:** no extra industry research; still need legal/localization validation + customer discovery (OQ-001; `SC-034`, `GAP-008`; no new IDs). Mapped: BR-002/BR-003; FR-041–048/053–057; etc.; GAP-001/GAP-005/GAP-008; OQ-001/018–021; no new IDs.

---

## 4. Classification: common vs industry-specific vs customer-specific

This is a **research classification**, not module design (`FR-049`–`FR-052`; `SC-014`; `BRule-003`; `BRule-007`; read-only Tryton research notes common+industry+customer layers **without** asserting Tryton modules).

### 4.1 Handled by common ERP modules (common core; mapped to existing requirements) **[Verified mapping + Inferred sufficiency]**

Requirements that are industry-agnostic and already represented in frozen common core, needing **no industry-specific layer**, though permissions/config vary:

- Tenant/SaaS: `FR-001`–`FR-015`; `FR-016`–`FR-025`; `FR-030`–`FR-040`; `SC-007`–`SC-013`,`SC-017`–`SC-021`; `DR-001`–`DR-013`; ADR-001/ADR-002.
- Organization: `FR-026`–`FR-029`,`DR-015`,`DR-016`.
- Accounting/finance: `FR-041`,`AC-038`; multi-currency `FR-077`–`FR-081`,`DR-041`,`DR-062`,`AC-048`–`AC-051`,`GAP-004`.
- HR/employee: `FR-042`,`AC-039` (+ note full payroll not asserted; read-only Tryton §4.2; no new requirement).
- Inventory/warehouse: `FR-043`,`AC-040`,`DR-010`.
- Sales: `FR-044`,`AC-041`.
- Purchasing: `FR-045`,`AC-042`.
- Reporting: `FR-046`,`FR-058`–`FR-061`,`BR-013`,`AC-019`,`AC-029`,`AC-037`,`DR-054`–`DR-057`,`GAP-006`.
- Documents/notifications: `FR-047`,`FR-048`,`FR-062`–`FR-064`.
- Audit: `FR-065`–`FR-068`,`BRule-006`,`SC-021`,`DR-023`.
- Workflows: `FR-054`,`BR-009`,`RP-019`–`RP-022`,`DR-050`–`DR-053`,`AC-056`–`AC-060`,`GAP-003`.
- Access/RBAC: `FR-016`–`FR-025`,`RP-001`–`RP-030`,`NFR-001`,`NFR-009`,`DR-044`–`DR-049`,`BR-006`,`BR-007`,`BRule-001`,`BRule-005`,`SC-009`,`SC-018`,`SC-019`.
- Localization/money: `FR-069`–`FR-071`,`FR-077`–`FR-081`,`NFR-036`–`NFR-040`,`DR-040`–`DR-042`,`DR-062`,`SC-034`–`SC-036`,`BR-010/011/015`,`GAP-008`.
- Integrations: `FR-072`–`FR-076`,`BR-014`,SRS §4.5,`DR-058`–`DR-061`,`SC-029`–`SC-033`,`AC-032`–`AC-035`,`GAP-007`,`OQ-005`.
- Customization baseline: `FR-053`–`FR-057`,`BR-012`,`BRule-007`,`AC-036`,`GAP-005`,`OQ-004`.
- Cross-cutting security/data: `NFR-001`–`NFR-050`,`DR-019`–`DR-039`,`DR-014`,`DR-017`,`DR-018`,`DR-021`,`SC-010`,`SC-020`,`BRule-002`,`BRule-004`,`BRule-006`,`OQ-013`–`OQ-017`.
- No new IDs.

### 4.2 Requirements needing industry-specific modules (research findings; NOT new requirements; NOT module planning) **[Proposed + Inferred]**

Mapped to `FR-049` (separately configurable industry modules), `FR-050` (integrate with common core), `FR-051` (own rules/permissions), `FR-052` (addable later), `FR-031` (industry packages ↔ eligible modules), `BR-004`, `BRule-003`, `BRule-004`, `SC-014`, `SRS §9.3` ("optional industry-specific features may be scheduled for later releases"), `SRS §11.3.4`, `GAP-001`. Per-industry lists in §3; summary:

| Candidate industry | Industry-specific findings (Proposed; not new IDs; no module boundary) |
|---|---|
| Manufacturing and Industrial | BOM; routing/work centers; production orders; WIP; MRP; capacity; shop-floor; OEE; QC; lot/serial traceability; scrap/rework; subcontracting; kitting; maintenance; standard/actual costing; safety stock; engineering change; process/batch; **RMG style/size/color, LC, shipment-compliance packs (Bangladesh)** (§3.1) |
| Education and Training | SIS; admissions; scheduling; grading/assessment; exams; attendance; transcripts; certificates; scholarship/financial-aid; grants; accreditation; LMS **interop** (not LMS replacement); staff scheduling; parent/student portals (§3.2) |
| Retail and Trading | POS; barcode/GS1; pricing; promotions; loyalty; returns; gift cards; cash; multi-store; replenishment; omnichannel; consignment; franchise; e-commerce; **trading LC/duty-paid/settlement** (§3.3) |
| NGO and Non-profit | **Fund accounting/restricted funds**; grants; donor/CRM; pledges; beneficiary; M&E/impact; volunteer; membership; restricted assets; donor reporting; IATI-style transparency (name; unverified) (§3.4) |
| Healthcare | Patient admin; clinical; pharmacy/medication; lot/expiry; controlled substances; claims/insurance; HIS/EMR **integration**; public-health support; **pharmaceutical GMP**; not clinical-certified (§3.5; domain-specific research required before implementation) |
| Services and Corporate | Project accounting; time; expense; billing rates; retainers; SOW; change orders; milestone/recurring billing; service contracts/SLA; case; field service; corporate shared services; multi-entity consolidation (§3.6) |
| General Business | **No industry-specific layer required** (§3.7) |

### 4.3 Requirements needing customer-specific customization (research findings; mapped) **[Proposed + Verified mapping]**

Customer-specific customization is a **third layer** independent of industry (Product Vision §5.3; `SC-014`; `BR-012`; `BRule-007`; `FR-053`–`FR-057`; `AC-036`; `GAP-005`; `OQ-004`; `DR-043`; `FR-055/060`; `FR-056` security; `FR-057` controlled extension; `RP-004–007`,`RP-030`; SRS §13.4 change control). Candidates surfaced by industry research (**not** approved, **no** new IDs):

- **Custom fields** (e.g., RMG buyer/size; accreditation fields; donor-restricted attributes; payer fields; project codes).
- **Custom workflows & approvals** (industry + customer variants on `FR-054`,`RP-019/020`,`RP-021`,`DR-050–053`).
- **Custom reports & dashboards** (accreditation; donor templates; buyer packs; store P&L; `FR-055`,`FR-060`,`AC-037`,`DR-054–057`).
- **Additional business rules** (local pricing; fund-restriction rules; clinical policy **without** asserting clinical safety; `FR-051`,`FR-057`).
- **Customer-specific integrations** (`FR-072`–`FR-076`,`FR-074`,`DR-058`–`DR-061`,`SC-029–033`,`OQ-005`; no provider; no ADR-003 effect).
- **Specialized modules** (`FR-057`,`FR-052`,`FR-030–035`,`BRule-007`; **not** module planning).
- **Customer-specific localization/formats** (`NFR-040`,`FR-071`,`AC-053`,`OQ-020`; no hardcoding `NFR-039`,`SC-036`).
- **Per-customer configuration not creating separate incompatible products** (`BRule-003`,`SC-014`; `BR-012`).
- **Safeguards retained:** `FR-056`,`FR-057`,`NFR-001/002/009`,`SC-018/019/020`,`BRule-007`,`RP-*`,`SC-033`; customizations don't bypass security/isolation; no claim Tryton sandboxes custom modules (read-only research note; not re-verified).

---

## 5. Common ERP requirements satisfied by common modules (consolidated)

**[Verified mapping + Inferred sufficiency]** Requirements in §4.1. No industry needs to redefine common core; industry modules **extend**. This is not a module list; no Tryton module named as guaranteed; `SRS §3.18` verification steps before implementation are unchanged.

---

## 6. Requirements needing industry-specific modules (consolidated)

**[Proposed]** See §4.2. **No new requirements; no new IDs; no module boundaries; no Tryton assertions; no approval.** `GAP-001` remains **Open**; `OQ-001` remains **Open**; `BR-004` mapping remains as in RTM; nothing re-statuses anything.

---

## 7. Requirements needing customer-specific customization (consolidated)

**[Proposed + Verified mapping]** See §4.3. `FR-053–FR-057`; `BR-012`; `BRule-007`; `GAP-005`; `AC-036`; `OQ-004`; `DR-043`; `FR-056/057`. **No new IDs.**

---

## 8. Bangladesh-specific regulatory research

**[Verified frozen]** Initial business focus **Bangladesh**, architecture for international expansion (Product Vision §8; `README` §6; BO-007; `BR-015`; `SC-035` Bangladesh evaluated during localization/compliance research; `SC-034`; `SC-036`; `SC-037`; `NFR-036–NFR-040`; `FR-069–071`; `FR-077–081`; `OQ-018–OQ-021`; `GAP-008`; `GAP-004`; `AC-052–AC-055`; `AC-048–AC-051`; no hardcoding `NFR-039`; no compliance claim). Bangladesh-first **research**; no industry claims; **not legal advice**; validate current official text + qualified counsel before implementation.

### 8.1 Verified in this pass (official sources fetched; §16) — Bangladesh

**Tax / revenue — National Board of Revenue (NBR), Ministry of Finance:**
- **NBR homepage** https://nbr.gov.bd — official regulator; e-services; regulations; VAT; income tax; customs; **e-TDS**; **e-Return**; **e-TIN**; **ePayment**; **EFDMS**; NBR-enlisted software firms; income-tax guidelines 2026–2027; myGov link. **[Verified]**
- **VAT acts** https://nbr.gov.bd/regulations/acts/vat-acts/eng — **Value Added Tax Act, 1991** (official PDF https://nbr.gov.bd/uploads/acts/5.pdf); **Value Added Tax and Supplementary Duty Act, 2012** (official PDFs https://nbr.gov.bd/uploads/acts/6.pdf + English-draft https://nbr.gov.bd/uploads/acts/18.pdf + Bangla); **Development Surcharge and Levy (Imposition and Collection) Act, 2015** (PDF https://nbr.gov.bd/uploads/acts/26.pdf); VAT rules/SROs/GOs; **VAT Instruction 2026–27** (official PDF link, not parsed). **[Verified names+links; rates/exemptions not restated; content of PDF not parsed.]**
- **Income tax acts** https://nbr.gov.bd/regulations/acts/income-tax-acts/eng — **Income Tax Act, 2023** (official English PDFs https://nbr.gov.bd/uploads/acts/Income_tax_act_2023.pdf + https://nbr.gov.bd/uploads/acts/Income_Tax_act.pdf + authentic-English SRO-404 PDF; amendment ordinances 59/2025 & 52/2025 seen; not parsed); replaces **IT Ordinance, 1984** as the listed current act (older PDF retained on page); **The Gift Tax Act, 1990**; **The Travel Tax Act, 2003**; income-tax rules/SROs; income-tax **e-Return** https://etaxnbr.gov.bd; **e-TDS** https://etds.gov.bd; **e-TIN** https://secure.incometax.gov.bd/TINHome. **[Verified names+links; not parsed; no rates.]**
- **e-TDS** https://etds.gov.bd — tax deducted at source reporting; **withholding/VDS** relevant. **[Verified site; not asserting a specific rule.]**
- **NBR VAT registration** https://vat.gov.bd — **eBIN/eVAT**; **13-digit BIN**; **9-digit BIN**; TIN links. **[Verified names/links.]** **TIN/BIN** requirement to *record* in ERP **[Inferred application; no new requirement; not asserting every entity must register — validate].**
- **NBR ePayment** https://nbr.sblesheba.com; **a-Chalan** https://ibas.finance.gov.bd/...; **eTCC** https://tcc.nbr.gov.bd. **[Verified names/links.]**
- **EFDMS (Electronic Fiscal Device Management System)** https://nbr.gov.bd `EFDMS` section; BIN-holder list PDF (not parsed); NBR-enlisted software firms https://nbr.gov.bd/nbr-enlisted/eng. **[Verified presence; **not asserting electronic-fiscal-device mandate or ERP connector**.]**
- **NBR project pages:** CMID, BMAP, NSW, VOP VAT; **Bangladesh Customs** links. **[Verified names/links; not relevant in depth.]**

**Customs — Bangladesh Customs (under NBR):**
- **Bangladesh Customs** https://bangladeshcustoms.gov.bd; **Operative Tariff**; **Preferential Tariff** import/export; **First Schedule**; **SAPTA/SAFTA**; **Customs Clearance**; **Insurance Guarantee**; **INCOTERMS**; **Currency Regulations**; **NRB Facilities**; **Dangerous Goods**; **AEO/Trusted Traders**; **Customs Act + allied acts + SROs + rules + orders** https://sro.bdcustoms.gov.bd; **import/export procedures**; **Bonded Warehouse**; **EPZ**; **Duty Drawback**; **Export Incentives**; **anti-dumping/countervailing/safeguard**; **money laundering**; **transfer pricing**; **IPR**; **endangered species**; **chemical weapons**; **ASYCUDA WORLD** http://customs.gov.bd; **CBMS**; **Bangladesh Single Window (BSW)** https://bswnbr.gov.bd; **National Enquiry Point**; **duty calculator**; **exchange rates**; **IMPORT EXPORT HUB** https://hub.bangladeshcustoms.gov.bd; **customs e-auction**; **AEO list**. **[Verified.]**
- **BSW verified list:** certificates/licenses/permits issued through Bangladesh Single Window by **DOE, DGDA, EPB, DOEX, BNACWC, BEZA, BEPZA** **[Verified on customs site]** — i.e., **Department of Environment; Bangladesh Drug Administration; Export Promotion Bureau; Directorate of Export...; Bangladesh Narcotics Control...; Bangladesh Economic Zones Authority; Bangladesh EPZ Authority** **[long names Inferred; **not** verified in full; use short verified tokens]**. **Not asserting which are mandatory.**
- **Bangladesh Tariff Commission (BTC)** http://www.btc.gov.bd; **Bangladesh Trade Portal**; **BIDA** http://www.boi.gov.bd; **World Customs Organization (WCO)** links. **[Verified names/links.]**

**Central bank — Bangladesh Bank:**
- **Bangladesh Bank** https://www.bb.org.bd; **Payment Systems** https://www.bb.org.bd/en/index.php/financialactivity/paysystems (**BPSR**; **MFS**; **banking**; **non-bank FI**; etc.); **FX**; **FX reference rate**; **remittances**; **inward remittance facilities**; **export development fund**; **BFIU** https://www.bfiu.org.bd **[AML/CFT]**; **IFRS 9 implementation** page **[Verified link on Bangladesh Bank]**; myGov; circulars. **[Verified; not asserting a payment-provider or NGO-specific rule; no PSP named as approved.]**
- **BFIU (Bangladesh Financial Intelligence Unit)** https://www.bfiu.org.bd — "central agency to fight money laundering and terrorist financing"; **STR/SAR + CTR**; supervision; international exchange; **Money Laundering Prevention Act + Anti-Terrorism Act + rules** names; **FATF** https://www.fatf-gafi.org **[Verified link]**; **APG**; **Egmont**; **UNSC sanction list** https://www.un.org/securitycouncil/content/un-sc-consolidated-list **[Verified link]**; **FATF high-risk/grey lists** https://www.fatf-gafi.org/en/countries/black-and-grey-lists.html **[Verified link]**; domestic sanction list. **[Verified; not asserting industry-specific obligation; no compliance claim.]**

**Labor & employment — Ministry of Labour and Employment:**
- **MOLE** https://mole.gov.bd; **Department of Labour** http://dol.gov.bd **[name/link seen; **not** re-fetched]**; **DIFE** http://dife.gov.bd (**LIMA** https://lima.dife.gov.bd inspection app; **LIMS** http://lims.dife.gov.bd; factory licensing/layout); **Minimum Wage Board** http://mwb.portal.gov.bd (garment sector minimum-wage gazette seen); **Labour Appeal Tribunal** http://lat.portal.gov.bd; **Labour Court**; **Bangladesh Labour Welfare Foundation**; **Central Fund**; **trade-union registration**; **myGov**; **Green Factory Award**; **OSH** pages; **child-labour** pages; **Bangladesh Labour Act, 2006** **[official name; statute not fetched; **not verified in pass**]**; **not asserting payroll/leave/OSH specifics**; `FR-042`,`SC-034`,`GAP-008`,`OQ-019`. **[Verified names/pages; **legal text not parsed**.]**

**Garments associations (manufacturing context; not statutes):**
- **BGMEA** https://bgmea.com.bd — Bangladesh Garment Manufacturers and Exporters Association; member lists; **sustainability**; **Responsible Business Hub**; **ESG data platform** https://esg.bgmea.com.bd; **Open Supply Hub**; **compliance statement verified**: assessed per **BSCI, WRAP, SMETA, ICS, Higg index, GTW, RTM, Join Life, ZDHC, Blue Sign, ISO, OCS, GOTS, Oekotex**; **duty-free market access to EU**; **not** a Bangladesh statute; not an ERP compliance claim. **[Verified on BGMEA site.]**
- **BKMEA** (Bangladesh Knitwear Manufacturers & Exporters Association) **[official name; site not reachable; **Unverified**.]**

**Healthcare — Ministry of Health & Family Welfare / DGHS / others:**
- **MOHFW** https://mohfw.gov.bd; **DGHS** https://dghs.gov.bd; **MEFWD** https://mefwd.gov.bd **[name/link on MOHFW page]**; **HSD** https://hsd.gov.bd; myGov; fire hotline; national policy; **Digital Health Strategy 2023–2027**; **Amar Swasthyo / National Digital Health Platform** https://amarswasthyo.mohfw.gov.bd (**Health ID**); **e-Appointment** https://eappointment.dghs.gov.bd; **DHIS2** family https://centraldhis.mohfw.gov.bd / https://dhis2tracker.dghs.gov.bd / https://communitydhis.mohfw.gov.bd / https://episurveillance.dghs.gov.bd (+DHIS2 https://dhis2.org/who-dq/ name); **eVLMIS** https://evlmis.dghs.gov.bd; **EPI/e-Tracker** https://epietracker.dghs.gov.bd; **vaxepi** https://vaxepi.gov.bd; **HRIS2** https://hrm.dghs.gov.bd; **facility registry** https://facilityregistry.dghs.gov.bd; **organization registry**; **geo-location registry**; **biometric attendance**; **telemedicine**; **hospital registration** ("Hospital Services Management"/"বেসরকারি প্রতিষ্ঠান নিবন্ধন"); **e-Health standards**; **not asserting legal mandate or ERP connector**. **[Verified presence on DGHS; not legal text; not compliance.]**
- **BMDC** (Bangladesh Medical & Dental Council) https://bmdc.org.bd **[fetch blocked 403; **Unverified content**; official name known].**
- **DGDA** (Bangladesh Drug Administration) https://www.dgda.gov.bd **[not reachable; **Unverified**; name also verified on customs BSW list as **DGDA**].**
- No verified Bangladesh-specific patient-data statute in this pass; **not assuming HIPAA/GDPR apply in Bangladesh**; `SC-034/037`, `OQ-015/021`, `GAP-008`. **[Unverified.]**

**Education — Ministry of Education / NCTB / Boards / UGC:**
- **Ministry of Education** **[official name; not fetched; **Unverified**.]** **NCTB (National Curriculum and Textbook Board)** https://nctb.gov.bd **[not reachable; **Unverified**.]** **Bangladesh Education Board** (SSC/Dakhil/HSC/Alim/PEC/JSC; results portals) **[official name; domain not reachable; **Unverified**.]** **Bangladesh Madrasa Education Board** **[official name; **Unverified**.]** **UGC (University Grants Commission)** https://www.ugc.gov.bd **[Verified reachable; content not extracted.]** **Bangladesh Open University**; **National University** **[names; **Unverified**.]** **School registration** **[not verified.]** **NCTB curriculum** **[name; not verified content.]** **Electric school bus import duty exemption** **[Verified NBR press note on NBR home page.]** **Education VAT treatment not asserted** (`OQ-019`, `GAP-008`, `SC-034`,`SC-037`). **No verified Bangladesh student-data statute in this pass.** **[Unverified.]**

**NGO — NGO Affairs Bureau + tax + AML + FX:**
- **NGOAB (NGO Affairs Bureau)** **[official name; **site not reachable**; **Unverified**.]** **NGO Ordinance, 1961 + rules** **[name; **not verified official in pass**.]** **Foreign funding approval** **[name; **not verified**.]** NBR **Income Tax Act 2023** + **Gift Tax Act 1990** **[Verified names; **NGO exemption not verified**; not claiming.]** Bangladesh Bank **FX/remittance** **[Verified site; **specific NGO rule Unverified**.]** **BFIU AML** **[Verified.]** **Procurement** **[not verified.]** `SC-034/037`, `OQ-015/018–021`, `GAP-008`. **[Unverified where noted.]**

**Corporate / cross-industry — myGov / RJSC / commerce / standards:**
- **myGov (মাইগভ)** https://www.mygov.bd — one-stop government services; **IDP** registration https://idp-v2.live.mygov.bd; **applications**; services by sector/office/recipient; **e-ticketing**; **not asserting integration**. **[Verified.]**
- **RJSC** **[official name; **not verified official in pass**.]** **Ministry of Commerce** **[official name; **not reachable**.]** **BSTI** (Bangladesh Standards and Testing Institution) https://www.bsti.gov.bd **[official name; **not reachable in this pass**; **Unverified content**.]** **Bangladesh Consumer Protection Act, 2009** **[name; **not verified official in pass**.]** **E-commerce Rules, 2021** **[name; **not verified official in pass**.]** **Bangladesh Intellectual Property Office** **[name; **not verified**.]** **No compliance claim.**

### 8.2 Bangladesh items NOT verified in this pass (must check current official source + counsel before implementation) **[Unverified]**

- Exact current **VAT rate(s)**, exemptions, **SRO** lists, **TDS/VDS** schedules, **customs** tariff/schedule details, **duty** treatment, **eFDMS/EFD** **mandate scope**, **e-invoicing** status, **TIN/BIN** registration obligations, service- vs goods-VAT nuances.
- **Income Tax Act 2023** full text & sections; NGO **exemption**; education/healthcare/NGO/service **tax treatment**; **scholarship/donation** rules; school-bus **exemption scope**; **travel tax**; **gift tax** application. (Act names + official PDF links verified; **content not parsed**.)
- **Bangladesh Labour Act 2006** full text; working hours; leave; **minimum wage** current gazette; **OSH**; **child labor**; **factory** inspection; **provident/gratuity**; **payroll**; **trade union**; service-sector labor. (Names/pages verified; **legal text not parsed**.)
- **NGOAB** registration/rules; **NGO Ordinance 1961**; foreign-funding approval; NGO procurement; beneficiary data. (Name known; **site not reachable**.)
- **BMDC** rules; **DGDA** drug/medicine/pharmacy/GMP/serialization/controlled-substance rules; hospital registration; clinical trials; **Bangladesh National Formulary**; **medical device**; **telemedicine** legal status; patient-data law. (Names known; **content not verified**; BMDC 403; DGDA not reachable.)
- **BSTI** standards/schedules/certification; product-specific rules; food safety; **not asserting**. (Site not reachable.)
- **NCTB** curriculum specifics; **Board** exams; **UGC** specifics; school registration; education data sharing; **not asserting**. (NCTB not reachable; UGC empty; Board not reachable.)
- **Bangladesh-specific data-privacy law status**; **Digital Security Act 2018 / Cyber Security Act 2023 / draft personal-data proposals** **[names not verified in this pass]**; **not claiming**; `OQ-015/021`, `SC-034/037`. (General SRS/NFR/DR data-security requirements still apply regardless.)
- **Bangladesh Single Window** full process & complete issuer list; **ASYCUDA WORLD** interface details; **AEO**; **BSW** connector; **not asserting** ERP integration.
- **Bangladesh payment systems**: current PSP list; **MFS** rules; **PCI** applicability in Bangladesh; **NPSB/IBBL** names **[not verified in this pass]**; **not asserting** a PSP; no provider chosen; no PCI claim.
- **Accounting framework**: which of IFRS / Bangladesh local GAAP / NBR schedules applies per industry; Bangladesh Bank **IFRS 9** context (link verified; not applied); `OQ-019`, `GAP-004`, `GAP-008`.
- **RMG-specific**: BGMEA/BKMEA current membership rules; **buyer** contracts; **LC** terms; EU/US/other buyer compliance regimes (not Bangladesh statutes); **not asserting**.
- **Public-sector procurement** for education/NGO/healthcare; **PPP**; **not asserting**.

### 8.3 Careful conclusions

**[Verified + Inferred; no compliance claim]** Bangladesh obligations are **cross-cutting**, not per-industry modules by default; they feed a **Bangladesh localization pack** concept that is **not** created here (`GAP-008`, `SC-034/035`, `NFR-039` no hardcoding, `SC-036`, `AC-054`, `AC-052–055`, `OQ-018–021`, `OQ-019`, `GAP-004`; no new ID; no module; not deciding Tryton localization; not deciding ADR-003). Industry layers must **respect** Bangladesh regulatory hooks **without** hardcoding rates (`NFR-039`, `SC-036`, `SC-034`); international considerations in §9.

---

## 9. International considerations

**[Verified frozen + Verified sources + Inferred + Unverified]**

- **Multi-currency** `FR-077`–`FR-081`; base currency per tenant `FR-078`; transaction currency `AC-049`; stored rates + effective dates + currency pair + source `FR-079`,`DR-062`,`AC-050`; conversion `FR-080`,`AC-050`; precision `FR-081`,`DR-041`,`AC-048`; authorized config `AC-051`; `NFR-037`; `GAP-004` **remains Partially Resolved; no exchange-rate/rounding/accounting policy invented**; `OQ-019`; read-only Tryton `currency` background **[not re-verified]**; `SC-034`,`SC-036`. **Bangladesh Bank FX reference rate** **[Verified site; no rate recorded].**
- **No regional tax/accounting hardcoding** `NFR-039`,`SC-036`,`SC-034`,`AC-054`,`BR-015`,`BR-010`,`SC-035`,`SC-036`. **[Verified frozen.]**
- **Timezone-aware** `NFR-038`,`DR-040`,`AC-053`,`AC-031`; regional date/number formats `NFR-040`,`AC-055`,`AC-053`; `OQ-020`. **[Verified frozen.]**
- **Multi-language** `NFR-036`,`FR-069`–`FR-071`,`BR-011`,`AC-052`,`AC-053`,`AC-031`; **Bangla + English** (Product Vision §8; `SC-035`; BR-011); `DR-042`. **[Verified frozen.]** Translation coverage project responsibility; read-only Tryton `translation` background **[not re-verified].**
- **Country/calendar:** ISO 3166-style country + subdivisions **[read-only Tryton `country` background; not re-verified]**; regional calendars **[Bangladesh Bangla calendar in practice; **not** asserting ERP requirement; `OQ-020`,`NFR-040`; Unverified].**
- **Accounting frameworks:** **IFRS** **[Verified IFRS Foundation https://www.ifrs.org; IASB; "more than 140 jurisdictions"; IFRS for SMEs; ISSB sustainability (IFRS S1/S2 names on page); IFRS 9/15/16 names on page]**; **local GAAP**; **Bangladesh**: NBR official acts + Bangladesh Bank **IFRS 9** context **[Verified link; not applied]** + not asserting Bangladesh GAAP; **IPSAS** **[name; https://www.ipsas.org reachable; content not extracted; not asserting]**; **FASB ASC 958/GASB** **[names; not fetched; Unverified]**; no choice made; `OQ-019`,`GAP-004`,`SC-034/036`. **Tryton ships "basic universal CoA (IFRS/GAAP ref)"** **[read-only background; not re-verified; not a compliance claim].**
- **Tax models** configurable; no hardcoded regional tax (`NFR-039`,`SC-034`); **VAT/GST/sales-tax** variations; withholding **VDS/TDS** **[Bangladesh e-TDS verified; generic names Inferred]**; incoterms **[Bangladesh Customs INCOTERMS verified]**; no tax rate restated; `OQ-019`,`GAP-008`,`SC-037`.
- **Payment localization:** payment providers vary; no provider chosen (SRS §4.5; `OQ-005`; `FR-072–076`; not ADR-003); Bangladesh payment systems **[Verified name; PSPs Unverified; PCI not claimed]**; **PCI DSS** **[Verified PCI SSC https://www.pcisecuritystandards.org; **PCI DSS v4.0.1** name on page; **compliance not claimed**; SRS already forbids storing raw card data without approved architecture SRS §4.5.3].**
- **Cross-border / data:** **data residency**; privacy regimes vary; **GDPR** EU **[name; not verified official in this pass]**; **CCPA** US **[name; not verified]**; **HIPAA** healthcare US **[name; not verified; not asserting outside US]**; **no identical rules** (`SC-036`); `NFR-001–010`,`DR-024–028`,`DR-029–033`,`OQ-015`,`OQ-021`,`SC-034`,`SC-037`. Tenant isolation already required (`BR-006`,`SC-007–012`,`SC-018`,`DR-008–013`,`RP-009–014`,`NFR-002`,`ADR-002`; not re-deciding).
- **International standards comparison:** see §10. **Nothing asserts identical requirements across countries** (`SC-036`); **no legal/compliance claim** (`SC-037`).

---

## 10. Industry standards comparison (relevant standards + official URLs + verification status)

**[Verified]** = official source fetched in this pass (§16). **[Unverified]** = official name known / link recalled; site blocked, empty, or not fetched in this pass; not a claim of applicability. **No standard is asserted as a *requirement*; no module; no compliance claim.** Mapping to existing requirements shown; no new IDs.

### 10.1 Cross-industry / accounting / quality / security / localization / data

| Standard / framework | Official URL | Verified? | What it covers | Relation to frozen requirements (mapping; no new IDs) |
|---|---|---|---|---|
| **IFRS** (IASB; IFRS Foundation) | https://www.ifrs.org | **[Verified]** | Global accounting; IFRS Accounting Standards; **IFRS for SMEs**; ISSB sustainability (IFRS S1/S2); IFRS 9/15/16 names | `FR-041`,`BR-010`,`FR-077–081`,`NFR-039`,`SC-034`,`OQ-019`,`GAP-004`,`GAP-008`; **no choice; no claim** |
| **US GAAP (FASB ASC)** | https://www.fasb.org | **[Unverified]** | US accounting; **ASC 958** not-for-profit; nonprofit | `FR-041`,`OQ-019`,`SC-034/036`; NGO §3.4; **no claim** |
| **IPSAS** (International Public Sector Accounting Standards) | https://www.ipsas.org | **[Unverified content]** | Public-sector/non-profit accounting | `FR-041`,`OQ-019`,`SC-034`, NGO §3.4; **no claim** |
| **GASB** | https://www.gasb.org | **[Unverified]** | US state/local gov accounting | `OQ-019`,`SC-034/036`; **no claim** |
| **ISO 9001** Quality management | https://www.iso.org | **[Unverified reachability]** (name known) | QMS | `FR-051`,`SC-022`,`SC-006`,`OQ-021`; **no claim** |
| **ISO 14001** Environmental management | https://www.iso.org | **[Unverified reachability]** | Environmental management | manufacturing `FR-051`,`SC-034`,`OQ-021`,`SC-037`; **no claim** |
| **ISO 45001** Occupational health & safety | https://www.iso.org | **[Unverified reachability]** | OSH | labor/OSH §3.1/§8, `SC-034`,`OQ-021`,`SC-037`; **no claim** |
| **IATF 16949** Automotive QMS | https://www.iso.org | **[Unverified]** | Automotive quality | manufacturing §3.1; `FR-051`,`SC-037`; **no claim**; not all manufacturing |
| **ISO 22400** Manufacturing KPIs | https://www.iso.org | **[Unverified]** | Manufacturing performance measures incl. OEE-related context | manufacturing reporting §3.1, `FR-058–061`; **no metric asserted**; no claim |
| **ISA-95** (IEC 62264) Enterprise–control integration | https://www.isa.org | **[Unverified]** | ERP↔MES/shop-floor levels | manufacturing integrations `FR-072–076`,`FR-074`,`SC-029`,`SC-030`,`DR-058–061`; **no connector; no claim** |
| **ISO 27001** Information security | https://www.iso.org | **[Unverified reachability]** | ISMS | `NFR-001–010`,`SC-022`,`SC-018–021`,`OQ-021`,`SC-037`; **no claim** |
| **GDPR** | https://eur-lex.europa.eu/eli/reg/2016/679/oj | **[Unverified official in pass]** | EU data protection | `NFR-001–010`,`DR-024–028`,`DR-029–033`,`OQ-015`,`OQ-021`,`SC-034`,`SC-037`; **no claim; not necessarily applicable in Bangladesh** |
| **PCI DSS** (PCI Security Standards Council) | https://www.pcisecuritystandards.org | **[Verified]** (PCI DSS v4.0.1 name on page) | Payment card security | `SRS §4.5`,`FR-072–076`,`SC-020`,`SC-022`,`SC-029`,`NFR-004`,`NFR-005`,`SC-037`; **no PCI claim; raw card data not stored** |
| **ISO 20022** financial messaging | https://www.iso.org | **[Unverified]** | Payment messaging | `FR-072–076`,`FR-074`,`DR-058–061`,`SC-029`,`SC-030`; **no connector** |
| **UN/EDIFACT** / **UN CEFACT** | https://unece.org | **[Unverified official in pass]** | Trade data exchange | `FR-072–076`,`FR-074`,`SC-029`,`SC-030`, manufacturing/retail trading §3.1/§3.3; **no protocol chosen** |
| **GS1** (GTIN/EAN, GS1 standards) | https://www.gs1.org | **[Unverified content; site blocked 403]** | Product/location identification; trade item | retail `FR-043`,`FR-074`,`SC-029`,`SC-030`, retail §3.3; **no standard asserted; no protocol** |
| **NBR / Bangladesh tax instruction & acts** | https://nbr.gov.bd | **[Verified]** | Bangladesh VAT/income tax; VAT instruction; acts | `SC-034/035/036/037`,`NFR-039`,`FR-041`,`FR-077–081`,`GAP-004`,`GAP-008`,`OQ-019`,`OQ-021`,`SC-034`; **no rate restated; no compliance claim** |
| **Bangladesh Customs** (tariff, BSW, ASYCUDA WORLD, AEO) | https://bangladeshcustoms.gov.bd | **[Verified]** | Customs; bonded; Single Window; AEO | `FR-072–076`,`FR-074`,`SC-029`,`SC-030`,`SC-034`,`SC-037`, `OQ-019/021`,`GAP-008`; **no connector; no claim** |
| **Bangladesh BSTI** | https://www.bsti.gov.bd | **[Unverified reachability]** | Standards/certification; BSTI mark | `SC-006`,`SC-022`,`SC-034`,`SC-037`,`OQ-021`; **no claim** |

### 10.2 Manufacturing

| Standard | Official URL | Verified? | Coverage | Mapping |
|---|---|---|---|---|
| ISO 9001 | https://www.iso.org | **[Unverified reachability]** | Quality | `FR-051`,`SC-022`,`SC-037`; no claim |
| ISO 14001 | https://www.iso.org | **[Unverified reachability]** | Environment | `SC-034`,`OQ-021`,`SC-037`; no claim |
| ISO 45001 | https://www.iso.org | **[Unverified reachability]** | OSH | labor `SC-034`,`OQ-021`,`SC-037`; no claim |
| IATF 16949 | https://www.iso.org | **[Unverified]** | Automotive QMS | §3.1; no claim; not all manufacturing |
| ISO 22400 | https://www.iso.org | **[Unverified]** | Manufacturing KPIs | `FR-058–061`,`FR-046`,`SC-037`; no metric asserted |
| ISA-95 / IEC 62264 | https://www.isa.org | **[Unverified]** | ERP↔MES | `FR-072–076`,`FR-074`,`SC-029/030`,`DR-058–061`; no connector |
| GS1 | https://www.gs1.org | **[Unverified content; blocked]** | Identification | `FR-043`,`FR-074`,`SC-029/030`; no claim |
| REACH / RoHS / CE / UN GHS / SDS | https://echa.europa.eu / https://eur-lex.europa.eu / official | **[Unverified official in pass]** | Chemicals/marking/safety data | manufacturing `SC-034`,`OQ-021`,`SC-037`,`FR-051`; **international consideration; no claim; not Bangladesh** |
| SA8000 / WRAP / BSCI / SMETA / Higg / OCS / GOTS / Oekotex / ZDHC / etc. | industry bodies; **BGMEA lists names** | **[Verified as listed on BGMEA]** + individual sites **[not fetched]** | Social/environmental compliance packs | §3.1 RMG; `SC-034`,`SC-037`,`OQ-021`,`FR-051`,`SC-022`; **buyer-driven; not statutes; no claim** |
| **Bangladesh Labour Act 2006** + OSH + minimum wage | https://mole.gov.bd | **[Verified name/page; text not parsed; legal detail Unverified]** | Labor | `FR-042`,`SC-034`,`GAP-008`,`OQ-019`,`OQ-021`,`SC-037`; no claim |
| **BSTI** | https://www.bsti.gov.bd | **[Unverified reachability]** | Product standards | `SC-034`,`SC-037`,`OQ-021`; no claim |
| **BGMEA / BKMEA** | https://bgmea.com.bd / BKMEA | **[BGMEA Verified; BKMEA Unverified]** | Industry association + compliance packs | §3.1; `SC-034`,`SC-037`,`OQ-021`,`SC-006`; not statutes |

### 10.3 Education

| Standard / regulator | Official URL | Verified? | Coverage | Mapping |
|---|---|---|---|---|
| **1EdTech** (formerly IMS Global) standards | https://www.1edtech.org | **[Verified]** | **LTI Advantage; OneRoster; Edu-API; Caliper; QTI; Common Cartridge; CASE; CLR; Open Badges**; certification; data-privacy/security rubrics | `FR-072–076`,`FR-074`,`FR-050`,`FR-049–052`,`DR-058–061`,`SC-029–033`,`OQ-005`,`FR-059`,`NFR-001`, education §3.2; **no claim; no LMS replacement** |
| **SCORM** | https://scorm.com | **[Unverified official in pass]** | Learning content packaging/runtime | `FR-074`,`FR-050`,`SC-029`,`SC-030`; no claim |
| **Ed-Fi Alliance** | https://www.ed-fi.org | **[Unverified official in pass; 1EdTech notes collaboration]** | Student data exchange | `FR-074`,`FR-050`,`SC-029`,`SC-030`,`OQ-005`; no claim |
| **Moodle** (LMS) | https://moodle.org | **[Verified name on 1EdTech; not independently fetched]** | LMS | `FR-074`,`FR-050`,`SC-029`,`SC-030`; **not ERP**; no claim |
| **Parchment** / **National Student Clearinghouse** | parchment.com / studentclearinghouse.org | **[names on 1EdTech; not independently fetched; Unverified]** | Credential exchange | education §3.2; `FR-074`,`SC-029`,`SC-030`; no claim |
| **FERPA** (US student records) | https://www2.ed.gov/policy/gen/guid/fpco/ferpa/index.html | **[Unverified official in pass]** | Student privacy (US) | `NFR-001–010`,`DR-024–028`,`OQ-015`,`OQ-021`,`SC-034`,`SC-037`; **not assuming applies in Bangladesh**; no claim |
| **COPPA** (US children online privacy) | https://www.ftc.gov | **[Unverified official in pass]** | Minors' data (US) | `NFR-001–010`,`DR-024–028`,`OQ-015`,`OQ-021`,`SC-034`,`SC-037`; **not assuming applies in Bangladesh** |
| **NCTB** | https://nctb.gov.bd | **[Unverified reachability]** | National curriculum/textbooks (Bangladesh) | education §3.2; `SC-034/035`,`GAP-008`,`OQ-018–021`,`SC-037`; no claim |
| **Bangladesh Education Board** | http://bangladesheduboard.gov.bd | **[Unverified reachability]** | Board exams/results (Bangladesh) | education §3.2; `SC-034/035`,`GAP-008`,`OQ-018–021`,`SC-037`; no claim |
| **UGC** | https://www.ugc.gov.bd | **[Verified reachable; content not extracted]** | University regulation (Bangladesh) | education §3.2; `SC-034/035`,`GAP-008`,`OQ-018–021`,`SC-037`; no claim |
| **Ministry of Education** | (official; not fetched) | **[Unverified]** | National education policy (Bangladesh) | `SC-034/035`,`GAP-008`,`OQ-018–021`,`SC-037`; no claim |
| **IFRS for SMEs / local GAAP / IPSAS** | https://www.ifrs.org / https://www.ipsas.org | **[Verified IFRS; IPSAS Unverified content]** | Institutional accounting | `FR-041`,`OQ-019`,`SC-034`,`SC-036`,`GAP-008`; no claim; not chosen |

### 10.4 Retail and Trading

| Standard / regulator | Official URL | Verified? | Coverage | Mapping |
|---|---|---|---|---|
| **GS1** | https://www.gs1.org | **[Unverified content; blocked 403]** | GTIN/EAN; trade-item data; barcodes | `FR-043`,`FR-074`,`SC-029`,`SC-030`,`FR-049–052`,`FR-050`, retail §3.3; no claim; no protocol |
| **PCI DSS** | https://www.pcisecuritystandards.org | **[Verified]** | Payment-card security | `SRS §4.5`,`FR-072–076`,`SC-020`,`SC-022`,`SC-029`,`SC-037`; **no PCI claim; no raw card storage**; `SRS §4.5.3` |
| **UN/EDIFACT / UN CEFACT** | https://unece.org | **[Unverified official in pass]** | Trade data exchange | `FR-074`,`SC-029`,`SC-030`, retail trading; no protocol |
| **ISO 20022** | https://www.iso.org | **[Unverified]** | Payment messaging | `FR-074`,`SC-029`,`SC-030`; no connector |
| **Bangladesh NBR + eFDMS + BSW + Customs** | https://nbr.gov.bd / https://bangladeshcustoms.gov.bd | **[Verified]** | Bangladesh VAT + fiscal + customs + Single Window | `SC-034/035/037`,`NFR-039`,`FR-077–081`,`FR-072–076`,`SC-029`,`GAP-004`,`GAP-008`,`OQ-019`,`OQ-021`,`SC-034`; no rate; no claim |
| **Bangladesh Bank payment systems** | https://www.bb.org.bd | **[Verified name; PSPs Unverified; no PCI claim]** | Banking; MFS; payment platforms; FX | `FR-072–076`,`FR-074`,`SC-029`,`SC-030`,`SC-037`,`OQ-005`,`OQ-021`; **no PSP chosen** |
| **BSTI** | https://www.bsti.gov.bd | **[Unverified reachability]** | Product standards | `SC-034`,`SC-037`,`OQ-021`; no claim |
| **Bangladesh Consumer Protection Act, 2009** | (official; not fetched) | **[Unverified]** | Consumer rights (Bangladesh) | `SC-034`,`SC-037`,`OQ-021`,`FR-051`,`SC-014`; no claim |
| **Bangladesh E-commerce Rules, 2021** | (Ministry of Commerce; not fetched) | **[Unverified]** | E-commerce (Bangladesh) | `FR-072–076`,`SC-034`,`SC-037`,`OQ-021`, retail §3.3; no claim |
| **ISO 9001** | https://www.iso.org | **[Unverified reachability]** | Quality | `FR-051`,`SC-022`,`SC-037`; no claim |

### 10.5 NGO and Non-profit

| Standard / regulator | Official URL | Verified? | Coverage | Mapping |
|---|---|---|---|---|
| **IPSAS** | https://www.ipsas.org | **[Unverified content]** | Public-sector/non-profit accounting | `FR-041`,`OQ-019`,`SC-034`,`SC-036`,`GAP-008`, NGO §3.4; no claim |
| **FASB ASC 958** (not-for-profit) | https://www.fasb.org | **[Unverified]** | US nonprofit accounting | `FR-041`,`OQ-019`,`SC-034`,`SC-036`, NGO §3.4; no claim; not necessarily applicable |
| **GASB** | https://www.gasb.org | **[Unverified]** | US public-sector accounting | `OQ-019`,`SC-034`,`SC-036`, NGO §3.4; no claim |
| **IFRS for SMEs** (+ optional for some NGOs) | https://www.ifrs.org | **[Verified IFRS site]** | SME/nonprofit-context accounting | `FR-041`,`OQ-019`,`SC-034`,`SC-036`, NGO §3.4; no claim; no choice |
| **IATI** (International Aid Transparency Initiative) | https://iatistandard.org | **[Unverified official in pass]** | Aid transparency data | `FR-072–076`,`FR-074`,`FR-058–061`,`SC-029`,`SC-030`,`OQ-005`, NGO §3.4; no claim; no new requirement |
| **GRI** sustainability reporting | https://www.globalreporting.org | **[Unverified official in pass]** | Sustainability reporting | `FR-058–061`,`FR-046`,`OQ-019`,`SC-037`, NGO §3.4; no claim |
| **UN SDGs** | https://sdgs.un.org | **[Unverified official in pass]** | Development goals framing | NGO §3.4 `FR-058–061`,`FR-046`,`SC-034`; no claim; not a reporting standard requirement |
| **FATF** | https://www.fatf-gafi.org | **[Verified link on BFIU]** | AML/CFT; sanctions lists | `FR-058`,`SC-022`,`SC-034`,`OQ-021`,`SC-037`, NGO §3.4; no claim |
| **US 990** (nonprofit tax) | irs.gov | **[Unverified official in pass]** | US nonprofit reporting | `FR-058`,`OQ-019`,`SC-034`,`SC-036`, NGO §3.4; **not Bangladesh**; no claim |
| **UK Charity Commission** | gov.uk | **[Unverified official in pass]** | UK charity regulation/reporting | `OQ-019`,`SC-034`,`SC-036`,`SC-037`, NGO §3.4; **not Bangladesh**; no claim |
| **NGOAB + NGO Ordinance 1961** | (official; **site not reachable**) | **[Unverified]** | Bangladesh NGO registration/funding | NGO §3.4; `SC-034/035`,`GAP-008`,`OQ-018–021`,`SC-037`; no claim |
| **Bangladesh Income Tax Act 2023 + Gift Tax Act 1990 + NBR** | https://nbr.gov.bd | **[Verified names; NGO exemption Unverified; content not parsed]** | Bangladesh NGO tax | `FR-041`,`SC-034/035`,`GAP-008`,`OQ-019`,`OQ-021`,`SC-037`, NGO §3.4; no exemption asserted |
| **BFIU AML/CFT** | https://www.bfiu.org.bd | **[Verified]** | AML/CFT; STR/SAR/CTR; sanctions | `SC-022`,`SC-034`,`OQ-021`,`SC-037`,`FR-058`,`SC-029`, NGO §3.4; no claim |
| **Bangladesh Bank FX/remittance** | https://www.bb.org.bd | **[Verified site; specific NGO rule Unverified]** | Inbound/outbound funding remittance | `FR-077–081`,`FR-072–076`,`SC-034`,`OQ-019`,`OQ-021`,`SC-037`, NGO §3.4; no claim |

### 10.6 Healthcare

| Standard / regulator | Official URL | Verified? | Coverage | Mapping |
|---|---|---|---|---|
| **HL7 International** | https://www.hl7.org | **[Verified]** | Health-data interoperability; **V2, V3, CDA, FHIR**; ANSI/ISO | `FR-072–076`,`FR-074`,`FR-050`,`FR-049–052`,`DR-058–061`,`SC-029`,`SC-030`,`SC-022`,`SC-037`, healthcare §3.5; **no claim; no connector** |
| **HL7 FHIR** | http://hl7.org/fhir/ | **[Verified]** **R5 v5.0.0**; CC0 | Clinical/admin/financial resources; REST; profiling; **Consent/Provenance/AuditEvent**; **terminology**; security | `FR-072–076`,`FR-074`,`FR-050`,`DR-058–061`,`SC-029`,`SC-030`,`FR-059`,`FR-065–068`,`NFR-001`,`SC-022`,`SC-037`, healthcare §3.5; **no Bangladesh FHIR IG asserted; no claim; no connector** |
| **DICOM** | https://www.dicomstandard.org | **[Unverified official in pass]** | Medical imaging | `FR-074`,`FR-050`,`SC-029`,`SC-030`, healthcare §3.5; no claim; no connector |
| **ICD-10 / ICD-11** (WHO) | https://icd.who.int | **[Unverified reachability]** | Diagnosis classification | `FR-074`,`FR-046`,`FR-058`,`SC-029`,`SC-030`,`OQ-020`,`SC-037`, healthcare §3.5; **no terminology choice; no claim** |
| **SNOMED CT** | https://www.snomed.org | **[Unverified official in pass]** | Clinical terminology | `FR-074`,`SC-029`,`SC-030`,`SC-037`, healthcare §3.5; no claim |
| **LOINC** | https://loinc.org | **[Unverified official in pass]** | Lab/observation codes | `FR-074`,`SC-029`,`SC-030`,`SC-037`, healthcare §3.5; no claim |
| **HIPAA** (US) | https://www.hhs.gov/hipaa | **[Unverified official in pass]** | US protected health info + security | `NFR-001–010`,`DR-024–028`,`FR-059`,`FR-065–068`,`OQ-015`,`OQ-021`,`SC-034`,`SC-037`, healthcare §3.5; **not assuming applies in Bangladesh; no claim** |
| **HITECH** (US) | https://www.hhs.gov | **[Unverified]** | US health IT + breach rules | `NFR-001–010`,`OQ-015`,`SC-037`, healthcare §3.5; **not Bangladesh; no claim** |
| **GDPR + eHealth** (EU) | https://eur-lex.europa.eu | **[Unverified official in pass]** | EU data protection incl. health | `NFR-001–010`,`DR-024–028`,`OQ-015`,`OQ-021`,`SC-034`,`SC-037`, healthcare §3.5; **not necessarily Bangladesh; no claim** |
| **ISO 13485** medical devices | https://www.iso.org | **[Unverified reachability]** | Medical-device QMS | `FR-051`,`SC-022`,`SC-037`,`OQ-021`, healthcare §3.5; no claim |
| **FDA 21 CFR Part 820 / Part 11** (US medical device / e-records) | https://www.accessdata.fda.gov | **[Unverified official in pass]** | US device QS + e-records | `FR-065–068`,`SC-022`,`SC-037`,`OQ-021`, healthcare §3.5; **not Bangladesh; no claim** |
| **EU MDR / IVDR** | https://eur-lex.europa.eu | **[Unverified official in pass]** | EU medical/IVD device | `FR-051`,`SC-022`,`SC-037`,`OQ-021`, healthcare §3.5; **not Bangladesh; no claim** |
| **GMP + ICH + GDP + serialization + 21 CFR Part 11** (pharma) | https://www.ich.org / https://www.fda.gov | **[Unverified official in pass]** | Pharmaceutical manufacturing + e-records | `FR-043`,`FR-051`,`SC-022`,`SC-034`,`SC-037`,`OQ-019`,`OQ-021`, healthcare §3.5; **no claim** |
| **MOHFW / DGHS** | https://mohfw.gov.bd / https://dghs.gov.bd | **[Verified]** | Bangladesh health policy + programs; digital health; DHIS2; vaccination; facility registry; e-appointment; eVLMIS; national digital health platform | `FR-072–076`,`FR-074`,`FR-058–061`,`SC-029`,`SC-030`,`SC-034/035`,`GAP-008`,`OQ-018–021`,`SC-037`, healthcare §3.5; **no legal text; no connector; no claim** |
| **BMDC** | https://bmdc.org.bd | **[Unverified content; 403]** | Bangladesh medical/dental practice regulation | `SC-034`,`GAP-008`,`OQ-021`,`SC-037`, healthcare §3.5; no claim |
| **DGDA** | https://www.dgda.gov.bd | **[Unverified reachability; name on BSW list verified]** | Bangladesh drug administration; pharma; pharmacy; GMP; controlled substances | `FR-043`,`FR-051`,`SC-029`,`SC-034`,`GAP-008`,`OQ-021`,`SC-037`, healthcare §3.5; no claim; no connector |
| **BSTI** (medical devices/health standards context) | https://www.bsti.gov.bd | **[Unverified reachability]** | Standards/certification | `SC-034`,`SC-037`,`OQ-021`, healthcare §3.5; no claim |
| **DHIS2** | https://dhis2.org | **[Verified name; **specific instance** https://centraldhis.mohfw.gov.bd etc **[Verified on DGHS]**; https://dhis2.org/who-dq/ **[Verified link]**]** | Public-health MIS; tracker; surveillance | `FR-072–076`,`FR-074`,`FR-058–061`,`SC-029`,`SC-030`,`SC-037`,`OQ-005`, healthcare §3.5; **integration not committed; no claim** |
| Bangladesh patient-data law | (not fetched) | **[Unverified]** | Bangladesh patient privacy | `NFR-001–010`,`DR-024–028`,`OQ-015`,`OQ-021`,`SC-034`,`SC-037`,`GAP-008`, healthcare §3.5; **not claiming** |

### 10.7 Services and Corporate

| Standard | Official URL | Verified? | Coverage | Mapping |
|---|---|---|---|---|
| **IFRS 15** revenue recognition | https://www.ifrs.org | **[Verified IFRS site; IFRS-15 page not fetched; name known]** | Revenue | `FR-041`,`FR-044`,`OQ-019`,`GAP-004`,`SC-034`,`SC-036`,`NFR-039`,`SC-037`,`FR-077–081`, services §3.6; **no claim; no choice** |
| **ISO 9001** | https://www.iso.org | **[Unverified reachability]** | Quality | `FR-051`,`SC-022`,`SC-037`; no claim |
| **ITIL** | https://www.peoplecert.org / official | **[Unverified official in pass]** | Service management | services §3.6 `FR-049–052`,`FR-050`,`FR-054`,`SC-037`; **not a requirement; no claim** |
| **PMBOK / PMI** | https://www.pmi.org | **[Unverified official in pass]** | Project management | services §3.6 `FR-054`,SRS §7.3 Project Manager,`FR-049–052`,`SC-037`; **not a requirement**; no claim |
| **Bangladesh NBR + RJSC + labor** | https://nbr.gov.bd / RJSC / https://mole.gov.bd | **[Verified NBR/MOLE; RJSC Unverified]** | Bangladesh tax + corporate + labor | `SC-034/035`,`GAP-008`,`OQ-018–021`,`FR-041/042`,`SC-037`, services §3.6; no claim |

### 10.8 General Business

**[Inferred + Verified mapping]** No industry-specific standard required; baseline = common-core standards in §10.1 + Bangladesh baseline in §8 + international baseline in §9; `FR-053–057`,`BR-012`; no claim.

### 10.9 Reconciliation with read-only prior research (not re-verified here)

**[Verified read-only background in `research/tryton/TRYTON-CAPABILITY-RESEARCH.md`, **not** re-verified in this pass; **not** asserting current Tryton module availability; not module planning]** Tryton `account*` base; **no verified Bangladesh pack**; **no verified payroll**; **no verified full CRM/audit**; **no verified industry modules**; **no verified localization pack**; `SC-004/005`,`SC-034/035/036/037`,`OQ-007`,`OQ-019`,`GAP-001`,`GAP-004`,`GAP-008`,`SC-033`. Read-only background `research/graphify/...` not used for industry claims; **Graphify not run**; `SC-032/033`,`OQ-011`. This document **adds no Tryton capability claim** and **does not** re-decide `SRS §3.18`, `OQ-007`, or `ADR-003`.

---

## 11. Mapping to existing BRD / SRS / RTM IDs

**[Verified]** All IDs below exist in frozen Version 0.2; **no new IDs**; **no re-statusing**; **no requirement changes**. "Research support" = this document informs the existing gap; it does **not** close it.

### 11.1 Business objectives & business requirements

- **BO-001..BO-007** (esp. **BO-002 multi-industry**, **BO-007 Bangladesh-first + international**, **BO-004 data protection**, **BO-006 extensibility**, **BO-003 SaaS**) — supported as research context; no change.
- **BR-001** multi-independent customers; **BR-002** multiple industries **[RTM Partially Mapped]**; **BR-003** reusable common core; **BR-004** industry-specific modules; **BR-005** optional module activation; **BR-006** tenant isolation; **BR-007** RBAC; **BR-008** subscription (not industry research; unchanged; GAP-002 Resolved + OQ-002); **BR-009** configurable workflows (GAP-003 Resolved); **BR-010** multi-currency (GAP-004 Partially Resolved + OQ-019); **BR-011** languages; **BR-012** customer-specific customization (GAP-005 Partially Resolved + OQ-004); **BR-013** reporting (GAP-006 + DR-054–057); **BR-014** external integrations (GAP-007 + DR-058–061 + OQ-005); **BR-015** international localization (GAP-008 Partially Resolved + OQ-018–021). **No status change.**
- **BRule-001..BRule-007** esp. **BRule-003 industry packages configurable; not separate incompatible products**, **BRule-004 module dependencies**, **BRule-007 customization safety**; **BRule-006 financial integrity**. No change.

### 11.2 Functional requirements

- Industry: **FR-008** industry selection; **FR-031** industry packages↔modules; **FR-049** separately configurable industry modules; **FR-050** integrate with common core; **FR-051** own rules/permissions; **FR-052** addable later; **FR-030–FR-035** module registry/activation/dependency/entitlement; **FR-036–FR-040** subscription (not industry; unchanged).
- Common core mapped: **FR-016–FR-025**; **FR-026–FR-029**; **FR-041–FR-048**; **FR-053–FR-057**; **FR-058–FR-061**; **FR-062–FR-064**; **FR-065–FR-068**; **FR-069–FR-071**; **FR-072–FR-076**; **FR-077–FR-081**; **FR-011–FR-015**; **FR-001–FR-010**.
- Acceptance (existing): **AC-016–AC-018** industry/module access+integrity; **AC-018**; **AC-038–AC-042** common core; **AC-019/AC-029/AC-036/AC-037** reporting/customization; **AC-032–AC-035** integrations; **AC-048–AC-051** currency; **AC-052–AC-055** localization; **AC-056–AC-060** workflow; **AC-011–AC-015** auth; **AC-006–AC-010** isolation; **AC-001–AC-004** provisioning. No new AC.

### 11.3 Non-functional / data / roles / constraints

- **NFR-001–NFR-050** relevant esp. **NFR-001/002/009** security; **NFR-007** audit; **NFR-026–030** modularity; **NFR-036–040** i18n/money; **NFR-037/039**; **NFR-038** timezone; **NFR-011/014** perf; **NFR-041–046** backup; **NFR-047–050** observability. No change.
- **DR-010/DR-043** extensibility; **DR-014–023** integrity; **DR-024–033** security/retention; **DR-040–043** formatting/localization; **DR-044–049** RBAC data; **DR-050–053** workflow; **DR-054–057** reporting; **DR-058–061** integration; **DR-062** exchange rate; **DR-001–013** tenant; **DR-015/016** multi-org. No change. (**No database design.**)
- **RP-001–RP-030** esp. **RP-006** custom roles; **RP-009–014** tenant scope; **RP-015–018** module; **RP-019–022** approval; **RP-021** separation of duties; **RP-023–026** temporary support; **RP-027–030**; role templates not approved (**SRS §7.11.6**). No change. SRS §7.3 role names restated as examples (**Production Manager, Project Manager, Sales Manager, Purchase Manager, Inventory Manager, Finance Manager, Accountant, HR Manager, Auditor, Employee** etc.).
- **SC-001–SC-041** esp. **SC-014** three layers; **SC-015/OQ-006 ADR-003 Proposed not decided**; **SC-029–033** integrations; **SC-034–SC-037** legal/Bangladesh/no-claim; **SC-004/005**; **SC-007–012**; **SC-018–021**. No change.
- **OQ-001–OQ-025** esp. **OQ-001** first-release industry/segment; **OQ-004** customization boundaries; **OQ-005** essential integrations; **OQ-007** Tryton version/modules; **OQ-015** retention/privacy; **OQ-018–OQ-021** countries/tax/payroll/legal/obligations; **OQ-019** country-specific tax/accounting/payroll/reporting; **OQ-020** languages/currencies/calendars/timezones; **OQ-021** legal/privacy/security/industry obligations; **OQ-002** subscription vocabulary (unchanged). No change.

### 11.4 Existing gaps referenced (unchanged)

- **GAP-001 Industry-specific Requirements (BR-002, BR-004): Open** — this research feeds it; **not closed**; no industry package; no module requirement spec; `SRS §11.2.4` governance; no new IDs.
- **GAP-004 Multi-Currency (BR-010): Partially Resolved** — no exchange-rate/rounding/accounting policy invented; `OQ-019`; `FR-077–081`; `DR-062`; `AC-048–051`; **not re-statused**.
- **GAP-005 Customer Customization (BR-012): Partially Resolved**; **GAP-006** reporting Partially Resolved; **GAP-007** integrations Partially Resolved; **GAP-008 International Localization (BR-015): Partially Resolved** (country-specific needs research; Bangladesh + international validate; **not re-statused**); **GAP-003** Resolved; **GAP-002** Resolved; **DR-GAP-001..004** Resolved; **AC-GAP-001..003** Resolved; **AC-GAP-004** Partially Resolved. Unchanged.
- **RTM §8 "Industry-specific validation: Pending"; "Regional localization validation: Pending"; "Product Owner approval: Pending"** — consistent; not modified.

---

## 12. Common vs industry-specific findings (summary)

**[Verified mapping + Proposed classification; no new IDs]**

**Common (handled by common ERP modules; §4.1, §5):** tenant/SaaS; org; accounting; HR (common-core scope); inventory; sales; purchasing; reporting; documents; notifications; audit; workflows; RBAC; localization; multi-currency; integrations; customization baseline; security/data. No industry re-derivation needed. **[frozen Verified + Inferred sufficiency.]**

**Industry-specific (need industry-specific modules; §4.2, §6; `FR-049–052`; not new requirements; not module boundaries):**
- **Manufacturing:** BOM/routing/WIP/MRP/QC/traceability/maintenance/costing/subcontracting; RMG specifics.
- **Education:** SIS/admissions/scheduling/grading/exams/transcripts/certificates/aid/grants/accreditation; LMS interop.
- **Retail/Trading:** POS/barcode/pricing/promotions/returns/cash/replenishment/omnichannel; trading LC/settlement.
- **NGO/Non-profit:** fund accounting/grants/donor/beneficiary/M&E/volunteer/membership/restricted.
- **Healthcare:** clinical/pharmacy/claims/HIS-interop/public-health; pharma GMP; **domain-specific research before implementation; no claim.**
- **Services/Corporate:** project/time/expense/billing/SLA/recurring/case; corporate shared services + consolidation.
- **General Business:** no industry-specific layer required.
- **Cross-cutting Bangladesh/localization layer (research; not module; `GAP-008`,`SC-034/035`,`OQ-018–021`,`NFR-039`,`SC-036`):** NBR VAT/income-tax + acts + VAT instruction + eFDMS/EFDMS names; customs + BSW + ASYCUDA WORLD + AEO + bonded; Bangladesh Bank + BFIU + FX; MOLE labor + OSH + minimum-wage + DIFE/LIMA/LIMS; BSTI; industry associations; Bangladesh digital health; Bangladesh education/UGC/NCTB names; NGOAB name; myGov; **not a compliance claim**; **not re-statused**. 

**Customer-specific (third layer; §4.3, §7; `FR-053–057`,`BR-012`,`GAP-005`,`OQ-004`,`FR-056/057`,`BRule-007`,`DR-043`,`AC-036`,`FR-055/060`,`RP-*`; not new requirements):** custom fields; custom workflows/approvals; custom reports; extra business rules; customer-specific integrations; specialized extensions; per-customer localization; industry+customer combinations; **without separate incompatible products** (`BRule-003`,`SC-014`); security retained.

**[Inferred]** Manufacturing/Healthcare/NGO/Education have deeper regulatory + domain layers than Services/General Business; Retail/Trading mixes deep inventory + payments; **none redefines common core**; Healthcare + NGO + Manufacturing carry the strongest compliance flags (not approved; `SC-034/037`,`GAP-008`,`OQ-021`,`SC-014`; Healthcare domain research required per Product Vision).

---

## 13. Gaps, assumptions, dependencies, unresolved questions, missing research areas

**Nothing here changes the frozen requirements** (`SRS §11.2.4`; `RTM §7`; `SRS §13.4`; baseline record §4; no new IDs; no new requirements; no re-statusing; no scope approval).

### 13.1 Verified gap anchors in frozen baseline (unchanged; restated for traceability)

- **GAP-001** Industry-specific Requirements (BR-002, BR-004) **Open**; **not closed by this research**; needs stakeholder validation + separate governed requirement specifications later; no package; no module. 
- **GAP-004** Multi-Currency Partially Resolved + `OQ-019`; no policy invented. 
- **GAP-005** Customer Customization Partially Resolved + `OQ-004`. 
- **GAP-006** Reporting Partially Resolved. 
- **GAP-007** Integrations Partially Resolved + `OQ-005`. 
- **GAP-008** International Localization Partially Resolved + `OQ-018–021` + `SC-034/035/036/037`; **not re-statused**. 
- **OQ-001** which industries/segments first **Open**; **OQ-004/005/015/018/019/020/021** **Open**; **OQ-007** Tryton **Open**; **OQ-002** unchanged. RTM industry/regional validation **Pending**; PO approval **Pending**.

### 13.2 Assumptions made in this research (labeled; not approved)

- **[Assumed]** Frozen requirement text is accurate as read; Version 0.2 baseline is authoritative input; no change is proposed to it.
- **[Assumed]** "Common vs industry vs customer" classification reflects **research structure**, not Tryton module reality or approved package boundaries (`FR-049–052`,`SC-014`,`BRule-003`,`BRule-007`,`SRS §3.18`,`OQ-007`, no module planning).
- **[Assumed]** Bangladesh is initial market (`Product Vision §8`,`SC-035`); international not assumed identical (`SC-036`); **nothing approves any country set** (`OQ-018`,`OQ-020`).
- **[Assumed]** No clinical safety, regulatory, tax, or compliance requirement is **satisfied** by this research; no new requirement is created; `SC-037`.
- **[Unverified]** General industry process descriptions are domain-knowledge **[Inferred]**, not verified per-industry against an official per-industry source in this pass (web search unavailable; see §17).
- **[Assumed]** Official names/URLs recorded were current at research date (2026-11-30) but **must be re-verified** before implementation; legal text not parsed.

### 13.3 Dependencies

- Common core before industry layers (`FR-041–048`,`FR-049–052`,`FR-050`,`FR-030–035`,`BRule-004`,`SC-014`,`SRS §11.3.4`).
- Existing tenant/security model (ADR-001/ADR-002; `SC-007–012`,`SC-018–021`,`RP-*`,`NFR-*`,`DR-*`); **not** re-deciding `ADR-003`; **not** module planning.
- Localization + legal validation (`SC-034`,`SC-035`,`SC-036`,`SC-037`,`GAP-008`,`OQ-018–021`,`OQ-019`,`NFR-039`,`AC-052–055`,`AC-054`,`FR-077–081`; Bangladesh §8).
- Tryton capability research read-only; `SRS §3.18`,`OQ-007`,`SC-004`,`SC-005`; **no install; not re-verified**; no module claim.
- Customer/stakeholder discovery & Product Owner approval (`SRS §13`,`RTM §7`,baseline; `OQ-001`,`OQ-004`,`OQ-021`; `SC-022`,`SC-034`,`SC-037`,`SRS §11.2.4`); **not done**.
- Integration provider selection **not** done (`OQ-005`,`SRS §4.5`,`FR-072–076`,`SC-029–033`); **not** `ADR-003`.

### 13.4 Unresolved questions (research; **not** creating OQ IDs; mapping to existing OQs)

- Which industry/segment first & package contents? → **OQ-001**; `BRD §13`; `FR-031`; `BR-004`; no decision.
- Exact industry workflows/roles/acceptance per industry → **GAP-001**; `SRS §3.10`,`SRS §7.11.6`,`RTM §4`; stakeholder validation; no new IDs.
- Country list & localization priorities → **OQ-018**,**OQ-020**; `SC-035/036`,`GAP-008`.
- Country-specific tax/accounting/payroll/reporting → **OQ-019**; `SC-034`,`GAP-004`,`GAP-008`,`NFR-039`,`SC-037`; no claim; no rate restated.
- Legal/privacy/security/industry obligations per market → **OQ-021**; `SC-034`,`SC-022`,`OQ-015`,`SC-037`.
- Data retention/export/deletion/privacy → **OQ-015**; `DR-029–033`,`SC-034`,`SC-037`.
- Customization boundaries → **OQ-004**; `FR-053–057`,`GAP-005`,`BRule-007`,`FR-056`,`FR-057`.
- Essential integrations → **OQ-005**; `FR-072–076`,`GAP-007`,`BR-014`,`SC-029–033`; provider not chosen.
- Tryton version/modules → **OQ-007**; `SC-004/005`,`SRS §3.18`,`SC-032/033`,`OQ-011`,`SC-014`; **no install**; no module asserted.
- App server `ADR-003` → **OQ-006**; **not decided**; `SC-015`. (Not touched.)
- HR/payroll depth → `FR-042`; read-only Tryton note no verified payroll; no new requirement; not re-verified. 
- PCI/payment handling → `SRS §4.5`,`FR-072–076`,`SC-020/022`,`SC-037`,`OQ-005`,`OQ-021`; PCI verified name; **no PCI claim; no PSP**. 
- Bangladesh digital health / education / NGO / fiscal-device legal force → `SC-034/035`,`OQ-018–021`,`SC-037`,`GAP-008`,`OQ-015`; **unverified**.
- Bangladesh-specific patient-data law status → `OQ-015/021`,`SC-034`,`SC-037`,`GAP-008`,`NFR-*`,`DR-024–028`; **not verified**.
- Accounting framework per industry (IFRS/GAAP/IPSAS/ASC 958/NBR) → `OQ-019`,`SC-034/036`,`GAP-004`,`GAP-008`,`BR-010`; **not chosen**.
- Clinical/domain validation for healthcare; not clinical-certified; `SC-037`,`OQ-021`,`OQ-015`,`GAP-008`, Product Vision §4.4/§5.2/§12. 
- Industry packaging vs `FR-052`/`FR-057`,`BRule-003`,`SC-014`,`ADR-001` hybrid onboarding (accepted) but packaging **not** decided. 
- No new IDs anywhere; `SRS §11.2.4.5`,`SRS §11.2.4.2`,`RTM §2`,`RTM §7`.

### 13.5 Missing research areas (identified; **not** changing frozen requirements; no new IDs) **[Proposed]**

**Industry deep-dives not completed in this pass:** per-industry official-source verification of workflows; per-industry stakeholder/customer interviews; per-industry acceptance scenarios (`SRS §10`,`RTM GAP-001`); per-industry Tryton module availability (`OQ-007`,`SRS §3.18`,`SC-004/005`, no install); per-industry role-permission matrix (`RP-*`,`SRS §7.11.6`,"detailed role-permission matrix maintained separately"); per-industry reporting definitions; per-industry integration specifics; per-industry data-model **research** (not design; `DR-*`,`SRS §6.15`, no DB design); per-industry localization + legal (`OQ-018–021`,`SC-034`,`GAP-008`,`SC-037`); RMG sub-research; healthcare **domain-specific research before implementation** (Product Vision); **Bangladesh-specific regulatory research track** (`SC-034/035`,`GAP-008`,`OQ-018–021`,`SC-037`,`OQ-019`,`OQ-015`,`GAP-004`): current statutes/SROs; NBR; customs; labor; environment; BSTI; NGOAB; MOHFW/DGHS/BMDC/DGDA; education board/UGC/NCTB; data-privacy law status; accounting framework; payment; procurement; accreditation; public-health reporting; **fetch PDFs + official reachable sites + counsel review**; **no compliance claim**; **international regulatory track** (`SC-036`,`GAP-008`,`OQ-018–021`); **industry standards adoption research** (not claims); **customer discovery** (`SRS §13.2`,`BRD §3` "problems must be validated"); **no changes to six-phase roadmap**; **no module planning**; **no new requirement**; **no `ADR-003`**; **no install**; **no Graphify**.

---

## 14. Sources and official URLs

**[Verified in this pass — fetched successfully §16; names+links; legal text/rate not restated; no compliance claim]** (Bangladesh `.gov.bd` + international standards):

**Bangladesh — NBR/Customs/Finance/AML/Labor/Health/Education/NGO/Standards/eGov + industry association:**
1. NBR https://nbr.gov.bd
2. NBR VAT Acts https://nbr.gov.bd/regulations/acts/vat-acts/eng — Value Added Tax Act 1991 (https://nbr.gov.bd/uploads/acts/5.pdf); Value Added Tax & Supplementary Duty Act 2012 (https://nbr.gov.bd/uploads/acts/6.pdf; https://nbr.gov.bd/uploads/acts/18.pdf; Bangla); Development Surcharge & Levy Act 2015 (https://nbr.gov.bd/uploads/acts/26.pdf); VAT Instruction 2026-27 (PDF link, not parsed); VAT Rules/SROs/GOs (links)
3. NBR Income Tax Acts https://nbr.gov.bd/regulations/acts/income-tax-acts/eng — Income Tax Act 2023 (https://nbr.gov.bd/uploads/acts/Income_tax_act_2023.pdf; https://nbr.gov.bd/uploads/acts/Income_Tax_act.pdf; authentic-English SRO-404 PDF; amendments 59/2025,52/2025 seen; not parsed); Gift Tax Act 1990 (https://nbr.gov.bd/uploads/acts/22.pdf); Travel Tax Act 2003 (https://nbr.gov.bd/uploads/acts/23.pdf); IT Ordinance 1984 (older; https://nbr.gov.bd/uploads/acts/25.pdf); income-tax guidelines 2026-27 (PDF link); rules/SROs/GOs
4. NBR e-TIN https://secure.incometax.gov.bd/TINHome ; e-TDS https://etds.gov.bd ; e-Return/eFiling https://etaxnbr.gov.bd ; e-Tax Service https://ticket.etaxnbr.gov.bd ; Return Verify/PSR https://etaxnbr.gov.bd/#/submission-verification
5. NBR VAT registration https://vat.gov.bd (eBIN/eVAT; 13-digit BIN; 9-digit BIN; TIN; 2026 school-bus exemption press note on NBR home; note "electric school bus" item linked from NBR press note: https://nbr.gov.bd/uploads/news-scroller/Press_Release_School_Bus.pdf **[name; not parsed]**)
6. NBR ePayment https://nbr.sblesheba.com ; a-Chalan https://ibas.finance.gov.bd ; eTCC https://tcc.nbr.gov.bd
7. NBR EFDMS https://nbr.gov.bd `EFDMS`; NBR-enlisted software firms https://nbr.gov.bd/nbr-enlisted/eng ; BIN holder list (PDF link, not parsed)
8. NBR Customs https://bangladeshcustoms.gov.bd ; Operative Tariff https://bangladeshcustoms.gov.bd/trade_info/operating_center ; Preferential https://bangladeshcustoms.gov.bd/trade_info/preferential_center(/_ex) ; First Schedule https://nbr.gov.bd/budget/tariff-schedule/eng ; SAPTA/SAFTA ; Customs Clearance ; Insurance Guarantee ; INCOTERMS ; Currency Regulations ; NRB Facilities ; Dangerous Goods ; AEO https://bangladeshcustoms.gov.bd/legislation/authorised_economic_operators + criteria + list ; Customs Act + allied + SROs https://sro.bdcustoms.gov.bd + rules + orders + rulings ; Import/Export ; Bonded Warehouse ; EPZ ; Duty Drawback https://bangladeshcustoms.gov.bd/trade_info/duty_drawback_ti ; Export Incentives ; anti-dumping/countervailing/safeguard ; Money Laundering ; Transfer Pricing ; IPR ; Endangered Species ; Chemical Weapons ; ASYCUDA WORLD http://customs.gov.bd/index.jsf ; CBMS ; **Bangladesh Single Window https://bswnbr.gov.bd** (issuers DOE,DGDA,EPB,DOEX,BNACWC,BEZA,BEPZA verified token; note); National Enquiry Point ; Duty Calculator ; Exchange Rates ; IMPORT EXPORT HUB https://hub.bangladeshcustoms.gov.bd ; e-Auction https://auction.bdcustoms.gov.bd ; BTC http://www.btc.gov.bd ; Bangladesh Trade Portal ; BIDA http://www.boi.gov.bd ; WCO links ; 2026-2027 budget
9. Bangladesh Bank https://www.bb.org.bd ; Payment Systems https://www.bb.org.bd/en/index.php/financialactivity/paysystems ; FX https://www.bb.org.bd/en/index.php/fxmarket/index ; FX Reference Rate https://www.bb.org.bd/en/index.php/econdata/rfrexrate ; Remittances ; Inward Remittance Facilities ; Export Development Fund ; **IFRS 9** https://www.bb.org.bd/en/index.php/financialactivity/ifrs_faq ; BFIU https://www.bfiu.org.bd ; myGov ; Circulars
10. BFIU https://www.bfiu.org.bd — AML/CFT/PF; STR/SAR + CTR; supervision; international; **Money Laundering Prevention Act** + **Anti-Terrorism Act** + rules (names); **FATF** https://www.fatf-gafi.org + black/grey lists https://www.fatf-gafi.org/en/countries/black-and-grey-lists.html ; **APG**; **Egmont**; **UNSC list** https://www.un.org/securitycouncil/content/un-sc-consolidated-list ; domestic sanction list
11. MOLE https://mole.gov.bd ; Department of Labour http://dol.gov.bd ; DIFE http://dife.gov.bd + LIMA https://lima.dife.gov.bd + LIMS http://lims.dife.gov.bd ; Minimum Wage Board http://mwb.portal.gov.bd ; Labour Appeal Tribunal http://lat.portal.gov.bd ; Labour Court ; Bangladesh Labour Welfare Foundation ; Central Fund ; trade-union registration ; myGov ; Green Factory Award ; OSH ; child-labour ; **Bangladesh Labour Act, 2006** (name; text not parsed); garments minimum-wage gazette (name)
12. BGMEA https://bgmea.com.bd ; sustainability ; Responsible Business Hub https://rbh.bgmea.com.bd ; ESG https://esg.bgmea.com.bd ; Open Supply Hub ; member lists ; **compliance statement** (BSCI,WRAP,SMETA,ICS,Higg,GTW,RTM,Join Life,ZDHC,Blue Sign,ISO,OCS,GOTS,Oekotex) ; duty-free EU access. (BKMEA **[Unverified reachability].**)
13. MOHFW https://mohfw.gov.bd ; DGHS https://dghs.gov.bd ; MEFWD https://mefwd.gov.bd ; HSD https://hsd.gov.bd ; national policy ; Digital Health Strategy 2023-2027 ; **Amar Swasthyo / National Digital Health Platform** https://amarswasthyo.mohfw.gov.bd (Health ID) ; e-Appointment https://eappointment.dghs.gov.bd ; **DHIS2** https://centraldhis.mohfw.gov.bd + https://dhis2tracker.dghs.gov.bd + https://communitydhis.mohfw.gov.bd + https://episurveillance.dghs.gov.bd (+links; not all re-fetched; verified presence) ; **eVLMIS** https://evlmis.dghs.gov.bd ; EPI/e-Tracker https://epietracker.dghs.gov.bd ; vaxepi https://vaxepi.gov.bd ; HRIS2 https://hrm.dghs.gov.bd ; facility registry https://facilityregistry.dghs.gov.bd ; organization/geo registry ; biometric ; telemedicine 16263 ; hospital registration ; e-Health standards ; **DHIS2 https://dhis2.org/who-dq/** (name+link). (BMDC 403; DGDA not reachable.)
14. UGC https://www.ugc.gov.bd (reachable; empty extract). (NCTB/MoE/Board/Madrasa/BOU/RJSC/MoCommerce/BSTI/NGOAB/BMDC/DGDA not reachable in this pass → **Unverified**; official names retained.)
15. **myGov** https://www.mygov.bd ; IDP https://idp-v2.live.mygov.bd ; services ; e-ticketing. 
16. Frozen project sources (not web): `AGENTS.md`,`README.md`,`PRODUCT-VISION-AND-SCOPE.md`,BRD,SRS,RTM,baseline record; read-only `research/tryton/...`,`research/graphify/...`,ADR-001/002/003.

**International — verified in this pass:**
17. **IFRS Foundation** https://www.ifrs.org — IASB; IFRS Accounting Standards; **IFRS for SMEs**; **ISSB**; IFRS S1/S2 names; IFRS 9/15/16 names; licensing; "more than 140 jurisdictions". **[Verified.]**
18. **PCI Security Standards Council** https://www.pcisecuritystandards.org — **PCI DSS v4.0.1**; P2PE; etc. **[Verified; no PCI claim.]**
19. **HL7 International** https://www.hl7.org — **V2, V3, CDA, FHIR**; ANSI/ISO; FHIR accelerators. **[Verified.]**
20. **HL7 FHIR** http://hl7.org/fhir/ — **R5 v5.0.0**; CC0; resources; Security/Consent/Provenance/AuditEvent; terminology; profiles; implementation guides registry. **[Verified.]**
21. **1EdTech** https://www.1edtech.org — **LTI Advantage; OneRoster; Edu-API; Caliper; QTI; Common Cartridge; CASE; CLR; Open Badges**; TrustEd Apps; privacy/security rubrics; Ed-Fi collaboration note; Moodle; credentials names. **[Verified.]**
22. **IPSAS** https://www.ipsas.org (reachable; content not extracted). **[Unverified content.]**
23. **FATF** https://www.fatf-gafi.org (link verified on BFIU). **[Verified link.]**
24. **UNSC sanctions** https://www.un.org/securitycouncil/content/un-sc-consolidated-list (link verified on BFIU). **[Verified link.]**

**Official but NOT verified in this pass (names retained; not claiming; re-check before relying) [Unverified]:**
- BSTI https://www.bsti.gov.bd (not reachable); NCTB https://nctb.gov.bd; Bangladesh Education Board http://bangladesheduboard.gov.bd; Bangladesh Madrasa Education Board; Ministry of Education; Bangladesh Open University; National University; Bangladesh Labour Act 2006 statute; NGOAB (+NGO Ordinance 1961); BMDC https://bmdc.org.bd (403); DGDA https://www.dgda.gov.bd; Bangladesh Drug rules; National Formulary; patient-data law; Bangladesh data-security acts names; **E-commerce Rules 2021**; **Consumer Protection Act 2009**; RJSC; Ministry of Commerce; Bangladesh IP Office; Department of Environment; BKMEA; PPP; public procurement; PSPs (incl. named examples); NPSB/IBBL; **Bangladesh Single Window** full list; **ASYCUDA WORLD** interface; AEO connector.
- International not fetched: **GS1** https://www.gs1.org (403); **ISO** https://www.iso.org (403); ISO 9001/14001/45001/27001/13485/20022; IATF 16949; ISO 22400; ISA-95/IEC 62264; **FASB** https://www.fasb.org (403) + ASC 958; GASB; **ICD WHO** https://icd.who.int; SNOMED CT; LOINC; DICOM; SCORM; Ed-Fi; Parchment; NSC; Moodle independent; **HIPAA/HITECH/HHS**; **FDA 21 CFR Part 820/11 + 814**; EU **MDR/IVDR**; **GMP/ICH/GDP**; **GDPR**; CCPA; **US 990**; Charity Commission; **IATI**; GRI; SDGs; **IFRS 15** specific page; **EDIFACT/UN CEFACT**; **ITIL**; **PMBOK/PMI**; **REACH/RoHS/CE/UN GHS/SDS**; **WRAP/BSCI/SMETA/Higg/OCS/GOTS/Oekotex/ZDHC/SA8000** individual sites (names verified on BGMEA; individual not fetched). No claim.

**Research date:** 2026-11-30. **No secrets.** **No third-party reliance.**

---

## 15. Evidence-tier register

**[Verified]** frozen baseline text + exact IDs (§0.3, §11); official sources fetched in pass (§14; §16); official names/links on verified official pages; BGMEA compliance statement; **verified instance/name, not legal force**. **[Inferred]** industry process structure; standards-mapping inference; sufficiency; Bangladesh application; role suggestions; "no industry layer" for General Business; **not** officially verified; must validate. **[Unverified]** blocked/empty/unreachable sites; un-parsed PDFs; un-checked statutes/rates/SROs; clinical/legal/technical details not confirmed; names retained but not verified; nothing relied on as fact. **[Proposed]** classification suggestions (common/industry/customer); research next-steps; validation; gap handling; **no requirement; no ID; no approval; no module; no ADR; no roadmap change; no compliance claim**. (Per finding tags in §3–§10 + §13.5.)

---

## 16. Verification record (exact mechanics; honesty)

- **Tools used:** `read` (frozen docs + `AGENTS.md` + `README.md` + read-only research + ADRs + directory listing), `glob`, `grep`, `shell` (directory inspection; **no** installs; **no** Graphify), `websearch` (**attempted; failed HTTP 402; one 429**), `webfetch` (successful official-page retrievals listed in §14; transport-error/403/unsupported-PDF cases listed in §14 + §8.2 + §17), `write` (single output file).
- **`websearch` unavailable** in this environment; findings rest on direct fetching of **known official URLs** + frozen text. **No third-party content relied on.**
- **Successfully fetched in this pass (official; §14):** NBR (home, VAT acts, income-tax acts, e-TDS/e-Return/e-TIN/e-Tax, vat.gov.bd, ePayment, a-Chalan, tcc, EFDMS, nbr-enlisted, school-bus press note name, customs-under-NBR links, income-tax guideline PDF **link only**, VAT instruction PDF **link only**, act PDF **links only**), Bangladesh Customs (+tariff, BSW, ASYCUDA WORLD name, AEO, SRO, bonded, BSW issuer note, etc.), Bangladesh Bank (+payment systems, FX, remittance, IFRS 9 link, BFIU), BFIU (+FATF/APG/Egmont/UNSC + acts names + sanctions), MOLE (+sub-offices +LIMA/LIMS +names), BGMEA (+sustainability +ESG +compliance statement), MOHFW, DGHS (+digital health +DHIS2 +vaccination +registries +HRIS +e-appointment +Amar Swasthyo +names), MEFWD/HSD name-on-page, myGov, UGC reachable, IFRS Foundation, PCI SSC, HL7, HL7 FHIR, 1EdTech, IPSAS reachable-empty. (Exact list in §14.)
- **Not parsed:** **PDF** (`application/pdf` unsupported); contents of official acts/instructions **not** read; official page **presence ≠ legal force**; no current-law guarantee; no rate/form/schedule restated. 
- **Not verified (blocked/empty/not fetched):** listed §14 last block + §8.2; BMDC 403; GS1/ISO/FASB 403; `www.*` variants failed where bare domain worked; NCTB/NGOAB/DGDA/BSTI/BKMEA/DoE/RJSC/MoCommerce/EducationBoard not reachable in this sandbox.
- **No legal review; no customer/domain expert review; no official per-industry standard document read; no clinical validation.**
- **No frozen file modified; no new file other than this one; no new IDs; no requirement added; no status changed; no ADR-003; no install; no Graphify; no roadmap change; no development.**

---

## 17. Research limitations

- **No web search** in environment (`websearch` HTTP 402/429); reliance on **direct official-URL fetch** + model background; **no guarantee of completeness/currency**. 
- **Several official `.gov.bd` sites unreachable/blocked** (transport error/403/empty) in this sandbox; some `www.` vs bare-domain differences; **not asserted**; must re-check online + counsel. 
- **PDFs/acts/schedules not parsed**; no fetch of PDF; no current rate/exemption/SRO/form restated. 
- **Industry processes are [Inferred]** domain knowledge, not per-industry official verification; **stakeholder validation pending** (`OQ-001`,`GAP-001`,`SRS §13.2`,`BRD §3`,`SRS §13.3`). 
- **No customer interviews; no Bangladesh legal review; no clinical/domain review; no regulator confirmation; no procurement/accreditation review; no official per-industry standard read.** 
- **No Tryton verification in this pass** (read-only background only; **not installed**; `OQ-007`,`SC-004`,`SRS §3.18`,`SC-033`; no module asserted; no ADR-003). **Graphify not run; not installed** (`SC-032/033`,`OQ-011`; not used for industry claims). 
- **Time-boxed single pass; not exhaustive**; names/URLs at 2026-11-30; legislation changes; `SC-036`; `SC-037`. 
- **Bangladesh specifics are pointers, not compliance**; **international standards are comparison references, not requirements**; **no new IDs; no scope; no modules; no roadmap change; research-only**.

---

## 18. Explicit non-actions (compliance with restrictions)

Research only. **No** modification to BRD/SRS/RTM/baseline/frozen docs; **no** new requirements or IDs; **no** re-prioritization or re-statusing; **no** industry scope approval/finalization; **no** industry sequencing; **no** database design; **no** module planning or development; **no** Tryton module assertion; **no** `ADR-003` decision (remains Proposed); **no** ADR change; **no** installation of Tryton or Graphify; **no** Graphify run; **no** six-phase roadmap change; **no** development started; **no** legal/compliance claim; **no** secrets; **single file created** `research/industry-research/INDUSTRY-DOMAIN-RESEARCH.md`. Nothing in §1–§17 overrides the frozen baseline; governed change control (SRS §13.4; RTM §7; SRS §11.2.4; baseline §4; `SC-033`,`SC-034`,`SC-037`,`SC-022`) applies to any later use.

---

**Document end.** Research-only. No requirement, scope, module, ADR, roadmap, or compliance change. Evidence tiers per finding: **[Verified] / [Inferred] / [Unverified] / [Proposed]**.
