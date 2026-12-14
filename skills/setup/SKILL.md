---
name: setup
description: Initialise repository workflow preferences and verification or configure T3 accounts and machine defaults.
disable-model-invocation: true
---
For repository setup, identify the target checkout, inspect AGENTS.md, CLAUDE.md and existing .rstack.yaml, then run `python3 route.py --repo ROOT --status`. Present discovered verification skills and the suggested `python3 route.py --repo ROOT --template` (Everyday by default). Offer a profile, review and concurrency preferences and verification selection. Only on confirmation create or patch the target .rstack.yaml, retaining unrelated keys and comments. Use two spaces for nested keys. Validate with --status and the dry-run skill. Never overwrite an existing configuration with a template. Do not change account bindings as part of repository setup.

Only for account or machine setup run `python3 route.py --show --repo ROOT` locally. Distinguish project account selection from shared profile/model defaults. Never infer work or personal from a name. Never change T3 settings or pstack.

For a project, follow the adapter's project context procedure. Feed the catalog to `python3 route.py --discover`. Show the relevant enabled instances and existing aliases. Confirm project, driver, alias and exact instance with the user. On confirmation run `python3 route.py --setup --check --bind DRIVER ALIAS INSTANCE --project ID --account DRIVER=ALIAS` with catalog JSON on stdin. Omit --bind for existing aliases. Repeat for other providers only when requested. `--clear DRIVER` instead of --account removes a project preference. Verify using doctor with the same project context. Never write credentials or machine IDs into project files.

For machine defaults use `python3 route.py --setup` interactively, preserving existing values with Enter. Shared distribution defaults belong in the source profiles.json, not the generated copy. These settings do not switch standalone CLI logins.
