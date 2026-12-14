---
name: release
description: Validate rstack changes, bump the version, commit, tag and push to GitHub after explicit approval.
disable-model-invocation: true
---
Work only in the rstack source checkout, never an installed copy or `dist/`.
1. Run `git status` and `git diff`. Summarise the changes. Stop if there are none.
2. Propose the next version (patch for fixes and model tweaks, minor for new skills or behaviour) and a commit message. Ask the user to approve both before changing anything.
3. After approval write the new number to `VERSION`, run `python3 rstack.py validate`, and stop on any failure.
4. Commit the changes, create the annotated tag `v<version>`, then show the commit SHA and ask for approval to push. Push only after approval with `git push --atomic origin main v<version>`. Never force-push or move an existing tag.
5. Report the pushed SHA and tag. Deploying to other machines is separate: run `update` on each, passing the full SHA, and only with the user's approval.
