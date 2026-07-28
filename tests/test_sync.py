import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "sync.py"


class SyncCliTests(unittest.TestCase):
    def run_cli(self, skill: Path, *args: str, state: Path) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["SKILL_SYNC_STATE"] = str(state)
        return subprocess.run([sys.executable, str(CLI), *args, str(skill)], text=True, capture_output=True, env=env, check=False)

    def make_skill(self, root: Path, text: str = "---\nname: demo-skill\ndescription: A demo skill\n---\n\n# Demo\n") -> Path:
        skill = root / "demo-skill"
        skill.mkdir()
        (skill / "SKILL.md").write_text(text, encoding="utf-8")
        return skill

    def test_preflight_accepts_valid_skill_and_hashes_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            result = self.run_cli(skill, "preflight", state=root / "state.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["status"], "ready")
            self.assertTrue(data["sourceHash"].startswith("sha256:"))

    def test_preflight_blocks_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            (skill / ".env").write_text("API_TOKEN=secret\n", encoding="utf-8")
            result = self.run_cli(skill, "preflight", state=root / "state.json")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("sensitive filename", result.stdout)

    def test_dry_run_does_not_prompt_or_write_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            state = root / "state.json"
            result = self.run_cli(skill, "sync", "--dry-run", state=state)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(state.exists())
            self.assertIn("skipped (deferred)", result.stdout)

    def test_invalid_frontmatter_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root, "# no frontmatter\n")
            result = self.run_cli(skill, "preflight", state=root / "state.json")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("frontmatter", result.stdout)

    def test_init_persists_platform_slots_without_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            state = root / "state.json"
            result = self.run_cli(skill, "init", state=state)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(state.read_text(encoding="utf-8"))
            record = next(iter(data["skills"].values()))
            self.assertEqual(set(record["platforms"]), {"github", "awesome-codex-plugins", "hol", "skills.sh", "skillsmp", "lobehub", "clawhub", "cursor-directory"})
            self.assertNotIn("token", state.read_text(encoding="utf-8").lower())

    def test_repository_root_is_a_valid_single_skill_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".git").mkdir()
            (root / "SKILL.md").write_text("---\nname: root-skill\ndescription: Root skill\n---\n", encoding="utf-8")
            # This test models a repository-root target without requiring git config.
            from scripts.preflight import inspect
            info = inspect(root)
            self.assertEqual(info["status"], "ready")
            self.assertEqual(info["unrelatedGitChanges"], [])

    def test_clean_github_source_is_not_an_empty_commit(self):
        from scripts.adapters import github
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            info = {
                "repoRoot": str(root),
                "skillDir": str(skill),
                "gitRemote": "https://github.com/example/demo.git",
                "gitBranch": "main",
                "gitStatus": "",
                "unrelatedGitChanges": [],
                "name": "demo-skill",
            }
            result = github(info, dry_run=True, yes=True)
            self.assertEqual(result.status, "planned")


if __name__ == "__main__":
    unittest.main()
