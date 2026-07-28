from __future__ import annotations

import json
import re
from pathlib import Path


SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


def read_version(repo_root: Path) -> str:
    path = repo_root / ".codex-plugin" / "plugin.json"
    if not path.is_file():
        return "0.1.0"
    try:
        value = json.loads(path.read_text(encoding="utf-8")).get("version", "0.1.0")
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"invalid plugin manifest: {exc}") from exc
    if not isinstance(value, str) or not SEMVER.fullmatch(value):
        raise RuntimeError(".codex-plugin/plugin.json version must be strict semver")
    return value


def bump_patch(version: str) -> str:
    match = SEMVER.fullmatch(version)
    if not match:
        raise ValueError(f"invalid semver: {version}")
    major, minor, patch = (int(part) for part in match.groups())
    return f"{major}.{minor}.{patch + 1}"
