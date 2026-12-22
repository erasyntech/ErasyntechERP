# Secure Control Plane Environment Setup & Preparation

**Date:** 2026-12-14  
**Branch:** `chore/phase7-ci-baseline` | **HEAD:** `3eaa05b`  
**Mode:** Read-Only Investigation & Setup Preparation (no DB connections, no credential changes, no service restarts).

---

## 1. Environment Investigation Findings
- **WSL Distribution & User:** `Ubuntu-ERP`, user `mypc`.
- **`ERASYNTECH_CONTROL_DSN` in Shell:** **NOT SET** in non-interactive `bash -lc` (confirmed in Task 32).
- **Existing Env File Presence (Values Not Inspected):**
  - `/etc/erasyntech/bff-wsl.env`: **MISSING**
  - `/mnt/d/Erasyntech-ERP/.env.m2-0`: **EXISTS** (not assumed to contain the authoritative Control Plane DSN).
- **Root Cause:** No automatic environment-loading hook exports `ERASYNTECH_CONTROL_DSN` into non-interactive WSL `bash -lc` sessions.

## 2. Credential Source & Configuration References
- `bff/.env.example` documents `ERASYNTECH_CONTROL_DSN`, `ERASYNTECH_TENANT_ADMIN_DSN`, `ERASYNTECH_SECRET_BACKEND`, and `ERASYNTECH_SECRET_FILE_DIR`.
- `platform/erasyntech_control/secrets.py` supports `FileSecretStore` (`D-04`, dev/bootstrap) and `AwsSecretsManagerStore` (`secretsmanager://`, `OQ-014`).

## 3. Secure Configuration Options Comparison

| Option | Access Control & Permissions | Service Compatibility | Exposure Risk | Rotation & Limitations |
|---|---|---|---|---|
| **A. Approved Secret Manager (`secretsmanager://` / `OQ-014`)** | IAM role + KMS key | Production/Staging BFF | Lowest | Automated rotation; requires AWS account & live staging (`OQ-014` open) |
| **B. Root-Owned Env File (`/etc/erasyntech/*.env`, `0640 root:erasyntech`)** | Root-owned, group-readable | Systemd / WSL services | Low | Manual rotation; requires `sudo` setup |
| **C. User-Level Protected Env File (`~/.config/erasyntech/control-ro.env`, `0600`)** | Owner-only (`0600 mypc:mypc`) | Interactive & `bash -lc` verification | Low (local WSL) | Manual rotation; suitable for local/WSL read-only verification |

- **Recommended Approach:** Use **Option C** (`0600` user-level protected env file, sourced explicitly only during authorized verification) for local WSL read-only verification, and **Option A** (`secretsmanager://`) for staging/production once `OQ-014` is closed.

## 4. Required Read-Only Database Permissions
- **Control Plane DB:** `SELECT` on `tenants`, `tenant_connections`, `tenant_entitlements` (or equivalent).
- **Target Operational DB:** `SELECT` on `company_company`.

## 5. Future Setup Instructions (Placeholders Only — Requires Separate Authorization)
1. Create `~/.config/erasyntech/` with `chmod 700 ~/.config/erasyntech`.
2. Create `~/.config/erasyntech/control-ro.env` with `chmod 600` containing:
   ```bash
   export ERASYNTECH_CONTROL_DSN="postgresql://<ro_user>:<password>@<host>:<port>/<control_db>?sslmode=require"
   ```
3. Source it only in the authorized verification shell (`set -a; source ~/.config/erasyntech/control-ro.env; set +a`).

## 6. Credential Security Checklist & Remaining Blockers
- [ ] File permissions verified `0600` (never inside `/mnt/d/Erasyntech-ERP` Git working tree).
- [ ] No passwords/DSNs printed in logs or reports.
- **Remaining Blockers:** Separate PO authorization required to populate `~/.config/erasyntech/control-ro.env` and execute Task 32 live read-only verification.
