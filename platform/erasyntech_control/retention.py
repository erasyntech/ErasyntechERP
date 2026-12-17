"""OQ-015 Data Retention Policy, Record Classification & Guarded Purge Controls.

Approved Project Owner policy (2026-12-04):
- Audit records retention: 7 years (2555 days).
- Operational records retention: 90 days.

Preserves:
- D-10: Append-only tenant_provisioning_attempt history (never purged).
- D-09 A1: Inert secret-file evidence retention (never auto-purged).
- Legal holds and backup/restore verification prerequisites.
- Automatic purge disabled by default until safety controls are verified.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable, Iterable
from uuid import UUID

from .errors import PlatformAccessDenied
from .resolution import PlatformOperatorPrincipal, PlatformPermission


AUDIT_RETENTION_DAYS = 7 * 365  # 2555 days (7 years)
OPERATIONAL_RETENTION_DAYS = 90


class RetentionPolicyError(Exception):
    """Raised when a retention or purge operation violates policy safeguards."""


class RecordClass(str, Enum):
    PROVISIONING_ATTEMPT = "provisioning_attempt"
    INERT_SECRET_EVIDENCE = "inert_secret_evidence"
    SECURITY_AUDIT_EVENT = "security_audit_event"
    TENANT_LIFECYCLE_HISTORY = "tenant_lifecycle_history"
    OPERATIONAL_RECORD = "operational_record"


class PurgeDecisionReason(str, Enum):
    ELIGIBLE = "eligible"
    DENIED_IMMUTABLE_D10 = "denied_immutable_d10"
    DENIED_IMMUTABLE_D09_A1 = "denied_immutable_d09_a1"
    DENIED_WITHIN_RETENTION = "denied_within_retention"
    DENIED_LEGAL_HOLD = "denied_legal_hold"
    DENIED_BACKUP_UNVERIFIED = "denied_backup_unverified"


@dataclass(frozen=True, slots=True)
class RetentionRule:
    record_class: RecordClass
    retention_days: int
    immutable: bool
    purge_allowed: bool
    governance_basis: str


RETENTION_MATRIX: dict[RecordClass, RetentionRule] = {
    RecordClass.PROVISIONING_ATTEMPT: RetentionRule(
        record_class=RecordClass.PROVISIONING_ATTEMPT,
        retention_days=AUDIT_RETENTION_DAYS,
        immutable=True,
        purge_allowed=False,
        governance_basis="OQ-015 (7y audit) + D-10 (append-only provisioning ledger)",
    ),
    RecordClass.INERT_SECRET_EVIDENCE: RetentionRule(
        record_class=RecordClass.INERT_SECRET_EVIDENCE,
        retention_days=AUDIT_RETENTION_DAYS,
        immutable=True,
        purge_allowed=False,
        governance_basis="OQ-015 (7y audit) + D-09 A1 (inert secret retention)",
    ),
    RecordClass.SECURITY_AUDIT_EVENT: RetentionRule(
        record_class=RecordClass.SECURITY_AUDIT_EVENT,
        retention_days=AUDIT_RETENTION_DAYS,
        immutable=False,
        purge_allowed=True,
        governance_basis="OQ-015 (7y audit record retention)",
    ),
    RecordClass.TENANT_LIFECYCLE_HISTORY: RetentionRule(
        record_class=RecordClass.TENANT_LIFECYCLE_HISTORY,
        retention_days=AUDIT_RETENTION_DAYS,
        immutable=False,
        purge_allowed=True,
        governance_basis="OQ-015 (7y audit record retention)",
    ),
    RecordClass.OPERATIONAL_RECORD: RetentionRule(
        record_class=RecordClass.OPERATIONAL_RECORD,
        retention_days=OPERATIONAL_RETENTION_DAYS,
        immutable=False,
        purge_allowed=True,
        governance_basis="OQ-015 (90d operational record retention)",
    ),
}


@dataclass(frozen=True, slots=True)
class RetentionCandidate:
    record_id: str
    record_class: RecordClass
    created_at: datetime
    tenant_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class PurgeEligibilityDecision:
    record_id: str
    record_class: RecordClass
    eligible: bool
    reason: PurgeDecisionReason


@dataclass(frozen=True, slots=True)
class PurgeAuditSummary:
    operator_subject: str
    record_class: RecordClass
    evaluated_count: int
    eligible_count: int
    purged_count: int
    dry_run: bool
    executed_at: datetime


@dataclass(slots=True)
class RetentionGovernanceService:
    """Evaluates and executes guarded, operator-authorized retention purges."""

    automatic_purge_enabled: bool = False
    global_legal_hold: bool = False
    tenant_legal_holds: set[UUID] = field(default_factory=set)

    @staticmethod
    def _require_operator(principal: object) -> PlatformOperatorPrincipal:
        if not isinstance(principal, PlatformOperatorPrincipal):
            raise PlatformAccessDenied("authenticated platform operator is required")
        if PlatformPermission.MANAGE_RETENTION not in principal.permissions:
            raise PlatformAccessDenied(
                "platform operator lacks 'manage_retention' permission"
            )
        return principal

    def place_legal_hold(self, principal: object, tenant_id: UUID | None = None) -> None:
        self._require_operator(principal)
        if tenant_id is None:
            self.global_legal_hold = True
        else:
            self.tenant_legal_holds.add(tenant_id)

    def release_legal_hold(self, principal: object, tenant_id: UUID | None = None) -> None:
        self._require_operator(principal)
        if tenant_id is None:
            self.global_legal_hold = False
        else:
            self.tenant_legal_holds.discard(tenant_id)

    def evaluate_candidate(
        self,
        candidate: RetentionCandidate,
        *,
        now: datetime | None = None,
        backup_verified: bool = False,
    ) -> PurgeEligibilityDecision:
        rule = RETENTION_MATRIX[candidate.record_class]

        if candidate.record_class is RecordClass.PROVISIONING_ATTEMPT:
            return PurgeEligibilityDecision(
                candidate.record_id,
                candidate.record_class,
                False,
                PurgeDecisionReason.DENIED_IMMUTABLE_D10,
            )
        if candidate.record_class is RecordClass.INERT_SECRET_EVIDENCE:
            return PurgeEligibilityDecision(
                candidate.record_id,
                candidate.record_class,
                False,
                PurgeDecisionReason.DENIED_IMMUTABLE_D09_A1,
            )
        if self.global_legal_hold or (
            candidate.tenant_id is not None
            and candidate.tenant_id in self.tenant_legal_holds
        ):
            return PurgeEligibilityDecision(
                candidate.record_id,
                candidate.record_class,
                False,
                PurgeDecisionReason.DENIED_LEGAL_HOLD,
            )
        if not backup_verified:
            return PurgeEligibilityDecision(
                candidate.record_id,
                candidate.record_class,
                False,
                PurgeDecisionReason.DENIED_BACKUP_UNVERIFIED,
            )

        ref_now = now or datetime.now(timezone.utc)
        cutoff = ref_now - timedelta(days=rule.retention_days)
        if candidate.created_at >= cutoff:
            return PurgeEligibilityDecision(
                candidate.record_id,
                candidate.record_class,
                False,
                PurgeDecisionReason.DENIED_WITHIN_RETENTION,
            )
        return PurgeEligibilityDecision(
            candidate.record_id,
            candidate.record_class,
            True,
            PurgeDecisionReason.ELIGIBLE,
        )

    def run_automatic_purge(self, principal: object) -> None:
        self._require_operator(principal)
        if not self.automatic_purge_enabled:
            raise RetentionPolicyError(
                "automatic purge is disabled until safety controls are verified (OQ-015)"
            )

    def execute_guarded_purge(
        self,
        principal: object,
        *,
        record_class: RecordClass,
        candidates: Iterable[RetentionCandidate],
        delete_fn: Callable[[list[str]], int],
        now: datetime | None = None,
        backup_verified: bool = False,
        dry_run: bool = True,
    ) -> PurgeAuditSummary:
        operator = self._require_operator(principal)
        rule = RETENTION_MATRIX[record_class]
        if not rule.purge_allowed:
            raise RetentionPolicyError(
                f"record class '{record_class.value}' is immutable ({rule.governance_basis})"
            )

        candidate_list = [c for c in candidates if c.record_class is record_class]
        eligible_ids: list[str] = []
        for cand in candidate_list:
            decision = self.evaluate_candidate(
                cand, now=now, backup_verified=backup_verified
            )
            if decision.eligible:
                eligible_ids.append(cand.record_id)

        purged_count = 0
        if not dry_run and eligible_ids:
            purged_count = int(delete_fn(eligible_ids))

        return PurgeAuditSummary(
            operator_subject=operator.subject,
            record_class=record_class,
            evaluated_count=len(candidate_list),
            eligible_count=len(eligible_ids),
            purged_count=purged_count,
            dry_run=dry_run,
            executed_at=now or datetime.now(timezone.utc),
        )
