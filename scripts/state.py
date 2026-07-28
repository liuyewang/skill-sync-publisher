from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PLATFORMS = (
    "github",
    "awesome-codex-plugins",
    "hol",
    "skills.sh",
    "skillsmp",
    "lobehub",
    "clawhub",
    "cursor-directory",
)
STATUSES = {"planned", "submitted", "pending_review", "published", "rejected", "blocked", "failed", "skipped", "indexed"}


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def state_path() -> Path:
    override = os.environ.get("SKILL_SYNC_STATE")
    return Path(override).expanduser() if override else Path.home() / ".codex" / "skill-sync" / "state.json"


def load() -> dict[str, Any]:
    path = state_path()
    if not path.exists():
        return {"version": 2, "skills": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"cannot read state file {path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("skills", {}), dict):
        raise RuntimeError(f"invalid state file {path}")
    return migrate(data)


def migrate(data: dict[str, Any]) -> dict[str, Any]:
    data["version"] = max(int(data.get("version", 1)), 2)
    for skill in data.get("skills", {}).values():
        for platform, item in skill.setdefault("platforms", {}).items():
            if not isinstance(item, dict):
                skill["platforms"][platform] = item = {}
            item.setdefault("submissionId", item.get("remoteId"))
            item.setdefault("remoteUrl", item.get("remoteUrl"))
            item.setdefault("remoteState", None)
            item.setdefault("lastCheckedAt", None)
            item.setdefault("lastSourceCommit", item.get("sourceCommit"))
            item.setdefault("lastPublishedVersion", item.get("publishedVersion"))
            item.setdefault("failureClass", None)
            item.setdefault("retryable", item.get("status") in {"failed", "blocked"})
            if platform == "awesome-codex-plugins" and item.get("status") == "published":
                url = str(item.get("remoteUrl") or "")
                if "/pull/" in url or item.get("remoteState") in {"open", "pending", "unknown", None}:
                    item["status"] = "submitted"
    return data


def save(data: dict[str, Any]) -> None:
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="state-", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def get_record(data: dict[str, Any], key: str) -> dict[str, Any]:
    return data.setdefault("skills", {}).setdefault(key, {"platforms": {}})


def update_platform(data: dict[str, Any], key: str, platform: str, **values: Any) -> None:
    record = get_record(data, key)
    record.setdefault("platforms", {}).setdefault(platform, {}).update(values)
