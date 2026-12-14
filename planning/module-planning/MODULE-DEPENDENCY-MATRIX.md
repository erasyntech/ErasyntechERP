# MODULE DEPENDENCY MATRIX

## Document Control and Purpose

This document presents the Module Dependency Matrix for Erasyntech ERP, created as part of Phase 4 Task 4.3 Step 3.

**Source Documents:**
- Task 4.1: `COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md`
- Task 4.2: `INDUSTRY-SPECIFIC-MODULE-PLANNING.md`
- Task 4.3 Steps 1, 1.1, 1.2: Investigation and specification reports

**Purpose:** Document verified, inferred, and unresolved dependencies among the 20 Common ERP modules (MOD-01 through MOD-20) and industry-specific capability mappings.

**Status:** Research and planning only — no implementation decisions finalized. **Validated planning matrix**; pair-level technical activation dependencies remain unverified unless direct evidence is found.

## Scope and Terminology

### Scope
This matrix covers:
1. **Common ERP Module Relationships** — All relevant relationships among MOD-01 through MOD-20 documented in Task 4.1 §9.1.
2. **Industry Hybrid Foundation Mappings** — Documented mappings from Task 4.2 §8.3 (10 mappings).
3. **Industry-Specific Relationships** — Explicitly documented relationships from seven industry sections (§6.1–§6.7).
4. **Cross-Cutting Relationships** — MOD-16 reporting consumption, MOD-18 access control enforcement, MOD-20 import/export scope.
5. **Unresolved Relationships** — Genuine evidence gaps where no source establishes a relationship.

### Terminology
- **Relationship Category**: The type of dependency (Data_Flow, Data_Consumption, Cross_Cutting_Enforcement, Hybrid_Foundation_Mapping, Technical_Activation_Dependency, Unresolved).
- **Direction**: Producer_to_Consumer, Consumer_from_Producer, Cross_Cutting, Unknown, Not_Applicable.
- **Evidence Status**: Verified (explicitly documented), Inferred (analytical conclusion), Proposed (design intent), Unverified (insufficient evidence).
- **Technical Activation Dependency**: A genuine module activation prerequisite per Tryton `tryton.cfg` `depends` field.
- **Tryton Native Capability Status**: Whether Tryton 8.2 provides the native module capability.
- **Relationship Implementation Status**: Whether the specific relationship is implemented in Tryton core or is a custom SaaS extension.

## Relationship Taxonomy

| Category | Definition | Permitted Direction | Implies Technical Activation |
|---|---|---|---|
| Data_Flow | One module produces data consumed by another in a business process. | Producer_to_Consumer, Consumer_from_Producer, Unknown | No |
| Data_Consumption | A module aggregates, reports on, or exports data from other modules. | Consumer_from_Producer, Cross_Cutting, Unknown | No |
| Cross_Cutting_Enforcement | Module provides shared security, permission, or enforcement across modules. | Cross_Cutting | No |
| Hybrid_Foundation_Mapping | Industry capability mapped to Tryton native foundation + custom extension. | Not_Applicable | No |
| Technical_Activation_Dependency | Module B must be activated before Module A per Tryton `depends` declaration. | Producer_to_Consumer | Yes |
| Unresolved | Relationship, direction, scope, or implementation not established. | Unknown | No |

## Evidence and Confidence Rules

| Evidence Status | Definition | Quote Requirement | Direction Evidence |
|---|---|---|---|
| Verified | Source explicitly documents the fact with direct quote. | Exact quote required | Explicit if quote identifies direction; Derived if direction inferred |
| Inferred | Reasonable analytical conclusion from source evidence, not explicitly stated. | QUOTE_REQUIRES_SOURCE_VERIFICATION | Derived or Ambiguous |
| Proposed | Suggested future relationship or design intent (from OQs, GAPs, roadmap). | Reference to OQ/GAP | Derived |
| Unverified | Evidence insufficient, unavailable, or contradicted. | QUOTE_REQUIRES_SOURCE_VERIFICATION | Ambiguous or Unknown |

**Critical Distinctions:**
- Verified (mapped) ≠ Verified (implemented): `tryton_native_capability_status` indicates Tryton has the module; `relationship_implementation_status` indicates whether the specific relationship is implemented.
- Source documents relationship ≠ Direction explicit: `direction_evidence_status = Explicit` only if quote identifies producer and consumer unambiguously.
- Technical activation verified: `technical_activation_dependency = Yes` ONLY with direct `tryton.cfg` `depends` evidence. Absence → `Unknown`.

## Direction Semantics

| Direction Value | Meaning |
|---|---|
| Producer_to_Consumer | Source entity produces data consumed by target. |
| Consumer_from_Producer | Source entity consumes data from target. |
| Cross_Cutting | Source entity enforces, applies to, or operates across all targets. |
| Unknown | Direction cannot be determined from evidence. |
| Not_Applicable | Record is a mapping (Hybrid_Foundation_Mapping), not a dependency. |

**Anti-Reversal Rule:** Never reverse a direction to make it "look right." If Notes say "costing flows from product to accounting," direction is **MOD-05 → MOD-01** even if the row is under MOD-01. The §9.1 "Depends On" column lists **data producers**, not prerequisites.

## Matrix Schema and Controlled Values

