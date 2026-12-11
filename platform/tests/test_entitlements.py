from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import psycopg
import pytest

from erasyntech_control import (
    AccessDenialReason,
    ActivationState,
    AuthenticatedPrincipal,
    DuplicateEntityError,
    HealthcareResearchOnlyError,
    ModuleBlockedError,
    ModuleNotAvailableError,
    NotFoundError,
    ValidationError,
)


def _active_tenant(
    repos, create_customer, create_tenant, register_connection, code: str
):
    customer = create_customer(
        legal_name=f"{code.title()} Ltd",
        primary_contact_email=f"ops@{code}.example",
    )
    tenant = create_tenant(customer=customer, tenant_code=code)
    register_connection(tenant)
    repos.connections.mark_verified(tenant.tenant_id)
    return repos.tenants.activate(tenant.tenant_id)


def _grant(entitlements, tenant, module_code: str = "MOD-01", **overrides):
    params = {"source": "custom", "granted_by": "platform-admin"}
    params.update(overrides)
    return entitlements.grant(
        tenant_id=tenant.tenant_id, module_code=module_code, **params
    )


def _make_active(entitlements, tenant, module_code: str = "MOD-01"):
    _grant(entitlements, tenant, module_code)
    return entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code=module_code,
        activation_state=ActivationState.ACTIVE,
        tryton_module_state="active",
    )


def test_entitled_and_active_module_is_allowed(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "acme-bd"
    )
    _make_active(entitlements, tenant)

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.allowed is True
    assert decision.reason is None
    assert decision.module is not None and decision.module.module_code == "MOD-01"
    assert decision.entitlement is not None and decision.entitlement.entitled is True
    assert decision.activation is not None
    assert decision.activation.activation_state is ActivationState.ACTIVE


def test_missing_entitlement_is_denied(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "no-ent"
    )
    entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-01",
        activation_state=ActivationState.ACTIVE,
    )

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.allowed is False
    assert decision.reason is AccessDenialReason.NOT_ENTITLED


def test_entitlement_without_activation_is_denied(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "no-act"
    )
    _grant(entitlements, tenant)

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.allowed is False
    assert decision.reason is AccessDenialReason.NOT_ACTIVE
    assert decision.entitlement is not None


@pytest.mark.parametrize(
    "state",
    [
        ActivationState.INACTIVE,
        ActivationState.ACTIVATING,
        ActivationState.DEACTIVATING,
        ActivationState.FAILED,
        ActivationState.INCOMPATIBLE,
    ],
)
def test_non_active_activation_states_are_denied(
    repos,
    create_customer,
    create_tenant,
    register_connection,
    entitlements,
    state: ActivationState,
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "state-test"
    )
    _grant(entitlements, tenant)
    entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-01",
        activation_state=state,
    )

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.allowed is False
    assert decision.reason is AccessDenialReason.NOT_ACTIVE


def test_revoked_entitlement_is_denied(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "revoked"
    )
    _make_active(entitlements, tenant)

    revoked = entitlements.revoke(tenant.tenant_id, "MOD-01")

    assert revoked.entitled is False
    assert entitlements.evaluate(tenant.tenant_id, "MOD-01").reason is (
        AccessDenialReason.NOT_ENTITLED
    )


def test_expired_entitlement_is_denied(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "expired"
    )
    now = datetime.now(timezone.utc)
    _grant(
        entitlements,
        tenant,
        valid_from=now - timedelta(hours=2),
        valid_until=now - timedelta(hours=1),
    )
    entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-01",
        activation_state=ActivationState.ACTIVE,
    )

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.reason is AccessDenialReason.ENTITLEMENT_EXPIRED


def test_future_entitlement_is_denied(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "future"
    )
    now = datetime.now(timezone.utc)
    _grant(entitlements, tenant, valid_from=now + timedelta(hours=1))
    entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-01",
        activation_state=ActivationState.ACTIVE,
    )

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.reason is AccessDenialReason.ENTITLEMENT_NOT_YET_VALID


