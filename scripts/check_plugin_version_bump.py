#!/usr/bin/env python3
#  SPDX-FileCopyrightText: Copyright (c) CloudZero, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""Fail when a plugin's files change without its plugin.json `version` being bumped. Run in CI on PRs.

Claude Code only updates an installed plugin when its plugin.json `version`
changes, so shipping new plugin content under an old version leaves users on
a stale install. For every `plugins/<name>/` with changes between the merge
base of BASE_REF and HEAD (ignoring the plugin's own CHANGELOG.md), this
requires HEAD's version to be valid SemVer and greater than the merge base's (an
unparseable base version may be replaced by any valid one). A file moved
between plugins counts as a change to both. New and deleted
plugins are skipped.

Usage: check_plugin_version_bump.py [BASE_REF]   (default: origin/main)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
IGNORED_FILES = {"CHANGELOG.md"}
SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")


def git(*args: str, cwd: Path = REPO_ROOT) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def changed_plugins(paths: list[str]) -> set[str]:
    """Plugin names with a changed file under plugins/<name>/, other than an ignored file at its root."""
    names = set()
    for path in paths:
        parts = path.split("/")
        if len(parts) < 3 or parts[0] != "plugins":
            continue
        if len(parts) == 3 and parts[2] in IGNORED_FILES:
            continue
        names.add(parts[1])
    return names


def _key(version: str) -> tuple | None:
    m = SEMVER.match(version)
    if not m:
        return None
    major, minor, patch, pre = m.groups()
    # A release sorts above its own pre-releases; pre-release ids compare per SemVer.
    pre_key: tuple = (1,) if pre is None else (0, *((0, int(p)) if p.isdigit() else (1, p) for p in pre.split(".")))
    return (int(major), int(minor), int(patch), pre_key)


def is_bump(old: str, new: str) -> bool:
    """True if `new` is valid SemVer and higher than `old`. Any valid `new` may replace an unparseable `old`."""
    old_key, new_key = _key(old), _key(new)
    if new_key is None:
        return False
    return old_key is None or new_key > old_key


def version_at(ref: str, plugin: str, cwd: Path) -> str | None:
    try:
        raw = git("show", f"{ref}:plugins/{plugin}/.claude-plugin/plugin.json", cwd=cwd)
    except subprocess.CalledProcessError:
        return None
    return str(json.loads(raw).get("version", ""))


def check(base_ref: str, cwd: Path = REPO_ROOT) -> list[str]:
    """Return one error message per plugin changed since the merge base without a version bump."""
    base = git("merge-base", base_ref, "HEAD", cwd=cwd).strip()
    # --no-renames: a rename lists only its destination, so a file moved between plugins would skip the source.
    paths = git("diff", "--name-only", "--no-renames", base, "HEAD", "--", "plugins/", cwd=cwd).splitlines()
    errors = []
    for plugin in sorted(changed_plugins(paths)):
        old, new = version_at(base, plugin, cwd), version_at("HEAD", plugin, cwd)
        if old is None or new is None:
            continue
        if _key(new) is None:
            errors.append(
                f"plugins/{plugin}/ changed but its .claude-plugin/plugin.json version {new!r} is not a valid SemVer "
                f"version (was {old!r} at {base_ref}); set a SemVer version higher than the old one"
            )
        elif not is_bump(old, new):
            errors.append(
                f"plugins/{plugin}/ changed but its .claude-plugin/plugin.json version is still {new!r} "
                f"(was {old!r} at {base_ref}); bump it so installed copies update"
            )
    return errors


def main(argv: list[str]) -> int:
    base_ref = argv[1] if len(argv) > 1 else "origin/main"
    errors = check(base_ref)
    for e in errors:
        print(f"FAIL: {e}", file=sys.stderr)
    if errors:
        return 1
    print(f"OK: every plugin changed since {base_ref} has a bumped version")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