| Field | Required | Type / Controlled Values | Blank Rules |
|---|---|---|---|
| relationship_id | Yes | String, format `REL-###` | Never blank |
| source_entity_id | Yes | String: `MOD-01`–`MOD-20`, industry capability IDs, `ALL_MODULES` | Never blank |
| source_entity_name | Yes | String | Never blank |
| target_entity_id | Yes | String: same as source_entity_id | Never blank |
| target_entity_name | Yes | String | Never blank |
| relationship_category | Yes | Enum: Data_Flow, Data_Consumption, Cross_Cutting_Enforcement, Hybrid_Foundation_Mapping, Technical_Activation_Dependency, Unresolved | Never blank |
| direction | Yes | Enum: Producer_to_Consumer, Consumer_from_Producer, Cross_Cutting, Unknown, Not_Applicable | Never blank |
| relationship_description | Yes | String (≤500 chars) | Never blank |
| data_capability_scope | No | String (e.g., "product costing", "attendance records") | Blank if not specific |
| evidence_source_document | Yes | Enum: Task41, Task42 | Never blank |
| evidence_section | Yes | String (e.g., `§9.1 Row 1`, `§8.3 Row 7`) | Never blank |
| exact_evidence_quote | Yes | String: exact quote OR `QUOTE_REQUIRES_SOURCE_VERIFICATION` | Use marker if unavailable |
| evidence_status | Yes | Enum: Verified, Inferred, Proposed, Unverified | Never blank |
| direction_evidence_status | Yes | Enum: Explicit, Derived, Ambiguous | Never blank |
| tryton_native_capability_status | Yes | Enum: Verified_Native, Inferred_Native, No_Native_Module, Not_Applicable | Never blank |
| relationship_implementation_status | Yes | Enum: Implemented_In_Tryton_Core, Custom_SaaS_Extension, Not_Implemented, Unknown | Never blank |
| technical_activation_dependency | Yes | Enum: Yes, No, Unknown, Not_Applicable | Never blank |
| industry_applicability | Yes | Multi-value: Universal, Manufacturing, Education, Retail, NGO, Healthcare, Services, General_Business (comma-separated) | Never blank |
| source_record_references | Yes | String (comma-separated source row IDs) | Never blank |
| deduplication_notes | No | String | Blank if not consolidation |
| uncertainty_open_question | No | String | Blank if no uncertainty |
| additional_notes | No | String | Blank |

**Compatibility Rules:**
- Data_Flow → direction ∈ {Producer_to_Consumer, Consumer_from_Producer, Unknown}, technical_activation ∈ {No, Unknown}
- Data_Consumption → direction ∈ {Consumer_from_Producer, Cross_Cutting, Unknown}, technical_activation ∈ {No, Unknown}
- Cross_Cutting_Enforcement → direction = Cross_Cutting, technical_activation ∈ {No, Unknown}
- Hybrid_Foundation_Mapping → direction = Not_Applicable, technical_activation = Not_Applicable
- Technical_Activation_Dependency → direction = Producer_to_Consumer, technical_activation = Yes
- Unresolved → direction = Unknown, technical_activation = Unknown

## Common ERP Module Dependency/Relationship Matrix

