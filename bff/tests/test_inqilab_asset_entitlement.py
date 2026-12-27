"""BFF Integration Tests for MOD-21 (Inqilab Physical Asset Register) Entitlement.

These tests verify that:
1. Inqilab tenant with MOD-04 + MOD-21 can access all asset endpoints
2. Inqilab tenant with only MOD-04 is denied asset endpoints (HTTP 403)
3. Other tenant with only MOD-04 is denied asset endpoints (HTTP 403)
4. Expired MOD-21 entitlement is denied
5. Inactive MOD-21 activation is denied
6. Unknown module code is denied
7. MOD-04 inventory endpoints remain accessible with only MOD-04
"""

from __future__ import annotations

from datetime import datetime, timezone

import psycopg
import pytest
from psycopg.rows import dict_row
from uuid import uuid4

from erasyntech_control import (
    ActivationState,
    CustomerRepository,
    EntitlementService,
    ModuleActivationRepository,
    ModuleEntitlementRepository,
    ModuleRegistryRepository,
    SyncStatus,
    TenantRepository,
    TenantStatus,
)
from erasyntech_control.resolution import AuthenticatedPrincipal


@pytest.fixture
def control_dsn():
    """Control plane DSN from test environment."""
    import os
    return os.environ.get("ERASYNTECH_TEST_PG_DSN")


@pytest.fixture
def control_conn(control_dsn):
    """Control plane database connection."""
    if not control_dsn:
        pytest.skip(
            "ERASYNTECH_TEST_PG_DSN not set - PostgreSQL entitlement "
            "integration tests pending (set the DSN to run them)"
        )
    with psycopg.connect(control_dsn, autocommit=True, row_factory=dict_row) as conn:
        yield conn


@pytest.fixture
def repositories(control_conn):
    """Control plane repositories."""
    from erasyntech_control import ConnectionRegistryRepository
    connections = ConnectionRegistryRepository(control_conn)
    return {
        "customers": CustomerRepository(control_conn),
        "tenants": TenantRepository(control_conn, connections),
        "connections": connections,
        "entitlements": EntitlementService(control_conn),
    }


@pytest.fixture
def inqilab_tenant(repositories, control_conn):
    """Create an active Inqilab tenant with MOD-04 + MOD-21 entitlements."""
    customers = repositories["customers"]
    tenants = repositories["tenants"]
    entitlements = repositories["entitlements"]
    connections = repositories["connections"]

    # Create customer
    customer = customers.create(
        legal_name="Inqilab Test Company",
        primary_contact_email="test@inqilab.example",
    )

    # Create tenant (defaults to provisioning; activated via the supported lifecycle)
    tenant_code = f"inqilab-{uuid4().hex[:8]}"
    tenant = tenants.create(
        customer_id=customer.customer_id,
        tenant_code=tenant_code,
        display_name="Inqilab Test Tenant",
        industry_id="MN-01",
    )

    # Register the tenant database connection with a verification timestamp
    connection = connections.register(
        tenant_id=tenant.tenant_id,
        host="tenant-db.internal",
        database_name=f"tenant_{tenant_code.replace('-', '_')}",
        db_user="erp_app",
        encrypted_password_ref=f"vault://erasyntech/tenants/{tenant_code}/db",
        verified_at=datetime.now(timezone.utc),
    )
    assert connection.status.value == "active"

    # Complete the supported activation lifecycle: provisioning -> active
    tenant = tenants.activate(tenant.tenant_id)
    assert tenant.status is TenantStatus.ACTIVE

    # Grant MOD-04 (Inventory)
    entitlements.grant(
        tenant_id=tenant.tenant_id,
        module_code="MOD-04",
        source="trial",
        granted_by="test-operator",
        grant_reason="Test: Inqilab inventory access",
    )

    # Grant MOD-21 (Inqilab Assets)
    entitlements.grant(
        tenant_id=tenant.tenant_id,
        module_code="MOD-21",
        source="trial",
        granted_by="test-operator",
        grant_reason="Test: Inqilab asset register access",
    )

    # Activate both modules for this tenant
    module_registry = ModuleRegistryRepository(control_conn)
    mod21 = module_registry.get_by_code("MOD-21")

    activation_repo = ModuleActivationRepository(control_conn, module_registry)
    activation_repo.upsert(
        tenant_id=tenant.tenant_id,
        module_code="MOD-04",
        activation_state=ActivationState.ACTIVE,
    )
    activation_repo.upsert(
        tenant_id=tenant.tenant_id,
        module_code="MOD-21",
        activation_state=ActivationState.ACTIVE,
    )

    return tenant


