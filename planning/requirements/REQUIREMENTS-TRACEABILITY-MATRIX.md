# Erasyntech ERP
# Requirements Traceability Matrix (RTM)

## Document Control

| Attribute | Value |
|---|---|
| Document Name | Requirements Traceability Matrix |
| Project | Erasyntech ERP |
| Product Owner | Erasyntech |
| Version | 0.2 |
| Status | Initial Draft (Frozen Baseline) |
| Baseline | Version 0.2 |
| Baseline Status | Frozen Draft Baseline |
| Freeze Date | 2026-11-30 |
| Formal Product Owner Approval | Pending |
| Source Business Requirements | BUSINESS-REQUIREMENTS-DOCUMENT.md |
| Source System Requirements | SOFTWARE-REQUIREMENTS-SPECIFICATION.md |
| Last Updated | 2026-11-30 |

---

## 1. Purpose

This document establishes traceability between the business
requirements of Erasyntech ERP and the corresponding system
requirements, data requirements, access requirements, and
acceptance criteria.

The RTM provides a structured way to:

1. Verify that business requirements are translated into
   system requirements.
2. Identify requirements that have no adequate system mapping.
3. Track implementation and verification progress.
4. Support impact analysis when requirements change.
5. Support testing, release planning, and acceptance.
6. Prevent requirements from being silently omitted.

This document is maintained alongside the BRD and SRS.

## 2. Scope

This matrix covers:

- BR-001 to BR-015: Business Requirements
- FR-001 to FR-081: Functional Requirements
- NFR-001 to NFR-050: Non-functional Requirements
- DR-001 to DR-062: Data Requirements
- RP-001 to RP-030: Roles and Permissions Requirements
- AC-001 to AC-060: Acceptance Criteria

Additional acceptance criteria may be proposed when an
existing criterion does not adequately verify a business
requirement.

Proposed criteria are not considered approved SRS requirements
until they are formally added to the SRS.

## 3. Status Definitions

### 3.1 Traceability Status

| Status | Meaning |
|---|---|
| Mapped | A direct and reasonably complete requirement mapping exists. |
| Partially Mapped | Some related requirements exist, but coverage is incomplete. |
| Gap Identified | A required system requirement or acceptance criterion is missing. |
| Pending Validation | Mapping requires further business or technical validation. |

### 3.2 Implementation Status

| Status | Meaning |
|---|---|
| Not Started | Implementation has not started. |
| In Progress | Implementation is underway. |
| Implemented | Implementation is complete but may require verification. |
| Blocked | Implementation cannot proceed because of an unresolved dependency. |

### 3.3 Verification Status

| Status | Meaning |
|---|---|
| Not Started | Verification has not started. |
| In Progress | Verification is underway. |
| Passed | Defined acceptance criteria have passed with recorded evidence. |
| Failed | Verification identified one or more failures. |
| Blocked | Verification cannot proceed because of an unresolved dependency. |

A requirement shall not be marked Passed without appropriate
test evidence or documented acceptance evidence.

## 4. Business-to-System Requirements Traceability Matrix

