# Contributing to CloudZero

Thank you for your interest in contributing to CloudZero, the CloudZero plugin marketplace for Claude Code! This document provides guidelines for contributing to this project.

## How to Contribute

### Reporting Issues

If you find a bug or have a feature request:

1. Check if the issue already exists in GitHub Issues
2. If not, create a new issue with a clear description
3. Include steps to reproduce for bugs
4. For feature requests, explain the use case

### Submitting Changes

1. Fork the repository
2. Create a new branch for your changes
3. Make your changes following our coding standards
4. Test your changes thoroughly
5. Submit a pull request with a clear description

### Pull Request Guidelines

- Keep changes focused and atomic
- Follow existing code style and conventions
- Update documentation as needed
- Ensure all SKILL.md files include proper frontmatter (name, description, author, version, license)
- Include tests for new functionality when applicable

## Coding Standards

### SKILL.md Files

All skill files must include YAML frontmatter with:

```yaml
---
name: skill-name
description: Brief description of the skill
author: Your Name <email@example.com>
version: X.Y.Z
license: Apache-2.0
---
```

### Adding a New Plugin

To add a plugin to the marketplace:

1. Create a self-contained directory at `plugins/<plugin-name>/` with a `.claude-plugin/plugin.json` manifest (`name`, `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords` — mirror an existing plugin's manifest)
2. Put skills in `skills/<skill-name>/SKILL.md` and agents in `agents/<agent-name>.md` inside the plugin directory
3. Register the plugin in `.claude-plugin/marketplace.json` with an entry like `{ "name": "<plugin-name>", "source": "./plugins/<plugin-name>/" }` (keep the leading `./` and trailing `/`)
4. Check for name conflicts with existing plugins' skills, agents, commands, and MCP server keys — installed plugins share one namespace
5. Update the root README (Available Plugins, Repository Structure, Installation, Available Skills) and the changelog

CI runs `scripts/validate_plugin_manifest.py`, `scripts/validate_agent_file.py`, and `scripts/validate_skill_frontmatter.py` on every push/PR — run them locally via `uv` before opening a PR (see CLAUDE.md for the exact commands, e.g. `uv run --no-project --with pyyaml --with pytest -- pytest tests/ -q`).

### Bumping Plugin Versions

Any PR that changes files under `plugins/<name>/` (other than that plugin's
`CHANGELOG.md`) must also raise `version` in
`plugins/<name>/.claude-plugin/plugin.json`, using SemVer. Claude Code only
updates an installed plugin when that version changes, so skipping the bump
leaves users on the old copy. CI's `plugin-version-bump` job enforces this;
run it locally with `uv run --no-project scripts/check_plugin_version_bump.py origin/main`.

### Cutting a Release

Maintainers only. Once the PR(s) for a release are merged to `main`, invoke the
`release` skill (`.claude/skills/release/SKILL.md`) from a Claude Code session
in this repo — it promotes changelogs, bumps `.claude-plugin/marketplace.json`,
tags, publishes the GitHub Release, and opens the companion docs PR against
`Cloudzero/cloudzero-documentation`'s `v2.0` branch. This is repo-local
maintainer tooling, not a plugin — it is never installed by marketplace
consumers.

### Documentation

- Use clear, concise language
- Include examples where helpful
- Keep README files up to date

## License

By contributing to this project, you agree that your contributions will be licensed under the Apache License 2.0.

## Code of Conduct

Please be respectful and constructive in all interactions. We are committed to providing a welcoming and inclusive environment for all contributors.

## Questions?

If you have questions about contributing, please contact [support@cloudzero.com](mailto:support@cloudzero.com).
