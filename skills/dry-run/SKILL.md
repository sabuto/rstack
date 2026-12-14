---
name: dry-run
description: Preview the rstack delegation plan for a task without starting agents, changing settings or executing the task.
disable-model-invocation: true
---
Read `python3 route.py --repo ROOT --status`. Map the task to an available role; identify simple work that would stay local. Follow the project context procedure and run `python3 route.py ROLE --repo ROOT --project ID --dry-run --check` with the catalog and context flags. Include independent review and required verification in the preview, resolving their roles separately when applicable. Show effort, account, concurrent batches and missing capabilities. Outside T3 omit --check and mark the preview unverified. Never delegate or execute verification.
