---
name: setup
description: Discover T3 accounts and configure project account preferences or machine-wide rstack profiles and models.
disable-model-invocation: true
---
Run `python3 route.py --show` locally. Distinguish project account selection from shared profile/model defaults. Never infer work or personal from a name. Never change T3 settings or pstack.

For a project, follow the adapter's project context procedure. Feed the catalog to `python3 route.py --discover`. Show the relevant enabled instances and existing aliases. Confirm project, driver, alias and exact instance with the user. On confirmation run `python3 route.py --setup --check --bind DRIVER ALIAS INSTANCE --project ID --account DRIVER=ALIAS` with catalog JSON on stdin. Omit --bind for existing aliases. Repeat for other providers only when requested. `--clear DRIVER` instead of --account removes a project preference. Verify using doctor with the same project context. Never write credentials or machine IDs into project files.

For machine defaults use `python3 route.py --setup` interactively, preserving existing values with Enter. Shared distribution defaults belong in the source profiles.json, not the generated copy. These settings do not switch standalone CLI logins.