def test_provisioning_tenant_is_denied(
    repos, create_customer, create_tenant, entitlements
) -> None:
    tenant = create_tenant(tenant_code="prov-tenant")

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.reason is AccessDenialReason.TENANT_NOT_ACTIVE


def test_suspended_tenant_is_denied(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "suspended"
    )
    _make_active(entitlements, tenant)
    repos.tenants.suspend(tenant.tenant_id)

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.reason is AccessDenialReason.TENANT_NOT_ACTIVE


def test_suspended_customer_is_denied(
    conn,
    repos,
    create_customer,
    create_tenant,
    register_connection,
    entitlements,
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "susp-cust"
    )
    _make_active(entitlements, tenant)
    conn.execute(
        "update customer set status = 'suspended' where customer_id = %s",
        (tenant.customer_id,),
    )

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")

    assert decision.reason is AccessDenialReason.CUSTOMER_NOT_ACTIVE


def test_unknown_tenant_is_reported_internally(
    entitlements,
) -> None:
    decision = entitlements.evaluate(uuid4(), "MOD-01")
    assert decision.reason is AccessDenialReason.TENANT_NOT_FOUND


def test_unknown_module_is_denied(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "unknown-mod"
    )

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-99")

    assert decision.allowed is False
    assert decision.reason is AccessDenialReason.MODULE_NOT_FOUND


def test_blocked_module_cannot_be_granted_or_activated(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "payroll"
    )

    with pytest.raises(ModuleBlockedError):
        _grant(entitlements, tenant, "MOD-09")
    with pytest.raises(ModuleBlockedError):
        entitlements.record_activation(
            tenant_id=tenant.tenant_id,
            module_code="MOD-09",
            activation_state=ActivationState.ACTIVE,
        )

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-09")
    assert decision.reason is AccessDenialReason.MODULE_BLOCKED


def test_healthcare_research_only_module_is_blocked_at_every_layer(
    conn,
    repos,
    create_customer,
    create_tenant,
    register_connection,
    entitlements,
) -> None:
    conn.execute(
        """
        insert into module_registry (
            module_id, module_code, module_name, classification,
            is_healthcare_research_only, status, mapping_status
        ) values (
            %s, 'MOD-92', 'Healthcare Clinical Record', 'industry_candidate',
            true, 'available', 'unverified'
        )
        """,
        (uuid4(),),
    )
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "healthcare"
    )

    with pytest.raises(HealthcareResearchOnlyError):
        _grant(entitlements, tenant, "MOD-92")
    with pytest.raises(HealthcareResearchOnlyError):
        entitlements.record_activation(
            tenant_id=tenant.tenant_id,
            module_code="MOD-92",
            activation_state=ActivationState.ACTIVE,
        )

    decision = entitlements.evaluate(tenant.tenant_id, "MOD-92")
    assert decision.allowed is False
    assert decision.reason is AccessDenialReason.HEALTHCARE_RESEARCH_ONLY


def test_deprecated_module_cannot_be_granted(
    conn,
    repos,
    create_customer,
    create_tenant,
    register_connection,
    entitlements,
) -> None:
    conn.execute(
        """
        insert into module_registry (
            module_id, module_code, module_name, classification,
            status, mapping_status
        ) values (
            %s, 'MOD-91', 'Retired Module', 'common_core', 'deprecated', 'verified'
        )
        """,
        (uuid4(),),
    )
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "deprecated"
    )

    with pytest.raises(ModuleNotAvailableError):
        _grant(entitlements, tenant, "MOD-91")

    assert entitlements.evaluate(tenant.tenant_id, "MOD-91").reason is (
        AccessDenialReason.MODULE_NOT_AVAILABLE
    )


def test_grants_are_isolated_per_tenant(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant_a = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-a"
    )
    tenant_b = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-b"
    )
    _make_active(entitlements, tenant_a)

    assert entitlements.entitlements.find(tenant_a.tenant_id, "MOD-01") is not None
    assert entitlements.entitlements.find(tenant_b.tenant_id, "MOD-01") is None
    assert entitlements.evaluate(tenant_b.tenant_id, "MOD-01").reason is (
        AccessDenialReason.NOT_ENTITLED
    )


