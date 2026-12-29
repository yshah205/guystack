"""Exercise the real CLI with a clean branch, then mixed local work."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parent / "skills/guystack/scripts/evidence.py"


class Scope(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.git("init", "-q", "-b", "main")
        (self.root / "tracked").write_text("original")
        self.git("add", "tracked")
        self.git("commit", "-qm", "base")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Test",
            "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
            "-c", "core.hooksPath=/dev/null", *args], cwd=self.root)

    def report(self):
        return subprocess.check_output([sys.executable, CLI, "main"],
            cwd=self.root, text=True)

    def test_clean(self):
        self.assertIn("Local changes: none", self.report())

    def test_mixed(self):
        (self.root / "tracked").write_text("staged")
        self.git("add", "tracked")
        (self.root / "tracked").write_text("PRIVATE_WORKTREE_CONTENT")
        (self.root / "new\nfile").write_text("PRIVATE_UNTRACKED_CONTENT")
        before = self.git("status", "--porcelain", "-z")
        result = self.report()
        self.assertIn("Staged (1)", result)
        self.assertIn("Unstaged (1)", result)
        self.assertIn("Untracked (1)", result)
        self.assertIn(r"new\nfile", result)
        self.assertNotIn("PRIVATE", result)
        self.assertEqual(before, self.git("status", "--porcelain", "-z"))

    def test_unmerged(self):
        self.git("switch", "-qc", "side")
        (self.root / "tracked").write_text("side")
        self.git("commit", "-qam", "side")
        self.git("switch", "-q", "main")
        (self.root / "tracked").write_text("main")
        self.git("commit", "-qam", "main")
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("merge", "side")
        self.assertIn("Conflicted (1)", self.report())


if __name__ == "__main__":
    unittest.main()