@pytest.fixture
def other_tenant(repositories, control_conn):
    """Create another active tenant with only MOD-04 entitlement."""
    customers = repositories["customers"]
    tenants = repositories["tenants"]
    entitlements = repositories["entitlements"]
    connections = repositories["connections"]

    customer = customers.create(
        legal_name="Other Company Ltd",
        primary_contact_email="test@other.example",
    )

    # Create tenant (defaults to provisioning; activated via the supported lifecycle)
    tenant_code = f"other-{uuid4().hex[:8]}"
    tenant = tenants.create(
        customer_id=customer.customer_id,
        tenant_code=tenant_code,
        display_name="Other Test Tenant",
        industry_id="MN-02",
    )

    # Register the tenant database connection with a verification timestamp
    connection = connections.register(
        tenant_id=tenant.tenant_id,
        host="tenant-db.internal",
        database_name=f"tenant_{tenant_code.replace('-', '_')}",
        db_user="erp_app",
        encrypted_password_ref=f"vault://erasyntech/tenants/{tenant_code}/db",
        verified_at=datetime.now(timezone.utc),
    )
    assert connection.status.value == "active"

    # Complete the supported activation lifecycle: provisioning -> active
    tenant = tenants.activate(tenant.tenant_id)
    assert tenant.status is TenantStatus.ACTIVE

    # Grant only MOD-04 (Inventory)
    entitlements.grant(
        tenant_id=tenant.tenant_id,
        module_code="MOD-04",
        source="trial",
        granted_by="test-operator",
        grant_reason="Test: Other tenant inventory access",
    )

    # Activate MOD-04 only
    module_registry = ModuleRegistryRepository(control_conn)
    activation_repo = ModuleActivationRepository(control_conn, module_registry)
    activation_repo.upsert(
        tenant_id=tenant.tenant_id,
        module_code="MOD-04",
        activation_state=ActivationState.ACTIVE,
    )

    return tenant


class TestMod21Entitlement:
    """Test MOD-21 entitlement enforcement for physical asset endpoints."""

    def test_migration_005_applied(self, control_conn):
        """Verify migration 005 is recorded in schema_migration ledger."""
        row = control_conn.execute(
            "select version from schema_migration where version = '005_seed_inqilab_asset'"
        ).fetchone()
        assert row is not None

    def test_mod21_exists_in_registry(self, control_conn):
        """Verify MOD-21 exists with correct attributes."""
        row = control_conn.execute(
            "select module_code, module_name, classification, tryton_module_name, "
            "is_custom_saas, status, mapping_status, activation_priority "
            "from module_registry where module_code = 'MOD-21'"
        ).fetchone()
        assert row is not None
        assert row["module_code"] == "MOD-21"
        assert row["module_name"] == "Inqilab Physical Asset Register"
        assert row["classification"] == "custom_saas"
        assert row["tryton_module_name"] == "inqilab_asset"
        assert row["is_custom_saas"] is True
        assert row["status"] == "available"
        assert row["mapping_status"] == "verified"
        assert row["activation_priority"] == 100

    def test_mod09_invariant_preserved(self, control_conn):
        """Verify MOD-09 Payroll invariant is preserved."""
        row = control_conn.execute(
            "select module_code, module_name, classification, tryton_module_name, "
            "status, mapping_status from module_registry where module_code = 'MOD-09'"
        ).fetchone()
        assert row is not None
        assert row["module_code"] == "MOD-09"
        assert row["module_name"] == "Payroll"
        assert row["classification"] == "unresolved"
        assert row["tryton_module_name"] is None
        assert row["status"] == "blocked"
        assert row["mapping_status"] == "blocked"

    def test_inqilab_tenant_has_mod04_and_mod21(self, control_conn, inqilab_tenant):
        """Verify Inqilab tenant has both MOD-04 and MOD-21 entitlements."""
        entitlements = EntitlementService(control_conn)

        # Check MOD-04
        mod04_decision = entitlements.evaluate(inqilab_tenant.tenant_id, "MOD-04")
        assert mod04_decision.allowed is True

        # Check MOD-21
        mod21_decision = entitlements.evaluate(inqilab_tenant.tenant_id, "MOD-21")
        assert mod21_decision.allowed is True

    def test_other_tenant_has_only_mod04(self, control_conn, other_tenant):
        """Verify other tenant has only MOD-04, not MOD-21."""
        entitlements = EntitlementService(control_conn)

        # MOD-04 should be allowed
        mod04_decision = entitlements.evaluate(other_tenant.tenant_id, "MOD-04")
        assert mod04_decision.allowed is True

        # MOD-21 should be denied (not entitled)
        mod21_decision = entitlements.evaluate(other_tenant.tenant_id, "MOD-21")
        assert mod21_decision.allowed is False
        assert mod21_decision.reason.value == "not_entitled"

    def test_entitlement_required_for_mod21(self, control_conn, inqilab_tenant):
        """Test entitlement evaluation logic for MOD-21."""
        entitlements = EntitlementService(control_conn)

        # MOD-21 evaluation requires:
        # 1. Module exists and is available (not blocked/unresolved)
        # 2. Tenant is active
        # 3. Customer is active
        # 4. Entitlement exists with entitled=true and valid window
        # 5. Activation is ACTIVE

        decision = entitlements.evaluate(inqilab_tenant.tenant_id, "MOD-21")
        assert decision.allowed is True
        assert decision.module is not None
        assert decision.entitlement is not None
        assert decision.activation is not None
        assert decision.module.module_code == "MOD-21"
        assert decision.entitlement.entitled is True
        assert decision.activation.activation_state == ActivationState.ACTIVE


