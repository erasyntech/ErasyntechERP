"""OQ-020 AWS Singapore (ap-southeast-1) Primary + Mumbai (ap-south-1) DR Validation."""

from __future__ import annotations

from pathlib import Path
import pytest

from erasyntech_control import (
    AwsSecretsManagerStore,
    SecretStoreError,
    parse_secretsmanager_reference,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
IAM_TEMPLATE = REPO_ROOT / "deploy" / "aws" / "iam-secretsmanager-policy-template.json"


def test_primary_and_dr_regions_supported_and_cross_region_arn_blocked() -> None:
    class _DummyClient:
        pass

    primary = AwsSecretsManagerStore(
        region_name="ap-southeast-1", client=_DummyClient()
    )
    dr = AwsSecretsManagerStore(region_name="ap-south-1", client=_DummyClient())
    assert primary.region_name == "ap-southeast-1"
    assert dr.region_name == "ap-south-1"

    # Cross-region ARN mismatch must fail closed
    sg_arn = "secretsmanager://arn:aws:secretsmanager:ap-southeast-1:123456789012:secret:db-sg"
    with pytest.raises(SecretStoreError, match="region"):
        parse_secretsmanager_reference(sg_arn, expected_region=dr.region_name)


def test_iam_policy_template_has_no_hardcoded_account_or_keys() -> None:
    text = IAM_TEMPLATE.read_text(encoding="utf-8")
    assert "<AWS_REGION>" in text
    assert "<AWS_ACCOUNT_ID>" in text
    assert "<KMS_KEY_ID>" in text
    assert "AKIA" not in text
