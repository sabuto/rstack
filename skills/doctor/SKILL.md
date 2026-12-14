---
name: doctor
description: Diagnose rstack installation, T3 connectivity and missing provider or model options without changing settings.
disable-model-invocation: true
---
Inside T3 follow the adapter's project context procedure. Run `python3 lifecycle.py --repo ROOT --project ID --check` from the distribution root with T3 default flags when applicable and capability JSON on stdin. Report profile, concurrency, verification, project, resolved account and effort per role (review/judge are pools), unavailable roles and repair steps. Do not expose unrelated projects. Catalog validation cannot guarantee project permission or sign-in. Outside T3 run `python3 lifecycle.py --repo ROOT` with a known project ID if configured; mark live availability untested. Do not change configuration or start tasks.