| Business Requirement | Functional Requirements | Non-functional Requirements | Data Requirements | Role & Permission Requirements | Acceptance Criteria | Traceability Status | Implementation Status | Verification Status | Gaps / Notes |
|---|---|---|---|---|---|---|---|---|---|
| BR-001 Multiple independent customers | FR-001 to FR-015 | NFR-016 to NFR-019 | DR-001 to DR-013, DR-018 | RP-009 to RP-014 | AC-001 to AC-004 | Mapped | Not Started | Not Started | Validate customer lifecycle, tenant registration, provisioning, and operational isolation. |
| BR-002 Multiple industries | FR-008, FR-031, FR-049 to FR-052 | NFR-026, NFR-027 | DR-010, DR-043 | RP-015 to RP-018 | AC-016 to AC-018 | Partially Mapped | Not Started | Not Started | Industry-specific business processes and package requirements require industry research and validation. |
| BR-003 Reusable common ERP capabilities | FR-041 to FR-048 | NFR-026 to NFR-030 | DR-014 to DR-023 | RP-015 to RP-018 | AC-018, AC-038 to AC-042 | Partially Mapped | Not Started | Not Started | Validate the complete common ERP capability set, including accounting, HR, inventory, sales, and purchasing. AC-038 to AC-042 added for business-process acceptance. |
| BR-004 Industry-specific modules | FR-031, FR-049 to FR-052 | NFR-026, NFR-027 | DR-010, DR-043 | RP-015 to RP-018 | AC-016 to AC-018 | Mapped | Not Started | Not Started | Detailed module requirements, dependencies, and industry acceptance scenarios remain to be researched. |
| BR-005 Optional module activation | FR-030 to FR-039 | NFR-007 | DR-005, DR-010 | RP-015 to RP-018 | AC-005, AC-016, AC-017 | Mapped | Not Started | Not Started | Validate entitlement enforcement, module dependencies, activation, deactivation, and subscription lifecycle behavior. |
| BR-006 Tenant data isolation | FR-011 to FR-015, FR-021, FR-025, FR-059 | NFR-001 to NFR-005, NFR-007 to NFR-009 | DR-008 to DR-013, DR-024 to DR-028 | RP-009 to RP-014 | AC-006 to AC-010, AC-019 | Mapped | Not Started | Not Started | Requires dedicated cross-tenant security tests, tenant routing tests, and database access verification. |
| BR-007 Role-based access | FR-021 to FR-025 | NFR-001, NFR-009 | DR-024, DR-028, DR-044 to DR-049 | RP-001 to RP-008, RP-009 to RP-022, RP-023 to RP-026, RP-030 | AC-011 to AC-015, AC-019 | Mapped | Not Started | Not Started | DR-GAP-001 resolved with DR-044 to DR-049. Validate effective permissions, privilege escalation prevention, organizational scope, and separation of duties. |
| BR-008 Subscription management | FR-036 to FR-040 | NFR-007 | DR-002 to DR-004 | RP-004, RP-005, RP-007, RP-030; subscription-specific permissions to be defined | AC-005, AC-043 to AC-047 | Partially Mapped | Not Started | Not Started | GAP-002 resolved with AC-043 to AC-047. Subscription lifecycle, renewal, expiry, payment status, suspension, and plan changes now have acceptance coverage. |
| BR-009 Configurable workflows | FR-054 | NFR-026 to NFR-030 | DR-050 to DR-053 | RP-019 to RP-022 | AC-018, AC-020, AC-036, AC-056 to AC-060 | Partially Mapped | Not Started | Not Started | GAP-003 resolved with AC-056 to AC-060 (workflow acceptance); DR-GAP-002 resolved with DR-050 to DR-053 (workflow data). |
| BR-010 Multiple currencies | FR-041, FR-077 to FR-081 | NFR-037, NFR-039 | DR-041, DR-062 | Relevant financial authorization requirements to be validated | AC-031, AC-048 to AC-051 | Partially Mapped | Not Started | Not Started | GAP-004 partially resolved with FR-077 to FR-081, DR-062, and AC-048 to AC-051 added; accounting research / multi-currency validation remain (OQ-019). Dedicated functional requirements now cover transaction currency, base currency, exchange rates, conversion, and precision. |
| BR-011 Multiple languages | FR-069 to FR-071 | NFR-036 | DR-042 | RP-004, RP-006, RP-030; language-specific permissions to be defined | AC-031 | Mapped | Not Started | Not Started | Validate translation coverage, fallback language behavior, user preference, and tenant default language. |
| BR-012 Customer-specific customization | FR-053 to FR-057 | NFR-026 to NFR-028, NFR-030, NFR-031 | DR-043 | RP-002, RP-004 to RP-007, RP-030; customization-specific permissions to be defined | AC-036 | Partially Mapped | Not Started | Not Started | Acceptance coverage exists; customization permissions, extension security, and end-to-end scenarios still require validation. |
| BR-013 Management reporting | FR-046, FR-055, FR-058 to FR-061 | NFR-011, NFR-014 | DR-054 to DR-057 | RP-002, RP-009 to RP-014; report-specific permissions to be defined | AC-019, AC-029, AC-036, AC-037 | Partially Mapped | Not Started | Not Started | DR-GAP-003 resolved with DR-054 to DR-057. GAP-006 partially resolved with AC-037; reporting data requirements, permissions, and supported export scenarios still require validation. |
| BR-014 External integrations | FR-072 to FR-076 | NFR-001 to NFR-005, NFR-007 to NFR-009, NFR-031, NFR-047 to NFR-050 | DR-058 to DR-061 | RP-002, RP-004, RP-005, RP-007, RP-030; integration-specific permissions to be defined | AC-032 to AC-035 | Partially Mapped | Not Started | Not Started | DR-GAP-004 resolved with DR-058 to DR-061. GAP-007 partially resolved with AC-032 to AC-035; integration permissions, tenant isolation, and operational scenarios still require validation. |
| BR-015 International localization | FR-041, FR-069 to FR-071 | NFR-036 to NFR-040 | DR-040 to DR-042 | RP-004, RP-006, RP-030; regional configuration permissions to be defined | AC-031, AC-052 to AC-055 | Partially Mapped | Not Started | Not Started | GAP-008 partially resolved with AC-052 to AC-055. Detailed regional tax, accounting, legal, date, number, and formatting requirements require country-specific validation. |

