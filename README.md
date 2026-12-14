# rstack

Personal pstack distribution for T3 Code. The upstream Claude harness is pinned in `pstack.lock` at v0.15.51. The build retains Lauren Tan’s MIT licence in each generated tree. No generated skills, credentials or local provider settings belong in Git.

## Build and try

Use Python 3.10+, Git and tar on macOS or Linux. Keep this checkout at a stable path. The first build clones `cursor/plugins` into `.upstream`; later builds export the pinned commit, ignoring working-tree edits.

```sh
python3 rstack.py build
python3 -m unittest -v
claude plugin validate ./dist/claude
claude --plugin-dir "$PWD/dist/claude"
```

Try `/rstack:arena` in the Claude test session. This does not register a persistent Claude plugin in T3. For user-level Codex discovery run `python3 rstack.py install-codex` and start a new session. This links `rstack-*` skills under `~/.agents/skills` without overwriting existing names. Try `$rstack-arena`. To uninstall, remove only symlinks pointing to this checkout’s `dist/codex/skills` tree. Do not move the checkout while linked.

## Routing

Edit `profiles.json` then rebuild. `balanced` is the default; `original-pstack` reproduces the nine role lines from free-vm (feature and refactoring are separate keys). Model aliases identify provider instances, not credentials. A different machine may need different IDs. A request in the current chat can override a profile. No automatic switch to a different provider.

```sh
python3 route.py arena
python3 route.py swarm --profile original-pstack
python3 route.py arena --check < capabilities.local.json
```

Without `--check`, output is a preview, not a T3 tool payload. With `--check`, supply a T3 `orchestrator_capabilities` result including all requested models. This checks every seat, including pool entries, and prints candidate targets. An empty target means inherit. The parent selects reviewers and checks vendor independence per `adapter.md`. The resolver never starts agents. Only a T3 session with delegation tools can dispatch; the adapter is guidance, not a permission boundary. Standalone sessions cannot provide T3 cross-provider routing.

## Maintenance

Keep project-specific verification in each project. Change shared instructions in `adapter.md`, not `dist/`. To update upstream, fetch in `.upstream`, review the diff under `harness/pstack/claude-code`, edit the lock commit and version, rebuild, test and review any added or removed links. Never edit the generated cache. Keep upstream pstack installed until the new workflows are verified in your hosts.