def test_principal_cannot_evaluate_another_tenant(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant_a = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-a"
    )
    tenant_b = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-b"
    )
    _make_active(entitlements, tenant_a)
    _make_active(entitlements, tenant_b)
    principal = AuthenticatedPrincipal.from_grants("user-1", [tenant_a.tenant_id])

    allowed = entitlements.evaluate_for(principal, tenant_a.tenant_id, "MOD-01")
    denied = entitlements.evaluate_for(principal, tenant_b.tenant_id, "MOD-01")
    unknown = entitlements.evaluate_for(principal, uuid4(), "MOD-01")

    assert allowed.allowed is True
    assert denied.allowed is False and denied.reason is AccessDenialReason.ACCESS_DENIED
    assert unknown.reason is AccessDenialReason.ACCESS_DENIED


def test_principal_evaluation_rejects_malformed_tenant_id(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "tenant-a"
    )
    principal = AuthenticatedPrincipal.from_grants("user-1", [tenant.tenant_id])

    with pytest.raises(ValidationError):
        entitlements.evaluate_for(principal, "' or 1=1 --", "MOD-01")


def test_entitlement_grant_records_audit_fields(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "audit"
    )
    entitlement = _grant(
        entitlements,
        tenant,
        source="platform",
        granted_by="platform-admin@erasyntech",
        grant_reason="onboarding",
        feature_flags={"multi_currency": False},
        limits={"seats": 5},
    )

    assert entitlement.source.value == "platform"
    assert entitlement.granted_by == "platform-admin@erasyntech"
    assert entitlement.grant_reason == "onboarding"
    assert entitlement.feature_flags == {"multi_currency": False}
    assert entitlement.limits == {"seats": 5}


def test_invalid_grants_are_rejected(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "invalid"
    )
    now = datetime.now(timezone.utc)

    with pytest.raises(ValidationError):
        _grant(entitlements, tenant, granted_by="   ")
    with pytest.raises(ValidationError):
        _grant(entitlements, tenant, source="tier")
    with pytest.raises(ValidationError):
        _grant(
            entitlements,
            tenant,
            valid_from=now + timedelta(hours=2),
            valid_until=now + timedelta(hours=1),
        )
    with pytest.raises(NotFoundError):
        _grant(entitlements, tenant, "MOD-99")


def test_grant_requires_existing_tenant(entitlements) -> None:
    with pytest.raises(NotFoundError):
        entitlements.grant(
            tenant_id=uuid4(),
            module_code="MOD-01",
            source="custom",
            granted_by="platform-admin",
        )


def test_duplicate_grant_is_rejected_and_connection_stays_usable(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "duplicate"
    )
    _grant(entitlements, tenant)

    with pytest.raises(DuplicateEntityError):
        _grant(entitlements, tenant)

    assert entitlements.entitlements.find(tenant.tenant_id, "MOD-01") is not None
    assert entitlements.evaluate(tenant.tenant_id, "MOD-01").reason is (
        AccessDenialReason.NOT_ACTIVE
    )


def test_revoke_requires_existing_entitlement(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "no-revoke"
    )
    with pytest.raises(NotFoundError):
        entitlements.revoke(tenant.tenant_id, "MOD-01")


def test_activation_upsert_is_idempotent_and_records_timestamps(
    conn, repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "activation"
    )

    pending = entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-01",
        activation_state=ActivationState.ACTIVATING,
        tryton_module_state="to activate",
    )
    active = entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-01",
        activation_state=ActivationState.ACTIVE,
        tryton_module_state="active",
    )
    inactive = entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-01",
        activation_state=ActivationState.INACTIVE,
    )

    assert pending.activated_at is None
    assert active.activated_at is not None
    assert inactive.deactivated_at is not None
    assert inactive.activated_at == active.activated_at

    row = conn.execute(
        "select count(*) as total from module_activation_sync where tenant_id = %s",
        (tenant.tenant_id,),
    ).fetchone()
    assert row["total"] == 1


