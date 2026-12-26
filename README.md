# rstack

Personal pstack distribution for T3 Code. The upstream Claude harness is pinned in `pstack.lock` at v0.15.51. The build retains Lauren Tan’s MIT licence in each generated tree. No generated skills, credentials or local provider settings belong in Git.

## Planning and build skills from Matt Pocock (v0.8.0)

These come from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, licence in each generated skill folder), pinned in `mattpocock.lock` at v1.3.2. They sit beside pstack, which is unchanged: use `/rstack:poteto-mode` and the other pstack commands whenever you want them.

1. Once per repository: `/rstack:setup-matt-pocock-skills` records the issue tracker, labels and docs layout in `docs/agents/`.
2. Plan: `/rstack:grill-with-docs`, then `/rstack:to-spec`, then `/rstack:to-tickets`.
3. Build: `/rstack:implement` for one ticket, or `/rstack:implement-spec` for the whole spec.

`/rstack:triage` sorts incoming issues, `/rstack:wayfinder` plans work too big for one session, and `/rstack:improve-codebase-architecture` looks for refactors. `/rstack:retro` (v0.9.0) reviews a coding session and suggests improvements to the agent's setup, such as missing checks, unclear standards or bloated `AGENTS.md` files; pstack's `reflect` only proposes skill edits. `retro` calls `writing-for-agents`, a style guide for skills, `AGENTS.md` and `CLAUDE.md`. `grilling`, `domain-modeling`, `codebase-design` and `writing-for-agents` can also start on their own when a request fits.

`matt-tdd`, `code-review`, `research` and `prototype` are included because the skills above call them. They never start on their own. `matt-tdd` is renamed because pstack has its own `tdd`. The build stops if any other name clashes. Rules for running these skills under T3 are in `adapter.md`; the Forgejo tracker template is rstack's own. To update, change the commit and version in `mattpocock.lock`, fetch in `.upstream-matt`, review the diff, rebuild and test.

## GitHub and Forgejo PR workflows from tstack (v0.7.0)

`babysit-pr`, `council`, `file-pr`, `full-send`, `full-stop`, `modernize`, `sol-loop` and `takeover` come from tstack at `b4260d8` (MIT, licence in each skill folder). They work on GitHub through `gh` and on Forgejo through `fj` (forgejo-cli). A PR is on Forgejo when its URL or the checkout's `origin` remote points at a host `fj` is logged in to. `babysit-pr/scripts/pr-wait` watches either forge. On Forgejo it reads the REST API with fj's saved token (or `FORGEJO_TOKEN`): commit statuses as checks, branch protection patterns as required checks, BEHIND from a compare, and DIRTY after two unmergeable polls on one head. Forgejo cannot resolve review threads through its API, so the skills ask the user to resolve them. `council` seats one vendor each from the `review` role, and saying "sol loop" asks for GPT Sol explicitly. Install `fj` and run `fj auth login` on each machine that works on Forgejo repositories.

## Skills from tstack (v0.6.0)

`catch-up` and `leaving-pr-comments` come from Theo Browne's [tstack](https://github.com/t3dotgg/tstack) (MIT, licence kept in each skill folder), at commits `2b470e9` and `680a65b`. `catch-up` triggers on "catch up" or "catch me up". It decides whether an old thread's work should be dropped (closes its own PRs, notifies, cleans up, settles the thread) or continued (rebases with `--force-with-lease` and gives a plain summary). `ketchup` is different: a read-only recap of the current chat, run only by `/ketchup`. Changes from upstream: a relative link to `leaving-pr-comments`, and both skills cover Forgejo as well as GitHub (v0.6.1); its Codex `agents/openai.yaml` is omitted because rstack renames Codex skills.

## Repository profiles (v0.4.0)

Existing checkouts keep their machine profile. To opt in, ask `/rstack:setup` or `$rstack-setup` in the target checkout. Preview a starter policy with `python3 route.py --repo /path/to/checkout --template` from the rstack distribution. It prints a suggestion only. A unique `verify-*` skill in `.claude/skills`, `.agents/skills` or `.codex/skills` is suggested as required. Review it before adding `.rstack.yaml` at the Git root.

