# Validation Catalogue
## Erasyntech ERP — Task 4.4 Step 3

**Document Status:** ACTIVE — Step 3 Deliverable  
**Date:** 2026-12-03  
**Phase:** 4 — Module Planning  
**Task:** 4.4 Step 3 — Phase D.5  

---

## 1. Purpose

This catalogue defines **14 explicit validation checks** (per MR-05) that must all be independently reproduced to satisfy acceptance criterion AC-09. No check may be replaced, omitted, or modified without explicit Project Owner authorization.

**Important:** These are **not** a copy of Task 4.3's 15 checks (AC-09 verifies they are a dedicated catalogue with different scope and methodology).

Each check defines: Check ID, Purpose, Input, Verification Procedure, and PASS/FAIL/PARTIAL/BLOCKED/NOT APPLICABLE conditions.

---

## 2. Validation Check List

| Check ID | Purpose | Input | Verification Procedure | Conditions |
|----------|---------|-------|----------------------|------------|
| **VC-01** | Confirm Tier 1 evidence is the **only** source that can independently establish a confirmed activation edge | All collected Tier 1, 2, 3, 4, 5 evidence items | Procedure: Review each evidence item against CR-02 Tier 1 requirement. Check: Does this item have a direct, exact-version `tryton.cfg depends` declaration?<br>**PASS:** All Tier 1 items have direct `tryton.cfg depends`; Tier 2/3 items explicitly labeled as corroborating/supporting only; Tier 4/5 items explicitly excluded.<br>**FAIL:** Any Tier 2/3 item presented as sufficient for confirmed edge; any Tier 4/5 item used to confirm an edge.<br>**PARTIAL:** Some items misclassified but corrective action documented.<br>**BLOCKED:** OQ-007 unresolved preventing full classification.<br>**NOT APPLICABLE:** No evidence collected yet (documented rationale). | |
| **VC-02** | Verify that **Tier 2 official documentation** is used only as corroborating evidence, **not** as a basis for confirmed edges | List of all Tier 2 evidence items in EVIDENCE-STANDARDS.md and TRYTON-DEPENDS-EVIDENCE-LOG.md | Procedure: For each Tier 2 item, confirm it references `docs.tryton.org` for Tryton 8.2.x and explicitly states it supports but does not establish a confirmed edge. Check that no Tier 2 item is used as the sole basis for a graph edge.<br>**PASS:** All Tier 2 items labeled as corroborating only; no graph edge relies solely on Tier 2.<br>**FAIL:** Any Tier 2 item used as sole basis for a graph edge.<br>**PARTIAL:** Some Tier 2 items misclassified; corrective action documented.<br>**BLOCKED:** OQ-007 unresolved.<br>**NOT APPLICABLE:** No Tier 2 items collected (documented rationale). | |
| **VC-03** | Verify that **Tier 3 source-code inspection** is used only as supporting evidence, **not** as a basis for confirmed edges | List of all Tier 3 evidence items | Procedure: For each Tier 3 item, confirm it involves source-code inspection at exact Git tag/commit for Tryton 8.2.4 and that it verifies but does not replace Tier 1. Check that no graph edge is tagged as Tier 1 solely on Tier 3 verification.<br>**PASS:** All Tier 3 items labeled as supporting only; no graph edge relies solely on Tier 3.<br>**FAIL:** Any Tier 3 item used as sole basis for a confirmed edge.<br>**PARTIAL:** Some Tier 3 items misclassified; corrective action documented.<br>**BLOCKED:** Git repository access prevented full inspection.<br>**NOT APPLICABLE:** No Tier 3 items collected (documented rationale). | |
| **VC-04** | Verify that **Tier 4 (Data_Flow / Functional Dependency)** is **explicitly excluded** from the technical activation graph per CR-02 | List of all Task 4.3 REL records and any Tier 4 evidence items | Procedure: For each functional dependency from Task 4.3, confirm it is marked as "cross-reference only" and does **not** appear as a technical activation edge in ACTIVATION-DEPENDENCY-GRAPH-V2.md. Check that no Data_Flow relationship is converted to a technical edge.<br>**PASS:** All Task 4.3 REL records marked as cross-reference only; zero Data_Flow edges in the confirmed graph.<br>**FAIL:** Any Data_Flow edge appears in the confirmed graph.<br>**PARTIAL:** Some Data_Flow edges tentatively included but documented as unconfirmed.<br>**BLOCKED:** OQ-007 unresolved.<br>**NOT APPLICABLE:** No Task 4.3 REL records reviewed (documented rationale). | |
| **VC-05** | Verify that **Tier 5 (Inferred / Derived Relationships)** are **explicitly excluded** from the technical activation graph | List of all inferred/derived relationship claims | Procedure: For each inferred or derived relationship claim (from business process, naming conventions, architectural assumptions), confirm it is marked as "cross-reference only" and does **not** appear as a technical activation edge. Check that no logical derivation is presented as confirmed evidence.<br>**PASS:** All Tier 5 items excluded from confirmed graph; explicit derivation status labels applied.<br>**FAIL:** Any inferred relationship presented as confirmed evidence.<br>**PARTIAL:** Some inferred items tentatively included but documented as unconfirmed.<br>**BLOCKED:** Insufficient documentation.<br>**NOT APPLICABLE:** No Tier 5 items collected (documented rationale). | |
| **VC-06** | Verify **graph direction consistency** — all edges follow `dependent → prerequisite` convention (MR-01) | Edge list from ACTIVATION-DEPENDENCY-GRAPH-V2.md | Procedure: For each of the 38 edges in the confirmed graph, verify that the edge direction matches the convention: the dependent module (edge source) declares the dependency in its `tryton.cfg depends` field, and the prerequisite module (edge target) is the declared dependency. Check for any reversed edges or ambiguous direction.<br>**PASS:** All 38 edges follow `dependent → prerequisite`; no reversed or ambiguous edges.<br>**FAIL:** Any edge direction reversed or ambiguous.<br>**PARTIAL:** Direction correct for majority; one ambiguous edge documented with rationale.<br>**BLOCKED:** OQ-007 unresolved prevents direction verification for affected modules.<br>**NOT APPLICABLE:** Graph not yet constructed (documented rationale). | |
| **VC-07** | Verify **no directed cycles** exist in the confirmed Tier 1 graph | Edge list from ACTIVATION-DEPENDENCY-GRAPH-V2.md (38 edges) | Procedure: Apply cycle-detection algorithm to the 38-edge directed graph. Confirm no cycle exists where a module depends (transitively) on itself. Per prior analysis, the graph is a DAG; verify this holds.<br>**PASS:** No directed cycles; graph is a DAG.<br>**FAIL:** One or more directed cycles detected.<br>**PARTIAL:** Potential cycle identified but not confirmed; further analysis recommended.<br>**BLOCKED:** Insufficient edge data for cycle detection.<br>**NOT APPLICABLE:** Graph not yet constructed (documented rationale). | |
| **VC-08** | Verify **all prerequisites referenced in edges exist in Tryton 8.2.4** | List of all prerequisite modules from edge inventory (EVD entries) | Procedure: For each of the 38 edges, confirm the prerequisite module exists in Tryton 8.2.4 core or authorized addons (per EVD verification in TRYTON-DEPENDS-EVIDENCE-LOG.md). Check that no edge references a module known to be absent (e.g., `stock_account` per GAP-009).<br>**PASS:** All 38 prerequisite modules exist in Tryton 8.2.4; no references to absent modules.<br>**FAIL:** Any prerequisite module absent from Tryton 8.2.4.<br>**PARTIAL:** Some prerequisites absent; others verified; documented gap.<br>**BLOCKED:** Git repository access prevented full verification.<br>**NOT APPLICABLE:** No edges to verify (documented rationale). | |
| **VC-09** | Verify **prerequisite identity** — each declared prerequisite matches a verified module identity in Tryton 8.2.4 | Prerequisite module names from edge inventory | Procedure: For each prerequisite module name in the 38 edges, confirm it matches a verified module from the TRYTON-DEPENDS-EVIDENCE-LOG.md prerequisite identity verification (Section 5). Check for any module name mismatches or aliases.<br>**PASS:** All 38 prerequisite names match verified modules; no mismatches.<br>**FAIL:** Any prerequisite name does not match a verified module.<br>**PARTIAL:** Most match; one or two mismatches documented.<br>**BLOCKED:** Access prevented full verification.<br>**NOT APPLICABLE:** No prerequisites to verify (documented rationale). | |
| **VC-10** | Verify **version consistency** — all evidence is from Tryton 8.2.4 (provisional research baseline) | All evidence items from TRYTON-DEPENDS-EVIDENCE-LOG.md and EVIDENCE-STANDARDS.md | Procedure: For each evidence item, confirm the Tryton version field reads "8.2.4". Check for any evidence from other versions (e.g., 8.2.3, 8.3.0) that was inadvertently included. Verify Git tag is `8.2.4`.<br>**PASS:** All evidence from Tryton 8.2.4; no version discrepancies.<br>**FAIL:** Any evidence from other Tryton versions.<br>**PARTIAL:** Most evidence from 8.2.4; one or two from other versions documented.<br>**BLOCKED:** OQ-007 unresolved prevents version finalization.<br>**NOT APPLICABLE:** No evidence yet collected (documented rationale). | |
| **VC-11** | Verify **Git tag provenance** — all evidence traceable to Git tag `8.2.4` | All evidence items with Git tag field | Procedure: For each evidence item, confirm the Git tag field reads `8.2.4`. Check for any tags like `8.2`, `8.2.3`, `master`, or other designations. Verify that "pending" entries have a plan for SHA capture.<br>**PASS:** All Git tags are `8.2.4`; "pending" SHAs have capture plan documented.<br>**FAIL:** Any Git tag other than `8.2.4`.<br>**PARTIAL:** Most tags are `8.2.4`; one or two other tags documented with rationale.<br>**BLOCKED:** Repository access prevented tag verification.<br>**NOT APPLICABLE:** No evidence yet collected (documented rationale). | |
| **VC-12** | Verify **edge coverage** — all MOD-ID pairs with confirmed Tier 1 evidence are represented in the graph | MOD-ID mapping from MOD-ID-TRYTON-MAPPING.md and edge list from ACTIVATION-DEPENDENCY-GRAPH-V2.md | Procedure: Cross-reference the 38 edges with the MOD-ID mapping table. For each MOD-ID that has verified or inferred Tryton module mapping, confirm at least one edge exists in the graph. Check that no MOD-ID with valid mapping is excluded from the graph without rationale.<br>**PASS:** All MOD-IDs with valid mappings have at least one graph edge; exclusions (MOD-09, no-mapping MOD-IDs) documented.<br>**FAIL:** Any MOD-ID with valid mapping has zero graph edges.<br>**PARTIAL:** Most MOD-IDs have edges; one or two gaps documented.<br>**BLOCKED:** OQ-007 unresolved prevents final mapping for affected MOD-IDs.<br>**NOT APPLICABLE:** Graph not yet related to MOD-ID mapping (documented rationale). | |
| **VC-13** | Verify **acceptance criteria statuses** — AC-01 through AC-13 each have documented evaluation status | Acceptance criteria table from the approved proposal | Procedure: For each of AC-01 through AC-13, confirm a documented evaluation status of PASS, FAIL, PARTIAL, BLOCKED, or NOT APPLICABLE with supporting rationale. No criterion may be unclassified. Check that BLOCKED and PARTIAL are never counted as PASS (per §8.1 rules).<br>**PASS:** All 13 criteria have documented statuses; BLOCKED/PARTIAL never count as PASS.<br>**FAIL:** Any criterion unclassified; or BLOCKED/PARTIAL counted as PASS.<br>**PARTIAL:** Some criteria unclassified; corrective action documented.<br>**BLOCKED:** OQ-007 or GAP-001 preventing classification of some criteria.<br>**NOT APPLICABLE:** Some criteria legitimately do not apply (documented rationale per §8.1). | |
| **VC-14** | Verify **five criterion status rules** are correctly applied | §8.1 rules from the approved proposal | Procedure: Confirm the following rules are documented and applied:<br>1. BLOCKED must never be counted as PASS<br>2. PARTIAL must never be counted as PASS<br>3. NOT APPLICABLE requires documented rationale in closure record<br>4. Missing evidence must not be treated as proof of no dependency<br>5. Final verdict must transpar reflect incomplete evidence or blocked criteria<br>**PASS:** All 5 rules documented and applied; no violations.<br>**FAIL:** Any rule violated (e.g., BLOCKED counted as PASS).<br>**PARTIAL:** Some rules documented; one or two needing clarification.<br>**BLOCKED:** OQ-007 or GAP-001 preventing full compliance documentation.<br>**NOT APPLICABLE:** Rules documentation not yet complete (documented rationale). | |

---

## 2. Validation Execution Status

| Check ID | PASS | FAIL | PARTIAL | BLOCKED | NOT APPLICABLE |
|----------|------|------|---------|---------|----------------|
| VC-01 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-02 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-03 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-04 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-04 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-05 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-06 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-07 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-08 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-09 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-10 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-11 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-12 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-13 | ✅ | ❌ | ❌ | ❌ | ❌ |
| VC-14 | ✅ | ❌ | ❌ | ❌ | ❌ |

**Current Status:** All 14 validation checks are **initialized** (setups complete, ready for execution).

**Note:** These checks will be formally executed during Phase D, and results recorded in the Step 3 closure record. Each check must achieve PASS status for the overall Step 3 verdict to be CONDITIONAL PASS or PASS (per §8.3 rules).

---

## 3. Change Control

This catalogue must not be modified during Step 3 execution without explicit Project Owner authorization. Any required changes must be documented with rationale and recorded in the Step 3 closure record.

The only authorized modifications are:
- Corrections of typos or formatting errors
- Updates to "pending" statuses when Git SHAs are captured
- Clarification of "NOT APPLICABLE" rationales

All other changes require formal authorization.

---

**End of Validation Catalogue**