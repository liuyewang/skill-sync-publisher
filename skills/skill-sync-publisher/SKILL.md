---
name: skill-sync-publisher
description: Validate and synchronize a local Codex skill across its enabled registries with authentication gates, dry-runs, and resumable status.
---

# Skill Sync Publisher

This plugin entry point delegates to the repository's deterministic CLI. From
the repository root, run `./bin/skill-sync`; from this nested skill directory,
run `../../bin/skill-sync`.

Always start with `preflight` or `sync --dry-run --json`. Never collect or save
credentials. Ask before first enabling each platform, require the user to log
in before authenticated checks, and report `planned`, `blocked`, `published`,
and `failed` separately. Read the root `references/` files for platform rules.
