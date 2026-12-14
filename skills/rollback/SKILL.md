---
name: rollback
description: Restore the previous rstack installation after a bad update.
disable-model-invocation: true
---
Run `python3 rstack.py version` first and show the installed and previous versions. If there is no previous release, say so and stop. Ask the user to confirm, then run `python3 rstack.py rollback` followed by `python3 rstack.py doctor`. Rollback swaps installations only; it does not undo edits to `profiles.json`, account preferences or repository configuration, and it leaves the source checkout untouched. Report the restored version and any doctor problems.
