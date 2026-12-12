import argparse
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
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

    def test_layout_mirrors_are_equal(self):
        from scripts.layout import check_layout
        self.assertTrue(check_layout(ROOT))

    def test_layout_drift_is_detected(self):
        from scripts.layout import check_layout
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "skills/skill-sync-publisher/agents").mkdir(parents=True)
            (root / "agents").mkdir()
            (root / "skills/skill-sync-publisher/SKILL.md").write_text("canonical", encoding="utf-8")
            (root / "SKILL.md").write_text("drift", encoding="utf-8")
            (root / "skills/skill-sync-publisher/agents/openai.yaml").write_text("a", encoding="utf-8")
            (root / "agents/openai.yaml").write_text("a", encoding="utf-8")
            import scripts.layout as layout
            original = layout.PAIRS
            layout.PAIRS = ((Path("skills/skill-sync-publisher/SKILL.md"), Path("SKILL.md")), (Path("skills/skill-sync-publisher/agents/openai.yaml"), Path("agents/openai.yaml")))
            try:
                self.assertFalse(check_layout(root))
            finally:
                layout.PAIRS = original

    def test_state_migrates_open_awesome_publication(self):
        from scripts.state import migrate
        data = {"version": 1, "skills": {"x": {"platforms": {"awesome-codex-plugins": {"status": "published", "remoteUrl": "https://github.com/hashgraph-online/awesome-codex-plugins/pull/332"}}}}}
        migrated = migrate(data)
        item = migrated["skills"]["x"]["platforms"]["awesome-codex-plugins"]
        self.assertEqual(item["status"], "submitted")
        self.assertIn("retryable", item)
        self.assertEqual(migrated["version"], 2)

    def test_plugin_manifest_is_single_version_source(self):
        from scripts.versioning import bump_patch, read_version
        self.assertEqual(read_version(ROOT), "0.1.0")
        self.assertEqual(bump_patch("0.1.0"), "0.1.1")

    def test_hol_without_key_is_blocked_as_auth(self):
        from scripts.adapters import hol
        old = os.environ.pop("REGISTRY_BROKER_API_KEY", None)
        try:
            result = hol({"skillDir": str(ROOT), "repoRoot": str(ROOT)}, dry_run=False)
        finally:
            if old is not None:
                os.environ["REGISTRY_BROKER_API_KEY"] = old
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.failure_class, "auth")

    def test_directory_platform_stays_planned(self):
        from scripts.adapters import directory
        result = directory({"gitRemote": "https://github.com/example/demo"}, "skillsmp")
        self.assertEqual(result.status, "planned")
        self.assertNotEqual(result.status, "published")

    def test_preflight_excludes_macos_metadata_from_skill_package_and_hash(self):
        from scripts.preflight import inspect
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            before = inspect(skill)
            (skill / ".DS_Store").write_bytes(b"private desktop metadata")
            after = inspect(skill)
            self.assertNotIn(".DS_Store", after["files"])
            self.assertEqual(before["sourceHash"], after["sourceHash"])

    def test_preflight_excludes_private_file_from_git_file_list(self):
        from scripts.preflight import inspect
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            (skill / ".DS_Store").write_bytes(b"private desktop metadata")
            info = inspect(skill)
            self.assertNotIn(".DS_Store", info["files"])
            self.assertNotIn(".DS_Store", info["gitFiles"])

    def test_sync_rejects_unknown_target_without_writing_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            state = root / "state.json"
            result = self.run_cli(skill, "sync", "--platform", "not-a-platform", state=state)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(state.exists())

    def test_sync_skips_duplicate_source_without_calling_adapter(self):
        import scripts.sync as sync_module
        from scripts.adapters import Result
        from scripts.preflight import inspect
        from scripts.state import save
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            state = root / "state.json"
            os.environ["SKILL_SYNC_STATE"] = str(state)
            try:
                info = inspect(skill)
                save({"version": 2, "skills": {info["sourceKey"]: {"platforms": {"skillsmp": {"choice": "enabled", "status": "published", "sourceHash": info["sourceHash"]}}}}})
                calls = []
                def fake_adapter(*args, **kwargs):
                    calls.append(True)
                    return Result("published", "unexpected call")
                args = argparse.Namespace(skill_dir=str(skill), platform="skillsmp", dry_run=False, yes=True, resume=False, version=None, json=True)
                with mock.patch.dict(sync_module.ADAPTERS, {"skillsmp": fake_adapter}):
                    self.assertEqual(sync_module.cmd_sync(args), 0)
                self.assertEqual(calls, [])
            finally:
                os.environ.pop("SKILL_SYNC_STATE", None)

    def test_sync_persists_success_before_later_platform_failure(self):
        import scripts.sync as sync_module
        from scripts.adapters import Result
        from scripts.preflight import inspect
        from scripts.state import load, save
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = self.make_skill(root)
            state = root / "state.json"
            os.environ["SKILL_SYNC_STATE"] = str(state)
            try:
                info = inspect(skill)
                save({"version": 2, "skills": {info["sourceKey"]: {"platforms": {
                    "skillsmp": {"choice": "enabled"}, "lobehub": {"choice": "enabled"}
                }}}})
                def success(*args, **kwargs):
                    return Result("published", "first target ok")
                def failure(*args, **kwargs):
                    return Result("failed", "second target failed", failure_class="remote")
                args = argparse.Namespace(skill_dir=str(skill), platform="skillsmp,lobehub", dry_run=False, yes=True, resume=False, version=None, json=True)
                with mock.patch.dict(sync_module.ADAPTERS, {"skillsmp": success, "lobehub": failure}):
                    self.assertEqual(sync_module.cmd_sync(args), 1)
                platforms = load()["skills"][info["sourceKey"]]["platforms"]
                self.assertEqual(platforms["skillsmp"]["status"], "published")
                self.assertEqual(platforms["lobehub"]["status"], "failed")
                self.assertEqual(platforms["lobehub"]["failureClass"], "remote")
            finally:
                os.environ.pop("SKILL_SYNC_STATE", None)


if __name__ == "__main__":
    unittest.main()