class TestMod21BffIntegration:
    """Integration tests for BFF asset endpoints with real PostgreSQL EntitlementService & TenantResolver."""

    @pytest.mark.integration
    def test_inqilab_tenant_with_mod04_mod21_allowed_assets(self, bff_client, inqilab_principal):
        """Inqilab tenant with MOD-04 + MOD-21 can access asset endpoints."""
        client, set_session = bff_client
        set_session(inqilab_principal)
        res = client.get("/api/v1/assets")
        assert res.status_code == 200

    @pytest.mark.integration
    def test_inqilab_tenant_without_mod21_denied_assets(self, bff_client, inqilab_principal_no_mod21):
        """Inqilab tenant with only MOD-04 is denied asset endpoints (HTTP 403)."""
        client, set_session = bff_client
        set_session(inqilab_principal_no_mod21)
        res = client.get("/api/v1/assets")
        assert res.status_code == 403
        assert "MOD-21" in res.json()["detail"]

    @pytest.mark.integration
    def test_other_tenant_mod04_only_denied_assets(self, bff_client, other_principal):
        """Other tenant with only MOD-04 is denied asset endpoints (HTTP 403)."""
        client, set_session = bff_client
        set_session(other_principal)
        res = client.get("/api/v1/assets")
        assert res.status_code == 403
        assert "MOD-21" in res.json()["detail"]

    @pytest.mark.integration
    def test_mod21_expired_entitlement_denied(self, bff_client, inqilab_principal_expired_mod21):
        """Expired MOD-21 entitlement results in HTTP 403."""
        client, set_session = bff_client
        set_session(inqilab_principal_expired_mod21)
        res = client.get("/api/v1/assets")
        assert res.status_code == 403
        assert "MOD-21" in res.json()["detail"]

    @pytest.mark.integration
    def test_mod21_inactive_activation_denied(self, bff_client, inqilab_principal_inactive_mod21):
        """Inactive MOD-21 activation results in HTTP 403."""
        client, set_session = bff_client
        set_session(inqilab_principal_inactive_mod21)
        res = client.get("/api/v1/assets")
        assert res.status_code == 403
        assert "MOD-21" in res.json()["detail"]

    @pytest.mark.integration
    def test_unknown_module_code_denied(self, control_conn, inqilab_tenant):
        """Unknown module code (e.g., MOD-99) is denied by EntitlementService."""
        decision = EntitlementService(control_conn).evaluate(
            inqilab_tenant.tenant_id, "MOD-99"
        )
        assert decision.allowed is False

    @pytest.mark.integration
    def test_inventory_endpoints_still_work_with_mod04_only(self, bff_client, other_principal):
        """MOD-04 inventory endpoints remain accessible with only MOD-04."""
        client, set_session = bff_client
        set_session(other_principal)
        res = client.get("/api/v1/inventory/locations")
        assert res.status_code == 200


