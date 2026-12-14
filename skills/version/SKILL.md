---
name: version
description: Show the installed rstack version and commit, the source checkout state, and whether GitHub has a newer release, without changing anything.
disable-model-invocation: true
---
Run `python3 rstack.py version --remote` in the rstack source checkout (the directory holding `rstack.py`; ask the user if unknown). Report source version, commit and dirty state; installed version and commit per host; previous release; and origin `main` and latest `v*` tag. State plainly whether installed matches source and whether origin is ahead. `--remote` only reads refs and never fetches. Never update, fetch, build or change settings.
