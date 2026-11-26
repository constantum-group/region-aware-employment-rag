# New Constantum repository

This repository was created from `constantum-group/repository-template`. Do these steps before the first real commit:

1. Replace this README with one about the new project.
2. In `.claude/claude-files.json`, set `check` to the project's build and test command, for example `"npm run build && npm test"`. The `check` workflow fails until it is set.
3. Leave `.claude/settings.json`, `.claude/hooks/gate.mjs` and `.github/workflows/check.yml` unchanged. The `check` workflow fails when they differ from the company standard in `constantum-group/claude-files`. Personal Claude Code settings go in `.claude/settings.local.json`.