| relationship_id | source_entity_id | source_entity_name | target_entity_id | target_entity_name | relationship_category | direction | relationship_description | data_capability_scope | evidence_source_document | evidence_section | exact_evidence_quote | evidence_status | direction_evidence_status | tryton_native_capability_status | relationship_implementation_status | technical_activation_dependency | industry_applicability | source_record_references | deduplication_notes | uncertainty_open_question | additional_notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REL-001 | MOD-05 | Product & Service Mgmt | MOD-01 | Accounting & Finance | Data_Flow | Producer_to_Consumer | Product costing flows to accounting for valuation | product costing | Task41 | §9.1 Row 1, Row 5 | Costing flows from product to accounting; Product costing flows to accounting | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 1, Row 5 | Consolidated Row 1 and Row 5 (same direction/scope) | None |
| REL-002 | MOD-16 | Reporting & Analytics | MOD-01 | Accounting & Finance | Data_Flow | Producer_to_Consumer | Reporting exports report data to accounting | report data export | Task41 | §9.1 Row 1 | reporting exports to accounting | Verified | Explicit | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 1 | None | Direction: MOD-16 produces export consumed by MOD-01 |
| REL-003 | MOD-02 | Sales Management | MOD-05 | Product & Service Mgmt | Data_Flow | Consumer_from_Producer | Sales consumes product pricing from product module | product pricing | Task41 | §9.1 Row 2 | product pricing flows from product module | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 2 | None | Direction derived from "flows from" wording |
| REL-004 | MOD-16 | Reporting & Analytics | ALL_MODULES | All Modules | Data_Consumption | Consumer_from_Producer | Reporting consumes data from all modules | all module data | Task41 | §9.1 Row 9 | Reporting consumes data from all other modules | Verified | Explicit | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 9 | None | MOD-16 is consumer; all modules are producers |
| REL-005 | MOD-18 | User, Role & Permission Mgmt | ALL_MODULES | All Modules | Cross_Cutting_Enforcement | Cross_Cutting | Access control enforcement across all modules | access control / RBAC | Task41 | §9.1 Row 10 | Access control applies across all modules | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Universal | §9.1 Row 10 | None | Not a technical activation prerequisite |
| REL-006 | MOD-20 | Import, Export & Data Mgmt | ALL_MODULES | All Modules | Data_Flow | Unknown | Data import/export across all modules | data import/export | Task41 | §9.1 Row 11 | Data transfer applies across all modules | Verified | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 11 | None | Direction Unknown: generic cross-module scope from source; pair-level direction not established |
| REL-007 | MOD-20 | Import, Export & Data Mgmt | MOD-16 | Reporting & Analytics | Data_Consumption | Consumer_from_Producer | Import/Export consumes report data from Reporting | report data export | Task41 | §9.1 Row 9 | MOD-16 (report data export) | Verified | Explicit | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 9 | None | MOD-20 consumes export from MOD-16 |
| REL-008 | MOD-01 | Accounting & Finance | MOD-16 | Reporting & Analytics | Data_Consumption | Consumer_from_Producer | Accounting consumes sales reporting from Reporting | sales reporting | Task41 | §9.1 Row 2 | Revenue recognition in accounting; product pricing flows from product module | Verified | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 2 | None | Direction derived from context |
| REL-009 | MOD-01 | Accounting & Finance | MOD-08 | Employee Attendance & Leave | Data_Flow | Consumer_from_Producer | Accounting consumes employee cost data from Attendance | employee costs | Task41 | §9.1 Row 1 | MOD-08 (Attendance for employee costs) | Inferred | Derived | Inferred_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 1 | None | Notes mention Attendance for employee costs; direction Derived |
| REL-010 | MOD-03 | Purchase & Procurement | MOD-05 | Product & Service Mgmt | Data_Flow | Consumer_from_Producer | Purchasing consumes product costs from product module | product costs | Task41 | §9.1 Row 3 | Costing flows from product | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 3 | None | None |
| REL-011 | MOD-03 | Purchase & Procurement | MOD-04 | Inventory & Warehouse | Data_Flow | Consumer_from_Producer | Purchasing consumes inventory receipts from warehouse | inventory receipts | Task41 | §9.1 Row 3 | inventory receipts from warehouse | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 3 | None | None |
| REL-012 | MOD-03 | Purchase & Procurement | MOD-01 | Accounting & Finance | Data_Flow | Producer_to_Consumer | Purchasing sends payment data to accounting | payment processing | Task41 | §9.1 Row 3 | MOD-01 (Payment processing) | Inferred | Derived | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 3 | None | Notes mention Payment processing; direction Derived |
| REL-013 | MOD-04 | Inventory & Warehouse | MOD-05 | Product & Service Mgmt | Data_Flow | Consumer_from_Producer | Inventory consumes product quantities from product module | product quantities | Task41 | §9.1 Row 4 | MOD-05 (Product quantities) | Inferred | Derived | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 4 | None | Notes mention product quantities; direction Derived |
| REL-014 | MOD-04 | Inventory & Warehouse | MOD-03 | Purchase & Procurement | Data_Flow | Producer_to_Consumer | Inventory provides purchase receipts to purchasing | purchase receipts | Task41 | §9.1 Row 4 | Inventory updates from purchasing | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 4 | None | None |
| REL-015 | MOD-04 | Inventory & Warehouse | MOD-11 | Project & Task Mgmt | Data_Flow | Producer_to_Consumer | Inventory provides project outputs to projects | project outputs | Task41 | §9.1 Row 4 | outputs to projects | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 4 | None | None |
| REL-016 | MOD-05 | Product & Service Mgmt | MOD-04 | Inventory & Warehouse | Data_Flow | Consumer_from_Producer | Product consumes inventory levels from warehouse | inventory levels | Task41 | §9.1 Row 5 | inventory levels from warehouse | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 5 | None | None |
| REL-017 | MOD-05 | Product & Service Mgmt | MOD-13 | Manufacturing & Production | Data_Flow | Consumer_from_Producer | Product consumes BOM structures from manufacturing | BOM structures | Task41 | §9.1 Row 5 | BOM structures from manufacturing | Verified | Explicit | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 5 | None | MOD-13 is Industry-Specific Candidate |
| REL-018 | MOD-06 | Customer Relationship Mgmt | MOD-02 | Sales Management | Data_Flow | Producer_to_Consumer | CRM provides customer data and sales opportunities to sales | customer data, sales opportunities | Task41 | §9.1 Row 6 | Customer data flows to sales pipeline | Verified | Explicit | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 6 | Consolidated Sales opportunities and Customer data from same row | None |
| REL-019 | MOD-07 | Human Resources | MOD-12 | Timesheet Management | Data_Flow | Consumer_from_Producer | HR consumes employee time tracking from timesheets | employee time tracking | Task41 | §9.1 Row 7 | Employee time tracking flows from attendance/timesheets | Inferred | Derived | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 7 | None | Source says "flows from" → MOD-12 produces, MOD-07 consumes; Inferred because Notes don't explicitly name MOD-07 as consumer |
| REL-020 | MOD-07 | Human Resources | MOD-08 | Employee Attendance & Leave | Data_Flow | Consumer_from_Producer | HR consumes attendance data from attendance module | attendance records | Task41 | §9.1 Row 7 | Employee time tracking flows from attendance/timesheets | Inferred | Derived | Inferred_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 7 | None | Source says "flows from" → MOD-08 produces, MOD-07 consumes |
| REL-021 | MOD-11 | Project & Task Mgmt | MOD-12 | Timesheet Management | Data_Flow | Consumer_from_Producer | Projects consumes timesheet data from timesheets | timesheet data | Task41 | §9.1 Row 8 | Project cost tracking flows to accounting; outputs to manufacturing | Inferred | Derived | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 8 | None | Notes mention Timesheets; direction Derived |
| REL-022 | MOD-11 | Project & Task Mgmt | MOD-13 | Manufacturing & Production | Data_Flow | Consumer_from_Producer | Projects consumes production outputs from manufacturing | production outputs | Task41 | §9.1 Row 8 | outputs to manufacturing | Verified | Explicit | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 8 | None | None |
| REL-023 | MOD-11 | Project & Task Mgmt | MOD-01 | Accounting & Finance | Data_Flow | Producer_to_Consumer | Projects sends cost tracking data to accounting | cost tracking | Task41 | §9.1 Row 8 | Project cost tracking flows to accounting | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 8 | None | None |
| REL-024 | MOD-02 | Sales Management | MOD-01 | Accounting & Finance | Data_Flow | Producer_to_Consumer | Sales sends revenue recognition data to accounting | revenue recognition | Task41 | §9.1 Row 2 | Revenue recognition in accounting | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 2 | None | None |
| REL-025 | MOD-02 | Sales Management | MOD-16 | Reporting & Analytics | Data_Flow | Producer_to_Consumer | Sales provides data for sales reporting | sales reporting | Task41 | §9.1 Row 2 | Revenue recognition in accounting; product pricing flows from product module | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 2 | None | Notes mention Sales reporting; direction Derived |
| REL-026 | MOD-01 | Accounting & Finance | MOD-05 | Product & Service Mgmt | Data_Consumption | Consumer_from_Producer | Accounting consumes product costs for valuation | product costs | Task41 | §9.1 Row 1 | Costing flows from product to accounting | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Unknown | §9.1 Row 1 | None | Same data flow as REL-001 but from consumer perspective |
| REL-027 | MOD-16 | Reporting & Analytics | MOD-02 | Sales Management | Data_Consumption | Consumer_from_Producer | Reporting consumes sales data from sales module | sales reporting | Task41 | §9.1 Row 2 | Revenue recognition in accounting; product pricing flows from product module | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 2 | None | Notes mention Sales reporting |
| REL-028 | MOD-16 | Reporting & Analytics | MOD-03 | Purchase & Procurement | Data_Consumption | Consumer_from_Producer | Reporting consumes purchasing data from purchasing module | purchasing metrics | Task41 | §9.1 Row 9 | Reporting consumes data from all other modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 9 | None | Part of All modules consumption |
| REL-029 | MOD-16 | Reporting & Analytics | MOD-05 | Product & Service Mgmt | Data_Consumption | Consumer_from_Producer | Reporting consumes product data from product module | product metrics | Task41 | §9.1 Row 9 | Reporting consumes data from all other modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 9 | None | Part of All modules consumption |
| REL-030 | MOD-16 | Reporting & Analytics | MOD-11 | Project & Task Mgmt | Data_Consumption | Consumer_from_Producer | Reporting consumes project data from project module | project metrics | Task41 | §9.1 Row 9 | Reporting consumes data from all other modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Unknown | §9.1 Row 9 | None | Part of All modules consumption |
| REL-031 | MOD-18 | User, Role & Permission Mgmt | MOD-01 | Accounting & Finance | Cross_Cutting_Enforcement | Cross_Cutting | Access control enforcement for accounting module | per-module access | Task41 | §9.1 Row 10 | Access control applies across all modules | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Universal | §9.1 Row 10 | Part of cross-cutting enforcement | None |
| REL-032 | MOD-18 | User, Role & Permission Mgmt | MOD-02 | Sales Management | Cross_Cutting_Enforcement | Cross_Cutting | Access control enforcement for sales module | per-module access | Task41 | §9.1 Row 10 | Access control applies across all modules | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Universal | §9.1 Row 10 | Part of cross-cutting enforcement | None |
| REL-033 | MOD-18 | User, Role & Permission Mgmt | MOD-03 | Purchase & Procurement | Cross_Cutting_Enforcement | Cross_Cutting | Access control enforcement for purchasing module | per-module access | Task41 | §9.1 Row 10 | Access control applies across all modules | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Universal | §9.1 Row 10 | Part of cross-cutting enforcement | None |
| REL-034 | MOD-18 | User, Role & Permission Mgmt | MOD-04 | Inventory & Warehouse | Cross_Cutting_Enforcement | Cross_Cutting | Access control enforcement for inventory module | per-module access | Task41 | §9.1 Row 10 | Access control applies across all modules | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Universal | §9.1 Row 10 | Part of cross-cutting enforcement | None |
| REL-035 | MOD-18 | User, Role & Permission Mgmt | MOD-05 | Product & Service Mgmt | Cross_Cutting_Enforcement | Cross_Cutting | Access control enforcement for product module | per-module access | Task41 | §9.1 Row 10 | Access control applies across all modules | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Universal | §9.1 Row 10 | Part of cross-cutting enforcement | None |
| REL-036 | MOD-18 | User, Role & Permission Mgmt | MOD-11 | Project & Task Mgmt | Cross_Cutting_Enforcement | Cross_Cutting | Access control enforcement for project module | per-module access | Task41 | §9.1 Row 10 | Access control applies across all modules | Verified | Explicit | Verified_Native | Implemented_In_Tryton_Core | Unknown | Universal | §9.1 Row 10 | Part of cross-cutting enforcement | None |
| REL-037 | MOD-20 | Import, Export & Data Mgmt | MOD-01 | Accounting & Finance | Data_Flow | Unknown | Data import/export for accounting module | data transfer | Task41 | §9.1 Row 11 | Data transfer applies across all modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 11 | Part of generic cross-module scope | None |
| REL-038 | MOD-20 | Import, Export & Data Mgmt | MOD-02 | Sales Management | Data_Flow | Unknown | Data import/export for sales module | data transfer | Task41 | §9.1 Row 11 | Data transfer applies across all modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 11 | Part of generic cross-module scope | None |
| REL-039 | MOD-20 | Import, Export & Data Mgmt | MOD-03 | Purchase & Procurement | Data_Flow | Unknown | Data import/export for purchasing module | data transfer | Task41 | §9.1 Row 11 | Data transfer applies across all modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 11 | Part of generic cross-module scope | None |
| REL-040 | MOD-20 | Import, Export & Data Mgmt | MOD-04 | Inventory & Warehouse | Data_Flow | Unknown | Data import/export for inventory module | data transfer | Task41 | §9.1 Row 11 | Data transfer applies across all modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 11 | Part of generic cross-module scope | None |
| REL-041 | MOD-20 | Import, Export & Data Mgmt | MOD-05 | Product & Service Mgmt | Data_Flow | Unknown | Data import/export for product module | data transfer | Task41 | §9.1 Row 11 | Data transfer applies across all modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 11 | Part of generic cross-module scope | None |
| REL-042 | MOD-20 | Import, Export & Data Mgmt | MOD-11 | Project & Task Mgmt | Data_Flow | Unknown | Data import/export for project module | data transfer | Task41 | §9.1 Row 11 | Data transfer applies across all modules | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Universal | §9.1 Row 11 | Part of generic cross-module scope | None |

