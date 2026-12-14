---
name: status
description: Show effective rstack repository profile, effort overrides, concurrency and verification requirements without making changes.
disable-model-invocation: true
---
Run `python3 route.py --repo ROOT --status` against the active checkout. Report whether the repository opts in, effective profile, role effort, concurrency and verification. Distinguish a policy from actual execution. Never launch tasks or change settings.
