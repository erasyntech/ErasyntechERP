# OQ-020 — Data Residency and Cross-Border Legal Review Checklist

**Date:** 2026-12-04  
**Scope:** Cross-border hosting in AWS `ap-southeast-1` (Singapore) and DR in `ap-south-1` (Mumbai) for Bangladesh (`OQ-019`) tenants under the **Personal Data Protection Act, 2026**.

> [!IMPORTANT]
> This checklist identifies legal review items and does **not** constitute legal compliance certification.

---

| # | Legal / Residency Item | Status | Required Sign-Off |
|---|---|---|---|
| 1 | Verify PDPA 2026 cross-border transfer rules & adequacy/contractual safeguards for hosting personal data in Singapore (`ap-southeast-1`) and DR in Mumbai (`ap-south-1`) | **OPEN** | Qualified Bangladesh Legal Counsel |
| 2 | Verify whether any Bangladesh sector-specific regulations (e.g., Bangladesh Bank / financial / government entities) mandate in-country hosting | **OPEN** | Legal / Sector Compliance |
| 3 | Execute AWS Data Processing Addendum (DPA) and document Standard Contractual Clauses / cross-border transfer disclosures in tenant Terms & Privacy Notice | **OPEN** | Legal Counsel / Project Owner |
| 4 | Confirm customer-managed KMS CMK encryption & regional key isolation (`ap-southeast-1` vs `ap-south-1`) satisfies technical safeguard obligations | **Prepared (Tech)** | Security / Legal Review |
| 5 | Confirm `Healthcare` (`RESEARCH_ONLY / BLOCKED`) remains excluded from commercial launch | **Preserved (`BLOCKED`)** | Project Owner |
