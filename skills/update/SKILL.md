---
name: update
description: Safely update the installed rstack to an approved GitHub commit, validating before install and verifying afterwards.
disable-model-invocation: true
---
1. In the rstack source checkout run `python3 rstack.py version --remote` and `git fetch origin`. Show what changed with `git log --oneline HEAD..origin/main` and `git diff --stat HEAD origin/main`. If nothing is new, say so and stop.
2. Summarise the incoming changes and flag edits to `profiles.json`, `adapter.md`, `route.py`, `accounts.py`, `lifecycle.py` or `pstack.lock`. Ask the user to approve the exact full commit SHA. Never update unattended.
3. Only after approval: `git merge --ff-only <sha>` (never merge, reset or discard local changes; stop if the checkout is dirty), then `python3 rstack.py update --revision <full-sha>`. This validates (build, tests, `claude plugin validate`) before touching the installation and rolls back automatically on failure.
4. Verify with `python3 rstack.py doctor` and `python3 rstack.py version`. Report installed version and commit. If doctor fails, tell the user and suggest `rollback`; do not roll back without asking.
5. Remind the user to start a fresh conversation to load updated skills. Do not change project assignments, account preferences or repository `.rstack.yaml` files.
