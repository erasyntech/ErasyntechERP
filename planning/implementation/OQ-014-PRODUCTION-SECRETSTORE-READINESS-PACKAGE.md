# OQ-014 — Production SecretStore Readiness Package

**Date:** 2026-12-05  
**Status:**
- **Implementation:** `EnvironmentSecretStore` (read-only `env://` backend) + `AwsSecretsManagerStore` + `build_secret_store` implemented in `platform/erasyntech_control/secrets.py`
- **Locally tested (stubbed):** YES (`platform/tests/test_aws_secrets_manager.py` + `test_secrets.py`)
- **Project Owner decision (`OQ-014`):** **APPROVED (2026-12-26)** for Render Environment-only read-only backend (`ERASYNTECH_SECRET_BACKEND=environment`)
- **AWS Staging IAM/KMS validation:** **OPEN** (separate optional backend; no AWS CLI, no AWS account/resources created)

---

## 0. Approved Render Environment-Only Backend (2026-12-26)

- Activated explicitly via `ERASYNTECH_SECRET_BACKEND=environment` in `production`/`prod`/`staging`.
- Returns `EnvironmentSecretStore` directly (no `FileSecretStore` fallback, no AWS region or credentials required).
- Resolves **only** `env://VARIABLE_NAME` references; rejects `file://` and `secretsmanager://`.
- **Operator-managed & immutable from application:** `create()` and `rotate()` raise `SecretStoreError`.
- **Rotation:** Requires updating the Render Environment Variable in the Render Dashboard and restarting/redeploying the service. Does **not** provide automatic secret rotation.
- **AWS Secrets Manager (`ERASYNTECH_SECRET_BACKEND=secretsmanager`)** remains a separate optional backend; live AWS validation remains **OPEN**.

---

## 1. Verified Security Controls (`platform/erasyntech_control/secrets.py`)

1. **No Silent Fallback to `FileSecretStore`:** `build_secret_store("production")` and `build_secret_store("staging")` raise `SecretStoreError` if `ERASYNTECH_SECRET_BACKEND=file` or if `ERASYNTECH_SECRET_BACKEND != "secretsmanager"`.
2. **Fail-Closed Missing Config/Secrets:** `AwsSecretsManagerStore.from_env()` requires explicit `ERASYNTECH_AWS_REGION` (no default region); `retrieve()` fails closed on `AccessDeniedException`, `ResourceNotFoundException`, `EndpointConnectionError`, or empty `SecretString`.
3. **Cross-Region ARN Restriction:** `parse_secretsmanager_reference(..., expected_region=...)` rejects `file://`, `vault://`, path traversal (`..`), query/fragment/embedded credentials, and ARNs whose region does not match the configured region (`ap-southeast-1` vs `ap-south-1`).
4. **Log & Error Redaction:** `_sanitise_aws_error` replaces any secret value with `<redacted>` and truncates error text; `AwsSecretsManagerStore.__repr__` masks KMS key details (`<configured>` / `<default>`).
5. **Least-Privilege IAM Policy (`deploy/aws/iam-secretsmanager-policy-template.json`):** Scoped to `secretsmanager:CreateSecret`, `GetSecretValue`, `PutSecretValue`, `DescribeSecret` on `arn:aws:secretsmanager:<AWS_REGION>:<AWS_ACCOUNT_ID>:secret:<SECRET_PREFIX>*`, and `kms:Decrypt`, `Encrypt`, `GenerateDataKey` conditioned on `kms:ViaService = secretsmanager.<AWS_REGION>.amazonaws.com`.

---

## 2. Production Deployment, Rotation & Recovery Runbook

1. **PO Decision:** Project Owner approves `OQ-014` (`AwsSecretsManagerStore` in `ap-southeast-1` primary and `ap-south-1` DR).
2. **AWS Provisioning (Authorized Cloud Admin Only):** Create KMS CMK and attach IAM role policy from `deploy/aws/iam-secretsmanager-policy-template.json`. Set `ERASYNTECH_ENV=production`, `ERASYNTECH_SECRET_BACKEND=secretsmanager`, `ERASYNTECH_AWS_REGION=ap-southeast-1`, `ERASYNTECH_AWS_SECRET_PREFIX=erasyntech/prod/`, and `ERASYNTECH_AWS_KMS_KEY_ID=<key-arn>`.
3. **Rotation:** Call `store.rotate(secret_ref, new_secret_value)` (updates `PutSecretValue` in-place preserving `secretsmanager://` ref), verify DB/app connectivity, and audit log the rotation event (never log secret values).
4. **Recovery:** If a secret is accidentally scheduled for deletion, restore within the AWS Secrets Manager recovery window (`7`–`30` days) via authorized AWS IAM admin.

---

## 3. Operational Evidence Checklist (OPEN)

- [ ] Project Owner formal approval of `OQ-014`
- [ ] Staging IAM workload identity + KMS CMK `CreateSecret` / `GetSecretValue` / `PutSecretValue` test in `ap-southeast-1`
- [ ] Cross-region ARN rejection verified in staging
- [ ] Secret rotation drill without downtime verified in staging
