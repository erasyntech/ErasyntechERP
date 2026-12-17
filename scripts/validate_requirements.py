#!/usr/bin/env python3
"""Requirements validation script for Erasyntech ERP.

Validates the BRD, SRS, RTM, and ADRs for:

1. No duplicate requirement IDs (within a document OR across documents).
2. IDs defined in their *canonical* document.
3. No missing IDs in contiguous sequences AND no unexpected extra IDs.
4. No invalid references (referenced but undefined IDs).
5. Valid GAP / DR-GAP / AC-GAP references and declared statuses
   (allowed vocabulary; no missing Status; SRS <-> RTM status match).
6. Markdown table column-count consistency.
7. Valid MoSCoW priority vocabulary for requirements that carry a priority.
8. Consistency of BR-to-FR/DR/RP/AC mappings between SRS section 11.1
   and RTM section 4 (same referenced IDs per business requirement).
9. SRS <-> RTM gap register symmetric matching (IDs and status).

Run from the project root:

    python scripts/validate_requirements.py

Exit code 0 = PASS, 1 = FAIL. Warnings do not fail; hard errors do.
"""

from pathlib import Path
import re
import sys

BASE = Path(__file__).resolve().parent.parent
BRD_PATH = BASE / "planning" / "requirements" / "BUSINESS-REQUIREMENTS-DOCUMENT.md"
SRS_PATH = BASE / "planning" / "requirements" / "SOFTWARE-REQUIREMENTS-SPECIFICATION.md"
RTM_PATH = BASE / "planning" / "requirements" / "REQUIREMENTS-TRACEABILITY-MATRIX.md"
ADR_DIR = BASE / "decisions" / "architecture-decisions"

# --- Requirement ID syntax -------------------------------------------------
ID_RE = re.compile(r"\b([A-Z]{2,})-(\d{3})\b")
# An ID as the FIRST cell of a table row: | ID-### description |
DEFINED_ID_RE = re.compile(r"^\|\s*([A-Z]{2,})-(\d{3})[^|]*\|", re.MULTILINE)
RANGE_RE = re.compile(r"\b([A-Z]{2,})-(\d{3})(?:\s+to\s+\1-(\d{3}))?")
# Gap identifiers (separate namespace, not requirement IDs).
GAP_RE = re.compile(r"\b(DR-GAP|AC-GAP|GAP)-(\d{3})\b")

# --- Canonical source per prefix ------------------------------------------
REQUIREMENT_PREFIXES = ["BR", "FR", "NFR", "DR", "RP", "AC", "SC", "OQ"]
SEQUENCE_PREFIXES = ["BR", "FR", "NFR", "DR", "RP", "AC", "SC", "OQ"]
CANONICAL_SOURCE = {
    "BR": "BRD", "FR": "SRS", "NFR": "SRS", "DR": "SRS", "RP": "SRS",
    "AC": "SRS", "SC": "SRS", "OQ": "SRS", "ADR": "ADR",
}
# Prefixes in the main requirement scan that are not requirement IDs.
EXEMPT_PREFIXES = {"BO", "GAP"}          # BO = business objectives; GAP handled separately
MAPPING_PREFIXES = {"FR", "NFR", "DR", "RP", "AC"}

# MoSCoW priority vocabulary (SRS section 9.1).
PRIORITY_OK = {"Must", "Should", "Could", "Won't", "Won't (This Release)"}
# Requirement prefixes that carry a MoSCoW priority column.
PRIORITY_PREFIXES = {"BR", "FR", "NFR", "DR", "RP"}

# Allowed gap-status keywords (first word before any "—" explanation).
GAP_STATUS_OK = {"Open", "Resolved", "Partially Resolved"}

errors: list[str] = []
warnings: list[str] = []


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        errors.append(f"File not found: {path}")
        return ""


# --- Reference-section stripping (so traceability tables are not counted
#     as definitions) -------------------------------------------------------
def strip_reference_sections(text: str, source: str) -> str:
    if source == "SRS":
        # Remove section 11 (traceability) which re-lists IDs.
        m = re.search(r"\n## 11\. Traceability", text)
        if m:
            n = re.search(r"\n## 12\. Open Questions", text[m.start():])
            end = m.start() + n.start() if n else len(text)
            return text[:m.start()] + text[end:]
    if source == "RTM":
        out = text
        for start_pat, end_pat in [(r"\n## 4\. ", r"\n## 5\. "),
                                   (r"\n## 6\. Additional Acceptance Criteria", r"\n## 7\. ")]:
            m = re.search(start_pat, out)
            if m:
                n = re.search(end_pat, out[m.start():])
                end = m.start() + n.start() if n else len(out)
                out = out[:m.start()] + out[end:]
        return out
    return text