```yaml
version: 1
profile: everyday
orchestration:
  max_parallel_agents: 3
  automatic_escalation: true
  maximum_automatic_effort: high
  independent_review: true
effort:
  implementation: medium
  swarm: low
```

For Sonnsturant, append this only where the verification skill is present:

```yaml
verification:
  skill: verify-sonnsturant
  required_before_completion: true
```

The dependency-free reader supports a strict YAML subset: unquoted words, digits, hyphens, underscores, `true`/`false`, comments and two-space nested mappings. Unknown keys, duplicate entries, paths, accounts, scripts and missing selected verification skills fail validation. Optional `safety` keys `production_changes` and `deployment` only accept `approval_required`. Neither repository preferences nor skill instructions grant tool permissions.

Everyday uses Claude Haiku Medium for research, Claude Opus Medium for refactoring and Claude Opus High for complex debugging. Routine fixes, documentation and swarm workers use Low. Normal development, architecture, tests and review use Medium.

`--failures 2` signals two verified unsuccessful attempts at the same task; the router raises effort by one step up to the ceiling, not once per invocation. The agent tracks attempts, schedules batches and performs review and verification; the CLI only resolves preferences. No automatic changes to the parent session, account choices or project defaults in T3.

Use `/rstack:status` for effective policy, `/rstack:models` for role assignments, `/rstack:profile` to switch and `/rstack:dry-run` to preview a task. Codex equivalents use `$rstack-` instead of `/rstack:`. From the distribution root:

```sh
python3 route.py --repo /path/to/checkout --status
python3 route.py feature --repo /path/to/checkout --dry-run --project PROJECT_ID
python3 route.py feature --repo /path/to/checkout --dry-run --project PROJECT_ID --failures 2
python3 lifecycle.py --repo /path/to/checkout --project PROJECT_ID
```

Profile priority: explicit `--profile`, repository, machine, shipped default. Per-role effort overrides take priority over `effort.default` and profile values; use the role names in `--status` or aliases `implementation` and `complex_debugging`. A repository-selected Maximum profile is capped at High unless explicitly requested. Repository effort values and automatic ceilings are low, medium or high. The agent honours the lower of the configured concurrency and profile limit (Economy 2, Everyday 3, others 4). Different checkouts can share this file without sharing account settings.

## Releasing and updating (v0.5.0)

The version lives in `VERSION`; the installed copy also records the Git commit it was built from. Skills: `version`, `update`, `release`, `rollback` (`/rstack:*` in Claude, `$rstack-*` in Codex).

```sh
python3 rstack.py version --remote      # source, installed and origin versions; reads refs only
python3 rstack.py validate              # build, unit tests, claude plugin validate
python3 rstack.py update --revision FULL_SHA   # requires a clean checkout at that commit; validates first
```

Release: edit, write the new number to `VERSION`, `validate`, commit, tag `vX.Y.Z`, `git push --atomic origin main vX.Y.Z`. Deploy on each machine: `git pull --ff-only`, then `update --revision $(git rev-parse HEAD)`. Updates are never automatic. GitHub Actions runs the unit tests on every push.

A scheduled morning check may run `version --remote` and `git fetch`, and report whether an update is available. It must not merge or install.

## Managed installation

Use Python 3.10+, Git and tar on macOS or Linux, plus the Claude CLI for Claude. From this repository:

```sh
python3 rstack.py install
python3 rstack.py doctor
```

Install builds both hosts by default. Add `--host claude` or `--host codex` at install time to select one. The local Claude marketplace is `rstack-local`; Codex discovers `~/.agents/skills/rstack-*` links. Each installed link matches the skill name; internal directories keep upstream names for relative references. Start a fresh session and try `/rstack:doctor` or `$rstack-doctor`.

Run `python3 rstack.py setup` to choose economy, everyday, balanced, maximum or original-pstack and override provider/model pairs in `~/.config/rstack/settings.json`. Press Enter to retain a choice. `python3 route.py --show` displays effective settings. These profiles control T3 instructions, not standalone agent permissions. Doctor checks local registration by default. For model checks use `python3 rstack.py doctor --check < capabilities.local.json` with a complete T3 provider catalog. This validates advertised options, not authentication or agent execution.

