---
name: setup
description: Configure rstack's T3 profile, provider instances and models for this machine.
disable-model-invocation: true
---
From the real distribution root run `python3 route.py --show`. In T3 compare with the target machine’s capability catalog. Ask for a profile and any alias overrides, showing only available choices. Explain which roles each alias affects. Confirm the proposed changes before running `python3 route.py --setup` interactively with the chosen profile, then provider/model pairs in displayed order, then y. Blank answers preserve existing choices. Verify with --show. Without a terminal offer the command to the user. Never write plugin files or change pstack. Do not claim standalone agents have T3 routing.