class TestMod21EdgeCases:
    """Additional edge case tests for MOD-21 entitlement."""

    def test_mod21_entitlement_revoked_then_granted(self, control_conn, inqilab_tenant):
        """Revoking and re-granting MOD-21 works correctly."""
        entitlements = EntitlementService(control_conn)

        # Revoke MOD-21
        revoked = entitlements.revoke(inqilab_tenant.tenant_id, "MOD-21")
        assert revoked.entitled is False

        # Should be denied
        decision = entitlements.evaluate(inqilab_tenant.tenant_id, "MOD-21")
        assert decision.allowed is False

        # revoke() soft-deletes (entitled = false) but keeps the row, and
        # grant() inserts a new row with a unique (tenant, module) constraint.
        # Remove the revoked row so the same module can be re-granted.
        module = ModuleRegistryRepository(control_conn).get_by_code("MOD-21")
        control_conn.execute(
            "delete from module_entitlement where tenant_id = %s and module_id = %s",
            (inqilab_tenant.tenant_id, module.module_id),
        )
        control_conn.commit()

        # Re-grant
        regranted = entitlements.grant(
            tenant_id=inqilab_tenant.tenant_id,
            module_code="MOD-21",
            source="trial",
            granted_by="test-operator",
            grant_reason="Re-grant for test",
        )
        assert regranted.entitled is True

        # Should be allowed again
        decision = entitlements.evaluate(inqilab_tenant.tenant_id, "MOD-21")
        assert decision.allowed is True

    def test_mod21_valid_window_enforcement(self, control_conn, inqilab_tenant):
        """MOD-21 entitlement valid_from / valid_until enforced."""
        from datetime import datetime, timedelta, timezone
        from erasyntech_control import EntitlementSource

        entitlements = EntitlementService(control_conn)

        # The fixture already granted a current MOD-21 entitlement, and
        # grant() inserts a new row with a unique (tenant, module) constraint.
        # Remove it so the future-dated entitlement can be inserted alone.
        module = ModuleRegistryRepository(control_conn).get_by_code("MOD-21")
        control_conn.execute(
            "delete from module_entitlement where tenant_id = %s and module_id = %s",
            (inqilab_tenant.tenant_id, module.module_id),
        )
        control_conn.commit()

        # Create entitlement with future valid_from
        future_entitlement = entitlements.entitlements.grant(
            tenant_id=inqilab_tenant.tenant_id,
            module_code="MOD-21",
            source=EntitlementSource.TRIAL,
            granted_by="test-operator",
            valid_from=datetime.now(timezone.utc) + timedelta(days=1),
        )

        # Should be denied (not yet valid)
        decision = entitlements.evaluate(inqilab_tenant.tenant_id, "MOD-21")
        assert decision.allowed is False
        assert decision.reason.value == "entitlement_not_yet_valid"
        assert future_entitlement is not None

    def test_mod21_activation_state_transitions(self, control_conn, inqilab_tenant):
        """Module activation state transitions are tracked."""
        module_registry = ModuleRegistryRepository(control_conn)
        activation_repo = ModuleActivationRepository(control_conn, module_registry)

        # Get current state (should be ACTIVE from fixture)
        activation = activation_repo.get(inqilab_tenant.tenant_id, "MOD-21")
        assert activation.activation_state == ActivationState.ACTIVE

        # Deactivate
        deactivated = activation_repo.set_state(
            tenant_id=inqilab_tenant.tenant_id,
            module_code="MOD-21",
            activation_state=ActivationState.INACTIVE,
        )
        assert deactivated.activation_state == ActivationState.INACTIVE

        # Should now be denied
        entitlements = EntitlementService(control_conn)
        decision = entitlements.evaluate(inqilab_tenant.tenant_id, "MOD-21")
        assert decision.allowed is False
        assert decision.reason.value == "not_active"

        # Reactivate
        reactivated = activation_repo.set_state(
            tenant_id=inqilab_tenant.tenant_id,
            module_code="MOD-21",
            activation_state=ActivationState.ACTIVE,
        )
        assert reactivated.activation_state == ActivationState.ACTIVE

        # Should be allowed again
        decision = entitlements.evaluate(inqilab_tenant.tenant_id, "MOD-21")
        assert decision.allowed is True

    def test_mod21_only_tenant_denied_inventory(self, bff_client, repositories, control_conn):
        """Tenant with only MOD-21 (no MOD-04) can access assets but is denied inventory endpoints."""
        customers = repositories["customers"]
        tenants = repositories["tenants"]
        entitlements = repositories["entitlements"]
        connections = repositories["connections"]

        customer = customers.create(
            legal_name="MOD-21 Only Co",
            primary_contact_email="mod21only@test.example",
        )
        tenant_code = f"mod21only-{uuid4().hex[:8]}"
        tenant = tenants.create(
            customer_id=customer.customer_id,
            tenant_code=tenant_code,
            display_name="MOD-21 Only Tenant",
            industry_id="MN-01",
        )
        connections.register(
            tenant_id=tenant.tenant_id,
            host="tenant-db.internal",
            database_name=f"tenant_{tenant_code.replace('-', '_')}",
            db_user="erp_app",
            encrypted_password_ref=f"vault://erasyntech/tenants/{tenant_code}/db",
            verified_at=datetime.now(timezone.utc),
        )
        tenant = tenants.activate(tenant.tenant_id)
        entitlements.grant(
            tenant_id=tenant.tenant_id,
            module_code="MOD-21",
            source="trial",
            granted_by="test-operator",
            grant_reason="Test: MOD-21 only access",
        )
        module_registry = ModuleRegistryRepository(control_conn)
        ModuleActivationRepository(control_conn, module_registry).upsert(
            tenant_id=tenant.tenant_id,
            module_code="MOD-21",
            activation_state=ActivationState.ACTIVE,
        )

        client, set_session = bff_client
        set_session(
            AuthenticatedPrincipal(
                subject="mod21only@test.example",
                tenant_ids=frozenset({tenant.tenant_id}),
            )
        )
        assert client.get("/api/v1/assets").status_code == 200
        inv = client.get("/api/v1/inventory/locations")
        assert inv.status_code == 403
        assert "MOD-04" in inv.json()["detail"]


