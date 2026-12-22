# OQ-019 — Personal Data Protection Act, 2026 Assessment

**Date:** 2026-12-04  
**Statute:** Personal Data Protection Act, 2026 (Act No. 63 of 2026, enacted April 10, 2026; core provisions retroactive from November 6, 2025)

---

## 1. Obligations & Technical Alignment

| Obligation | Platform Status | Remaining Gap / Blocker |
|---|---|---|
| **Lawful Processing & Consent** | BFF authentication + explicit tenant onboarding | Consent-capture UI & privacy notice require legal sign-off |
| **Data-Subject Rights (Access/Correction/Erasure/Portability)** | `RetentionGovernanceService` supports per-tenant legal holds & guarded purge | Self-service DSAR export/erasure workflow not yet built |
| **Security Safeguards** | Database-per-tenant isolation, `require_access`, OQ-013 TOTP MFA, OQ-014 `AwsSecretsManagerStore`, OWASP headers | Phased CDO / breach-notification SLA (`NDMA`) requires legal/ops runbook |
| **Retention Reconciliation (`OQ-015`)** | 7-year audit (`D-10` immutable), 90-day operational retention preserved | Legal hold overrides purge when statutory/dispute hold applies |
| **Cross-Border Transfers** | Reserved for **`OQ-020`** (Hosting Region & Data Residency) | Remains open until `OQ-020` is decided |
