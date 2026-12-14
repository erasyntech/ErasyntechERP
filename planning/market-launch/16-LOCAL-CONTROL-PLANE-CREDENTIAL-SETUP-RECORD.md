# Local WSL Control Plane Credential Setup Record

**Date:** 2026-12-14  
**Task:** TASK 34 — Local WSL Read-only Control Plane Credential Setup  
**Target Environment:** WSL distribution `Ubuntu-ERP`, Linux user `mypc`

---

## Setup Result: **BLOCKED** — Awaiting Project Owner secure credential input

---

## Directory & File Status

| Item | Status | Details |
|------|--------|---------|
| `~/.config/erasyntech/` | **CREATED** | Permissions `700`, owner `mypc:mypc` |
| `~/.config/erasyntech/control-ro.env` | **NOT CREATED** | Does not exist (not overwritten) |

**Directory verification:**
```
drwx------ 2 mypc mypc 4096 Dec 14 03:05 ~/.config/erasyntech/
```

---

## Credential Source Confirmation

| Requirement | Status |
|-------------|--------|
| Authorized Control Plane read-only DSN supplied by Project Owner | **NOT PROVIDED** |
| DSN extracted from `.env.m2-0` | **NOT ATTEMPTED** (explicitly prohibited) |
| DSN guessed or inferred | **NOT ATTEMPTED** (explicitly prohibited) |
| BFF service credential used | **NOT ATTEMPTED** (explicitly prohibited unless confirmed) |

**Blocker:** Project Owner has not yet provided the authorized read-only DSN through a secure local terminal input method.

---

## Security Verification (Current State)

| Check | Result |
|-------|--------|
| Directory exists | PASS (`700`) |
| Directory owner is `mypc` | PASS |
| File exists | N/A (not created) |
| File permissions `600` | N/A (not created) |
| File owner is `mypc` | N/A (not created) |
| File outside Git repository | PASS (in `~/.config/`) |
| Variable `ERASYNTECH_CONTROL_DSN` present | N/A (file not created) |

---

## Actions Taken

1. Created protected directory `~/.config/erasyntech/` with `700` permissions ✓
2. **Stopped** before creating credential file — awaiting Project Owner secure DSN input
3. No file created, no credentials stored, no shell history contamination
4. No database connection tested, no SQL executed
5. No modifications to `.bashrc`, `.profile`, systemd, `/etc/erasyntech/bff-wsl.env`, `.env.m2-0`, or any Git-tracked files
6. All 267 existing workspace changes and CMS M1 / Inqilab M2 frozen baselines preserved

---

## Future Secure Load Method (Documentation Only)

When the authorized DSN is available and written to `~/.config/erasyntech/control-ro.env` with `600` permissions, an authorized verification shell may load it safely via:

```bash
# In an interactive shell (not in scripts, not in history):
set -a
source ~/.config/erasyntech/control-ro.env
set +a
# Use $ERASYNTECH_CONTROL_DSN immediately; do not export globally
```

**Do not** add to `.bashrc`, `.profile`, systemd, or any persistent configuration.

---

## Next Steps

**Await separate authorization** from Project Owner to:
1. Provide the Control Plane read-only DSN via secure local terminal input
2. Write the DSN to `~/.config/erasyntech/control-ro.env` with `600` permissions
3. Verify file security (permissions, ownership, variable presence)
4. Update this record with PASS/FAIL results

No database verification will be performed until explicitly authorized.