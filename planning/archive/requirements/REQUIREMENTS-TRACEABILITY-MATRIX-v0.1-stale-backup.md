# Erasyntech ERP
# Requirements Traceability Matrix (RTM)

## Document Control

| Attribute | Value |
|---|---|
| Document Name | Requirements Traceability Matrix |
| Project | Erasyntech ERP |
| Product Owner | Erasyntech |
| Version | 0.1 |
| Status | Initial Draft |
| Source Business Requirements | BUSINESS-REQUIREMENTS-DOCUMENT.md |
| Source System Requirements | SOFTWARE-REQUIREMENTS-SPECIFICATION.md |
| Last Updated | 2026-11-29 |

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
- FR-001 to FR-076: Functional Requirements
- NFR-001 to NFR-050: Non-functional Requirements
- DR-001 to DR-043: Data Requirements
- RP-001 to RP-030: Roles and Permissions Requirements
- AC-001 to AC-031: Existing Acceptance Criteria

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
| BR-001 Multiple independent customers | FR-001 to FR-015 | NFR-016 to NFR-019 | DR-001 to DR-018 | RP-009 to RP-014 | AC-001 to AC-004 | Mapped | Not Started | Not Started | Validate customer lifecycle, tenant registration, provisioning, and operational isolation. |
| BR-002 Multiple industries | FR-008, FR-031, FR-049 to FR-052 | NFR-026, NFR-027 | DR-010, DR-043 | RP-015 to RP-018 | AC-016, AC-018 | Partially Mapped | Not Started | Not Started | Industry-specific business processes and package requirements require industry research and validation. |
| BR-003 Reusable common ERP capabilities | FR-041 to FR-048 | NFR-026 to NFR-030 | DR-014 to DR-023 | RP-015 to RP-018 | AC-018 | Partially Mapped | Not Started | Not Started | Validate the complete common ERP capability set, including accounting, HR, inventory, sales, and purchasing. |
| BR-004 Industry-specific modules | FR-031, FR-049 to FR-052 | NFR-026, NFR-027 | DR-010, DR-043 | RP-015 to RP-018 | AC-016 to AC-018 | Mapped | Not Started | Not Started | Detailed module requirements, dependencies, and industry acceptance scenarios remain to be researched. |
| BR-005 Optional module activation | FR-030 to FR-035, FR-037 to FR-039 | NFR-007 | DR-005 | RP-015 to RP-018 | AC-005, AC-016, AC-017 | Mapped | Not Started | Not Started | Validate entitlement enforcement, module dependencies, activation, deactivation, and subscription lifecycle behavior. |
| BR-006 Tenant data isolation | FR-011 to FR-015, FR-021, FR-025, FR-059 | NFR-001 to NFR-005, NFR-007 to NFR-009 | DR-008 to DR-013, DR-024 to DR-028 | RP-009 to RP-014 | AC-006 to AC-010, AC-019 | Mapped | Not Started | Not Started | Requires dedicated cross-tenant security tests, tenant routing tests, and database access verification. |
| BR-007 Role-based access | FR-021 to FR-025 | NFR-001, NFR-009 | Relevant access-control data requirements to be validated | RP-001 to RP-008, RP-015 to RP-022, RP-027 to RP-030 | AC-011 to AC-015, AC-019 | Mapped | Not Started | Not Started | Validate effective permissions, privilege escalation prevention, organizational scope, and separation of duties. |
| BR-008 Subscription management | FR-036 to FR-040 | NFR-007 | DR-004, DR-005 | Relevant SaaS administration permissions to be validated | AC-005 | Partially Mapped | Not Started | Not Started | Subscription lifecycle, renewal, expiry, payment status, suspension, and plan changes require detailed acceptance coverage. |
| BR-009 Configurable workflows | FR-054 | NFR-026 to NFR-030 | Workflow-related data structures to be validated | RP-019 to RP-022 | AC-018, AC-020 | Partially Mapped | Not Started | Not Started | Existing criteria verify approval behavior but do not fully cover workflow configuration, versioning, and modification. |
| BR-010 Multiple currencies | FR-041 | NFR-037, NFR-039 | DR-041 | Relevant financial authorization requirements to be validated | AC-031 | Partially Mapped | Not Started | Not Started | Dedicated functional requirements are needed for transaction currency, base currency, exchange rates, conversion, and currency precision. |
| BR-011 Multiple languages | FR-069 to FR-071 | NFR-036 | DR-042 | Relevant tenant language administration permissions to be validated | AC-031 | Mapped | Not Started | Not Started | Validate translation coverage, fallback language behavior, user preference, and tenant default language. |
| BR-012 Customer-specific customization | FR-053 to FR-057 | NFR-026 to NFR-028, NFR-030, NFR-031 | DR-043 | Customization administration permissions to be validated | AC-036 | Partially Mapped | Not Started | Not Started | Acceptance coverage exists; customization permissions, extension security, and end-to-end scenarios still require validation. |
| BR-013 Management reporting | FR-046, FR-055, FR-058 to FR-061 | NFR-011, NFR-014 | Reporting data requirements to be validated | Report-specific access permissions to be validated | AC-019, AC-037 | Partially Mapped | Not Started | Not Started | Acceptance coverage exists; reporting data requirements, permissions, and supported export scenarios still require validation. |
| BR-014 External integrations | FR-072 to FR-076 | NFR-001 to NFR-005, NFR-007 to NFR-009, NFR-031, NFR-047 to NFR-050 | Integration data requirements to be validated | RP-001 to RP-008, where applicable | AC-032 to AC-035 | Partially Mapped | Not Started | Not Started | Acceptance coverage exists; integration data requirements, permissions, tenant isolation scenarios, and operational behavior still require validation. |
| BR-015 International localization | FR-041, FR-069 to FR-071 | NFR-036 to NFR-040 | DR-040 to DR-042 | Regional configuration permissions to be validated | AC-031 | Partially Mapped | Not Started | Not Started | Detailed regional tax, accounting, legal, date, number, and formatting requirements require country-specific validation. |

