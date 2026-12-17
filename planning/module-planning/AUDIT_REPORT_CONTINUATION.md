## G. OPEN ISSUES REGISTER (continued)

| Issue ID | Industry | Issue | Evidence | Impact | Recommended Future Action |
|---|---|---|---|---|---|
| OI-06 | Retail | **Reclassification audit trail missing** | Six capabilities reclassified from Inferred to Unverified without source evidence shown | Cannot verify reclassification basis | Document reclassification evidence or revert |
| OI-07 | Retail | **Constructed CU IDs not in source** | CU-1 through CU-29 may be analysis artifacts | Canonical IDs should trace to source | Use source capability names directly |
| OI-08 | Healthcare | **Evidence completeness FAIL/OPEN** | BMDC/DGDA blocked; no Bangladesh patient-data statute; HIPAA not assumed; CSS-6 borderline unconfirmed | Cannot upgrade to full PASS | Keep as CONDITIONAL PASS; do not claim production readiness |
| OI-09 | Healthcare | **Zero Verified Healthcare table entries** | Source-recorded table: V0/I4/P0/U6 (10 rows) | No Tryton-native healthcare module established | Domain-specific research required (OQ-018-OQ-021) |
| OI-10 | Healthcare | **CSS-6 borderline to MOD-16 unconfirmed** | Public-health dashboard integration (CSS-6) related to Public-Health Reporting (L860) and MOD-16 | Potential double-count if merged | Keep separate; no merge |
| OI-11 | Manufacturing | **§7.2 vs §6.1 metric mismatch** | §7.2: 37; §6.1 canonical: 20 (excl Common) | Different denominators not clearly labeled | Add explicit note distinguishing Phase 2 research from Task 4.2 canonical |
| OI-12 | All (except GenBus) | **§7.2 vs §6.x metric mismatch** | §7.2 uses Phase 2 research counts; §6.x uses Task 4.2 evidence-based canonical | Cross-section comparison misleading | Document the two counting methodologies in each section |
| OI-13 | General Business | **§8.1 maps only 5/8 Common Core + MOD-16** | §8.1: MOD-01,02,12,18 explicit; MOD-16 no row; MOD-03,04,05,11 omitted | Evidence gaps for GenBus applicability | Research Phase 2 applicability for omitted modules |
| OI-14 | NGO | **Common ERP MOD-07/MOD-08 classification** | Line 812: "HR/Attendance (MOD-07, MOD-08) — verified" | MOD-07 is Optional/Advanced; MOD-08 is Common Supporting per Task 4.1 | Align labels with Task 4.1 |
| OI-15 | Manufacturing | **MOD-05, MOD-18 audit-assigned** | Not in explicit §6.1 Common ERP list (7 entries) | Provenance correctly labeled but not source-recorded | Consider adding to explicit list for completeness |