class _EntitlementStubTryton:
    """Minimal Tryton stub for BFF entitlement integration tests (no live Tryton needed)."""

    def list_records(self, *args, **kwargs):
        return {"items": [], "total": 0, "offset": 0, "limit": 25}

    def list_physical_assets(self, *args, **kwargs):
        return {"items": [], "total": 0, "offset": 0, "limit": 50}


class _PgEntitlementControlPlane:
    """Control-plane adapter backed directly by the disposable PostgreSQL connection."""

    def __init__(self, conn) -> None:
        self._conn = conn

    def resolve_tenant_db(self, principal: AuthenticatedPrincipal, tenant_id):
        from erasyntech_control import ConnectionRegistryRepository, TenantResolver

        connections = ConnectionRegistryRepository(self._conn)
        resolver = TenantResolver(
            TenantRepository(self._conn, connections),
            CustomerRepository(self._conn),
            connections,
        )
        return resolver.resolve(principal, tenant_id).connection.database_name

    def check_entitlement(self, tenant_id, module_code: str) -> bool:
        return bool(EntitlementService(self._conn).evaluate(tenant_id, module_code).allowed)

    def is_healthy(self) -> bool:
        return True


def _create_active_test_tenant(repositories, control_conn, *, label: str):
    customers = repositories["customers"]
    tenants = repositories["tenants"]
    connections = repositories["connections"]
    customer = customers.create(
        legal_name=f"{label} Co",
        primary_contact_email=f"{label.lower()}@test.example",
    )
    code = f"{label.lower()}-{uuid4().hex[:8]}"
    tenant = tenants.create(
        customer_id=customer.customer_id,
        tenant_code=code,
        display_name=label,
        industry_id="MN-01",
    )
    connections.register(
        tenant_id=tenant.tenant_id,
        host="tenant-db.internal",
        database_name=f"tenant_{code.replace('-', '_')}",
        db_user="erp_app",
        encrypted_password_ref=f"vault://erasyntech/tenants/{code}/db",
        verified_at=datetime.now(timezone.utc),
    )
    return tenants.activate(tenant.tenant_id)