## 5. Identified Requirement Gaps

The following gaps require resolution before the relevant
requirements can be considered fully covered.

### GAP-001: Industry-specific Requirements

Related Business Requirements: BR-002, BR-004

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

Issues:

- Subscription renewal and expiration scenarios need explicit
  acceptance coverage.
- Subscription suspension and reactivation need validation.
- Plan changes and entitlement synchronization require testing.

Planned Action:

Expand subscription lifecycle acceptance criteria.

### GAP-003: Workflow Configuration Acceptance Coverage

Related Business Requirement: BR-009

Issues:

- Existing acceptance criteria verify approval enforcement.
- They do not fully verify workflow configuration and modification.
- Workflow versioning and change history require further analysis.

Planned Action:

Add detailed workflow configuration and lifecycle acceptance
criteria.

### GAP-004: Multi-Currency Functional Requirements

Related Business Requirement: BR-010

Issues:

- Existing requirements define configurable currency handling
  and monetary data precision.
- Detailed multi-currency business behavior is not yet specified.
- Exchange-rate management and currency conversion need validation.
- Base currency and transaction currency behavior need definition.

Planned Action:

Research accounting requirements and define dedicated functional
requirements and acceptance criteria.

### GAP-005: Customer Customization Acceptance Coverage

Related Business Requirement: BR-012

Issues:

- Custom fields, configurable workflows, reports, and extensions
  have functional requirements.
- Dedicated end-to-end acceptance coverage is incomplete.
- Tenant isolation and security of customer extensions require
  explicit verification.

Planned Action:

AC-036 is now included in the SRS. Validate its coverage against customization permissions, extension security, and end-to-end customization scenarios.

### GAP-006: Management Reporting Acceptance Coverage

Related Business Requirement: BR-013

Issues:

- Report generation, filters, and dashboards have functional
  requirements.
- Existing AC-019 verifies report data authorization only.
- Report output, filtering, dashboard configuration, and export
  require additional acceptance coverage.

Planned Action:

AC-037 is now included in the SRS. Validate its coverage against reporting data requirements, access permissions, filtering, dashboards, and export scenarios.

### GAP-007: External Integration Acceptance Coverage

Related Business Requirement: BR-014

Issues:

- FR-072 to FR-076 define integration management capabilities.
- Dedicated integration acceptance criteria have now been added to the SRS.
- Integration data requirements, permissions, tenant isolation,
  and operational scenarios still require validation.

Planned Action:

Validate AC-032 to AC-035 against the integration functional,
security, data, and operational requirements. Confirm that
the verification scenarios are sufficient before implementation.

### GAP-008: International Localization

Related Business Requirement: BR-015

Issues:

- General localization requirements exist.
- Country-specific tax and accounting rules require research.
- Bangladesh-specific and international regulatory requirements
  must be validated separately.
- Currency, timezone, date, number, and formatting behavior
  require detailed scenarios.

Planned Action:

Prepare a localization and regional compliance research document.
Do not claim legal or regulatory compliance without verification.

## 6. Additional Acceptance Criteria

The following acceptance criteria were reviewed and approved
by the Product Owner for inclusion in SRS Section 10.

| ID | Related Business Requirement | Purpose |
|---|---|---|
| AC-032 | BR-014 | Integration configuration and administration |
| AC-033 | BR-014 | Integration authentication and security |
| AC-034 | BR-014 | Integration data exchange and integrity |
| AC-035 | BR-014 | Integration execution status and error handling |
| AC-036 | BR-012 | Customer customization validation |
| AC-037 | BR-013 | Management reporting validation |

Their implementation and verification statuses remain Not Started.
Their coverage must continue to be validated against detailed
functional, security, data, and operational requirements.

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

## 8. Review and Approval

| Review Item | Status |
|---|---|
| BRD requirement coverage | Initial review completed |
| Functional requirement mapping | Initial review completed |
| Non-functional requirement mapping | Initial review completed |
| Data requirement mapping | Initial review completed |
| Role and permission mapping | Initial review completed |
| Acceptance criteria mapping | Gaps identified |
| Industry-specific validation | Pending |
| Regional localization validation | Pending |
| Product Owner approval | Pending |

This document is an initial working draft.
It does not imply formal approval of the BRD, SRS, or product scope.

---

**Document End**