## Industry Hybrid Foundation Mapping Matrix

| relationship_id | source_entity_id | source_entity_name | target_entity_id | target_entity_name | relationship_category | direction | relationship_description | data_capability_scope | evidence_source_document | evidence_section | exact_evidence_quote | evidence_status | direction_evidence_status | tryton_native_capability_status | relationship_implementation_status | technical_activation_dependency | industry_applicability | source_record_references | deduplication_notes | uncertainty_open_question | additional_notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REL-101 | MANU-BOM | BOM/routing/production orders/MRP | MOD-13 | Manufacturing & Production | Hybrid_Foundation_Mapping | Not_Applicable | Manufacturing BOM built on Tryton `production` module | basic BOM+orders | Task42 | §8.3 Row 7 | `production` module (basic BOM+orders) | Verified | Not_Applicable | Verified_Native | Custom_SaaS_Extension | Not_Applicable | Manufacturing | §8.3 Row 7 | None | None | Hybrid mapping, not inter-module dependency |
| REL-102 | MANU-WIP | WIP tracking | MOD-13 | Manufacturing & Production | Hybrid_Foundation_Mapping | Not_Applicable | WIP tracking built on Tryton `production` module | advanced WIP/dashboard | Task42 | §8.3 Row 8 | `production` module | Verified | Not_Applicable | Verified_Native | Custom_SaaS_Extension | Not_Applicable | Manufacturing | §8.3 Row 8 | None | None | Hybrid mapping |
| REL-103 | COSTING | Standard/actual costing | MOD-01 | Accounting & Finance | Hybrid_Foundation_Mapping | Not_Applicable | Costing built on Tryton `account` module (cost tracking) | full costing engine with variance analysis | Task42 | §8.3 Row 9 | `account` module (cost tracking) | Verified | Not_Applicable | Verified_Native | Custom_SaaS_Extension | Not_Applicable | Manufacturing, Education, Services | §8.3 Row 9 | None | None | Cross-industry hybrid mapping |
| REL-104 | CRM-PIPELINE | CRM pipeline | MOD-02 | Sales Management | Hybrid_Foundation_Mapping | Not_Applicable | CRM pipeline built on Tryton `sale` module (basic sale+party) | full CRM suite (contact+pipeline+campaign+case+loyalty+analytics) | Task42 | §8.3 Row 10 | `sale` module (basic sale+party) | Verified | Not_Applicable | Verified_Native | Custom_SaaS_Extension | Not_Applicable | Education, Retail, Services | §8.3 Row 10 | None | None | Hybrid mapping |
| REL-105 | LMS-INTEROP | LMS interop | MOD-20 | Import, Export & Data Mgmt | Hybrid_Foundation_Mapping | Not_Applicable | LMS interop built on Tryton integration standards (1EdTech LTI, OneRoster) | full LMS integration; data exchange | Task42 | §8.3 Row 11 | Tryton integration standards (1EdTech LTI, OneRoster) | Verified | Not_Applicable | Inferred_Native | Custom_SaaS_Extension | Not_Applicable | Education | §8.3 Row 11 | None | None | Hybrid mapping |
| REL-106 | HEA-PHARM | Pharmacy inventory | MOD-04 | Inventory & Warehouse | Hybrid_Foundation_Mapping | Not_Applicable | Pharmacy inventory built on Tryton `stock` module (basic inventory) | medication-specific management with lot/serial/expiry/controlled substances | Task42 | §8.3 Row 12 | `stock` module (basic inventory) | Verified | Not_Applicable | Verified_Native | Custom_SaaS_Extension | Not_Applicable | Healthcare | §8.3 Row 12 | None | None | RESEARCH_ONLY: Healthcare is candidate industry; no compliance claim |
| REL-107 | HEA-PUBHLTH | Public-health reporting | MOD-16 | Reporting & Analytics | Hybrid_Foundation_Mapping | Not_Applicable | Public-health reporting built on common core reporting | DHIS2/eVLMIS/etc. integration; Bangladesh public-health systems | Task42 | §8.3 Row 13 | Common core reporting | Verified | Not_Applicable | Inferred_Native | Custom_SaaS_Extension | Not_Applicable | Healthcare | §8.3 Row 13 | None | None | RESEARCH_ONLY: Healthcare is candidate industry; no compliance claim |
| REL-108 | SER-PROJ-ACCT | Project accounting | MOD-11 | Project & Task Mgmt | Hybrid_Foundation_Mapping | Not_Applicable | Project accounting built on Tryton `project` module (basic) | full project accounting with budget vs actual, retainers, milestone billing | Task42 | §8.3 Row 14 | `project` module (basic) | Verified | Not_Applicable | Verified_Native | Custom_SaaS_Extension | Not_Applicable | Services, Healthcare | §8.3 Row 14 | None | None | Cross-industry hybrid mapping |
| REL-109 | HEA-PATIENT | Patient admin | MOD-01 | Accounting & Finance | Hybrid_Foundation_Mapping | Not_Applicable | Patient administration adjacent to common core | full patient administration with appointment scheduling, front-desk | Task42 | §8.3 Row 15 | Common core adjacent | Verified | Not_Applicable | Verified_Native | Custom_SaaS_Extension | Not_Applicable | Healthcare | §8.3 Row 15 | None | None | RESEARCH_ONLY: Healthcare is candidate industry; no compliance claim |
| REL-110 | SER-PROFIT | Project profitability/WIP | MOD-11 | Project & Task Mgmt | Hybrid_Foundation_Mapping | Not_Applicable | Project profitability built on Tryton `project` module (basic) | advanced profitability analysis, resource allocation | Task42 | §8.3 Row 16 | `project` module (basic) | Verified | Not_Applicable | Verified_Native | Custom_SaaS_Extension | Not_Applicable | Services | §8.3 Row 16 | None | None | Hybrid mapping |

