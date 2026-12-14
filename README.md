# rstack

Personal pstack distribution for T3 Code. The upstream Claude harness is pinned in `pstack.lock` at v0.15.51. The build retains Lauren Tan’s MIT licence in each generated tree. No generated skills, credentials or local provider settings belong in Git.

## Managed installation (v0.3.0)

Use Python 3.10+, Git and tar on macOS or Linux, plus the Claude CLI for Claude. From this repository:

```sh
python3 rstack.py install
python3 rstack.py doctor
```

Install builds both hosts by default. Add `--host claude` or `--host codex` at install time to select one. The local Claude marketplace is `rstack-local`; Codex discovers `~/.agents/skills/rstack-*` links. Each installed link matches the skill name; internal directories keep upstream names for relative references. Start a fresh session and try `/rstack:doctor` or `$rstack-doctor`.

Run `python3 rstack.py setup` (or `/rstack:setup`) to choose economy, balanced, maximum or original-pstack and override provider/model pairs in `~/.config/rstack/settings.json`. Press Enter to retain a choice. `python3 route.py --show` displays effective settings. These profiles control T3 instructions, not standalone agent permissions. Doctor checks local registration by default. For model checks use `python3 rstack.py doctor --check < capabilities.local.json` with a complete T3 provider catalog. This validates advertised options, not authentication or agent execution.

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

Edit `profiles.json` then rebuild. `balanced` is the default; `original-pstack` reproduces the nine role lines from free-vm (feature and refactoring are separate keys). Model aliases identify provider instances, not credentials. A different machine may need different IDs. A request in the current chat can override a profile. No automatic switch to a different provider.

```sh
python3 route.py arena
python3 route.py swarm --profile original-pstack
python3 route.py arena --check < capabilities.local.json
```

Without `--check`, output is a preview, not a T3 tool payload. With `--check`, supply a T3 `orchestrator_capabilities` result including all requested models. This checks every seat, including pool entries, and prints candidate targets. An empty target means inherit. The parent selects reviewers and checks vendor independence per `adapter.md`. The resolver never starts agents. Only a T3 session with delegation tools can dispatch; the adapter is guidance, not a permission boundary. Standalone sessions cannot provide T3 cross-provider routing.

## Maintenance

Keep project-specific verification in each project. Change shared instructions in `adapter.md`, not `dist/`. To update upstream, fetch in `.upstream`, review the diff under `harness/pstack/claude-code`, edit the lock commit and version, rebuild, test and review any added or removed links. Never edit the generated cache. Keep upstream pstack installed until the new workflows are verified in your hosts.
