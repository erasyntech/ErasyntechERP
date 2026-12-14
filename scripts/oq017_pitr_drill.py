"""OQ-017 Local Disposable PostgreSQL 18.6 PITR Restore Drill.

Implements the three-level OQ-017 PITR verification specification:
- Level 1: Basebackup integrity and internal WAL verification via pg_verifybackup
  (without --no-parse-wal) on a plain-format (-Fp -Xs) backup with backup_manifest.
- Level 2: Backup metadata extraction (backup_label, archived *.backup history file,
  pg_controldata, backup_manifest WAL-Ranges), timeline ancestry (.history) validation,
  pg_switch_wal() no-op/switch validation, and independent external archive continuity
  verified via the configured restore_command.
- Level 3: Isolated single-writer LSN-targeted PITR restore (recovery_target_lsn,
  recovery_target_inclusive=on, recovery_target_action='promote'), target-reached proof
  from PostgreSQL recovery logs and replay LSN, T1/T2 data assertions, and UTC RPO/RTO
  metric calculation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover - allows pure unit tests without psycopg
    psycopg = None  # type: ignore[assignment]
    dict_row = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[1]
PLATFORM_ROOT = REPO_ROOT / "platform"
if str(PLATFORM_ROOT) not in sys.path:
    sys.path.insert(0, str(PLATFORM_ROOT))

PG_BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")
WAL_FILENAME_RE = re.compile(r"^([0-9A-F]{8})([0-9A-F]{8})([0-9A-F]{8})$")
LSN_RE = re.compile(r"^([0-9A-Fa-f]{1,8})/([0-9A-Fa-f]{1,8})$")
ARCHIVE_WAIT_TIMEOUT_S = 60.0
ARCHIVE_POLL_INTERVAL_S = 0.5
RESTORE_PROMOTE_TIMEOUT_S = 60.0
RPO_TARGET_S = 900.0
RTO_TARGET_S = 7200.0


@dataclass(frozen=True)
class WalSegment:
    """Parsed PostgreSQL WAL segment identifier."""

    tli: int
    log_id: int
    seg_id: int
    segno: int
    name: str


def parse_lsn(lsn: str) -> int:
    """Parse a PostgreSQL X/Y LSN string into a 64-bit unsigned integer."""
    m = LSN_RE.match(lsn.strip())
    if not m:
        raise ValueError(f"Invalid PostgreSQL LSN format: {lsn!r}")
    hi = int(m.group(1), 16)
    lo = int(m.group(2), 16)
    return (hi << 32) | lo


def format_lsn(value: int) -> str:
    """Format a 64-bit unsigned integer as PostgreSQL X/Y LSN."""
    if value < 0 or value > 0xFFFFFFFFFFFFFFFF:
        raise ValueError(f"LSN integer out of uint64 range: {value}")
    return f"{(value >> 32) & 0xFFFFFFFF:X}/{value & 0xFFFFFFFF:08X}"


def segments_per_log_id(wal_segment_size: int) -> int:
    """Return the number of WAL segments per 32-bit log ID."""
    if wal_segment_size <= 0 or (wal_segment_size & (wal_segment_size - 1)) != 0:
        raise ValueError(f"Invalid wal_segment_size (must be power of 2): {wal_segment_size}")
    if 0x100000000 % wal_segment_size != 0:
        raise ValueError(f"wal_segment_size does not divide 4GiB: {wal_segment_size}")
    return 0x100000000 // wal_segment_size


def parse_wal_segment_name(filename: str, wal_segment_size: int) -> WalSegment:
    """Parse a strict 24-hex-character WAL segment filename."""
    m = WAL_FILENAME_RE.match(filename.strip())
    if not m:
        raise ValueError(f"Invalid WAL segment filename: {filename!r}")
    tli = int(m.group(1), 16)
    log_id = int(m.group(2), 16)
    seg_id = int(m.group(3), 16)
    segs_per_id = segments_per_log_id(wal_segment_size)
    if tli < 1 or seg_id >= segs_per_id:
        raise ValueError(f"WAL segment components out of range for size {wal_segment_size}: {filename!r}")
    segno = (log_id * segs_per_id) + seg_id
    return WalSegment(tli=tli, log_id=log_id, seg_id=seg_id, segno=segno, name=filename.strip())


def format_wal_segment_name(tli: int, segno: int, wal_segment_size: int) -> WalSegment:
    """Format a timeline ID and linear segment number into a WalSegment."""
    if tli < 1 or segno < 0:
        raise ValueError(f"Invalid timeline ({tli}) or segment number ({segno})")
    segs_per_id = segments_per_log_id(wal_segment_size)
    log_id = segno // segs_per_id
    seg_id = segno % segs_per_id
    name = f"{tli:08X}{log_id:08X}{seg_id:08X}"
    return WalSegment(tli=tli, log_id=log_id, seg_id=seg_id, segno=segno, name=name)


def lsn_to_seg(
    tli: int,
    lsn: int,
    wal_segment_size: int,
    *,
    boundary_prev: bool = False,
) -> WalSegment:
    """Map (timeline, LSN) to a WAL segment, using lsn-1 on exact boundaries when boundary_prev=True."""
    if lsn < 0:
        raise ValueError(f"LSN cannot be negative: {lsn}")
    effective_lsn = lsn - 1 if (boundary_prev and lsn > 0 and lsn % wal_segment_size == 0) else lsn
    segno = effective_lsn // wal_segment_size
    return format_wal_segment_name(tli, segno, wal_segment_size)


def compare_same_timeline_segments(a: WalSegment, b: WalSegment) -> int:
    """Compare two WAL segments on the same timeline (-1, 0, 1). Raises on cross-timeline."""
    if a.tli != b.tli:
        raise ValueError(
            f"Refusing direct segment comparison across timelines ({a.tli} vs {b.tli}); "
            "resolve via timeline history switchpoints."
        )
    if a.segno < b.segno:
        return -1
    if a.segno > b.segno:
        return 1
    return 0


def parse_pg_controldata(output: str) -> dict[str, Any]:
    """Parse key fields from pg_controldata output."""
    wal_seg_size: int | None = None
    checkpoint_tli: int | None = None
    checkpoint_lsn: int | None = None
    redo_lsn: int | None = None

    for raw_line in output.splitlines():
        if ":" not in raw_line:
            continue
        key, val = raw_line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if key == "Bytes per WAL segment":
            wal_seg_size = int(val)
        elif key == "Latest checkpoint's TimeLineID":
            checkpoint_tli = int(val)
        elif key == "Latest checkpoint location":
            checkpoint_lsn = parse_lsn(val)
        elif key == "Latest checkpoint's REDO location":
            redo_lsn = parse_lsn(val)

    if wal_seg_size is None or checkpoint_tli is None:
        raise ValueError("pg_controldata output missing Bytes per WAL segment or Latest checkpoint's TimeLineID")
    segments_per_log_id(wal_seg_size)
    return {
        "wal_segment_size": wal_seg_size,
        "checkpoint_tli": checkpoint_tli,
        "checkpoint_lsn": checkpoint_lsn,
        "redo_lsn": redo_lsn,
    }


def parse_backup_label(text: str) -> dict[str, Any]:
    """Parse backup_label metadata."""
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        if ":" not in raw_line:
            continue
        key, val = raw_line.split(":", 1)
        fields[key.strip()] = val.strip()

    if "START WAL LOCATION" not in fields or "START TIMELINE" not in fields:
        raise ValueError("backup_label missing START WAL LOCATION or START TIMELINE")
    m = re.match(r"^([0-9A-Fa-f]+/[0-9A-Fa-f]+)\s+\(file\s+([0-9A-F]{24})\)$", fields["START WAL LOCATION"])
    if not m:
        raise ValueError(f"Unparseable START WAL LOCATION in backup_label: {fields['START WAL LOCATION']!r}")

    return {
        "start_wal_location_raw": fields["START WAL LOCATION"],
        "start_lsn": parse_lsn(m.group(1)),
        "start_wal_file": m.group(2),
        "start_tli": int(fields["START TIMELINE"]),
        "checkpoint_lsn": parse_lsn(fields["CHECKPOINT LOCATION"]) if "CHECKPOINT LOCATION" in fields else None,
        "backup_from": fields.get("BACKUP FROM", "").lower(),
        "start_time": fields.get("START TIME", ""),
        "label": fields.get("LABEL", ""),
    }


def parse_backup_manifest(manifest_path: Path) -> list[dict[str, Any]]:
    """Parse and validate all WAL-Ranges entries from backup_manifest."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"backup_manifest missing at {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    wal_ranges = data.get("WAL-Ranges")
    if not isinstance(wal_ranges, list) or not wal_ranges:
        raise ValueError("backup_manifest missing non-empty WAL-Ranges array")

    parsed: list[dict[str, Any]] = []
    for idx, item in enumerate(wal_ranges):
        if not isinstance(item, dict):
            raise ValueError(f"WAL-Ranges[{idx}] is not an object")
        tli = int(item["Timeline"])
        start_lsn = parse_lsn(str(item["Start-LSN"]))
        end_lsn = parse_lsn(str(item["End-LSN"]))
        if tli < 1:
            raise ValueError(f"WAL-Ranges[{idx}] invalid Timeline: {tli}")
        if start_lsn > end_lsn:
            raise ValueError(
                f"WAL-Ranges[{idx}] Start-LSN ({format_lsn(start_lsn)}) > End-LSN ({format_lsn(end_lsn)})"
            )
        parsed.append({"timeline": tli, "start_lsn": start_lsn, "end_lsn": end_lsn})
    return parsed


def parse_backup_history_file(text: str) -> dict[str, Any]:
    """Parse an archived PostgreSQL *.backup history file."""
    fields: dict[str, str] = {}
    for raw_line in text.splitlines():
        if ":" not in raw_line:
            continue
        key, val = raw_line.split(":", 1)
        fields[key.strip()] = val.strip()

    required = ("START WAL LOCATION", "STOP WAL LOCATION", "START TIMELINE", "STOP TIMELINE")
    for req in required:
        if req not in fields:
            raise ValueError(f"Archived *.backup file missing required field {req}")

    sm = re.match(r"^([0-9A-Fa-f]+/[0-9A-Fa-f]+)\s+\(file\s+([0-9A-F]{24})\)$", fields["START WAL LOCATION"])
    em = re.match(r"^([0-9A-Fa-f]+/[0-9A-Fa-f]+)\s+\(file\s+([0-9A-F]{24})\)$", fields["STOP WAL LOCATION"])
    if not sm or not em:
        raise ValueError("Unparseable START/STOP WAL LOCATION in *.backup file")

    start_lsn = parse_lsn(sm.group(1))
    stop_lsn = parse_lsn(em.group(1))
    if stop_lsn < start_lsn:
        raise ValueError(f"Invalid *.backup file: STOP_LSN ({format_lsn(stop_lsn)}) < START_LSN ({format_lsn(start_lsn)})")

    return {
        "start_wal_location_raw": fields["START WAL LOCATION"],
        "start_lsn": start_lsn,
        "start_wal_file": sm.group(2),
        "stop_wal_location_raw": fields["STOP WAL LOCATION"],
        "stop_lsn": stop_lsn,
        "stop_wal_file": em.group(2),
        "start_tli": int(fields["START TIMELINE"]),
        "stop_tli": int(fields["STOP TIMELINE"]),
        "backup_from": fields.get("BACKUP FROM", "").lower(),
        "start_time": fields.get("START TIME", ""),
        "label": fields.get("LABEL", ""),
    }


def match_archived_backup_history(
    candidates: list[tuple[str, str]],
    backup_label: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """Match the exact archived *.backup history file against backup_label metadata."""
    matches: list[tuple[str, dict[str, Any]]] = []
    for filename, content in candidates:
        try:
            parsed = parse_backup_history_file(content)
        except ValueError:
            continue
        if parsed["start_wal_location_raw"] != backup_label["start_wal_location_raw"]:
            continue
        if backup_label.get("start_time") and parsed.get("start_time") != backup_label["start_time"]:
            continue
        if backup_label.get("label") and parsed.get("label") != backup_label["label"]:
            continue
        if parsed["start_tli"] != backup_label["start_tli"]:
            continue
        if backup_label.get("backup_from") and parsed.get("backup_from") and parsed["backup_from"] != backup_label["backup_from"]:
            continue
        matches.append((filename, parsed))

    if not matches:
        raise RuntimeError(
            f"Missing archived *.backup history file matching START WAL LOCATION "
            f"{backup_label['start_wal_location_raw']} and LABEL {backup_label.get('label')!r}"
        )
    if len(matches) > 1:
        names = [m[0] for m in matches]
        raise RuntimeError(f"Ambiguous archived *.backup history files matched: {names}")
    return matches[0]


def parse_history_file(tli: int, text: str) -> list[tuple[int, int, str]]:
    """Parse a PostgreSQL XXXXXXXX.history file and validate per-branch parent/switchpoint ordering."""
    if tli <= 1:
        raise ValueError(f"Timeline {tli} does not have a .history file")
    entries: list[tuple[int, int, str]] = []
    prev_switch_lsn = -1
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t", 2)
        if len(parts) < 2:
            parts = line.split(None, 2)
        if len(parts) < 2:
            raise ValueError(f"Malformed .history line for TLI {tli}: {raw_line!r}")
        parent_tli = int(parts[0])
        switch_lsn = parse_lsn(parts[1])
        reason = parts[2].strip() if len(parts) > 2 else ""
        if parent_tli < 1 or parent_tli >= tli:
            raise ValueError(f"Invalid parent timeline {parent_tli} in TLI {tli}.history")
        if switch_lsn < prev_switch_lsn:
            raise ValueError(
                f"Non-monotonic switchpoint within TLI {tli}.history: "
                f"{format_lsn(switch_lsn)} < {format_lsn(prev_switch_lsn)}"
            )
        prev_switch_lsn = switch_lsn
        entries.append((parent_tli, switch_lsn, reason))

    if not entries:
        raise ValueError(f"Empty .history file for timeline {tli}")
    return entries


def validate_timeline_ancestry(
    start_tli: int,
    target_tli: int,
    manifest_timelines: list[int],
    checkpoint_tli: int,
    backup_from: str,
    history_loader: Callable[[int], str | None],
) -> dict[int, list[tuple[int, int, str]]]:
    """Validate required .history files, ancestry from start_tli to target_tli, and controldata context."""
    histories: dict[int, list[tuple[int, int, str]]] = {}

    def _ensure_chain(tli: int) -> set[int]:
        if tli == 1:
            return {1}
        if tli not in histories:
            text = history_loader(tli)
            if text is None:
                raise RuntimeError(f"Missing required timeline history file {tli:08X}.history")
            histories[tli] = parse_history_file(tli, text)
        ancestors = {tli}
        for parent_tli, _, _ in histories[tli]:
            ancestors.add(parent_tli)
            if parent_tli > 1:
                ancestors.update(_ensure_chain(parent_tli))
        return ancestors

    target_ancestors = _ensure_chain(target_tli)
    if start_tli not in target_ancestors:
        raise RuntimeError(
            f"START_TLI ({start_tli}) is not in TARGET_TLI ({target_tli}) ancestry {sorted(target_ancestors)}"
        )

    all_valid_tlis = set(target_ancestors)
    for m_tli in manifest_timelines:
        m_anc = _ensure_chain(m_tli)
        all_valid_tlis.update(m_anc)
        if start_tli not in m_anc and m_tli not in target_ancestors:
            raise RuntimeError(
                f"Manifest timeline {m_tli} is disconnected from START_TLI ({start_tli}) / TARGET_TLI ({target_tli})"
            )

    if checkpoint_tli not in all_valid_tlis:
        raise RuntimeError(
            f"pg_controldata checkpoint timeline ({checkpoint_tli}) not in validated timeline chain {sorted(all_valid_tlis)}"
        )
    if backup_from == "primary" and checkpoint_tli not in _ensure_chain(start_tli):
        raise RuntimeError(
            f"Primary backup checkpoint timeline ({checkpoint_tli}) is not an ancestor of START_TLI ({start_tli})"
        )

    return histories


def evaluate_pg_switch_wal(
    lsn_before: int,
    seg_before: WalSegment,
    switch_lsn: int,
    lsn_after: int,
    seg_after: WalSegment,
    t1_seg: WalSegment,
    wal_segment_size: int,
) -> WalSegment:
    """Validate pg_switch_wal() semantics and return LAST_REQUIRED_WAL (always a closed segment)."""
    if seg_after.tli != seg_before.tli:
        if t1_seg.tli != seg_before.tli or t1_seg.segno > seg_before.segno:
            raise RuntimeError("T1 segment is not closed across timeline switch")
        return seg_before

    if seg_after.segno > seg_before.segno:
        # Actual switch: switch_lsn is end+1 of completed segment (at or past seg_before boundary)
        if switch_lsn < lsn_before:
            raise RuntimeError("pg_switch_wal() returned LSN earlier than pre-switch LSN")
        last_closed = seg_before
    elif seg_after.segno == seg_before.segno:
        # No-op switch: no WAL activity occurred since last switch; switch_lsn is start of current segment
        if switch_lsn % wal_segment_size != 0:
            raise RuntimeError(
                f"pg_switch_wal() did not advance segment and returned non-boundary LSN {format_lsn(switch_lsn)}"
            )
        if seg_before.segno == 0:
            raise RuntimeError("pg_switch_wal() was a no-op on segment 0; no prior closed segment exists")
        last_closed = format_wal_segment_name(seg_before.tli, seg_before.segno - 1, wal_segment_size)
    else:
        raise RuntimeError("WAL segment number regressed across pg_switch_wal()")

    if t1_seg.tli != last_closed.tli or t1_seg.segno > last_closed.segno or last_closed.segno >= seg_after.segno:
        raise RuntimeError(
            f"T1 segment {t1_seg.name} is not strictly closed before current open segment {seg_after.name}"
        )
    return last_closed


def compute_required_archive_segments(
    start_tli: int,
    start_lsn: int,
    stop_tli: int,
    stop_lsn: int,
    last_required_wal: WalSegment,
    wal_segment_size: int,
    histories: dict[int, list[tuple[int, int, str]]],
) -> list[str]:
    """Compute contiguous required archived WAL segments across [START_LSN .. STOP_LSN .. LAST_REQUIRED_WAL]."""
    target_tli = last_required_wal.tli
    required: list[str] = []

    if start_tli == target_tli:
        start_seg = lsn_to_seg(start_tli, start_lsn, wal_segment_size)
        stop_seg = lsn_to_seg(stop_tli, stop_lsn, wal_segment_size, boundary_prev=(stop_lsn > start_lsn))
        end_segno = max(stop_seg.segno, last_required_wal.segno)
        for segno in range(start_seg.segno, end_segno + 1):
            required.append(format_wal_segment_name(start_tli, segno, wal_segment_size).name)
        return required

    # Multi-timeline branch path: follow parent links in target_tli's history from start_tli -> target_tli
    branch_chain: list[tuple[int, int, int]] = []
    cur_tli = target_tli
    cur_end_segno = last_required_wal.segno
    while cur_tli != start_tli:
        if cur_tli not in histories:
            raise RuntimeError(f"Missing history for timeline {cur_tli}")
        parent_tli, switch_lsn, _ = histories[cur_tli][-1]
        switch_seg = lsn_to_seg(cur_tli, switch_lsn, wal_segment_size)
        branch_chain.append((cur_tli, switch_seg.segno, cur_end_segno))
        parent_switch_seg = lsn_to_seg(parent_tli, switch_lsn, wal_segment_size)
        cur_tli = parent_tli
        cur_end_segno = parent_switch_seg.segno

    start_seg = lsn_to_seg(start_tli, start_lsn, wal_segment_size)
    branch_chain.append((start_tli, start_seg.segno, cur_end_segno))
    branch_chain.reverse()

    for tli, s_segno, e_segno in branch_chain:
        for segno in range(s_segno, e_segno + 1):
            required.append(format_wal_segment_name(tli, segno, wal_segment_size).name)

    stop_seg = lsn_to_seg(stop_tli, stop_lsn, wal_segment_size, boundary_prev=(stop_lsn > start_lsn))
    if stop_seg.name not in required:
        required.append(stop_seg.name)
    return required


def verify_recovery_target_reached(
    log_text: str,
    target_lsn: int,
    replay_lsn_before_promote: int | None,
) -> dict[str, Any]:
    """Verify PostgreSQL recovery reached T_TARGET_LSN using log evidence and replay LSN (no exact equality)."""
    stop_matches = re.findall(
        r'recovery stopping (?:after|before) (?:WAL location \(LSN\) "?|LSN )([0-9A-Fa-f]+/[0-9A-Fa-f]+)',
        log_text,
    )
    consistent_matches = re.findall(
        r"consistent recovery state reached at ([0-9A-Fa-f]+/[0-9A-Fa-f]+)",
        log_text,
    )
    if not stop_matches:
        raise RuntimeError(
            f"Recovery log lacks 'recovery stopping after/before LSN' evidence for target {format_lsn(target_lsn)}"
        )

    stopped_lsn = parse_lsn(stop_matches[-1])
    if stopped_lsn < target_lsn:
        raise RuntimeError(
            f"Recovery stopped at {format_lsn(stopped_lsn)}, before target {format_lsn(target_lsn)}"
        )
    if replay_lsn_before_promote is not None and replay_lsn_before_promote < target_lsn:
        raise RuntimeError(
            f"Replay LSN before promotion ({format_lsn(replay_lsn_before_promote)}) < target {format_lsn(target_lsn)}"
        )

    return {
        "target_lsn": format_lsn(target_lsn),
        "log_stopped_lsn": format_lsn(stopped_lsn),
        "consistent_lsn": consistent_matches[-1] if consistent_matches else None,
        "replay_lsn_before_promote": (
            format_lsn(replay_lsn_before_promote) if replay_lsn_before_promote is not None else None
        ),
        "target_reached": True,
    }


def compute_drill_metrics(
    *,
    t1_commit: datetime,
    t_target: datetime,
    t_recovered: datetime,
    t2_commit: datetime,
    start_rto: float,
    end_rto: float,
    single_writer_isolated: bool = True,
) -> dict[str, Any]:
    """Compute OQ-017 synthetic RPO and technical restore RTO metrics using UTC timestamps."""
    for label, ts in (
        ("t1_commit", t1_commit),
        ("t_target", t_target),
        ("t_recovered", t_recovered),
        ("t2_commit", t2_commit),
    ):
        if ts.tzinfo is None:
            raise ValueError(f"{label} must be timezone-aware UTC")

    recovery_point_lag_s = round((t_target - t_recovered).total_seconds(), 6)
    simulated_data_loss_s = (
        round((t2_commit - t_recovered).total_seconds(), 6) if single_writer_isolated else None
    )
    technical_restore_rto_s = round(end_rto - start_rto, 3)

    if technical_restore_rto_s < 0 or technical_restore_rto_s > RTO_TARGET_S:
        raise RuntimeError(f"Technical restore RTO out of bounds: {technical_restore_rto_s}s")
    if simulated_data_loss_s is not None and simulated_data_loss_s > RPO_TARGET_S:
        raise RuntimeError(f"Synthetic RPO exceeded threshold: {simulated_data_loss_s}s > {RPO_TARGET_S}s")

    return {
        "t1_commit_utc": t1_commit.astimezone(timezone.utc).isoformat(),
        "t_target_utc": t_target.astimezone(timezone.utc).isoformat(),
        "t_recovered_utc": t_recovered.astimezone(timezone.utc).isoformat(),
        "t2_commit_utc": t2_commit.astimezone(timezone.utc).isoformat(),
        "recovery_point_lag_s": recovery_point_lag_s,
        "simulated_data_loss_interval_s": simulated_data_loss_s,
        "technical_restore_rto_s": technical_restore_rto_s,
        "rpo_threshold_s": RPO_TARGET_S,
        "rto_threshold_s": RTO_TARGET_S,
    }


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _run(
    cmd: list[str], *, check: bool = True, detach_io: bool = False
) -> subprocess.CompletedProcess[str]:
    if detach_io:
        res = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        if check and res.returncode != 0:
            raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}")
        return res
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if check and res.returncode != 0:
        raise RuntimeError(
            f"Command failed ({res.returncode}): {' '.join(cmd)}\n"
            f"STDOUT: {res.stdout}\nSTDERR: {res.stderr}"
        )
    return res


def _restore_probe(wal_archive: Path, filename: str, tmp_dir: Path) -> bytes | None:
    """Invoke the exact configured restore_command semantics to retrieve an archived file."""
    dst = tmp_dir / f"probe_{filename}"
    if dst.exists():
        dst.unlink()
    src = wal_archive / filename
    res = subprocess.run(
        ["cmd", "/c", "copy", "/y", str(src), str(dst)],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if res.returncode != 0 or not dst.exists():
        return None
    data = dst.read_bytes()
    dst.unlink(missing_ok=True)
    return data


def _poll_archive_file(wal_archive: Path, filename: str, tmp_dir: Path, timeout_s: float) -> bytes:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        data = _restore_probe(wal_archive, filename, tmp_dir)
        if data is not None and len(data) > 0:
            return data
        time.sleep(ARCHIVE_POLL_INTERVAL_S)
    raise RuntimeError(f"Timed out waiting for archived file via restore_command: {filename}")


def main() -> None:
    if psycopg is None:
        raise RuntimeError("psycopg is required to execute the live PITR drill")
    from erasyntech_control import (
        ConnectionRegistryRepository,
        CustomerRepository,
        TenantRepository,
        apply_migrations,
    )

    for exe in ("initdb.exe", "pg_ctl.exe", "pg_basebackup.exe", "pg_verifybackup.exe", "pg_controldata.exe"):
        if not (PG_BIN / exe).exists():
            raise RuntimeError(f"PostgreSQL 18 binary not found: {PG_BIN / exe}")

    tmp = Path(tempfile.mkdtemp(prefix="erasyntech_oq017_"))
    pg_orig = tmp / "pg_primary"
    pg_restore = tmp / "pg_restored"
    wal_archive = tmp / "wal_archive"
    basebackup = tmp / "basebackup"
    probe_dir = tmp / "probe"
    wal_archive.mkdir(parents=True, exist_ok=True)
    probe_dir.mkdir(parents=True, exist_ok=True)

    port_orig = _free_port()
    port_restore = _free_port()
    orig_started = False
    restore_started = False

    try:
        # 1. Initialize disposable primary cluster with track_commit_timestamp=on before first startup
        _run(
            [
                str(PG_BIN / "initdb.exe"),
                "-D",
                str(pg_orig),
                "-U",
                "postgres",
                "-A",
                "trust",
                "--encoding=UTF8",
                "--locale=C",
            ]
        )
        wal_escaped = str(wal_archive).replace("\\", "\\\\")
        with (pg_orig / "postgresql.conf").open("a", encoding="utf-8") as fh:
            fh.write(
                f"\nport = {port_orig}\n"
                "listen_addresses = '127.0.0.1'\n"
                "timezone = 'UTC'\n"
                "wal_level = replica\n"
                "archive_mode = on\n"
                "archive_timeout = 300\n"
                "track_commit_timestamp = on\n"
                f'archive_command = \'cmd /c copy /y "%p" "{wal_escaped}\\\\%f"\'\n'
            )

        _run(
            [
                str(PG_BIN / "pg_ctl.exe"),
                "-D",
                str(pg_orig),
                "-l",
                str(tmp / "primary.log"),
                "start",
            ],
            detach_io=True,
        )
        orig_started = True

        # 2. Verify track_commit_timestamp=on, create control DB, apply migrations & seed tenants
        with psycopg.connect(
            host="127.0.0.1", port=port_orig, dbname="postgres", user="postgres", autocommit=True
        ) as c:
            tct = c.execute("SHOW track_commit_timestamp").fetchone()[0]
            if str(tct).lower() != "on":
                raise RuntimeError(f"Expected track_commit_timestamp=on, got {tct!r}")
            c.execute("create database erasyntech_ctrl_pitr")

        ctrl_dsn_orig = f"host=127.0.0.1 port={port_orig} dbname=erasyntech_ctrl_pitr user=postgres"
        with psycopg.connect(ctrl_dsn_orig, autocommit=True, row_factory=dict_row) as conn:
            apply_migrations(conn)
            cust_repo = CustomerRepository(conn)
            conn_repo = ConnectionRegistryRepository(conn)
            ten_repo = TenantRepository(conn, conn_repo)
            ca = cust_repo.create(legal_name="DR Tenant A", primary_contact_email="a@dr.test")
            cb = cust_repo.create(legal_name="DR Tenant B", primary_contact_email="b@dr.test")
            ten_repo.create(
                customer_id=ca.customer_id,
                tenant_code="dr-tenant-a",
                display_name="DR Tenant A",
                industry_id="GEN-01",
            )
            ten_repo.create(
                customer_id=cb.customer_id,
                tenant_code="dr-tenant-b",
                display_name="DR Tenant B",
                industry_id="GEN-01",
            )

        # 3. Level 1: Plain-format pg_basebackup (-Fp -Xs) + mandatory pg_verifybackup (with WAL parsing)
        _run(
            [
                str(PG_BIN / "pg_basebackup.exe"),
                "-h",
                "127.0.0.1",
                "-p",
                str(port_orig),
                "-U",
                "postgres",
                "-D",
                str(basebackup),
                "-Fp",
                "-Xs",
                "-c",
                "fast",
            ]
        )
        _run([str(PG_BIN / "pg_verifybackup.exe"), str(basebackup)])

        # 4. Level 3 sequence on isolated single-writer cluster:
        #    T1 commit -> T1_LSN/T1_TS -> pg_switch_wal -> verify T1 closed ->
        #    pg_create_restore_point (T_TARGET_LSN) -> T2 commit -> T2_POST_LSN -> post-T2 switch
        with psycopg.connect(ctrl_dsn_orig, autocommit=True, row_factory=dict_row) as conn:
            conn.execute("CREATE TABLE pitr_marker (id int primary key, label text)")
            conn.execute("INSERT INTO pitr_marker VALUES (1, 'good_state_t1')")
            t1_row = conn.execute(
                "SELECT pg_current_wal_lsn()::text AS lsn, "
                "(clock_timestamp() AT TIME ZONE 'UTC') AS ts, "
                "pg_walfile_name(pg_current_wal_lsn()) AS wal_file, "
                "pg_xact_commit_timestamp(xmin) AS commit_ts "
                "FROM pitr_marker WHERE id = 1"
            ).fetchone()
            t1_lsn = parse_lsn(t1_row["lsn"])
            t1_ts = t1_row["ts"].replace(tzinfo=timezone.utc)
            t1_commit_ts = t1_row["commit_ts"].astimezone(timezone.utc)
            t1_wal_file = t1_row["wal_file"]

            ctrl_out = _run([str(PG_BIN / "pg_controldata.exe"), "-D", str(basebackup)]).stdout
            ctrl_meta = parse_pg_controldata(ctrl_out)
            wal_seg_size = int(ctrl_meta["wal_segment_size"])

            t1_parsed_file = parse_wal_segment_name(t1_wal_file, wal_seg_size)
            t1_seg = lsn_to_seg(t1_parsed_file.tli, t1_lsn, wal_seg_size, boundary_prev=True)
            if t1_seg.tli != t1_parsed_file.tli:
                raise RuntimeError(f"T1_TLI mismatch: {t1_seg.tli} != {t1_parsed_file.tli}")

            pre_sw = conn.execute(
                "SELECT pg_current_wal_lsn()::text AS lsn, pg_walfile_name(pg_current_wal_lsn()) AS wf"
            ).fetchone()
            sw_lsn = parse_lsn(conn.execute("SELECT pg_switch_wal()::text AS lsn").fetchone()["lsn"])
            post_sw = conn.execute(
                "SELECT pg_current_wal_lsn()::text AS lsn, pg_walfile_name(pg_current_wal_lsn()) AS wf"
            ).fetchone()
            last_required_wal = evaluate_pg_switch_wal(
                parse_lsn(pre_sw["lsn"]),
                parse_wal_segment_name(pre_sw["wf"], wal_seg_size),
                sw_lsn,
                parse_lsn(post_sw["lsn"]),
                parse_wal_segment_name(post_sw["wf"], wal_seg_size),
                t1_seg,
                wal_seg_size,
            )

            rp = conn.execute(
                "SELECT pg_create_restore_point('oq017_target')::text AS lsn, "
                "(clock_timestamp() AT TIME ZONE 'UTC') AS ts"
            ).fetchone()
            t_target_lsn = parse_lsn(rp["lsn"])
            t_target_ts = rp["ts"].replace(tzinfo=timezone.utc)

            conn.execute("INSERT INTO pitr_marker VALUES (2, 'bad_state_t2')")
            t2_row = conn.execute(
                "SELECT pg_current_wal_lsn()::text AS lsn, "
                "pg_xact_commit_timestamp(xmin) AS commit_ts "
                "FROM pitr_marker WHERE id = 2"
            ).fetchone()
            t2_post_lsn = parse_lsn(t2_row["lsn"])
            t2_commit_ts = t2_row["commit_ts"].astimezone(timezone.utc)
            t2_wal_file = conn.execute("SELECT pg_walfile_name(pg_current_wal_lsn()) AS wf").fetchone()["wf"]

            if not (t1_lsn <= t_target_lsn < t2_post_lsn):
                raise RuntimeError(
                    f"Watermark ordering violated: T1={format_lsn(t1_lsn)}, "
                    f"TARGET={format_lsn(t_target_lsn)}, T2_POST={format_lsn(t2_post_lsn)}"
                )

            conn.execute("SELECT pg_switch_wal()")
            t_target_seg = lsn_to_seg(t1_parsed_file.tli, t_target_lsn, wal_seg_size, boundary_prev=True)
            t2_parsed_file = parse_wal_segment_name(t2_wal_file, wal_seg_size)
            t2_seg = lsn_to_seg(t2_parsed_file.tli, t2_post_lsn, wal_seg_size, boundary_prev=True)

        # 5. Level 2: Metadata validation, archived *.backup matching, .history ancestry & external archive continuity
        backup_label = parse_backup_label((basebackup / "backup_label").read_text(encoding="utf-8"))
        manifest_ranges = parse_backup_manifest(basebackup / "backup_manifest")

        backup_candidates: list[tuple[str, str]] = []
        for p in sorted(wal_archive.glob(f"{backup_label['start_wal_file']}.*.backup")):
            data = _restore_probe(wal_archive, p.name, probe_dir)
            if data is not None:
                backup_candidates.append((p.name, data.decode("utf-8", errors="replace")))
        if not backup_candidates:
            # Wait boundedly for the canonical *.backup file if archiver is still flushing
            deadline = time.monotonic() + ARCHIVE_WAIT_TIMEOUT_S
            while time.monotonic() < deadline and not backup_candidates:
                for p in sorted(wal_archive.glob(f"{backup_label['start_wal_file']}.*.backup")):
                    data = _restore_probe(wal_archive, p.name, probe_dir)
                    if data is not None:
                        backup_candidates.append((p.name, data.decode("utf-8", errors="replace")))
                if not backup_candidates:
                    time.sleep(ARCHIVE_POLL_INTERVAL_S)

        matched_backup_name, backup_hist = match_archived_backup_history(backup_candidates, backup_label)

        def _history_loader(tli: int) -> str | None:
            raw = _restore_probe(wal_archive, f"{tli:08X}.history", probe_dir)
            return raw.decode("utf-8", errors="replace") if raw is not None else None

        histories = validate_timeline_ancestry(
            start_tli=backup_label["start_tli"],
            target_tli=last_required_wal.tli,
            manifest_timelines=[r["timeline"] for r in manifest_ranges],
            checkpoint_tli=int(ctrl_meta["checkpoint_tli"]),
            backup_from=backup_label["backup_from"],
            history_loader=_history_loader,
        )

        required_wals = compute_required_archive_segments(
            start_tli=backup_label["start_tli"],
            start_lsn=backup_label["start_lsn"],
            stop_tli=backup_hist["stop_tli"],
            stop_lsn=backup_hist["stop_lsn"],
            last_required_wal=last_required_wal,
            wal_segment_size=wal_seg_size,
            histories=histories,
        )
        for wf in required_wals:
            _poll_archive_file(wal_archive, wf, probe_dir, ARCHIVE_WAIT_TIMEOUT_S)
        for post_wf in dict.fromkeys((t_target_seg.name, t2_seg.name)):
            _poll_archive_file(wal_archive, post_wf, probe_dir, ARCHIVE_WAIT_TIMEOUT_S)

        # 6. Level 3: Disposable restore with recovery_target_lsn + recovery_target_inclusive=on + promote
        rto_start = time.perf_counter()
        shutil.copytree(basebackup, pg_restore)
        (pg_restore / "recovery.signal").write_text("", encoding="utf-8")
        with (pg_restore / "postgresql.conf").open("a", encoding="utf-8") as fh:
            fh.write(
                f"\nport = {port_restore}\n"
                "listen_addresses = '127.0.0.1'\n"
                "timezone = 'UTC'\n"
                f'restore_command = \'cmd /c copy /y "{wal_escaped}\\\\%f" "%p"\'\n'
                f"recovery_target_lsn = '{format_lsn(t_target_lsn)}'\n"
                "recovery_target_inclusive = on\n"
                "recovery_target_action = 'promote'\n"
            )

        restored_log_path = tmp / "restored.log"
        _run(
            [
                str(PG_BIN / "pg_ctl.exe"),
                "-D",
                str(pg_restore),
                "-l",
                str(restored_log_path),
                "start",
            ],
            detach_io=True,
        )
        restore_started = True

        ctrl_dsn_restored = (
            f"host=127.0.0.1 port={port_restore} dbname=erasyntech_ctrl_pitr user=postgres"
        )
        replay_lsn_before_promote: int | None = None
        promoted = False
        promote_deadline = time.monotonic() + RESTORE_PROMOTE_TIMEOUT_S
        while time.monotonic() < promote_deadline:
            try:
                with psycopg.connect(ctrl_dsn_restored, autocommit=True) as rconn:
                    in_rec, last_rep = rconn.execute(
                        "SELECT pg_is_in_recovery(), pg_last_wal_replay_lsn()::text"
                    ).fetchone()
                    if last_rep:
                        replay_lsn_before_promote = parse_lsn(last_rep)
                    if not in_rec:
                        promoted = True
                        break
            except Exception:
                pass
            time.sleep(0.2)

        if not promoted:
            raise RuntimeError("Restored cluster did not promote within RESTORE_PROMOTE_TIMEOUT_S")
        rto_end = time.perf_counter()

        # Capture T_RECOVERED immediately after promotion before any restart
        with psycopg.connect(ctrl_dsn_restored, autocommit=True) as rconn:
            t_rec_raw = rconn.execute(
                "SELECT (pg_last_xact_replay_timestamp() AT TIME ZONE 'UTC')"
            ).fetchone()[0]
            if t_rec_raw is None:
                raise RuntimeError("pg_last_xact_replay_timestamp() returned NULL after recovery")
            t_recovered_ts = t_rec_raw.replace(tzinfo=timezone.utc)

        log_text = restored_log_path.read_text(encoding="utf-8", errors="replace")
        target_proof = verify_recovery_target_reached(log_text, t_target_lsn, replay_lsn_before_promote)

        # 7. Final data assertions only after target-reached proof & promotion
        with psycopg.connect(ctrl_dsn_restored, autocommit=True) as rconn:
            assert rconn.execute("SELECT 1").fetchone()[0] == 1
            marker_rows = rconn.execute("SELECT id, label FROM pitr_marker ORDER BY id").fetchall()
            tenant_codes = [
                r[0]
                for r in rconn.execute("SELECT tenant_code FROM tenant ORDER BY tenant_code").fetchall()
            ]

        if marker_rows != [(1, "good_state_t1")]:
            raise RuntimeError(f"Expected only id=1 after PITR, got {marker_rows}")
        if tenant_codes != ["dr-tenant-a", "dr-tenant-b"]:
            raise RuntimeError(f"Unexpected tenant_codes: {tenant_codes}")

        metrics = compute_drill_metrics(
            t1_commit=t1_commit_ts,
            t_target=t_target_ts,
            t_recovered=t_recovered_ts,
            t2_commit=t2_commit_ts,
            start_rto=rto_start,
            end_rto=rto_end,
            single_writer_isolated=True,
        )

        result = {
            "status": "PASS",
            "pg_version": "18.6",
            "track_commit_timestamp": "on",
            "pg_verifybackup": "PASS (plain format, WAL parsed)",
            "matched_backup_history": matched_backup_name,
            "stop_lsn": format_lsn(backup_hist["stop_lsn"]),
            "t1_lsn_watermark": format_lsn(t1_lsn),
            "t_target_lsn": format_lsn(t_target_lsn),
            "t2_post_lsn_watermark": format_lsn(t2_post_lsn),
            "last_required_wal": last_required_wal.name,
            "required_archive_wal_count": len(required_wals),
            "target_reached_proof": target_proof,
            "restored_marker_rows": marker_rows,
            "restored_tenants": tenant_codes,
            "metrics": metrics,
        }
        print(json.dumps(result, indent=2))
    finally:
        if restore_started:
            _run([str(PG_BIN / "pg_ctl.exe"), "-D", str(pg_restore), "stop", "-m", "immediate"], check=False)
        if orig_started:
            _run([str(PG_BIN / "pg_ctl.exe"), "-D", str(pg_orig), "stop", "-m", "immediate"], check=False)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