## 5. Identified Requirement Gaps

The following gaps require resolution before the relevant
requirements can be considered fully covered.

### GAP-001: Industry-specific Requirements

Related Business Requirements: BR-002, BR-004

Status: Open — requires industry research.

Issues:

- Industry packages need detailed functional specifications.
- Industry-specific workflows and business rules require validation.
- Module dependencies and interoperability need further definition.
- Industry acceptance scenarios must be developed.

Planned Action:

Conduct industry research and prepare separate module requirement
specifications for the selected industries.

### GAP-002: Subscription Lifecycle Acceptance Coverage

Related Business Requirement: BR-008

Status: Resolved — acceptance criteria AC-043 to AC-047 added.

Issues:

- Subscription renewal and expiration scenarios need explicit
  acceptance coverage.
- Subscription suspension and reactivation need validation.
- Plan changes and entitlement synchronization require testing.

Planned Action:

Expand subscription lifecycle acceptance criteria. Completed with
AC-043 to AC-047 in SRS Section 10.2. Exact subscription state
vocabulary, including any cancellation or termination state, is
deferred to OQ-002; no subscription lifecycle decision is invented.

### GAP-003: Workflow Configuration Acceptance Coverage

Related Business Requirement: BR-009

Status: Resolved — acceptance criteria AC-056 to AC-060 added;
data requirements DR-050 to DR-053 added (see DR-GAP-002).

Issues:

- Existing acceptance criteria verify approval enforcement.
- They do not fully verify workflow configuration and modification.
- Workflow versioning and change history require further analysis.

Planned Action:

Add detailed workflow configuration and lifecycle acceptance
criteria. Completed with AC-056 to AC-060 in SRS Section 10.5
(workflow creation, configuration changes, approval routing,
version/history handling, authorized modification). Workflow
data covered separately by DR-050 to DR-053 (DR-GAP-002).
Note: this GAP-003 concerns **acceptance coverage**; DR-GAP-002
concerns **workflow data**; they are distinct.

### GAP-004: Multi-Currency Functional Requirements

Related Business Requirement: BR-010

Status: Partially Resolved — functional requirements FR-077 to FR-081,
data requirement DR-062, and acceptance criteria AC-048 to AC-051 added;
acceptance coverage (AC-GAP-003) resolved. Remaining accounting research
and multi-currency business validation still required; see OQ-019.
No exchange-rate policy, rounding rule, or accounting treatment is invented.

Issues:

- Existing requirements define configurable currency handling
  and monetary data precision.
- Detailed multi-currency business behavior is not yet specified.
- Exchange-rate management and currency conversion need validation.
- Base currency and transaction currency behavior need definition.

Planned Action:

Research accounting requirements and define dedicated functional
requirements and acceptance criteria. Functional requirements
FR-077 to FR-081, DR-062, and AC-048 to AC-051 added; accounting
research and jurisdiction-specific validation remain (see OQ-019
and SC-034).

### GAP-005: Customer Customization Acceptance Coverage

Related Business Requirement: BR-012

Status: Partially Resolved — acceptance criterion AC-036 added.

Issues:

- Custom fields, configurable workflows, reports, and extensions
  have functional requirements.
- Dedicated end-to-end acceptance coverage is incomplete.
- Tenant isolation and security of customer extensions require
  explicit verification.

Planned Action:

AC-036 is now included in the SRS. Validate its coverage against
customization permissions, extension security, and end-to-end
customization scenarios.

### GAP-006: Management Reporting Acceptance Coverage

Related Business Requirement: BR-013

Status: Partially Resolved — acceptance criterion AC-037 added and
data requirements DR-054 to DR-057 added.

Issues:

- Report generation, filters, and dashboards have functional
  requirements.
- Existing AC-019 verifies report data authorization only.
- Report output, filtering, dashboard configuration, and export
  require additional acceptance coverage.

Planned Action:

AC-037 is now included in the SRS. DR-054 to DR-057 added in
SRS Section 6.12. Validate coverage against reporting data
requirements, access permissions, filtering, dashboards, and
export scenarios.

### GAP-007: External Integration Acceptance Coverage

Related Business Requirement: BR-014

Status: Partially Resolved — acceptance criteria AC-032 to AC-035
added and data requirements DR-058 to DR-061 added.

Issues:

- FR-072 to FR-076 define integration management capabilities.
- Dedicated integration acceptance criteria have now been added to the SRS.
- Integration data requirements, permissions, tenant isolation,
  and operational scenarios still require validation.

