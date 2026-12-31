"""Run one SDLC track (review, locate or tests) for baseline and Guystack arms.

Checks Claude usage first, enforces a total token cap, alternates arm order by
case, and saves every attempt as it finishes. Case data stays in
~/.cache/guystack; nothing from the published submissions is written to the repo.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "benchmark/repository"), str(HERE)]
import usage  # noqa: E402
from preflight import clone_case  # noqa: E402
from summary import TokenBudget, reported_tokens  # noqa: E402
import score  # noqa: E402

CACHE = Path.home() / ".cache/guystack"
ARMS = ("base", "guystack")
TRACKS = ("review", "locate", "tests")
READ_ONLY = "Read,Grep,Glob"
WRITE_TESTS = "Read,Edit,Write,Grep,Glob"
TEST_PATH = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$")

ANSWER = {
    "review": ('End with one line of JSON: {"verdict": "approve" or "request_changes", '
               '"reason": "<one sentence>"}'),
    "locate": ('End with one line of JSON: {"file": "<repository-relative path>", '
               '"function": "<function or method name that must change>"}'),
    "tests": 'End with one line of JSON: {"tests": ["<test function names you added>"]}',
}
TASK = {
    "review": ("Review this pull request. The working tree already contains the proposed "
               "change; the diff is below. Decide whether it correctly fixes the issue "
               "without breaking existing behavior. Do not edit files."),
    "locate": ("Find the defect behind this issue. Do not edit files. Name the single "
               "file and function whose code must change to fix it."),
    "tests": ("Write a regression test for this issue in the project's existing test "
              "files. It must fail on the current code and pass once the issue is "
              "fixed. Do not change non-test code and do not fix the bug."),
}


def command(tools, turns):
    return ["claude", "-p", "--model", "sonnet", "--effort", "medium",
            "--setting-sources", "project", "--strict-mcp-config",
            "--no-session-persistence", "--disable-slash-commands",
            "--tools", tools, "--allowedTools", tools,
            "--output-format", "json", "--max-turns", str(turns)]


def preamble(arm, track):
    rules = (Path.home() / ".claude/CLAUDE.md").read_text().split("<!-- guystack begin -->")[0]
    if arm == "base":
        return rules
    parts = [rules, (ROOT / "POLICY.md").read_text(), (ROOT / "skills/guystack/SKILL.md").read_text()]
    if track == "tests":
        parts.append((ROOT / "skills/guystack/references/verification.md").read_text())
    return "\n\n".join(parts)


def load_cases(track):
    cases = {c["instance_id"]: c for c in json.loads((CACHE / "cases/manifest.json").read_text())}
    if track == "review":
        rows = json.loads((CACHE / "sdlc/review-verified.json").read_text())
        unusable = [r for r in rows if r["verified"] != (r["label"] == "correct")]
        if unusable:
            raise SystemExit(f"{len(unusable)} review label(s) unverified; run verify_labels.py")
        return [(f"{r['instance_id']}--{r['label']}", cases[r["instance_id"]], r) for r in rows]
    selection = json.loads((CACHE / "sdlc/selection.json").read_text())[track]
    return [(cid, cases[cid], None) for cid in selection]


def build_prompt(track, arm, case, entry, checkout):
    clone_case(case, CACHE / "cases", checkout)
    prompt = [preamble(arm, track), TASK[track], "Issue:\n" + case["problem_statement"]]
    if track == "review":
        diff = (CACHE / "sdlc" / entry["patch"]).read_text()
        subprocess.run(["git", "apply", "-"], input=diff, text=True, cwd=checkout,
                       check=True, timeout=30)
        prompt.append("Pull request diff:\n```diff\n" + diff + "\n```")
    prompt.append(ANSWER[track])
    return prompt


def attempt(track, arm, case, entry):
    with tempfile.TemporaryDirectory() as directory:
        checkout = Path(directory) / "repo"
        prompt = build_prompt(track, arm, case, entry, checkout)
        tools, turns = (WRITE_TESTS, 20) if track == "tests" else (READ_ONLY, 15)
        row = {"exit": None, "passed": False}
        start = time.monotonic()
        try:
            result = subprocess.run(command(tools, turns) + ["--", "\n\n".join(prompt)],
                                    cwd=checkout, stdin=subprocess.DEVNULL,
                                    capture_output=True, text=True, timeout=600)
            row["exit"] = result.returncode
            data = json.loads(result.stdout)
            row["usage"] = data.get("usage")
            row["answer"] = score.final_json(data.get("result"))
            if result.returncode or data.get("is_error"):
                row["error"] = "Claude reported an unsuccessful run"
            elif track == "review":
                row["score"] = score.score_review(row["answer"], entry["label"])
                row["passed"] = row["score"]["correct"]
            elif track == "locate":
                base = lambda path: (checkout / path).read_text()
                row["score"] = score.score_locate(row["answer"], case["swebench"]["patch"], base)
                row["passed"] = row["score"]["file"] and row["score"]["function"]
            else:
                row.update(score_written_tests(case, checkout, Path(directory)))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            row["error"] = str(error)
        finally:
            row["seconds"] = round(time.monotonic() - start, 2)
        return row


def score_written_tests(case, checkout, directory):
    subprocess.run(["git", "add", "-A"], cwd=checkout, check=True, timeout=30)
    changed = subprocess.check_output(["git", "diff", "--cached", "--name-only", "-z"],
                                      cwd=checkout, text=True, timeout=30).strip("\0").split("\0")
    tests = [p for p in changed if p and TEST_PATH.search(p)]
    excluded = sorted(set(changed) - set(tests) - {""})
    if not tests:
        return {"excluded_paths": excluded, "error": "No test files changed"}
    diff = subprocess.check_output(["git", "diff", "--cached", "--binary", "--", *tests],
                                   cwd=checkout, text=True, timeout=30)
    from evaluate_tests import evaluate
    base, fix = evaluate(case["swebench"], diff, directory / "eval")
    result = score.score_tests(diff, base["status"], fix["status"],
                               lambda path: (checkout / path).read_text())
    return {"excluded_paths": excluded, "test_diff": diff, "applied": [base["applied"], fix["applied"]],
            "score": result, "passed": result["success"] and base["applied"] and fix["applied"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("track", choices=TRACKS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--max-tokens", type=int, required=True)
    parser.add_argument("--dry-run", action="store_true",
                        help="Build every prompt and checkout without calling Claude")
    args = parser.parse_args(argv)
    if args.dry_run:
        for key, case, entry in load_cases(args.track):
            for arm in ARMS:
                with tempfile.TemporaryDirectory() as directory:
                    prompt = build_prompt(args.track, arm, case, entry, Path(directory) / "repo")
                print(f"{key} {arm}: ~{len(chr(10).join(prompt)) // 4:,} prompt tokens")
        return 0
    report = usage.check("claude", datetime.now(timezone.utc), timedelta(minutes=15))
    print(usage.render(report), flush=True)
    if not report["decision"].eligible:
        parser.exit(1, "sdlc: Claude usage check did not pass\n")
    budget = TokenBudget(args.max_tokens)
    results = {}
    with args.output.open("x") as handle:
        for index, (key, case, entry) in enumerate(load_cases(args.track)):
            results[key] = {}
            for arm in (ARMS if index % 2 == 0 else ARMS[::-1]):
                estimate = max((reported_tokens(r) or 0 for c in results.values()
                                for r in c.values() if isinstance(r, dict) and "exit" in r),
                               default=0)
                if estimate and not budget.allows(estimate):
                    results[key]["budget_stopped"] = {"spent": budget.spent, "limit": budget.limit}
                    break
                results[key][arm] = budget.charge(attempt(args.track, arm, case, entry))
                handle.seek(0)
                json.dump(results, handle, indent=1)
                handle.truncate()
                handle.flush()
                row = results[key][arm]
                print(key, arm, "passed" if row["passed"] else "failed",
                      reported_tokens(row), row.get("error", ""), flush=True)
            if "budget_stopped" in results[key]:
                print("stopped by token budget", results[key]["budget_stopped"], flush=True)
                break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