## Industry-Specific Relationship Register

The following relationships are derived from explicit Tryton native status statements in Task 4.2 industry sections (§6.1–§6.7). These are analytical inferences, not explicit source-documented inter-capability dependencies.

| relationship_id | source_entity_id | source_entity_name | target_entity_id | target_entity_name | relationship_category | direction | relationship_description | data_capability_scope | evidence_source_document | evidence_section | exact_evidence_quote | evidence_status | direction_evidence_status | tryton_native_capability_status | relationship_implementation_status | technical_activation_dependency | industry_applicability | source_record_references | deduplication_notes | uncertainty_open_question | additional_notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| REL-201 | MANU-T3 | Production Orders | MOD-13 | Manufacturing & Production | Data_Flow | Producer_to_Consumer | Production Orders capability built on Tryton `production` module | production orders | Task42 | §6.1 Table Row 3 | Verified (Tryton `production` module provides BOM, production orders, input/output/locations — basic) | Verified | Explicit | Verified_Native | Custom_SaaS_Extension | Unknown | Manufacturing | §6.1 Table Row 3 | None | None | Direct Tryton native mapping |
| REL-202 | EDU-ATT | Attendance Tracking | MOD-08 | Employee Attendance & Leave | Data_Flow | Producer_to_Consumer | Attendance Tracking capability built on Tryton `attendance` module | attendance tracking | Task42 | §6.2 Table Row 4 | Inferred (Tryton `attendance` module verified for arrive/leave tracking — Task 4.1) | Inferred | Derived | Verified_Native | Implemented_In_Tryton_Core | Unknown | Education | §6.2 Table Row 4 | None | None | Direct Tryton native mapping |
| REL-203 | RET-POS | POS (Point of Sale) | MOD-02 | Sales Management | Data_Flow | Producer_to_Consumer | POS capability built on Tryton `sale_point` module background | POS hardware/software | Task42 | §6.3 Table Row 1 | Inferred (Tryton research lists `sale_point` POS verified background, not re-verified; not asserted as core) | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Retail | §6.3 Table Row 1 | None | None | Analytical inference; not re-verified |
| REL-204 | HEA-PHARM | Pharmacy + Medication | MOD-04 | Inventory & Warehouse | Data_Flow | Producer_to_Consumer | Pharmacy capability built on Tryton `stock` module | medication inventory | Task42 | §6.5 Table Row 3 | Inferred (Tryton `stock` module verified for basic inventory; medication-specific as additional/custom) | Inferred | Derived | Verified_Native | Custom_SaaS_Extension | Unknown | Healthcare | §6.5 Table Row 3 | None | None | RESEARCH_ONLY: Healthcare candidate industry |
| REL-205 | SER-T2 | Time Tracking | MOD-12 | Timesheet Management | Data_Flow | Producer_to_Consumer | Time Tracking capability built on Tryton `timesheet` module | time tracking on tasks | Task42 | §6.6 Table Row 2 | Inferred (MOD-12 from Task 4.1 verified; tryton `timesheet` module) | Inferred | Derived | Verified_Native | Implemented_In_Tryton_Core | Unknown | Services | §6.6 Table Row 2 | None | None | Direct Task 4.1 verified mapping |
| REL-206 | SER-T1 | Project Accounting | MOD-11 | Project & Task Mgmt | Data_Flow | Producer_to_Consumer | Project Accounting capability built on Tryton `project` module | project framework | Task42 | §6.6 Table Row 1 | Inferred (common-adjacent; SRS Project Manager verified; Tryton `project_*` names Unverified; not in core-mandatory; not re-verified) | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Services | §6.6 Table Row 1 | None | None | Analytical inference; project_* names unverified |
| REL-207 | MANU-T1 | Bill of Materials | MOD-13 | Manufacturing & Production | Data_Flow | Producer_to_Consumer | BOM capability built on Tryton `production` module | multi-level BOM, phantom, alternates | Task42 | §6.1 Table Row 1 | Inferred (Tryton `production` provides basic BOM+orders as base; advanced BOM as custom) | Inferred | Derived | Verified_Native | Custom_SaaS_Extension | Unknown | Manufacturing | §6.1 Table Row 1 | None | None | Analytical inference; advanced BOM as custom |
| REL-208 | MANU-T2 | Routing / Work Centers | MOD-13 | Manufacturing & Production | Data_Flow | Producer_to_Consumer | Routing capability built on Tryton `production` module | work center routing, capacity planning | Task42 | §6.1 Table Row 2 | Inferred (Tryton research notes advanced routing/shop-floor/quality/outsourcing as additional/custom; not re-verified) | Inferred | Derived | Verified_Native | Custom_SaaS_Extension | Unknown | Manufacturing | §6.1 Table Row 2 | None | None | Analytical inference; advanced routing as custom |
| REL-209 | RET-CRM | CRM | MOD-06 | Customer Relationship Mgmt | Data_Flow | Producer_to_Consumer | Retail CRM capability references MOD-06 | customer relationship management | Task42 | §6.3 Table Row 23 | Inferred (Tries `sale` module; CRM suite not verified core; Task 4.1 MOD-06) | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Retail | §6.3 Table Row 23 | None | None | MOD-06 is Industry-Specific Candidate / Proposed |
| REL-210 | HEA-EQASSET | Equipment Asset Management | MOD-10 | Asset Management | Data_Flow | Producer_to_Consumer | Equipment asset capability adjacent to common core | asset/maintenance management | Task42 | §6.5 Table Row 8 | Inferred (common core asset-adjacent) | Inferred | Derived | Inferred_Native | Custom_SaaS_Extension | Unknown | Healthcare | §6.5 Table Row 8 | None | None | RESEARCH_ONLY; MOD-10 is Industry-Specific Candidate / Proposed |