def _truncate(seq, limit=15):
    seq = list(seq)
    return seq if len(seq) <= limit else seq[:limit] + ["..."]


def table_blocks(text: str):
    """Yield contiguous Markdown table blocks."""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            yield block
        else:
            i += 1


def cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def defined_ids(text: str):
    """IDs defined as the first cell of a table row."""
    out = []
    for m in DEFINED_ID_RE.finditer(text):
        out.append((m.group(1), int(m.group(2))))
    return out


def referenced_ids(text: str):
    """Every requirement-ID reference anywhere in the text."""
    return [(m.group(1), int(m.group(2))) for m in ID_RE.finditer(text)]


def expand_refs(text: str, restrict=None):
    """Expand 'X-001 to X-010' ranges and singletons into a set."""
    out = set()
    for m in RANGE_RE.finditer(text):
        pfx, a, b = m.group(1), int(m.group(2)), m.group(3)
        hi = int(b) if b else a
        if restrict and pfx not in restrict:
            continue
        out.update((pfx, n) for n in range(a, hi + 1))
    return out


def table_column_issues(text: str):
    issues = []
    for block in table_blocks(text):
        if len(block) < 2:
            continue
        counts = [len(cells(r)) for r in block]
        if len(set(counts)) > 1:
            issues.append(
                f"table column-count mismatch: rows have {sorted(set(counts))} "
                f"columns (starts '{block[0][:70]}...')"
            )
    return issues


# --- Gap parsing -----------------------------------------------------------
def gap_section(text: str, source: str) -> str:
    if source == "SRS":
        m = re.search(r"\n#### 11\.2\.", text)
        n = re.search(r"\n### 11\.3", text)
        return text[m.start():n.start()] if (m and n) else (text[m.start():] if m else "")
    if source == "RTM":
        m = re.search(r"\n## 5\. Identified Requirement Gaps", text)
        n = re.search(r"\n## 7\. Traceability Governance", text)
        return text[m.start():n.start()] if (m and n) else (text[m.start():] if m else "")
    return ""


def parse_gaps(text: str, source: str):
    """Return {gap_id: status_keyword_or_None} for gaps defined in a section."""
    sec = gap_section(text, source)
    found = {}
    # Definitions appear as '### GAP-001:' (RTM) or '**GAP-001 —' / '**DR-GAP-001 —' (SRS/RTM)
    pattern = re.compile(r"(?:###\s+|\*\*)(DR-GAP|AC-GAP|GAP)-(\d{3})\b")
    for m in pattern.finditer(sec):
        gid = f"{m.group(1)}-{int(m.group(2)):03d}"
        window = sec[m.end():m.end() + 500]
        sm = re.search(r"Status:\s*([A-Za-z ]+)", window)
        status = None
        if sm:
            kw = sm.group(1).strip()
            for allowed in GAP_STATUS_OK:
                if kw.startswith(allowed):
                    status = allowed
                    break
            if status is None:
                status = f"INVALID:{kw.split()[0] if kw.split() else kw}"
        found[gid] = status
    return found