- `python3 rstack.py update` builds the current checkout, not a remote branch. Fetch and review source changes first.
- `python3 rstack.py rollback` swaps the current and previous installations. It does not undo profile edits.
- `python3 rstack.py uninstall` deactivates the installed hosts, retaining preferences and snapshots in `~/.local/share/rstack`. Reinstall to change hosts.

## Build without installing

Use Python 3.10+, Git and tar on macOS or Linux. Keep this checkout at a stable path. The first build clones `cursor/plugins` into `.upstream`; later builds export the pinned commit, ignoring working-tree edits.

```sh
python3 rstack.py build
python3 -m unittest -v
claude plugin validate ./dist/claude
claude --plugin-dir "$PWD/dist/claude"
```

Try `/rstack:arena` in the Claude test session. The legacy `install-codex` command links directly to the checkout. Do not mix these links with a managed install. If migrating, first remove only the links that point to your old `dist/codex/skills` tree.

## Routing

### Project accounts in T3

From a project, ask `/rstack:setup` (Claude) or `$rstack-setup` (Codex) to list available accounts and pin one provider for this project. Use the doctor skill to preview routing. This controls **rstack child tasks**, not the open thread, standalone CLI login, or T3's provider permissions. Set the parent account in T3 itself. No accounts are classified automatically.

Selection is per driver (`codex` or `claudeAgent`): one-off alias → saved project alias → explicit T3 project instance → same-driver parent → machine model setting → shipped default. A Codex preference does not change Claude. `inherit-parent` stops if the parent conflicts. A missing, disabled or incompatible selected instance fails rather than falling back. A catalog check cannot guarantee T3 will permit a task in that project.

The adapter supplies the exact target T3 project ID and default instance; the Python CLI cannot query T3 by itself. Use the IDs from the target environment, not project display names. Only aliases, instance IDs and project mappings are saved in machine-local `~/.config/rstack/accounts.json`, separate from profile settings. Repeat setup on each machine. Once project mappings exist, supply `--project` when resolving roles. Unmapped projects follow T3 and machine defaults.

For manual use, `capabilities.local.json` below is a credentials-free T3 capabilities response including the parent instance and requested models. Replace example IDs with actual values. Only `--setup` persists changes:

```sh
python3 route.py --discover < capabilities.local.json
python3 route.py --setup --check --bind codex work WORK_INSTANCE --project WORK_PROJECT --account codex=work < capabilities.local.json
python3 route.py --setup --check --bind codex personal PERSONAL_INSTANCE --project PERSONAL_PROJECT --account codex=personal < capabilities.local.json
python3 route.py arena --project WORK_PROJECT --check < capabilities.local.json
python3 rstack.py doctor --project WORK_PROJECT --check < capabilities.local.json
```

To pass a native default add `--t3-default codex=INSTANCE`. To override once add `--account codex=work` without `--setup`. To revert to inheritance use `python3 route.py --setup --check --project WORK_PROJECT --clear codex < capabilities.local.json`. Reusing an alias for another ID is refused; bind a new alias instead.

### Model profiles

Edit `profiles.json` then rebuild. `everyday` is the default; `original-pstack` reproduces the nine role lines from free-vm (feature and refactoring are separate keys). Model aliases identify provider instances, not credentials. A different machine may need different IDs. A request in the current chat can override a profile. No automatic switch to a different provider.

```sh
python3 route.py arena
python3 route.py swarm --profile original-pstack
python3 route.py arena --check < capabilities.local.json
```

Without `--check`, output is a preview, not a T3 tool payload. With `--check`, supply a T3 `orchestrator_capabilities` result including all requested models. This checks every seat, including pool entries, and prints candidate targets. An empty target means inherit. The parent selects reviewers and checks vendor independence per `adapter.md`. The resolver never starts agents. Only a T3 session with delegation tools can dispatch; the adapter is guidance, not a permission boundary. Standalone sessions cannot provide T3 cross-provider routing.

## Maintenance

Keep project-specific verification in each project. Change shared instructions in `adapter.md`, not `dist/`. To update upstream, fetch in `.upstream`, review the diff under `harness/pstack/claude-code`, edit the lock commit and version, rebuild, test and review any added or removed links. Never edit the generated cache. Keep upstream pstack installed until the new workflows are verified in your hosts.
