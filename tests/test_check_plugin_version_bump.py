#  SPDX-FileCopyrightText: Copyright (c) CloudZero, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""Tests for scripts/check_plugin_version_bump.py."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_plugin_version_bump as cpvb  # noqa: E402


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("1.2.0", "1.5.0", True),
        ("0.2.0", "0.3.0", True),
        ("1.9.0", "1.10.0", True),
        ("1.0.0-beta.2", "1.0.0", True),
        ("1.0.0-beta.2", "1.0.0-beta.10", True),
        ("1.2.0", "1.2.0", False),
        ("1.10.0", "1.9.0", False),
        ("1.0.0", "1.0.0-rc.1", False),
        ("1.5.0", "latest", False),
        ("v1", "1.0.0", True),
        ("v1", "v2", False),
        ("v1", "v1", False),
    ],
)
def test_is_bump(old: str, new: str, expected: bool) -> None:
    assert cpvb.is_bump(old, new) is expected


def test_changed_plugins_ignores_root_changelog_and_non_plugin_paths() -> None:
    paths = [
        "README.md",
        "plugins/a/CHANGELOG.md",
        "plugins/b/skills/x/SKILL.md",
        "plugins/c/docs/CHANGELOG.md",
    ]
    assert cpvb.changed_plugins(paths) == {"b", "c"}


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo, check=True, capture_output=True)


def _write_plugin(repo: Path, name: str, version: str, body: str = "v1") -> None:
    root = repo / "plugins" / name
    (root / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": name, "version": version}))
    (root / "SKILL.md").write_text(body)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _write_plugin(tmp_path, "alpha", "1.0.0")
    _write_plugin(tmp_path, "beta", "0.1.0")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "base")
    _git(tmp_path, "checkout", "-qb", "feature")
    return tmp_path


def _commit(repo: Path) -> None:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "change")


def test_change_without_bump_fails(repo: Path) -> None:
    (repo / "plugins" / "alpha" / "SKILL.md").write_text("v2")
    _commit(repo)
    errors = cpvb.check("main", cwd=repo)
    assert len(errors) == 1 and "plugins/alpha/" in errors[0]


def test_change_with_bump_passes(repo: Path) -> None:
    _write_plugin(repo, "alpha", "1.1.0", body="v2")
    _commit(repo)
    assert cpvb.check("main", cwd=repo) == []


def test_changelog_only_and_new_plugin_pass(repo: Path) -> None:
    (repo / "plugins" / "beta" / "CHANGELOG.md").write_text("notes")
    _write_plugin(repo, "gamma", "0.1.0")
    _commit(repo)
    assert cpvb.check("main", cwd=repo) == []


def test_move_between_plugins_requires_both_to_bump(repo: Path) -> None:
    (repo / "plugins" / "beta" / "skills").mkdir()
    (repo / "plugins" / "alpha" / "SKILL.md").rename(repo / "plugins" / "beta" / "skills" / "SKILL.md")
    _commit(repo)
    errors = cpvb.check("main", cwd=repo)
    assert len(errors) == 2
    assert any("plugins/alpha/" in e for e in errors) and any("plugins/beta/" in e for e in errors)


def test_valid_to_invalid_version_fails(repo: Path) -> None:
    _write_plugin(repo, "alpha", "latest", body="v2")
    _commit(repo)
    errors = cpvb.check("main", cwd=repo)
    assert len(errors) == 1 and "plugins/alpha/" in errors[0] and "not a valid SemVer" in errors[0]


def test_invalid_to_valid_version_passes(repo: Path) -> None:
    _write_plugin(repo, "alpha", "broken")
    _commit(repo)
    _git(repo, "checkout", "-q", "main")
    _git(repo, "merge", "-q", "feature")
    _git(repo, "checkout", "-q", "feature")
    _write_plugin(repo, "alpha", "1.1.0", body="v2")
    _commit(repo)
    assert cpvb.check("main", cwd=repo) == []
