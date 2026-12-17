# OQ-014 — AWS Secrets Manager (`secretsmanager://`) Architecture & Configuration

**Date:** 2026-12-04  
**Decision:** `OQ-014` Option A (Approved by Project Owner)  
**Status:** **`IMPLEMENTED & VERIFIED (LOCAL / BOTOCORE STUB)`** *(No live AWS resources created)*

---

## 1. Implementation Summary

- **Adapter:** [`AwsSecretsManagerStore`](file:///d:/Erasyntech-ERP/platform/erasyntech_control/secrets.py) implementing the `SecretStore` protocol (`create`, `retrieve`, `rotate`).
- **Reference Scheme:** Strict `secretsmanager://<secret_id>` parsing (`parse_secretsmanager_reference`), rejecting non-`secretsmanager` schemes, `..` path traversal, query/fragment components, embedded credentials, and cross-region ARN mismatches.
- **No Silent Defaults:** `region_name` (`ERASYNTECH_AWS_REGION`) is mandatory and validated; no default AWS region is assumed. Uses `boto3.session.Session(region_name=...).client("secretsmanager")` credential provider chain (IAM role / workload identity), never hardcoded AWS keys.
- **Fail-Closed & Redaction:** All AWS/network/credential errors raise `SecretStoreError` with `_sanitise_aws_error()` redacting secret values; `__repr__` never exposes credentials or secret strings.
- **Backward Compatibility:** `FileSecretStore` (`file://`) remains intact for local development/bootstrap (`D-04`, `CFG-03`).
- **Dependencies:** Added `boto3>=1.34` to [`platform/pyproject.toml`](file:///d:/Erasyntech-ERP/platform/pyproject.toml), generated [`platform/requirements-lock.txt`](file:///d:/Erasyntech-ERP/platform/requirements-lock.txt), and updated [`.github/workflows/ci.yml`](file:///d:/Erasyntech-ERP/.github/workflows/ci.yml).
- **IAM Policy Template:** [`deploy/aws/iam-secretsmanager-policy-template.json`](file:///d:/Erasyntech-ERP/deploy/aws/iam-secretsmanager-policy-template.json) (placeholders only; no `DeleteSecret` or wildcard `*` permissions).

## 2. Local Development vs Production Configuration

| Setting | Local / Bootstrap (`D-04`) | Production (`OQ-014` Option A) |
|---|---|---|
| Backend | `FileSecretStore` (`file://`) | `AwsSecretsManagerStore` (`secretsmanager://`) |
| Required Env Vars | `ERASYNTECH_SECRET_FILE_DIR` | `ERASYNTECH_AWS_REGION` (mandatory), `ERASYNTECH_AWS_SECRET_PREFIX`, optional `ERASYNTECH_AWS_KMS_KEY_ID` |
| Auth | OS NTFS / POSIX `0700`/`0600` ACLs | AWS IAM Role / Workload Identity credential chain |

## 3. Unresolved Production Configuration Decisions (Pending Phase 8 / Infrastructure Governance)

The following values are intentionally **not** invented or defaulted:
- Target AWS Account ID and AWS Region (`OQ-020`).
- Exact IAM Role ARN and SCP/permission boundary.
- Customer-managed KMS Key strategy & key rotation policy.
- Production secret naming convention (`<env>/tenants/<tenant_id>/...`).
- Automated rotation interval (e.g. 90-day Lambda rotation) and emergency rotation runbook.
- VPC Endpoint (`com.amazonaws.<region>.secretsmanager`) vs private NAT network policy.
- CloudTrail / CloudWatch audit alerts and AWS Secrets Manager billing alerts.