def main() -> int:
    brd = read_text(BRD_PATH)
    srs = read_text(SRS_PATH)
    rtm = read_text(RTM_PATH)
    adr_text = ""
    adr_ids = set()
    if ADR_DIR.exists():
        for p in sorted(ADR_DIR.glob("ADR-*.md")):          # exclude README/index
            adt = p.read_text(encoding="utf-8")
            adr_text += adt + "\n"
            for m in re.finditer(r"^#\s*ADR-(\d{3})\b", adt, re.MULTILINE):
                adr_ids.add(("ADR", int(m.group(1))))

    docs = {"BRD": brd, "SRS": srs, "RTM": rtm, "ADR": adr_text}

    # --- Collect definitions across ALL documents (reference sections stripped) ---
    definitions: dict[tuple[str, int], list[str]] = {}   # (pfx,num) -> [sources]
    for source, text in docs.items():
        if source == "ADR":
            continue                                        # ADRs handled via heading scan
        for pfx, num in defined_ids(strip_reference_sections(text, source)):
            definitions.setdefault((pfx, num), []).append(source)
    for aid in adr_ids:
        definitions.setdefault(aid, []).append("ADR")

    # --- Canonical source + cross-document duplicate detection ---
    for (pfx, num), sources in sorted(definitions.items()):
        canonical = CANONICAL_SOURCE.get(pfx)
        # duplicate within one doc
        for s in set(sources):
            if sources.count(s) > 1:
                errors.append(f"Duplicate ID {pfx}-{num:03d} defined twice in {s}")
        # cross-document duplicate
        if len(set(sources)) > 1:
            errors.append(
                f"Cross-document duplicate definition {pfx}-{num:03d} in {sorted(set(sources))}"
            )
        # canonical source
        if canonical and canonical not in sources:
            errors.append(
                f"ID {pfx}-{num:03d} not defined in canonical document {canonical}"
            )
        if canonical and any(s != canonical for s in set(sources)):
            errors.append(
                f"ID {pfx}-{num:03d} defined in non-canonical document(s) "
                f"{sorted(set(sources) - {canonical})}; canonical is {canonical}"
            )

    all_defined = set(definitions.keys())

    # expose for report()
    globals()["ALL_DEFINED"] = all_defined
    summary: dict[str, list[int]] = {}
    for (pfx, num) in all_defined:
        summary.setdefault(pfx, []).append(num)
    globals()["SUMMARY"] = summary

    # --- Sequence: no missing AND no unexpected extra ---
    by_prefix: dict[str, set[int]] = {}
    for (pfx, num) in all_defined:
        if pfx in SEQUENCE_PREFIXES:
            by_prefix.setdefault(pfx, set()).add(num)
    for pfx in SEQUENCE_PREFIXES:
        nums = by_prefix.get(pfx, set())
        if not nums:
            continue
        ordered = sorted(nums)
        # contiguous 1..N with no duplicates (duplicates already reported)
        expected = list(range(1, len(ordered) + 1))
        if ordered != expected:
            expected_set = set(expected)
            missing = sorted(expected_set - nums)
            extra = sorted(nums - expected_set)
            parts = []
            if missing:
                parts.append("missing=" + ",".join(f"{pfx}-{n:03d}" for n in _truncate(missing)))
            if extra:
                parts.append("unexpected_extra=" + ",".join(f"{pfx}-{n:03d}" for n in _truncate(extra)))
            if not missing and not extra:
                parts.append(f"not contiguous: {_truncate(ordered)}")
            errors.append(f"{pfx} sequence error (" + "; ".join(parts) + ")")
        for n in nums:
            if n < 1:
                errors.append(f"Invalid {pfx} number {n:03d}")

    # --- Invalid requirement references ---
    for source, text in docs.items():
        for pfx, num in referenced_ids(text):
            if pfx in EXEMPT_PREFIXES:
                continue
            if (pfx, num) not in all_defined:
                errors.append(
                    f"Invalid reference {pfx}-{num:03d} in {source}: not defined in any document"
                )

    # --- Gap namespace: references + statuses + SRS<->RTM match ---
    srs_gaps = parse_gaps(srs, "SRS")
    rtm_gaps = parse_gaps(rtm, "RTM")
    defined_gaps = set(srs_gaps) | set(rtm_gaps)

    # validate gap references anywhere (DR-GAP/AC-GAP/GAP not exempt-checked above)
    for source, text in docs.items():
        for m in GAP_RE.finditer(text):
            gid = f"{m.group(1)}-{int(m.group(2)):03d}"
            if gid not in defined_gaps:
                errors.append(
                    f"Invalid gap reference {gid} in {source}: no such gap declared"
                )

    # status validation
    for source, gaps in [("SRS", srs_gaps), ("RTM", rtm_gaps)]:
        for gid, status in gaps.items():
            if status is None:
                errors.append(f"{source}: gap {gid} has no explicit Status declaration")
            elif not isinstance(status, str) or status not in GAP_STATUS_OK:
                errors.append(
                    f"{source}: gap {gid} has incorrect status '{status}'; "
                    f"allowed {sorted(GAP_STATUS_OK)}"
                )

    # SRS <-> RTM symmetric match + status agreement
    for gid in sorted(set(srs_gaps) | set(rtm_gaps)):
        in_srs = gid in srs_gaps
        in_rtm = gid in rtm_gaps
        if in_srs != in_rtm:
            errors.append(
                f"Gap {gid} appears in {'SRS' if in_srs else 'RTM'} but not the other"
            )
        elif srs_gaps[gid] != rtm_gaps[gid]:
            errors.append(
                f"Gap {gid} status mismatch: SRS='{srs_gaps[gid]}' RTM='{rtm_gaps[gid]}'"
            )

    # --- Table column counts ---
    for source, text in docs.items():
        if source == "ADR":
            continue
        for issue in table_column_issues(text):
            errors.append(f"[{source}] {issue}")

    # --- Priority vocabulary ---
    for source, text in docs.items():
        if source == "ADR":
            continue
        for block in table_blocks(strip_reference_sections(text, source)):
            for row in block[1:]:
                c = cells(row)
                if len(c) < 2:
                    continue
                m = ID_RE.match(c[0])
                if not m or m.group(1) not in PRIORITY_PREFIXES:
                    continue
                priority = c[-1]
                if priority not in PRIORITY_OK:
                    errors.append(
                        f"[{source}] {m.group(1)}-{m.group(2)} invalid priority "
                        f"'{priority}'; allowed {sorted(PRIORITY_OK)}"
                    )

    # --- SRS 11.1 <-> RTM 4 mapping consistency ---
    srs_map = extract_br_map(srs, srs_style=True)
    rtm_map = extract_br_map(rtm, srs_style=False)
    if set(srs_map) != set(rtm_map):
        errors.append(
            f"BR set mismatch SRS11.1 vs RTM4: "
            f"SRS-only={sorted(set(srs_map)-set(rtm_map))} RTM-only={sorted(set(rtm_map)-set(srs_map))}"
        )
    for br in sorted(set(srs_map) & set(rtm_map)):
        a = {x for x in srs_map[br] if x[0] in MAPPING_PREFIXES}
        b = {x for x in rtm_map[br] if x[0] in MAPPING_PREFIXES}
        if a != b:
            errors.append(
                f"Mapping mismatch for {br}: SRS11.1-only={sorted(a-b)} RTM4-only={sorted(b-a)}"
            )

    # --- Cross-cutting traceability classification presence ---
    if "Cross-Cutting Requirements" not in rtm:
        warnings.append("RTM does not classify cross-cutting requirements (section 7.1)")

    return report()


