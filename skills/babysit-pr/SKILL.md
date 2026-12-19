---
name: babysit-pr
description: Monitor a pull request through review and CI. Use when the user asks to monitor, watch, or babysit a PR.
---

# Babysit PR

Works on GitHub (`gh`) and Forgejo (`fj`). Tell them apart by the PR URL or
the `origin` remote: `github.com` is GitHub; a host `fj` is logged in to is
Forgejo.

## Waiting

Never write your own polling or `sleep` loop. Use one watcher per PR:

- **In T3 Code:** Handle current checks and comments first, then call
  `watch_pull_request` and end your turn. Call `unwatch_pull_request` before
  handing off, blocking, or asking the user a question. If it refuses the PR
  (for example, a Forgejo PR it cannot watch), use `pr-wait` as below.
- **Outside T3 Code, or when `watch_pull_request` refuses:** Run
  `scripts/pr-wait <pr> [--repo owner/name] [--host forgejo-host] [--until ready|green|any-change]`
  from this skill's directory under the host's background monitor (Claude
  Code's `Monitor`). Exit 0 = ready/merged, 1 = needs action, 2 = bad input.
  It detects Forgejo from a Forgejo PR URL or the checkout's `origin` remote,
  and reads the token `fj` saved (or `FORGEJO_TOKEN`).

If a wake needs no action, end your turn silently (never post "still waiting").
If watching fails on GitHub rate limits, check
`gh api rate_limit --jq .resources.graphql` and use REST endpoints
(`gh api repos/<owner>/<repo>/pulls/<n>` and `.../commits/<sha>/check-runs`)
when GraphQL is low.

On Forgejo, read state with `fj pr status <n>` (add `--wait` to block until
checks finish), `fj pr view <n> comments`, `fj pr review <n> list` and
`fj actions tasks`. Failed Forgejo Actions jobs link to their logs in the
status `target_url`.

## Reviews and CI

- Act only on checks and comments newer than the latest push. Verify every bot
  finding against the code before changing anything, and separate real breaks
  from CI flakes.
- Read `.macroscope/check-run-agents/*.md` if present before replying to
  Macroscope findings.
- CodeRabbit is advisory: fix real bugs it catches, but never wait for it or
  hold a merge on it.
- Dismiss false positives or low-value asks with a written reason and resolve
  the thread ([leaving-pr-comments](../leaving-pr-comments/SKILL.md)).
  Forgejo's API cannot resolve review conversations: reply with the reason and
  tell the user which threads to resolve in the web UI.
- Keep the PR small: prove each fix, keep a permanent test only if it clears
  the repo's testing bar, and prefer deleting or narrowing code. If review
  fixes start growing the PR meaningfully, stop immediately and check with the
  user.

## Base branch and merge

- Run `git fetch` and check `main` before calling the PR ready or merging
  (`watch_pull_request` alerts on conflicts, not `BEHIND`). Rebase if `BEHIND`,
  `DIRTY`, or if new base commits touch this PR's files. On Forgejo, `fj pr
  status` shows merge conflicts; compare `git rev-list --count HEAD..origin/<base>`
  for BEHIND.
- If another PR makes this one obsolete, unwatch, report it, and ask before
  closing unless closure was authorized.
- Merge only if explicitly requested; otherwise unwatch and report that the PR
  is ready.
