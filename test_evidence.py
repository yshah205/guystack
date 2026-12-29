import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "skills/guystack/scripts/evidence.py"


class Evidence(unittest.TestCase):
    def test_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()

            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=Fixture",
                    "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                    "-c", "core.hooksPath=/dev/null", *args], cwd=repo)

            def run(*args, ok=True):
                result = subprocess.run([sys.executable, SCRIPT, *args], cwd=repo,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, ok, result.stderr)
                return result.stdout

            git("init", "-q", "-b", "main")
            git("commit", "--allow-empty", "-qm", "base")
            git("switch", "-qc", "work")
            (repo / "a").write_text("one\ntwo\n")
            (repo.parent / "outside").write_text("PRIVATE")
            (repo / "link").symlink_to("../outside")
            git("add", "a", "link")
            git("commit", "-qm", "change")
            (repo / "a").write_text("dirty")
            before = git("status", "--porcelain")
            self.assertIn("2 files changed", run("main"))
            self.assertIn("'two'", run("main", "--line", "a", "2"))
            self.assertIn("'../outside'", run("main", "--line", "link", "1"))
            for path, number in [("../outside", "1"), ("a", "0"), ("a", "3")]:
                run("main", "--line", path, number, ok=False)
            run("--", "--help", ok=False)
            run("unknown", ok=False)
            self.assertEqual(before, git("status", "--porcelain"))
            self.assertEqual((repo / "a").read_text(), "dirty")


if __name__ == "__main__":
    unittest.main()
