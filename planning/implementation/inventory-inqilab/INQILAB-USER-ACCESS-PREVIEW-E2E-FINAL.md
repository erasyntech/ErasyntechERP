# Inqilab User & Access Management — Preview E2E Final Verification & Customer Handoff

**Date:** 2026-12-31  
**Branch / Merge Commit:** `main` @ `5b3b4eb4de5746853c6be94728cea1544df81661`  
**Related PRs:** PR #31 (`b64f3d4`), PR #32 (`64a5ca0`), PR #33 (`5b3b4eb` — Tryton Pool initialization fix)  
**Overall Preview Verdict:** **PASS** (Invitation, Provisioning, Authentication, and Read-Only Authorization)  
**Production Status:** **OPEN — Separate Approval Required** (No Production changes executed)

---

## 1. Preview Environment

| Component | Target |
|---|---|
| Cloudflare Pages | `erasyntech-public-preview` (`https://preview.erasyntech-public-preview.pages.dev`) |
| Render BFF | `erasyntech-bff-preview` (`https://erasyntech-bff-preview.onrender.com`) |
| Deployed Commit | `5b3b4eb4de5746853c6be94728cea1544df81661` (`main`) |
| Databases | Isolated Preview Control Plane & Preview Inqilab Neon DBs only |
| Storage | `erasyntech-inqilab-preview-attachments` |

Preview health verified:
- `GET https://erasyntech-bff-preview.onrender.com/api/v1/health` → **HTTP `200`** (`{"status":"ok","service":"erasyntech-bff"}`)
- `GET https://preview.erasyntech-public-preview.pages.dev/api/v1/health` → **HTTP `200`**
- `GET https://preview.erasyntech-public-preview.pages.dev/workspace/inqilab/access` → **HTTP `200`**
- `GET https://preview.erasyntech-public-preview.pages.dev/invite/accept` → **HTTP `200`**

---

## 2. Invitation, Provisioning & Audit Trail E2E — **PASS**

Synthetic Read-Only test account:
- Email: `preview-e2e-ro-02@erasyntech.invalid`
- Tryton login: `preview.e2e.ro02`
- Role template: `inqilab_read_only` (`Inqilab Read-Only`, group ID `12`)
- Note: Existing synthetic account `preview-e2e-ro-01@erasyntech.invalid` and all smoke-test data were preserved untouched.

| Step | Result | Evidence |
|---|---|---|
| Create invitation (`POST /api/v1/inqilab/access/users`) | **PASS** | HTTP **`201`**; Control Plane row created with `status='invited'` |
| One-time Preview link retrieval (`POST /api/v1/inqilab/access/invitations/{email}/preview-link`) | **PASS** | 1st call (MFA + CSRF): HTTP **`200`** (`Cache-Control: no-store`); 2nd call: HTTP **`404`** (one-time enforcement) |
| `/invite/accept#token=...` fragment stripping | **PASS** | Token stripped immediately via `window.history.replaceState` (`pathname: "/invite/accept"`, `hashLength: 0`) |
| Atomic rollback before PR #33 | **PASS** | Prior `502` left `status='invited'` with zero partial `res_user` rows |
| Account activation after PR #33 (`POST /api/v1/inqilab/access/invitations/accept`) | **PASS** | HTTP **`200`** (`Your account has been activated. You can now sign in with your credentials.`) |
| Control Plane final state | **PASS** | `status='active'`, `role_template='inqilab_read_only'`, invite token & expiry cleared |
| Tryton `res_user` provisioning | **PASS** | `(id=9, login='preview.e2e.ro02', active=True, company=1)` |
| Audit events (`inqilab_user_access_audit`) | **PASS** | `inqilab_user_created` (`11:01:10Z`), `inqilab_preview_invite_link_retrieved` (`11:01:31Z`), `inqilab_user_invite_accepted` (`11:19:51Z`) |

---

## 3. Read-Only Authentication & Authorization E2E — **PASS**

Authenticated as `preview-e2e-ro-02@erasyntech.invalid` (`inqilab_read_only`) in the Preview browser:

