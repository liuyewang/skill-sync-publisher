from __future__ import annotations

import shutil
from pathlib import Path


PAIRS = (
    (Path("skills/skill-sync-publisher/SKILL.md"), Path("SKILL.md")),
    (Path("skills/skill-sync-publisher/agents/openai.yaml"), Path("agents/openai.yaml")),
)


def layout_status(repo_root: Path) -> list[dict[str, str | bool]]:
    rows = []
    for canonical_rel, mirror_rel in PAIRS:
        canonical = repo_root / canonical_rel
        mirror = repo_root / mirror_rel
        equal = canonical.is_file() and mirror.is_file() and canonical.read_bytes() == mirror.read_bytes()
        rows.append({"canonical": str(canonical_rel), "mirror": str(mirror_rel), "equal": equal})
    return rows


def check_layout(repo_root: Path) -> bool:
    return all(bool(row["equal"]) for row in layout_status(repo_root))


def write_layout(repo_root: Path) -> None:
    for canonical_rel, mirror_rel in PAIRS:
        canonical = repo_root / canonical_rel
        mirror = repo_root / mirror_rel
        if not canonical.is_file():
            raise RuntimeError(f"missing canonical skill file: {canonical_rel}")
        mirror.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(canonical, mirror)