def extract_br_map(text: str, srs_style: bool):
    """Per-BR referenced IDs (FR/NFR/DR/RP/AC)."""
    if srs_style:
        block = text.split("### 11.1 Business-to-System Requirements Traceability", 1)[-1].split("### 11.2", 1)[0]
        hdr = lambda l: "Business Requirement" in l and "Functional Requirements" in l
    else:
        block = text.split("## 4. Business-to-System Requirements Traceability Matrix", 1)[-1].split("## 5.", 1)[0]
        hdr = lambda l: "Business Requirement | Functional Requirements" in l
    result = {}
    in_table = False
    for line in block.splitlines():
        if hdr(line):
            in_table = True
            continue
        if in_table and line.strip().startswith("|"):
            c = cells(line)
            if not c or not c[0] or c[0].startswith("---"):
                continue
            m = re.match(r"(BR)-(\d{3})", c[0])
            if not m:
                continue
            br = ("BR", int(m.group(2)))
            ids = set()
            # scan ONLY mapping columns (not traceability/status/gaps-notes)
            if srs_style:
                mapping_cells = c[1:4]      # FR ; combined NFR/DR/RP ; AC
            else:
                mapping_cells = c[1:6]      # FR ; NFR ; DR ; RP ; AC
            for cell in mapping_cells:
                ids |= expand_refs(cell, restrict=MAPPING_PREFIXES)
            ids.discard(br)
            result[br] = ids
        elif in_table and not line.strip().startswith("|"):
            in_table = False
    return result


def report() -> int:
    print("=" * 70)
    print("Erasyntech ERP - Requirements Validation Report")
    print("=" * 70)
    print("Documents checked: BRD, SRS, RTM, ADRs")
    print(f"Defined requirement IDs: {len(ALL_DEFINED)}")
    print("\n--- Summary by prefix ---")
    for pfx in sorted(SUMMARY):
        nums = sorted(SUMMARY[pfx])
        print(f"{pfx}: {len(nums)} defined ({pfx}-{nums[0]:03d} to {pfx}-{nums[-1]:03d})")
    print(f"\nErrors:   {len(errors)}")
    print(f"Warnings: {len(warnings)}")
    if errors:
        print("\n--- ERRORS ---")
        for e in errors:
            print(f"  [ERROR] {e}")
    if warnings:
        print("\n--- WARNINGS ---")
        for w in warnings:
            print(f"  [WARN]  {w}")
    print("\n" + "=" * 70)
    print("RESULT: " + ("VALIDATION FAILED" if errors else "VALIDATION PASSED"))
    return 1 if errors else 0


# populated in main() before report(); kept module-level for readability
ALL_DEFINED: set = set()
SUMMARY: dict = {}


if __name__ == "__main__":
    sys.exit(main())