| Check | Expected | Actual | Status |
|---|---|---|---|
| `GET /api/v1/auth/me` | `200` | **`200`** (`role: inqilab_read_only`) | **PASS** |
| `GET /api/v1/assets` | `200` | **`200`** (`797` bytes) | **PASS** |
| Dashboard `/workspace/inqilab` | Accessible | Shows `PREVIEW-E2E ReadOnly 02`; no Access Management sidebar link | **PASS** |
| Assets `/workspace/inqilab/assets` | Read-only | Loaded `AST-000001`; no create/mutate controls | **PASS** |
| Assignments `/workspace/inqilab/assignments` | Read-only | Loaded Assignment History (3) & Transfer History (2); no action buttons | **PASS** |
| Reports `/workspace/inqilab/reports` | Read-only | Loaded Asset Register report (Total: 1) | **PASS** |
| `GET /api/v1/inqilab/access/users` | `403` | **`403`** (`Missing required permission: inqilab:access:manage`) | **PASS** |
| `GET /api/v1/inqilab/access/audit` | `403` | **`403`** (`Missing required permission: inqilab:access:manage`) | **PASS** |
| `POST /api/v1/inqilab/access/users` (+ CSRF) | `403` | **`403`** (`Missing required permission: inqilab:access:manage`) | **PASS** |
| `POST /api/v1/assets` (+ CSRF, `{}`) | `403` | **`403`** (`Insufficient permissions`) | **PASS** |
| UI `/workspace/inqilab/access` | Blocked | Displays `403 Forbidden: Inqilab Manager access (\`inqilab:access:manage\`) is required.` | **PASS** |

No data was modified during negative authorization tests.

---

## 4. Production Readiness Checklist

### Completed on Preview
- [x] Manager-controlled user onboarding Preview E2E
- [x] One-time invitation acceptance Preview E2E
- [x] Tryton account provisioning Preview E2E (PR #33 / `5b3b4eb`)
- [x] Read-Only role authentication and permitted read access
- [x] Server-side forbidden-operation authorization tests (`403`)
- [x] Manager-only UI/API access restrictions

### Still OPEN for Production (Separate Approval Required)
- [ ] Production migrations `009`/`010`/`011`
- [ ] Production deployment and configuration
- [ ] Production user provisioning and MFA validation
- [ ] Production smoke tests
- [ ] Backup redundancy / offline USB evidence and remaining DR gates

---

## 5. Customer Handoff Guidance — User & Access Management

> **Important:** Preview E2E verification is complete. Production rollout of User & Access Management requires separate owner approval.

### Manager Onboarding Workflow
1. Sign in as an authorized **Inqilab Manager** with MFA step-up verified.
2. Navigate to **Inqilab Workspace → Users & Access** (`/workspace/inqilab/access`).
3. Enter the user's **Work email**, **Display name**, and **Tryton login**.
4. Select the approved **Role template** (`Inqilab Staff Viewer (Read-Only)` or `Inqilab Manager (Operational + Access Admin)`).
5. Select module permissions within your authority ceiling and click **Create User Invitation**.
6. Creating or modifying a Manager account requires recent MFA step-up verification.

### Read-Only Role Capabilities & Restrictions
- **Allowed:** View dashboard, assets, assignments, transfers, and reports scoped to the assigned company.
- **Denied (enforced server-side with HTTP `403`):** Create/edit/delete assets, approve workflows, access Users & Access Management, or view Access Audit logs.

### One-Time Invitation Acceptance & Login
1. Open the invitation link (`/invite/accept#token=...`) in a browser.
2. The page reads the token client-side and immediately clears it from the address bar.
3. Set and confirm a strong password (minimum 12 characters) and click **Activate Account**.
4. The invitation link is single-use and expires automatically after 24 hours.
5. After activation, sign in via `/login` using the assigned account credentials.

### Security Boundaries & Escalation
- Managers cannot create platform Super Admins or assign permissions outside their own authority.
- Never share passwords, invitation links, MFA codes, or recovery codes in chat, email threads, or tickets.
- For role/access escalations or suspected unauthorized access, suspend the user immediately from **Users & Access** and contact the platform administrator.

---

## 6. Evidence References
- Conversation artifact recordings (local session):
  - `recording.mp4` — Preview Manager invitation creation, suspend/reactivate, and audit verification
  - `recording_2.mp4` — One-time Preview link retrieval (`200` / `404`) and `/invite/accept` fragment stripping
  - `recording_3.mp4` — Post-PR #33 activation (`200`)
  - `recording.mp4` (Read-Only session) — Read-Only UI & API `403` verification
- No passwords, invitation tokens, cookies, API keys, DSNs, MFA secrets, or private credentials are included in this document.