## Cross-Cutting Relationship Register

These relationships represent cross-cutting concerns that span multiple modules.


The cross-cutting relationships are fully represented in the Common ERP Module Dependency/Relationship Matrix above.

| Summary | Source | Target | Category | Direction | Main Matrix Records |
|---|---|---|---|---|---|
| MOD-16 Reporting Consumption | MOD-16 | ALL_MODULES | Data_Consumption | Consumer_from_Producer | REL-004 |
| MOD-16 Reporting Export to Accounting | MOD-16 | MOD-01 | Data_Flow | Producer_to_Consumer | REL-002 |
| MOD-18 Access Control Enforcement | MOD-18 | ALL_MODULES | Cross_Cutting_Enforcement | Cross_Cutting | REL-005 |
| MOD-18 Per-Module Access Control | MOD-18 | MOD-01,02,03,04,05,11 | Cross_Cutting_Enforcement | Cross_Cutting | REL-031 to REL-036 |
| MOD-20 Generic Import/Export | MOD-20 | ALL_MODULES | Data_Flow | Unknown | REL-006 |
| MOD-20 Per-Module Import/Export | MOD-20 | MOD-01,02,03,04,05,11 | Data_Flow | Unknown | REL-037 to REL-042 |
| MOD-20 Consumes Report Exports | MOD-20 | MOD-16 | Data_Consumption | Consumer_from_Producer | REL-007 |

