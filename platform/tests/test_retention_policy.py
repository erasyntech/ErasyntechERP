"""OQ-015 Data Retention Policy Tests (7y Audit, 90d Operational, D-10 & D-09 A1)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from erasyntech_control import (
    AUDIT_RETENTION_DAYS,
    OPERATIONAL_RETENTION_DAYS,
    RETENTION_MATRIX,
    AuthenticatedPrincipal,
    PlatformAccessDenied,
    PlatformOperatorPrincipal,
    PlatformPermission,
    PurgeDecisionReason,
    RecordClass,
    RetentionCandidate,
    RetentionGovernanceService,
    RetentionPolicyError,
)


def test_retention_matrix_matches_approved_oq015_and_d10_d09a1() -> None:
    assert AUDIT_RETENTION_DAYS == 2555
    assert OPERATIONAL_RETENTION_DAYS == 90
    assert RETENTION_MATRIX[RecordClass.PROVISIONING_ATTEMPT].immutable is True
    assert RETENTION_MATRIX[RecordClass.PROVISIONING_ATTEMPT].purge_allowed is False
    assert RETENTION_MATRIX[RecordClass.INERT_SECRET_EVIDENCE].immutable is True
    assert RETENTION_MATRIX[RecordClass.INERT_SECRET_EVIDENCE].purge_allowed is False
    assert RETENTION_MATRIX[RecordClass.SECURITY_AUDIT_EVENT].retention_days == 2555
    assert RETENTION_MATRIX[RecordClass.TENANT_LIFECYCLE_HISTORY].retention_days == 2555
    assert RETENTION_MATRIX[RecordClass.OPERATIONAL_RECORD].retention_days == 90


def test_automatic_purge_disabled_and_operator_authorization() -> None:
    svc = RetentionGovernanceService()
    assert svc.automatic_purge_enabled is False

    tenant_user = AuthenticatedPrincipal.from_grants("admin@tenant.test", [uuid4()])
    op_no_perm = PlatformOperatorPrincipal.from_verified(
        "viewer-op@erasyntech.test", [PlatformPermission.VIEW_CONTROL_PLANE]
    )
    op_ret = PlatformOperatorPrincipal.from_verified(
        "ret-op@erasyntech.test", [PlatformPermission.MANAGE_RETENTION]
    )

    with pytest.raises(PlatformAccessDenied):
        svc.run_automatic_purge(tenant_user)
    with pytest.raises(PlatformAccessDenied):
        svc.run_automatic_purge(op_no_perm)
    with pytest.raises(RetentionPolicyError, match="automatic purge is disabled"):
        svc.run_automatic_purge(op_ret)


def test_d10_d09a1_immutability_legal_holds_backup_guard_and_boundaries() -> None:
    svc = RetentionGovernanceService()
    op = PlatformOperatorPrincipal.from_verified(
        "ret-op@erasyntech.test", [PlatformPermission.MANAGE_RETENTION]
    )
    now = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
    tid_hold = uuid4()
    tid_free = uuid4()

    # D-10 & D-09 A1 are ALWAYS denied even when > 10 years old and backup_verified=True
    ancient = now - timedelta(days=4000)
    d10_dec = svc.evaluate_candidate(
        RetentionCandidate("att-1", RecordClass.PROVISIONING_ATTEMPT, ancient, tid_free),
        now=now,
        backup_verified=True,
    )
    assert not d10_dec.eligible
    assert d10_dec.reason is PurgeDecisionReason.DENIED_IMMUTABLE_D10

    d09_dec = svc.evaluate_candidate(
        RetentionCandidate("sec-1", RecordClass.INERT_SECRET_EVIDENCE, ancient, tid_free),
        now=now,
        backup_verified=True,
    )
    assert not d09_dec.eligible
    assert d09_dec.reason is PurgeDecisionReason.DENIED_IMMUTABLE_D09_A1

    with pytest.raises(RetentionPolicyError, match="immutable"):
        svc.execute_guarded_purge(
            op,
            record_class=RecordClass.PROVISIONING_ATTEMPT,
            candidates=[],
            delete_fn=lambda ids: len(ids),
            backup_verified=True,
            dry_run=False,
        )

    # Backup unverified blocks operational purge even at 91 days
    old_op = RetentionCandidate(
        "op-old", RecordClass.OPERATIONAL_RECORD, now - timedelta(days=91), tid_free
    )
    assert (
        svc.evaluate_candidate(old_op, now=now, backup_verified=False).reason
        is PurgeDecisionReason.DENIED_BACKUP_UNVERIFIED
    )

    # Boundary: exactly 90 days -> still within retention; 91 days -> eligible
    boundary_90 = RetentionCandidate(
        "op-90", RecordClass.OPERATIONAL_RECORD, now - timedelta(days=90), tid_free
    )
    assert (
        svc.evaluate_candidate(boundary_90, now=now, backup_verified=True).reason
        is PurgeDecisionReason.DENIED_WITHIN_RETENTION
    )
    assert (
        svc.evaluate_candidate(old_op, now=now, backup_verified=True).reason
        is PurgeDecisionReason.ELIGIBLE
    )

    # Legal hold blocks purge for held tenant, allows free tenant; dry_run=True deletes 0
    svc.place_legal_hold(op, tid_hold)
    held_op = RetentionCandidate(
        "op-held", RecordClass.OPERATIONAL_RECORD, now - timedelta(days=120), tid_hold
    )
    assert (
        svc.evaluate_candidate(held_op, now=now, backup_verified=True).reason
        is PurgeDecisionReason.DENIED_LEGAL_HOLD
    )

    deleted_ids: list[str] = []
    dry = svc.execute_guarded_purge(
        op,
        record_class=RecordClass.OPERATIONAL_RECORD,
        candidates=[old_op, held_op, boundary_90],
        delete_fn=lambda ids: (deleted_ids.extend(ids) or len(ids)),
        now=now,
        backup_verified=True,
        dry_run=True,
    )
    assert dry.eligible_count == 1
    assert dry.purged_count == 0
    assert deleted_ids == []

    real = svc.execute_guarded_purge(
        op,
        record_class=RecordClass.OPERATIONAL_RECORD,
        candidates=[old_op, held_op, boundary_90],
        delete_fn=lambda ids: (deleted_ids.extend(ids) or len(ids)),
        now=now,
        backup_verified=True,
        dry_run=False,
    )
    assert real.eligible_count == 1
    assert real.purged_count == 1
    assert deleted_ids == ["op-old"]
