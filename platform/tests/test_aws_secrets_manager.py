"""OQ-014 Option A — AwsSecretsManagerStore Unit, Stub, Security & Redaction Tests."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError, EndpointConnectionError
from botocore.stub import ANY, Stubber
import pytest

from erasyntech_control import (
    AwsSecretsManagerStore,
    SchemeRoutingSecretStore,
    SecretStore,
    SecretStoreError,
    ValidationError,
    parse_secretsmanager_reference,
)
from erasyntech_control.secrets import build_secret_store


def test_aws_store_requires_explicit_valid_region(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ERASYNTECH_AWS_REGION", raising=False)
    with pytest.raises(SecretStoreError, match="ERASYNTECH_AWS_REGION"):
        AwsSecretsManagerStore.from_env()

    with pytest.raises(SecretStoreError, match="region_name"):
        AwsSecretsManagerStore(region_name="")

    with pytest.raises(SecretStoreError, match="region_name"):
        AwsSecretsManagerStore(region_name="invalid-region")


def test_aws_store_create_retrieve_rotate_with_botocore_stub() -> None:
    client = boto3.client(
        "secretsmanager",
        region_name="ap-southeast-1",
        aws_access_key_id="stub-key",
        aws_secret_access_key="stub-secret",
    )
    stubber = Stubber(client)
    store = AwsSecretsManagerStore(
        region_name="ap-southeast-1",
        secret_prefix="erasyntech/test/",
        kms_key_id="alias/erasyntech-test-key",
        client=client,
    )
    assert isinstance(store, SecretStore)

    stubber.add_response(
        "create_secret",
        {"ARN": "arn:aws:secretsmanager:ap-southeast-1:123456789012:secret:erasyntech/test/x", "Name": "erasyntech/test/x"},
        {"Name": ANY, "SecretString": "s3cr3t-v1", "KmsKeyId": "alias/erasyntech-test-key"},
    )
    stubber.add_response(
        "get_secret_value",
        {"Name": "erasyntech/test/x", "SecretString": "s3cr3t-v1"},
        {"SecretId": ANY},
    )
    stubber.add_response(
        "put_secret_value",
        {"Name": "erasyntech/test/x", "VersionId": "00000000-0000-4000-8000-000000000002"},
        {"SecretId": ANY, "SecretString": "s3cr3t-v2"},
    )

    with stubber:
        ref = store.create("s3cr3t-v1")
        assert ref.startswith("secretsmanager://erasyntech/test/")
        assert store.retrieve(ref) == "s3cr3t-v1"
        rotated_ref = store.rotate(ref, "s3cr3t-v2")
        assert rotated_ref == ref
    stubber.assert_no_pending_responses()


def test_parse_secretsmanager_reference_rejects_invalid_and_traversal() -> None:
    assert (
        parse_secretsmanager_reference("secretsmanager://erasyntech/prod/tenant-a")
        == "erasyntech/prod/tenant-a"
    )
    for bad in (
        "file:///tmp/secret",
        "vault://kv/data/secret",
        "plaintext-secret",
        "secretsmanager://erasyntech/../other",
        "secretsmanager://erasyntech/secret?foo=bar",
        "secretsmanager://erasyntech/secret#frag",
        "secretsmanager://user:pass@erasyntech/secret",
        "secretsmanager://",
    ):
        with pytest.raises((SecretStoreError, ValidationError)):
            parse_secretsmanager_reference(bad, expected_region="ap-southeast-1")

    with pytest.raises(SecretStoreError, match="region"):
        parse_secretsmanager_reference(
            "secretsmanager://arn:aws:secretsmanager:us-east-1:123456789012:secret:db-abc",
            expected_region="ap-southeast-1",
        )


def test_aws_store_permission_denied_outage_and_redaction() -> None:
    class _FailingClient:
        def create_secret(self, **kwargs):
            raise RuntimeError(f"boom leaking {kwargs['SecretString']}")

        def get_secret_value(self, **kwargs):
            raise ClientError(
                {"Error": {"Code": "AccessDeniedException", "Message": "not authorized"}},
                "GetSecretValue",
            )

        def put_secret_value(self, **kwargs):
            raise EndpointConnectionError(endpoint_url="https://secretsmanager.ap-southeast-1.amazonaws.com")

    store = AwsSecretsManagerStore(region_name="ap-southeast-1", client=_FailingClient())
    assert "ap-southeast-1" in repr(store)

    with pytest.raises(SecretStoreError) as exc_create:
        store.create("MY_TOP_SECRET_VALUE")
    assert "MY_TOP_SECRET_VALUE" not in str(exc_create.value)
    assert "<redacted>" in str(exc_create.value)

    with pytest.raises(SecretStoreError, match="AccessDeniedException"):
        store.retrieve("secretsmanager://erasyntech/prod/tenant-a")


def test_build_secret_store_blocks_file_fallback_in_production_and_staging(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    monkeypatch.delenv("ERASYNTECH_SECRET_BACKEND", raising=False)
    monkeypatch.delenv("ERASYNTECH_AWS_REGION", raising=False)

    with pytest.raises(SecretStoreError, match="ERASYNTECH_SECRET_BACKEND=secretsmanager"):
        build_secret_store("production", file_dir=tmp_path)

    monkeypatch.setenv("ERASYNTECH_SECRET_BACKEND", "file")
    with pytest.raises(SecretStoreError, match="prohibited in production/staging"):
        build_secret_store("staging", file_dir=tmp_path)

    monkeypatch.setenv("ERASYNTECH_SECRET_BACKEND", "secretsmanager")
    with pytest.raises(SecretStoreError, match="ERASYNTECH_AWS_REGION"):
        build_secret_store("production")

    monkeypatch.setenv("ERASYNTECH_AWS_REGION", "ap-southeast-1")
    client = boto3.client(
        "secretsmanager",
        region_name="ap-southeast-1",
        aws_access_key_id="stub-key",
        aws_secret_access_key="stub-secret",
    )
    prod_store = build_secret_store("production", aws_client=client)
    assert isinstance(prod_store, SchemeRoutingSecretStore)
    # env:// references still resolve in production via the process env…
    monkeypatch.setenv("INQILAB_SUPABASE_DB_PASSWORD", "sentinel-env-secret")
    assert prod_store.retrieve("env://INQILAB_SUPABASE_DB_PASSWORD") == "sentinel-env-secret"
    # …but file:// references have no store in production (no file fallback).
    with pytest.raises(SecretStoreError, match="no file secret store"):
        prod_store.retrieve("file:///tmp/any.secret")