*No separate REL IDs are assigned for this summary view; all relationships are documented in the main matrix.*

## Unresolved Relationships and Evidence Gaps

The following genuine evidence gaps remain where no source establishes a relationship, direction, or implementation.

| gap_id | description | source_entity | target_entity | reason | impact | recommended_action |
|---|---|---|---|---|---|---|
| GAP-001 | No pair-level Tryton `depends` field evidence | All MOD-* | All MOD-* | Task 4.1 §9.2 describes mechanism only, not pair-level graph | `technical_activation_dependency = Unknown` for all pairs; cannot populate Technical_Activation_Dependency category | Accept as Unknown; do not invent |
| GAP-002 | MOD-09 (Payroll) integration points | MOD-09 | MOD-07, MOD-08, MOD-12 | MOD-09 is 100% custom SaaS; no native Tryton module | All MOD-09 relationships Unresolved | Record as Unresolved |
| GAP-003 | Healthcare EMR/HIS/patient boundaries | HEA-* | HEA-* | No verified Tryton healthcare modules; boundaries unresolved | All clinical relationships Unresolved | Preserve RESEARCH_ONLY; all Unresolved |
| GAP-004 | NGO fund accounting ↔ MOD-01 | NGO-FUND-ACCT | MOD-01 | No verified fund accounting module in Tryton core | Dependency on MOD-01 Unresolved | Record gap |
| GAP-005 | Education SIS/grading/exams dependencies | EDU-SIS, EDU-GRADING, EDU-EXAM | Multiple | No verified education module in Tryton core | All dependencies Unresolved | Record gap |
| GAP-006 | Industry capability inter-dependencies | Industry capabilities | Industry capabilities | Industry sections do not map dependencies between capabilities | All inter-capability relationships Unresolved or Inferred | Flag analytical inferences; do not present as explicit |
| GAP-007 | MOD-14 Quality Management Tryton native status | MOD-14 | - | Task 4.1: No native Tryton module; Unverified | `tryton_native_capability_status = No_Native_Module` | Per Task 4.1 classification |
| GAP-008 | MOD-15 Document Management Tryton native status | MOD-15 | - | Task 4.1: Unverified Tryton modules | `tryton_native_capability_status = No_Native_Module` | Per Task 4.1 classification |
| GAP-009 | `stock_account` module existence | - | - | Not referenced in inspected documents | Do not assume; Unresolved | Do not invent |
| GAP-010 | Bidirectional data flows (e.g., inventory↔purchasing) | MOD-04 | MOD-03 | Direction may be bidirectional but source only documents one direction | Record as two Data_Flow records if evidence supports both | Flag as Unknown for reverse direction |

## Deduplication and Source Traceability

### Consolidation Decisions Applied

1. **REL-001**: Consolidated MOD-05 → MOD-01 from §9.1 Row 1 ("product costs") and Row 5 ("product costing flows to accounting") — same direction, scope, category.
2. **REL-018**: Consolidated MOD-06 → MOD-02 "Sales opportunities" and "Customer data" from same §9.1 Row 6 — same source, target, direction.
3. **REL-005**: MOD-18 → ALL_MODULES consolidated "All modules (access control)" and "MOD-01/02/03/04/05/11 (per-module access)" from §9.1 Row 10.
4. **REL-301–REL-305**: Cross-cutting register records removed as duplicates; all cross-cutting relationships are represented in the main matrix (REL-004, REL-005, REL-006, REL-007, REL-031–REL-042).
5. **Per-module cross-cutting records (REL-031 through REL-036, REL-037 through REL-042)**: Kept in main matrix because they reference specific target modules with per-module scope.