def test_activation_validation(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "act-invalid"
    )

    with pytest.raises(ValidationError):
        entitlements.record_activation(
            tenant_id=tenant.tenant_id,
            module_code="MOD-01",
            activation_state="enabled",
        )
    with pytest.raises(ValidationError):
        entitlements.record_activation(
            tenant_id=tenant.tenant_id,
            module_code="MOD-01",
            activation_state=ActivationState.ACTIVE,
            tryton_module_state="enabled",
        )
    with pytest.raises(NotFoundError):
        entitlements.record_activation(
            tenant_id=tenant.tenant_id,
            module_code="MOD-99",
            activation_state=ActivationState.ACTIVE,
        )
    with pytest.raises(NotFoundError):
        entitlements.record_activation(
            tenant_id=uuid4(),
            module_code="MOD-01",
            activation_state=ActivationState.ACTIVE,
        )


def test_entitlement_constraints_reject_invalid_rows(
    conn, repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "constraints"
    )
    entitlement = _grant(entitlements, tenant)

    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(
            """
            insert into module_entitlement (
                entitlement_id, tenant_id, module_id, source, granted_by
            ) values (gen_random_uuid(), %s, %s, 'custom', 'admin')
            """,
            (tenant.tenant_id, entitlement.module_id),
        )


def test_revoking_a_future_dated_grant_is_allowed(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "future-revoke"
    )
    now = datetime.now(timezone.utc)
    _grant(entitlements, tenant, valid_from=now + timedelta(days=1))

    revoked = entitlements.revoke(tenant.tenant_id, "MOD-01")

    assert revoked.entitled is False
    assert revoked.valid_until is not None
    assert revoked.valid_until >= revoked.valid_from
    assert entitlements.evaluate(tenant.tenant_id, "MOD-01").reason is (
        AccessDenialReason.NOT_ENTITLED
    )


def test_grant_with_expired_window_and_no_start_is_rejected(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "expired-window"
    )
    past = datetime.now(timezone.utc) - timedelta(days=1)

    with pytest.raises(ValidationError):
        _grant(entitlements, tenant, valid_until=past)


def test_deprecated_module_cannot_be_activated_but_can_be_deactivated(
    conn,
    repos,
    create_customer,
    create_tenant,
    register_connection,
    entitlements,
) -> None:
    conn.execute(
        """
        insert into module_registry (
            module_id, module_code, module_name, classification,
            status, mapping_status
        ) values (
            %s, 'MOD-91', 'Retired Module', 'common_core', 'deprecated', 'verified'
        )
        """,
        (uuid4(),),
    )
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "deprecated-act"
    )

    with pytest.raises(ModuleNotAvailableError):
        entitlements.record_activation(
            tenant_id=tenant.tenant_id,
            module_code="MOD-91",
            activation_state=ActivationState.ACTIVE,
        )

    deactivated = entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-91",
        activation_state=ActivationState.INACTIVE,
    )
    assert deactivated.activation_state is ActivationState.INACTIVE


def test_immediate_evaluate_uses_database_clock_without_skew(
    repos, create_customer, create_tenant, register_connection, entitlements
) -> None:
    tenant = _active_tenant(
        repos, create_customer, create_tenant, register_connection, "clock-sync"
    )
    entitlement = _grant(entitlements, tenant, module_code="MOD-01")
    entitlements.record_activation(
        tenant_id=tenant.tenant_id,
        module_code="MOD-01",
        activation_state=ActivationState.DEACTIVATING,
    )

    for _ in range(10):
        decision = entitlements.evaluate(tenant.tenant_id, "MOD-01")
        assert decision.allowed is False
        assert decision.reason is AccessDenialReason.NOT_ACTIVE

    before_valid = entitlement.valid_from - timedelta(microseconds=1)
    skewed_decision = entitlements.evaluate(
        tenant.tenant_id, "MOD-01", at=before_valid
    )
    assert skewed_decision.allowed is False
    assert skewed_decision.reason is AccessDenialReason.ENTITLEMENT_NOT_YET_VALID
