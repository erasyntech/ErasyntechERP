"""Safe, non-destructive by default AWS Secrets Manager validation script (OQ-014).

Requires pre-configured non-production AWS credentials (IAM role / env) and
boto3. Never prints secret values. Fails closed on missing/unreadable secrets.
"""
from __future__ import annotations

import argparse
import os
import sys

from erasyntech_control.errors import SecretStoreError
from erasyntech_control.secrets import AwsSecretsManagerStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate OQ-014 AwsSecretsManagerStore (non-prod only).")
    parser.add_argument("--secret-ref", required=True, help="secretsmanager://region/secret-id (non-prod only)")
    parser.add_argument("--region", default=os.environ.get("ERASYNTECH_AWS_REGION", "ap-southeast-1"))
    args = parser.parse_args()

    if not args.secret_ref.startswith("secretsmanager://"):
        print("ERROR: --secret-ref must use secretsmanager:// scheme", file=sys.stderr)
        return 2

    store = AwsSecretsManagerStore(region_name=args.region)
    try:
        secret = store.retrieve(args.secret_ref)
    except SecretStoreError as exc:
        print(f"FAIL-CLOSED OK (SecretStoreError): {type(exc).__name__}", file=sys.stderr)
        return 1

    # Never print secret value — only length and redaction check
    print(f"RETRIEVED OK: region={args.region} length={len(secret)} value=<REDACTED>")

    # Verify fail-closed on non-existent secret
    missing_ref = f"secretsmanager://{args.region}/erasyntech/nonprod-validation/does-not-exist-oq014"
    try:
        store.retrieve(missing_ref)
        print("ERROR: missing secret did not fail closed!", file=sys.stderr)
        return 1
    except SecretStoreError as exc:
        print(f"MISSING-SECRET FAIL-CLOSED OK: {type(exc).__name__}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
