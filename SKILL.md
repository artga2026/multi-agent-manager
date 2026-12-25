---
name: multi-agent-manager
description: A multi-agent director that watches your AI providers, switches models when one falls, and creates new skills that are safety-audited before they exist. Local-first, no API keys for the core, paid providers only with explicit opt-in.
---

# Multi-Agent Manager

*by ARTGA*

Your agent stops when its model falls. Multi-Agent Manager keeps the work moving.

## What it does
1. **Health board** — probes every configured provider, classifies
   OK / DEGRADED / DOWN / COOLDOWN with latency, keeps local history.
2. **Model switcher** — routes each task to the healthiest provider, fails
   over with bounded retries, logs every switch with its reason, and never
   silently spends on a paid provider (explicit opt-in flag required).
3. **Skill factory** — turns a plain-language description into a complete
   skill package (SKILL.md, working core, tests, README, examples), then
   safety-audits it: prompt injection, exfiltration, dangerous commands and
   exposed secrets (always redacted) are flagged or refused.

## Commands
- `multi-agent-manager demo` — full offline story: provider falls, switch, skill created + audited + tests pass
- `multi-agent-manager health` / `board` — provider traffic-light board
- `multi-agent-manager route "task"` — route with failover (`--allow-paid` to opt in)
- `multi-agent-manager create-skill "Name" "description"` — generate an audited skill
- `multi-agent-manager init-config` — example provider config (keys via env vars only)

## Gates (non-negotiable)
No auto-install, no auto-publish, no spending without opt-in, no network in
demo mode, secrets never printed. A human approves every generated skill.
