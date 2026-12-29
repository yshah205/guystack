"""Fetch pinned Git objects only. Never check out or execute candidate code."""
import json
from pathlib import Path
import subprocess
import tempfile
import sys

cases = json.loads(Path(__file__).with_name("cases.json").read_text())
for case in cases[1:4]:
    owner, repo = case["pr_url"].split("/")[3:5]
    url = f"https://github.com/review-bench/{owner}_{repo}.git"
    print(case["pr_url"], flush=True)
    with tempfile.TemporaryDirectory() as directory:
        def git(*args):
            return subprocess.check_output(["git", "-C", directory, *args])
        git("init", "--bare", "-q")
        base, head = case["base"], case["head"]
        git("fetch", "-q", "--no-tags", url, base, head)
        start = git("merge-base", base, head).decode().strip()
        diff = ("diff", "--no-ext-diff", "--no-textconv")
        counts = git(*diff, "--numstat", start, head).splitlines()
        actual = [len(counts)] + [sum(int(row.split()[i]) for row in counts) for i in (0, 1)]
        expected = [case[k] for k in ("files_changed", "lines_added", "lines_removed")]
        if actual != expected:
            print(f"Scope mismatch: {actual} vs {expected}")
        print(actual, flush=True)
        if "--diff" in sys.argv:
            sys.stdout.buffer.write(git(*diff, "-U1", start, head))
            sys.stdout.flush()
