# KAN-637 — Linux-controlled Aside bridge test for the BRR submission

**Date:** 4 November 2026

**Target package commit:** `ca186b94f25bc697d0bf146bd6dca2cff4f90996`

**Package:** `manuscript/submission/biological-rhythm-research/`

**Disposition:** `BLOCKED` at the Windows-local Aside REPL preflight. The Linux-to-Windows SSH route works, but Aside was not running in the interactive Windows session, so no browser navigation, portal render, metadata entry, or upload test could be performed.

## Bridge discovery

| Item | Value |
|---|---|
| Bridge command | `/home/physics-lab/.local/bin/aside-delegate` |
| Symlink target | `/home/physics-lab/.local/share/aside-delegate/bin/aside-delegate` |
| Backend | `windows-local-ssh` |
| Windows host alias | `win-dev` |
| Windows endpoint | `desktop-mpc64k9.tail6534d8.ts.net`, user `j` |
| SSH check | `ssh -o BatchMode=yes -o ConnectTimeout=10 win-dev 'echo BRIDGE_SSH_OK'` returned `BRIDGE_SSH_OK` |
| Windows interactive session | Console session 1 active, user `J` |
| Windows Aside CLI | `C:\Users\J\AppData\Local\Aside\CLI\versions\win-x64\1.26.1028.2335\aside.exe` |

The installed bridge is explicitly one-shot and read-only: it permits one public HTTPS URL plus title/URL/accessibility/screenshot observation, and rejects click, fill, upload, submit, and similar page-action requests. It does not use Aside Remote Control, the cloud host, `aside host`, a Pro-only API, `aside exec`, or a new model/agent session.

## Phase 1 — read-only canary

Command:

```sh
aside-delegate \
  --backend windows-local-ssh \
  --host win-dev \
  --timeout 90 \
  --artifacts-dir /var/tmp/physics-lab/opencode/kan637-artifacts \
  -- 'Open https://example.com and report the actual final URL, page title, and visible heading and page text. Capture the required screenshot.'
```

Result:

- Process exit code: **1**
- Run ID: `19f7a54e5a864dd6a3148f456e62e770`
- Task status: `TASK_NOT_STARTED`
- Failure phase: `PREFLIGHT`
- Exact error: `Aside is not running in the verified interactive session.`
- SSH client exit code: `1`
- PowerShell exit code: `1`
- Aside CLI exit code: `null` (not started)
- Screenshot: none
- Browser navigation: none

Windows diagnostics confirmed session 1 is active for user `J`, the signed CLI is present, and no Aside process was running. No Windows configuration was changed. No retry was made.

**Layer:** `ASIDE_REPL` (Windows-local Aside GUI/daemon unavailable). SSH and the Windows PowerShell bridge were reached successfully.

## Phases 2 and 3 — not run

Because the Phase 1 canary failed before task start, the target portal read-only canary and controlled submission dry run were **not attempted**. Specifically:

- Taylor & Francis NBRR portal: not opened.
- Authentication state: unknown.
- Portal upload UI: unknown.
- CAPTCHA/challenge: unknown.
- Metadata entry: not tested.
- File upload: not tested.
- Subscription/non-open-access route: not inspected in the portal.
- Paid Open Access: not selected.
- APC/payment: not authorized.
- Final submission: not clicked.

## Safety and evidence

- No portal submission or account action was performed.
- No manuscript or submission-package file was modified.
- No credentials, tokens, cookies, or private browser storage were recorded.
- The wrapper did not persist a screenshot or result artifact because the task did not start. The invocation metadata is recorded in this document; the run ID and exact error are the available evidence.
- The local repository remained at the target package commit until this documentation-only record was added.

## Next step

From the Windows console session, start Aside and confirm it is running in session 1 for user `J` (for example, `Get-Process Aside | Select-Object Id,SessionId,Path`). Then rerun the Phase 1 read-only canary. Only after that passes should the NBRR portal read-only canary and controlled dry run proceed.

**No portal submission has been performed.**
