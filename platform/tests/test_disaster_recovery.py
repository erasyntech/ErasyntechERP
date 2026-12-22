"""OQ-017 Disaster Recovery Config & WAL Continuity Regression Tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
from uuid import uuid4

import pytest

from erasyntech_control import (
    PurgeDecisionReason,
    RecordClass,
    RetentionCandidate,
    RetentionGovernanceService,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import oq017_pitr_drill as pitr  # noqa: E402

PITR_CONF = REPO_ROOT / "deploy" / "staging" / "postgresql-pitr.conf"
PITR_SH = REPO_ROOT / "deploy" / "staging" / "run_pitr_drill.sh"
SEG_16M = 16 * 1024 * 1024


def test_staging_pitr_config_meets_rpo_15m_policy() -> None:
    assert PITR_CONF.exists()
    assert PITR_SH.exists()
    text = PITR_CONF.read_text(encoding="utf-8")
    assert "wal_level = replica" in text
    assert "archive_mode = on" in text
    assert "track_commit_timestamp = on" in text
    m = re.search(r"archive_timeout\s*=\s*(\d+)", text)
    assert m is not None
    # RPO <= 15 minutes (900 seconds) requires archive_timeout <= 900
    assert int(m.group(1)) <= 900


def test_recovery_unverified_backup_blocks_retention_purge() -> None:
    svc = RetentionGovernanceService()
    cand = RetentionCandidate(
        record_id="op-dr-check",
        record_class=RecordClass.OPERATIONAL_RECORD,
        created_at=datetime.now(timezone.utc) - timedelta(days=120),
        tenant_id=uuid4(),
    )
    decision = svc.evaluate_candidate(cand, backup_verified=False)
    assert not decision.eligible
    assert decision.reason is PurgeDecisionReason.DENIED_BACKUP_UNVERIFIED


def test_wal_segment_filename_parsing_and_ordering() -> None:
    s1 = pitr.parse_wal_segment_name("0000000100000000000000FF", SEG_16M)
    s2 = pitr.parse_wal_segment_name("000000010000000100000000", SEG_16M)
    assert s1.tli == 1 and s1.log_id == 0 and s1.seg_id == 0xFF and s1.segno == 255
    assert s2.tli == 1 and s2.log_id == 1 and s2.seg_id == 0 and s2.segno == 256
    assert pitr.compare_same_timeline_segments(s1, s2) == -1
    assert pitr.compare_same_timeline_segments(s2, s1) == 1
    assert pitr.compare_same_timeline_segments(s1, s1) == 0

    with pytest.raises(ValueError):
        pitr.parse_wal_segment_name("00000002.history", SEG_16M)
    with pytest.raises(ValueError):
        pitr.parse_wal_segment_name("000000010000000000000100", SEG_16M)

    s_tli2 = pitr.parse_wal_segment_name("000000020000000000000001", SEG_16M)
    with pytest.raises(ValueError, match="across timelines"):
        pitr.compare_same_timeline_segments(s1, s_tli2)


def test_t1_segment_boundary_and_timeline_validation() -> None:
    boundary_lsn = pitr.parse_lsn("0/02000000")  # exact 32MiB boundary
    seg_prev = pitr.lsn_to_seg(1, boundary_lsn, SEG_16M, boundary_prev=True)
    seg_curr = pitr.lsn_to_seg(1, boundary_lsn, SEG_16M, boundary_prev=False)
    assert seg_prev.name == "000000010000000000000001"
    assert seg_curr.name == "000000010000000000000002"

    # Cross-check T1_TLI against WAL filename timeline
    wf = pitr.parse_wal_segment_name("000000020000000000000005", SEG_16M)
    assert wf.tli == 2


def test_watermark_ordering_and_pg_controldata_parsing() -> None:
    t1 = pitr.parse_lsn("0/02000100")
    target = pitr.parse_lsn("0/03000000")
    t2 = pitr.parse_lsn("0/030000A0")
    assert t1 <= target < t2

    ctrl = pitr.parse_pg_controldata(
        "Latest checkpoint location:           0/2000060\n"
        "Latest checkpoint's REDO location:    0/2000028\n"
        "Latest checkpoint's TimeLineID:       1\n"
        "Bytes per WAL segment:                16777216\n"
    )
    assert ctrl["wal_segment_size"] == SEG_16M
    assert ctrl["checkpoint_tli"] == 1
    assert ctrl["checkpoint_lsn"] == pitr.parse_lsn("0/2000060")


def test_backup_metadata_extraction_and_matching(tmp_path: Path) -> None:
    label_text = (
        "START WAL LOCATION: 0/2000028 (file 000000010000000000000002)\n"
        "CHECKPOINT LOCATION: 0/2000060\n"
        "BACKUP METHOD: streamed\n"
        "BACKUP FROM: primary\n"
        "START TIME: 2026-12-12 01:00:00 UTC\n"
        "LABEL: pg_basebackup base backup\n"
        "START TIMELINE: 1\n"
    )
    bl = pitr.parse_backup_label(label_text)
    assert bl["start_tli"] == 1
    assert bl["start_wal_file"] == "000000010000000000000002"

    manifest = tmp_path / "backup_manifest"
    manifest.write_text(
        json.dumps(
            {
                "PostgreSQL-Backup-Manifest-Version": 2,
                "WAL-Ranges": [
                    {"Timeline": 1, "Start-LSN": "0/2000028", "End-LSN": "0/2000100"},
                    {"Timeline": 2, "Start-LSN": "0/2000100", "End-LSN": "0/2000200"},
                ],
            }
        ),
        encoding="utf-8",
    )
    ranges = pitr.parse_backup_manifest(manifest)
    assert len(ranges) == 2
    assert ranges[1]["timeline"] == 2

    hist_ok = (
        label_text
        + "STOP WAL LOCATION: 0/2000188 (file 000000010000000000000002)\n"
        "STOP TIME: 2026-12-12 01:00:02 UTC\n"
        "STOP TIMELINE: 1\n"
    )
    name, matched = pitr.match_archived_backup_history(
        [("000000010000000000000002.00000028.backup", hist_ok)],
        bl,
    )
    assert name == "000000010000000000000002.00000028.backup"
    assert matched["stop_lsn"] == pitr.parse_lsn("0/2000188")

    # Missing backup history must abort
    with pytest.raises(RuntimeError, match="Missing archived"):
        pitr.match_archived_backup_history([], bl)

    # Ambiguous backup history must abort
    with pytest.raises(RuntimeError, match="Ambiguous archived"):
        pitr.match_archived_backup_history(
            [("a.backup", hist_ok), ("b.backup", hist_ok)],
            bl,
        )


def test_timeline_ancestry_and_history_validation() -> None:
    # Sibling timeline 3 branching earlier than timeline 2 is valid (no global LSN monotonicity)
    histories_map = {
        2: "1\t0/5000000\tno reason\n",
        3: "1\t0/3000000\tbranch from 1\n",
    }
    loaded = pitr.validate_timeline_ancestry(
        start_tli=1,
        target_tli=3,
        manifest_timelines=[1, 3],
        checkpoint_tli=1,
        backup_from="primary",
        history_loader=lambda t: histories_map.get(t),
    )
    assert 3 in loaded

    # Missing required .history file fails
    with pytest.raises(RuntimeError, match="Missing required timeline history"):
        pitr.validate_timeline_ancestry(
            start_tli=1,
            target_tli=2,
            manifest_timelines=[1, 2],
            checkpoint_tli=1,
            backup_from="primary",
            history_loader=lambda _t: None,
        )


def test_pg_switch_wal_noop_and_archive_coverage() -> None:
    seg2 = pitr.parse_wal_segment_name("000000010000000000000002", SEG_16M)
    seg3 = pitr.parse_wal_segment_name("000000010000000000000003", SEG_16M)
    seg1 = pitr.parse_wal_segment_name("000000010000000000000001", SEG_16M)

    # Actual switch: seg_before=2 -> seg_after=3, T1 in seg2 -> closed seg2 returned
    closed = pitr.evaluate_pg_switch_wal(
        pitr.parse_lsn("0/2000100"),
        seg2,
        pitr.parse_lsn("0/3000000"),
        pitr.parse_lsn("0/3000000"),
        seg3,
        seg2,
        SEG_16M,
    )
    assert closed.name == seg2.name

    # No-op switch at boundary of seg2: T1 in seg1 -> closed seg1 returned
    closed_noop = pitr.evaluate_pg_switch_wal(
        pitr.parse_lsn("0/2000000"),
        seg2,
        pitr.parse_lsn("0/2000000"),
        pitr.parse_lsn("0/2000000"),
        seg2,
        seg1,
        SEG_16M,
    )
    assert closed_noop.name == seg1.name

    # No-op switch when T1 is in unclosed seg2 -> must fail
    with pytest.raises(RuntimeError, match="not strictly closed"):
        pitr.evaluate_pg_switch_wal(
            pitr.parse_lsn("0/2000000"),
            seg2,
            pitr.parse_lsn("0/2000000"),
            pitr.parse_lsn("0/2000000"),
            seg2,
            seg2,
            SEG_16M,
        )

    req = pitr.compute_required_archive_segments(
        start_tli=1,
        start_lsn=pitr.parse_lsn("0/1000028"),
        stop_tli=1,
        stop_lsn=pitr.parse_lsn("0/2000000"),
        last_required_wal=seg2,
        wal_segment_size=SEG_16M,
        histories={},
    )
    assert req == [
        "000000010000000000000001",
        "000000010000000000000002",
    ]


def test_recovery_target_proof_and_metrics() -> None:
    target = pitr.parse_lsn("0/3000060")
    log_ok = (
        "2026-12-12 01:00:05 UTC LOG:  consistent recovery state reached at 0/2000188\n"
        '2026-12-12 01:00:06 UTC LOG:  recovery stopping after WAL location (LSN) "0/3000060"\n'
    )
    # Replay LSN strictly greater than target_lsn (no exact equality required)
    proof = pitr.verify_recovery_target_reached(log_ok, target, pitr.parse_lsn("0/3000090"))
    assert proof["target_reached"] is True

    # Replay LSN before target_lsn must fail
    with pytest.raises(RuntimeError, match="Replay LSN before promotion"):
        pitr.verify_recovery_target_reached(log_ok, target, pitr.parse_lsn("0/2000188"))

    # Missing log stop marker must fail
    with pytest.raises(RuntimeError, match="lacks 'recovery stopping"):
        pitr.verify_recovery_target_reached("LOG: database system is ready", target, None)

    base = datetime(2026, 12, 12, 1, 0, 0, tzinfo=timezone.utc)
    metrics = pitr.compute_drill_metrics(
        t1_commit=base,
        t_target=base + timedelta(seconds=1),
        t_recovered=base + timedelta(seconds=0.5),
        t2_commit=base + timedelta(seconds=2),
        start_rto=10.0,
        end_rto=14.25,
        single_writer_isolated=True,
    )
    assert metrics["technical_restore_rto_s"] == 4.25
    assert metrics["simulated_data_loss_interval_s"] == 1.5

    with pytest.raises(RuntimeError, match="Synthetic RPO exceeded"):
        pitr.compute_drill_metrics(
            t1_commit=base,
            t_target=base + timedelta(seconds=1),
            t_recovered=base,
            t2_commit=base + timedelta(seconds=901),
            start_rto=10.0,
            end_rto=12.0,
        )