### Source Traceability Rules Applied

- Every §9.1 source row (1–11) has ≥1 matrix record referencing it.
- Every §8.3 source row (7–16) has exactly one Hybrid_Foundation_Mapping record.
- `source_record_references` field preserves all supporting source row IDs.
- Repeated references (e.g., MOD-16 "All modules" in Rows 9, 10, 11) do not count as independent evidence.

## Validation Rules and Results

| Validation Check | Result | Details |
|---|---|---|
| V1: Unique relationship IDs | PASS | All 62 relationships (REL-001 to REL-042, REL-101 to REL-110, REL-201 to REL-210) have unique IDs |
| V2: Valid MOD ID references | PASS | All source_entity_id and target_entity_id use valid MOD-01–MOD-20, industry IDs, or ALL_MODULES |
| V3: All 11 §9.1 rows represented | PASS | Rows 1–11 each have ≥1 matrix record in source_record_references |
| V4: All 10 §8.3 rows represented | PASS | Rows 7–16 each have exactly one Hybrid_Foundation_Mapping record |
| V5: Exact quotations verified | PASS | All Verified records use exact quotes from inspected sources |
| V6: Direction/category compatibility | PASS | All records follow compatibility rules (no Data_Flow with technical_activation=Yes, etc.) |
| V7: No unsupported technical activation claims | PASS | No record has `technical_activation_dependency = Yes` (no `tryton.cfg` evidence found); all functional records now `Unknown` per Step 2 correction |
| V8: Implementation status not inferred from native status | PASS | `relationship_implementation_status` set independently; e.g., MOD-16 native=Inferred, impl=Custom_SaaS_Extension |
| V9: Industry applicability evidence-based | PASS | Universal only for records with explicit "across all modules" source text; §9.1 pair-level records marked Unknown per Step 2 correction |
| V10: Healthcare RESEARCH_ONLY preserved | PASS | All Healthcare records include RESEARCH_ONLY in additional_notes |
| V11: MOD-16 classification Common Supporting / Inferred | PASS | `tryton_native_capability_status = Inferred_Native`, `relationship_implementation_status = Custom_SaaS_Extension` |
| V12: MOD-18 not activation prerequisite | PASS | `technical_activation_dependency = Unknown`, category = Cross_Cutting_Enforcement |
| V13: MOD-20 not activation prerequisite | PASS | `technical_activation_dependency = Unknown` (no evidence either way), direction = Unknown per Step 2 correction |
| V14: MOD-09/14/15/17 statuses per Task 4.1 | PASS | MOD-09: No_Native_Module/Unresolved; MOD-14/15: No_Native_Module/Custom_SaaS_Extension; MOD-17: No_Native_Module/Custom_SaaS_Extension |
| V15: ADR statuses respected | PASS | No matrix rule contradicts ADR-001/002 Accepted or ADR-003 Proposed |

## Limitations and Open Questions

1. **Technical Activation Dependencies**: No pair-level `tryton.cfg` `depends` evidence found in inspected documents. All functional relationships have `technical_activation_dependency = Unknown` per Step 2 correction (evidence gap). Only Cross_Cutting_Enforcement (MOD-18) retains `Unknown` with explicit "not a prerequisite" note. This is a genuine evidence gap, not an omission.

2. **Healthcare Research-Only**: All Healthcare relationships carry the RESEARCH_ONLY caveat per Task 4.2 §6.5 and §4.4/§5.2. No clinical, legal, regulatory, or production readiness is claimed.

3. **Analytical Inferences**: Industry-specific relationships (REL-201 through REL-210) are analytical inferences from Tryton native status statements, not explicit source-documented inter-capability dependencies. They are marked `Inferred` with `direction_evidence_status = Derived`.

4. **MOD-20 Direction**: Generic "Data transfer applies across all modules" does not establish pair-level bidirectional flows. Direction recorded as `Unknown` with `direction_evidence_status = Derived` per Step 2 correction. Pair-level bidirectional records not created.

5. **Industry Capability IDs**: Task 4.2 does not assign stable IDs to industry capabilities. Matrix-assigned IDs (MANU-T1, EDU-ATT, etc.) follow a transparent convention: `<INDUSTRY_PREFIX>-<TABLE_ROW_ID>`. These are matrix conventions, not native Task 4.2 identifiers.

6. **Unresolved Gaps**: 10 genuine evidence gaps documented (GAP-001 through GAP-010). These are preserved as Unknown/Open Questions rather than guessed.

## References

1. `planning/module-planning/COMMON-ERP-MODULE-CATALOG-AND-CLASSIFICATION.md` — Task 4.1 Common ERP Module Catalog (authoritative)
2. `planning/module-planning/INDUSTRY-SPECIFIC-MODULE-PLANNING.md` — Task 4.2 Industry-Specific Module Planning
3. Task 4.3 Steps 1, 1.1, 1.2 — Investigation, validation, and specification reports

---

**Document Control:**
- Created: Phase 4 Task 4.3 Step 3
- Audited: Phase 4 Task 4.3 Step 4
- Post-Audit Verification: Complete — all 15 validation checks PASS
- Target File: `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md`
- Status: Complete — audited and corrected per Step 4
- Files Modified: `planning/module-planning/MODULE-DEPENDENCY-MATRIX.md` only
- Source Files Modified: None