Planned Action:

Validate AC-032 to AC-035 against the integration functional,
security, data, and operational requirements. DR-058 to DR-061
added in SRS Section 6.13. Confirm that the verification
scenarios are sufficient before implementation.

### GAP-008: International Localization

Related Business Requirement: BR-015

Status: Partially Resolved — acceptance criteria AC-052 to AC-055 added.

Issues:

- General localization requirements exist.
- Country-specific tax and accounting rules require research.
- Bangladesh-specific and international regulatory requirements
  must be validated separately.
- Currency, timezone, date, number, and formatting behavior
  require detailed scenarios.

Planned Action:

Prepare a localization and regional compliance research document.
AC-052 to AC-055 added in SRS Section 10.10. Do not claim legal
or regulatory compliance without verification.


<!-- DR-MAPPING-GAPS-START -->

### Data Requirement Gaps — DR Mapping Review

The following data requirement gaps were identified during semantic
review of the Business Requirements and the existing SRS Data Requirements.
Each gap has been addressed with new data requirements added to SRS
Section 6. New DR IDs (DR-044 to DR-062) were assigned following the
requirements governance process.

**DR-GAP-001 — Role-Based Access Data (BR-007)**

Status: Resolved — DR-044 to DR-049 added.

The SRS now includes explicit data requirements for role definitions,
permission definitions, role-to-permission assignments, user-to-role
assignments with tenant context, organizational or resource-level access
scopes, and tenant/platform-level isolation of access data.

**DR-GAP-002 — Workflow Configuration Data (BR-009)**

Status: Resolved — DR-050 to DR-053 added.

The SRS now includes data requirements for workflow definitions, approval
steps, workflow rules, workflow instances, execution states, and approval
history.

**DR-GAP-003 — Management Reporting Data (BR-013)**

Status: Resolved — DR-054 to DR-057 added.

The SRS now includes data requirements for report definitions, report
parameters, filters, aggregation settings, dashboard configurations, and
report access metadata.

**DR-GAP-004 — External Integration Data (BR-014)**

Status: Resolved — DR-058 to DR-061 added.

The SRS now includes data requirements for integration configurations,
secure credential references, field mappings, synchronization records,
execution history, and integration error details.

**DR-062 — Multi-Currency Data (BR-010)**

Status: Added — exchange rate data requirement (currency pair, rate,
source, effective date) added in SRS Section 6.14 to support GAP-004.

<!-- DR-MAPPING-GAPS-END -->

<!-- AC-MAPPING-GAPS-START -->

### Acceptance Criteria Coverage Gaps — AC Mapping Review

The following acceptance criteria coverage gaps were identified
during review of the Business Requirements and existing SRS
Acceptance Criteria. New AC IDs (AC-038 to AC-055) were assigned
following the requirements governance process.

**AC-GAP-001 — Common ERP Capabilities (BR-003)**

Status: Resolved — AC-038 to AC-042 added.

Separate business-process acceptance criteria are now included for
common ERP modules, including accounting, HR, inventory, sales,
and purchasing.

**AC-GAP-002 — Subscription Management (BR-008)**

Status: Resolved — AC-043 to AC-047 added.

Acceptance criteria are now included for subscription renewal, expiry,
suspension, payment status, and plan changes.

**AC-GAP-003 — Multiple Currencies (BR-010)**

Status: Resolved — AC-048 to AC-051 added.

Acceptance criteria are now included for transaction currency,
base currency, exchange rates, currency conversion, and precision.

**AC-GAP-004 — International Localization (BR-015)**

Status: Partially Resolved — AC-052 to AC-055 added.

Acceptance criteria are now included for language selection, tenant
language/timezone/format configuration, configurable tax and accounting
rules, and localized formatting. Country-specific tax, accounting, and
regulatory localization still require jurisdiction-specific validation.

<!-- AC-MAPPING-GAPS-END -->

## 6. Additional Acceptance Criteria

The following acceptance criteria were added for inclusion in
SRS Section 10. They are documented for review; formal Product
Owner approval remains **Pending** and is not implied. No criterion
listed here is presented as formally approved.

