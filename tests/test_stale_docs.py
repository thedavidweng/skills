import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "maintenance/stale-docs-cleanup/scripts/audit_stale_docs.sh"
)


class StaleDocsAuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")

    def env(self, **extra):
        clean = {key: value for key, value in os.environ.items()
                 if key not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")}
        return {**clean, **extra}

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True,
                       env=self.env())

    def put(self, name, data):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def run_audit(self, *args, maximum="80", cwd=None):
        return subprocess.run(
            ["bash", str(SCRIPT), ".", *args], cwd=cwd or self.repo,
            env=self.env(MAX_HITS=maximum), capture_output=True, text=True,
        )

    def test_inventories_bytes_and_nul_safe_paths_from_repo_root(self):
        kept = {"docs/agent instructions.md": "handoff ☃\n".encode(),
                "docs/line\nbreak.md": b"phase 2\n", ".cursor/rules/project.mdc": b"notes\n",
                ".clinerules": b"notes\n", "docs/archive/contract.txt": b"API\nphase 2"}
        for name, data in kept.items():
            self.put(name, data)
        result = self.run_audit("--json", cwd=self.repo / "docs")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual({row["path"]: row["bytes"] for row in report["documents"]},
                         {name: len(data) for name, data in kept.items()})
        self.assertEqual(report["archive_folders"], ["docs/archive"])
        self.assertEqual(report["signals"]["contract-journey"],
                         [{"path": "docs/archive/contract.txt", "line": 2}])

    def test_ignored_nested_dependencies_and_symlinks_are_not_read(self):
        self.put(".gitignore", b"ignore-me.md\n")
        self.put("ignore-me.md", b"phase 2\n")
        self.put("docs/node_modules/dependency/archive/notes.md", b"phase 2\n")
        self.put("other.md", b"ordinary content")
        self.put("tracked.md", b"ordinary content")
        self.git("add", "tracked.md")
        self.put(".gitignore", b"ignore-me.md\ntracked.md\n")
        outside_file = self.root / "outside.md"
        outside_file.write_bytes(b"handoff synthetic-private-marker")
        (self.repo / "external.md").symlink_to(outside_file)
        self.put("replaced/note.md", b"ordinary content")
        self.git("add", "replaced/note.md")
        (self.repo / "replaced/note.md").unlink()
        (self.repo / "replaced").rmdir()
        outside_dir = self.root / "elsewhere"
        outside_dir.mkdir()
        (outside_dir / "note.md").write_bytes(b"handoff synthetic-private-marker")
        (self.repo / "replaced").symlink_to(outside_dir, target_is_directory=True)
        report = json.loads(self.run_audit("--json").stdout)
        self.assertEqual(report["documents"], [{"path": "other.md", "bytes": 16},
                                               {"path": "tracked.md", "bytes": 16}])
        self.assertEqual(report["skipped"], [{"path": "external.md", "reason": "symlink"},
                                             {"path": "replaced/note.md", "reason": "symlink"}])
        self.assertEqual(report["signals"]["plan-era"], [])
        self.assertEqual(report["signals"]["agent-instructions"], [])

    def test_redacts_remotes_and_source_lines_in_both_formats(self):
        self.git("remote", "add", "origin", "https://user:synthetic-secret@github.com/acme/project.git")
        self.git("remote", "add", "upstream", "git@gitlab.com:acme/project.git")
        self.git("remote", "add", "other", "https://not-github.example/github.com/another/repo")
        self.put("notes.md", b"phase 2: synthetic-source-body\nphase 3: more")
        for args in [(), ("--json",)]:
            result = self.run_audit(*args, maximum="1")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("GitHub", result.stdout)
            self.assertIn("GitLab", result.stdout)
            self.assertNotIn("synthetic-secret", result.stdout)
            self.assertNotIn("acme/project", result.stdout)
            self.assertNotIn("synthetic-source-body", result.stdout)
        report = json.loads(self.run_audit("--json", maximum="1").stdout)
        self.assertEqual(report["signals"]["plan-era"], [{"path": "notes.md", "line": 1}])

    def test_tracker_does_not_infer_from_path_or_wrong_hostname(self):
        self.git("remote", "add", "origin", "https://my-github.com.example/github.com/acme/project")
        report = json.loads(self.run_audit("--json").stdout)
        self.assertEqual(report["trackers"], [])

    def test_invalid_max_hits_errors_instead_of_returning_an_empty_report(self):
        result = self.run_audit("--json", maximum="bad")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