@pytest.fixture
def bff_client(control_conn):
    """Real FastAPI BFF TestClient wired to the disposable PostgreSQL control DB."""
    from fastapi.testclient import TestClient
    from erasyntech_bff.app import SESSION_COOKIE_NAME, create_bff_app
    from erasyntech_bff.security import ROLE_PERMISSIONS, ServerSessionStore

    sessions = ServerSessionStore()
    app = create_bff_app(
        control_plane=_PgEntitlementControlPlane(control_conn),
        tryton=_EntitlementStubTryton(),
        session_store=sessions,
        environment="development",
    )
    client = TestClient(app)

    def _set_session(principal: AuthenticatedPrincipal) -> None:
        tid = next(iter(principal.tenant_ids))
        rec = sessions.create(
            subject=principal.subject,
            display_name=principal.subject,
            role_name="inqilab_manager",
            permissions=ROLE_PERMISSIONS["inqilab_manager"],
            tenant_id=tid,
            tenant_ids=principal.tenant_ids,
            company_id=1,
            allowed_company_ids=frozenset({1}),
            tryton_user_id=1,
            mfa_required=True,
            mfa_verified=True,
        )
        client.cookies.set(SESSION_COOKIE_NAME, rec.session_id)

    return client, _set_session


@pytest.fixture
def inqilab_principal(inqilab_tenant):
    """Authenticated principal for Inqilab tenant with MOD-04 + MOD-21."""
    return AuthenticatedPrincipal(
        subject="inqilab@test.example",
        tenant_ids=frozenset({inqilab_tenant.tenant_id}),
    )


@pytest.fixture
def inqilab_principal_no_mod21(repositories, control_conn):
    """Authenticated principal for Inqilab tenant with only MOD-04."""
    tenant = _create_active_test_tenant(repositories, control_conn, label="inqilab-nomod21")
    entitlements = repositories["entitlements"]
    entitlements.grant(
        tenant_id=tenant.tenant_id,
        module_code="MOD-04",
        source="trial",
        granted_by="test-operator",
        grant_reason="Test: MOD-04 only",
    )
    reg = ModuleRegistryRepository(control_conn)
    ModuleActivationRepository(control_conn, reg).upsert(
        tenant_id=tenant.tenant_id,
        module_code="MOD-04",
        activation_state=ActivationState.ACTIVE,
    )
    return AuthenticatedPrincipal(
        subject="nomod21@test.example",
        tenant_ids=frozenset({tenant.tenant_id}),
    )


@pytest.fixture
def other_principal(other_tenant):
    """Authenticated principal for other tenant with only MOD-04."""
    return AuthenticatedPrincipal(
        subject="other@test.example",
        tenant_ids=frozenset({other_tenant.tenant_id}),
    )


@pytest.fixture
def inqilab_principal_expired_mod21(repositories, control_conn):
    """Authenticated principal for Inqilab tenant with expired MOD-21."""
    from datetime import timedelta

    tenant = _create_active_test_tenant(repositories, control_conn, label="inqilab-exp")
    entitlements = repositories["entitlements"]
    entitlements.grant(
        tenant_id=tenant.tenant_id,
        module_code="MOD-21",
        source="trial",
        granted_by="test-operator",
        grant_reason="Test: expired MOD-21",
        valid_from=datetime.now(timezone.utc) - timedelta(days=2),
        valid_until=datetime.now(timezone.utc) - timedelta(days=1),
    )
    reg = ModuleRegistryRepository(control_conn)
    ModuleActivationRepository(control_conn, reg).upsert(
        tenant_id=tenant.tenant_id,
        module_code="MOD-21",
        activation_state=ActivationState.ACTIVE,
    )
    return AuthenticatedPrincipal(
        subject="expired@test.example",
        tenant_ids=frozenset({tenant.tenant_id}),
    )


@pytest.fixture
def inqilab_principal_inactive_mod21(repositories, control_conn):
    """Authenticated principal for Inqilab tenant with inactive MOD-21 activation."""
    tenant = _create_active_test_tenant(repositories, control_conn, label="inqilab-inact")
    entitlements = repositories["entitlements"]
    entitlements.grant(
        tenant_id=tenant.tenant_id,
        module_code="MOD-21",
        source="trial",
        granted_by="test-operator",
        grant_reason="Test: inactive MOD-21",
    )
    reg = ModuleRegistryRepository(control_conn)
    ModuleActivationRepository(control_conn, reg).upsert(
        tenant_id=tenant.tenant_id,
        module_code="MOD-21",
        activation_state=ActivationState.FAILED,
    )
    return AuthenticatedPrincipal(
        subject="inactive@test.example",
        tenant_ids=frozenset({tenant.tenant_id}),
    )