"""OQ-017 Disaster Recovery Config & Failure-Handling Regression Tests."""

from __future__ import annotations

from pathlib import Path
import re

import pytest

from erasyntech_control import (
    RetentionGovernanceService,
    RetentionCandidate,
    RecordClass,
    PurgeDecisionReason,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PITR_CONF = REPO_ROOT / "deploy" / "staging" / "postgresql-pitr.conf"
PITR_SH = REPO_ROOT / "deploy" / "staging" / "run_pitr_drill.sh"


def test_staging_pitr_config_meets_rpo_15m_policy() -> None:
    assert PITR_CONF.exists()
    assert PITR_SH.exists()
    text = PITR_CONF.read_text(encoding="utf-8")
    assert "wal_level = replica" in text
    assert "archive_mode = on" in text
    m = re.search(r"archive_timeout\s*=\s*(\d+)", text)
    assert m is not None
    # RPO <= 15 minutes (900 seconds) requires archive_timeout <= 900
    assert int(m.group(1)) <= 900


def test_recovery_unverified_backup_blocks_retention_purge() -> None:
    svc = RetentionGovernanceService()
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4

    cand = RetentionCandidate(
        record_id="op-dr-check",
        record_class=RecordClass.OPERATIONAL_RECORD,
        created_at=datetime.now(timezone.utc) - timedelta(days=120),
        tenant_id=uuid4(),
    )
    decision = svc.evaluate_candidate(cand, backup_verified=False)
    assert not decision.eligible
    assert decision.reason is PurgeDecisionReason.DENIED_BACKUP_UNVERIFIED