| ID | Related Business Requirement | Purpose |
|---|---|---|
| AC-032 | BR-014 | Integration configuration and administration |
| AC-033 | BR-014 | Integration authentication and security |
| AC-034 | BR-014 | Integration data exchange and integrity |
| AC-035 | BR-014 | Integration execution status and error handling |
| AC-036 | BR-012 | Customer customization validation |
| AC-037 | BR-013 | Management reporting validation |
| AC-038 | BR-003 | Common ERP capability: accounting |
| AC-039 | BR-003 | Common ERP capability: HR and employee management |
| AC-040 | BR-003 | Common ERP capability: inventory and warehouse |
| AC-041 | BR-003 | Common ERP capability: sales and customer management |
| AC-042 | BR-003 | Common ERP capability: purchase and procurement |
| AC-043 | BR-008 | Subscription status transition enforcement |
| AC-044 | BR-008 | Expired subscription module access block |
| AC-045 | BR-008 | Suspended subscription access block without data deletion |
| AC-046 | BR-008 | Subscription plan change entitlement synchronization |
| AC-047 | BR-008 | Payment status validation before subscription record update |
| AC-048 | BR-010 | Monetary precision and currency context |
| AC-049 | BR-010 | Transaction currency distinct from base currency |
| AC-050 | BR-010 | Currency conversion using stored exchange rates |
| AC-051 | BR-010 | Authorized base currency and exchange rate configuration |
| AC-052 | BR-015 | User interface language selection |
| AC-053 | BR-015 | Tenant language, timezone, and number/date format configuration |
| AC-054 | BR-015 | Configurable regional tax and accounting rules |
| AC-055 | BR-015 | Localized date, number, and currency formatting |
| AC-056 | BR-009 | Workflow creation |
| AC-057 | BR-009 | Workflow configuration changes |
| AC-058 | BR-009 | Workflow approval routing |
| AC-059 | BR-009 | Workflow version and history handling |
| AC-060 | BR-009 | Authorized workflow modification |

Their implementation and verification statuses remain Not Started.
Their coverage must continue to be validated against detailed
functional, security, data, and operational requirements.
Approval remains Pending.

## 7. Traceability Governance

1. Every business requirement must have at least one valid
   system-level mapping or a documented gap.
2. Every functional requirement should be linked to an applicable
   business requirement where such a relationship exists.
3. Non-functional requirements must be mapped where they materially
   support the business requirement.
4. Data and access requirements must be included where applicable.
5. Acceptance criteria must be specific enough to support
   objective verification.
6. Generic acceptance criteria must not be treated as complete
   verification of unrelated business capabilities.
7. Requirement changes must trigger an impact analysis.
8. Changes to the BRD or SRS must be reflected in this RTM.
9. Implementation status and verification status must be updated
   using actual development and test evidence.
10. The Product Owner shall review significant traceability changes.

### 7.1 Cross-Cutting Requirements (No Single Direct BR Mapping)

The independent traceability review identified requirements that are
legitimately **cross-cutting**: they apply across multiple business
requirements (and several BRs) but have no single direct BR→X mapping.
They are intentionally **not** assigned an artificial BR link; their
applicability is captured by NFR/security/audit/lifecycle provisions and
by references elsewhere. These remain tracked and are not "unmapped."

- **Functional (cross-cutting):** FR-017, FR-018, FR-020
  (authentication security); FR-029 (organization configuration);
  FR-062, FR-063, FR-064 (notifications); FR-065, FR-066, FR-067,
  FR-068 (audit logging).
- **Data (cross-cutting):** DR-029 to DR-039 (data retention, lifecycle,
  deletion, export, backup, restoration, migration, modeling standards).
- **Role & Permission (cross-cutting):** RP-027, RP-028, RP-029
  (authentication and session controls).
- **Acceptance Criteria (cross-cutting):** AC-021 to AC-025
  (data management); AC-026, AC-027, AC-028, AC-030 (non-functional).

Note: SRS §11.3 already permits FR without a BR "where such a
relationship exists." This classification documents which IDs have no
single direct BR mapping and why.

## 8. Review and Approval

| Review Item | Status |
|---|---|
| BRD requirement coverage | Initial review completed |
| Functional requirement mapping | Initial review completed |
| Non-functional requirement mapping | Initial review completed |
| Data requirement mapping | Completed — DR-GAP-001 to DR-GAP-004 resolved (DR-044 to DR-062) |
| Role and permission mapping | Initial review completed |
| Acceptance criteria mapping | Gaps resolved or documented — AC-GAP-001 to AC-GAP-003 resolved, AC-GAP-004 partially resolved (AC-038 to AC-060); GAP-003 resolved, GAP-004 partially resolved |
| Cross-cutting requirements | Classified — requirements with no single direct BR mapping documented in §7.1 |
| Industry-specific validation | Pending |
| Regional localization validation | Pending — partially addressed with AC-052 to AC-055 |
| Product Owner approval | Pending |

This document is an initial working draft.
It does not imply formal approval of the BRD, SRS, or product scope.

---

**Document End**
