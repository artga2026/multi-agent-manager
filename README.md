<p align="center"><img src="assets/logo.png" alt="Multi-Agent Manager logo" width="220"></p>

# Multi-Agent Manager

*by ARTGA*

**When your model falls, the work doesn't stop.**

![Local](https://img.shields.io/badge/local-yes-2ee6a8) ![No cloud](https://img.shields.io/badge/cloud-none-22d3ee) ![No API keys](https://img.shields.io/badge/API_keys-none-d4af37) ![Tests](https://img.shields.io/badge/tests-15%2F15-2ee6a8)

<p align="center"><img src="assets/github-banner.png" alt="Multi-Agent Manager banner" width="100%"></p>

<p align="center"><img src="assets/demo-report.png" alt="Multi-Agent Manager real demo output" width="100%"></p>

## The problem

Every agent workflow dies the same way: the model falls, hits a cooldown, or
returns 503 — and the work stops. And every new skill you install is a leap
of faith. Multi-Agent Manager is the director's desk for both problems, distilled
from ARTGA, a real autonomous multi-agent system that runs on a phone in Italy.

## Watch — provider health board

Configure your providers once (name, base URL, health path, model, paid flag;
keys only via environment variables, never stored or printed). The Director
probes them with timeouts and classifies each one:

- 🟢 **OK** · 🟡 **DEGRADED** (slow or auth issue) · 🔴 **DOWN** · 🟠 **COOLDOWN**
- Latency, failure counts and local JSON history
- Traffic-light board in Markdown or JSON

## Switch — model router with failover

Each task goes to the healthiest provider. If it falls mid-task, the Director
switches to the next healthy one with bounded retries and **logs every switch
with its reason**. Paid providers are never used silently: they require the
explicit `--allow-paid` opt-in. Free stays free.

## Create — verified skill factory

Describe a skill in plain language. The factory generates a complete package —
`SKILL.md`, a working core function, tests, README, examples — and
**safety-audits it before it exists**: prompt injection, exfiltration,
dangerous commands and exposed secrets (always redacted) are flagged, and
unsafe specs are refused. Generated skills pass their own tests in the demo.

## Try it in 10 seconds (offline, zero keys)

```bash
PYTHONPATH=src python3 -m multi_agent_manager demo
```

A provider falls mid-task, the Director switches, a skill is created, audited
and tested — all offline with mock providers. Nothing is installed or
published: human approval is the next gate.

## Commands

| Command | What it does |
|---|---|
| `demo` | Full offline story end-to-end |
| `health` / `board` | Provider traffic-light board (`--json` available) |
| `route "task"` | Route with failover (`--allow-paid` = explicit opt-in) |
| `create-skill "Name" "description"` | Generate a safety-audited skill package |
| `init-config` | Example provider config (keys via env vars only) |

## Gates

No auto-install. No auto-publish. No spending without opt-in. No network in
demo mode. Secrets never printed. A human approves every generated skill.

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

15 tests: health classification, cooldown, failover logging, paid opt-in gate,
skill generation (3 kinds), unsafe-spec refusal, secret redaction, demo story.

*By Gastón ArtGa · ARTGA — how, verified. Local · No cloud · No API keys.*
