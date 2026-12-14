---
name: doctor
description: Diagnose rstack installation, T3 connectivity and missing provider or model options without changing settings.
disable-model-invocation: true
---
Run `python3 lifecycle.py` in the real distribution root. Inside T3 inspect the target environment's reachability and provider capabilities under host rules. Run `python3 lifecycle.py --check` with provider capability JSON on stdin, excluding secrets. If the catalog omits models, search by missing model before declaring it unavailable. Report the active profile, unavailable roles and precise repair steps. Outside T3 mark connectivity and live availability untested. Do not change configuration or start tasks.
