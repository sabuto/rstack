---
name: profile
description: Preview or switch rstack execution profiles for a single checkout or a single request.
disable-model-invocation: true
---
Read `python3 route.py --repo ROOT --status`. Preview the requested profile with `--status --profile NAME`. For one task pass --profile without editing files. For a confirmed persistent repository switch, patch only profile in .rstack.yaml (create version: 1 if absent). Preserve effort overrides and explain their effect. Recheck --status without a CLI override. Never change machine defaults or account mappings.
