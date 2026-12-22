# Issue tracker: Forgejo

Issues and specs for this repo live as Forgejo issues. Use the `fj` CLI, run inside the clone. It works out the repo from the git remote.

## Conventions

- **Create an issue**: `fj issue create "<title>" --no-template --body-file <file>`. It has no label option, so add labels afterwards.
- **Read an issue**: `fj issue view <n>` for the title and body, then `fj issue view <n> comments`.
- **List issues**: `fj issue search --all --state open`, narrowed with `--labels <label>` or `--assignee <user>`.
- **Parent and child**: Forgejo has no sub-issues. Put `Part of #<parent>` at the top of the child body, and keep a task list of children (`- [ ] #<n> <title>`) in the parent body.
- **Blocking**: use native dependencies. `fj issue depend add <child> <blocker>...` adds them and `fj issue depend list <child>` shows them. A ticket is unblocked when every dependency is closed. If the repo has dependencies turned off, put `Blocked by: #<n>` at the top of the child body.
- **Comment**: `fj issue comment <n> --body-file <file>`.
- **Labels**: `fj issue edit <n> labels --add <label>` or `--rm <label>`. List them with `fj repo labels view`. Create one with `fj repo labels create <name> <hex colour> --description "<text>"`.
- **Close**: `fj issue close <n> --with-msg "<explanation>"`.

Always pass a body or body file. Without one `fj` opens an editor and hangs. File issues only in the user's own repo.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats external PRs as feature requests; `/triage` reads this flag.)_

When set to `yes`, use the `fj pr` equivalents (`fj pr --help`). Issues and PRs share one number space, so a bare `#42` may be either.

## When a skill says "publish to the issue tracker"

Create a Forgejo issue.

## When a skill says "fetch the relevant ticket"

Read it as in **Read an issue** above.

## Wayfinding operations

Used by `/wayfinder`. The **map** is one issue, with its tickets as **child** issues.

- **Map**: an issue labelled `wayfinder:map`, holding the map body plus a `## Tickets` task list, because Forgejo cannot query children.
- **Child ticket**: an issue with `Part of #<map>` at the top, labelled `wayfinder:<type>` (`research`, `prototype`, `grilling` or `task`), and listed in the map's task list.
- **Blocking**: as under Conventions.
- **Frontier**: go through the map's task list in order. Skip closed issues, any with an assignee (`fj issue view <n> assignees`) and any with an open dependency (`fj issue depend list <n>`). The first one left wins.
- **Claim**: `fj issue assign <n> <user>`, the session's first write.
- **Resolve**: `fj issue comment <n> --body-file <answer>`, then `fj issue close <n>`, then add a link and one-line gist under the map's `## Decisions so far` and tick its task list entry. Edit the map with `fj issue edit <map> body "$(cat <file>)"`.
