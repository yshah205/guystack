from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

import handoff

NOW = datetime(2026, 12, 30, 7, 0, tzinfo=timezone.utc)
FIELDS = {"goal": "Ship the usage check", "next": "Run the tests",
          "built": ["usage.py"], "verified": ["37 tests pass"],
          "running": ["holdout run, log in /tmp/run.log"]}


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.repo = base / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        (self.repo / "a.txt").write_text("a\n")
        self.git("add", "a.txt")
        self.commit("base")
        patcher = mock.patch.object(handoff, "HANDOFFS", base / "notes")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def commit(self, message):
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", message)

    def run_cli(self, argv, stdin="", now=NOW):
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            code = handoff.main(argv + ["--folder", str(self.repo)],
                                stdin=io.StringIO(stdin), now=now)
        return code, out.getvalue()

    def write(self, fields=FIELDS):
        return self.run_cli(["write", "--provider", "codex", "--no-usage"], json.dumps(fields))

    def test_note_records_status_sections_and_git_state(self):
        (self.repo / "b.txt").write_text("b\n")
        code, out = self.write()
        self.assertEqual(code, 0)
        text = Path(out.strip()).read_text()
        for expected in ("# Handoff from codex", "## Goal", "Ship the usage check",
                         "## Built, not verified", "- usage.py", "## Verified",
                         "## Still running", "?? b.txt", "1 changed or untracked"):
            self.assertIn(expected, text)
        self.assertNotIn("## Planned", text)
        self.assertFalse(str(Path(out.strip())).startswith(str(self.repo)))

    def test_show_without_drift_reports_only_age(self):
        self.write()
        code, out = self.run_cli(["show"], now=NOW + timedelta(minutes=5))
        self.assertEqual(code, 0)
        self.assertIn("! Note is 5 min old.", out)
        self.assertNotIn("HEAD moved", out)
        self.assertNotIn("differ", out)

    def test_show_flags_new_changes_and_moved_head(self):
        self.write()
        (self.repo / "a.txt").write_text("changed\n")
        _, out = self.run_cli(["show"])
        self.assertIn("Working-tree changes differ", out)
        self.git("add", "a.txt")
        self.commit("next")
        _, out = self.run_cli(["show"])
        self.assertIn("HEAD moved", out)

    def test_show_flags_further_edits_to_a_modified_file(self):
        (self.repo / "a.txt").write_text("first edit\n")
        self.write()
        (self.repo / "a.txt").write_text("second edit\n")
        _, out = self.run_cli(["show"])
        self.assertIn("Working-tree changes differ", out)

    def test_rejects_missing_or_malformed_fields(self):
        for bad in ({"goal": "x"}, {"goal": "x", "next": " "},
                    {**FIELDS, "built": "not a list"}, {**FIELDS, "extra": []}, []):
            with self.subTest(bad=bad), self.assertRaises(SystemExit) as raised, \
                 mock.patch("sys.stderr", io.StringIO()):
                self.write(bad)
            self.assertEqual(raised.exception.code, 2)
        self.assertEqual(self.run_cli(["show"])[0], 1)

    def test_previous_note_is_kept(self):
        self.write()
        self.write({**FIELDS, "goal": "Second goal"})
        path = handoff.note_path(self.repo)
        self.assertIn("Second goal", path.read_text())
        self.assertIn("Ship the usage check", path.with_suffix(".prev.md").read_text())

    def test_folders_with_the_same_name_get_separate_notes(self):
        other = Path(self.tmp.name) / "elsewhere" / "repo"
        self.assertNotEqual(handoff.note_path(self.repo), handoff.note_path(other))

    def test_non_git_folder_still_writes(self):
        plain = Path(self.tmp.name) / "plain"
        plain.mkdir()
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            handoff.main(["write", "--provider", "claude", "--no-usage", "--folder", str(plain)],
                         stdin=io.StringIO(json.dumps(FIELDS)), now=NOW)
        self.assertNotIn("## Git", Path(out.getvalue().strip()).read_text())


if __name__ == "__main__":
    unittest.main()
