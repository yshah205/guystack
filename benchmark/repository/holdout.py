"""Run one preflighted holdout case after a fresh subscription quota check."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from retry import compare_retries
from preflight import check_case, clone_case, score_case
from summary import TokenBudget, reported_tokens

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import usage  # noqa: E402
ARMS = ("base", "compact", "full")
COMMAND = [
    "claude", "-p", "--model", "sonnet", "--effort", "medium",
    "--setting-sources", "project", "--strict-mcp-config",
    "--no-session-persistence", "--disable-slash-commands",
    "--tools", "Read,Edit,Grep,Glob", "--allowedTools", "Read,Edit,Grep,Glob",
    "--output-format", "json", "--max-turns", "12",
]


def score_docker(case, diff, directory):
    dataset = directory / "case.jsonl"
    predictions = directory / "predictions.jsonl"
    dataset.write_text(json.dumps(case["swebench"]) + "\n")
    predictions.write_text(json.dumps({
        "instance_id": case["instance_id"],
        "model_name_or_path": "guystack",
        "model_patch": diff.decode("utf-8"),
    }) + "\n")
    subprocess.run([
        "uv", "run", "--offline", "--no-project", "--python", "3.12",
        "--with", "swebench==4.1.0", "python", "-m",
        "swebench.harness.run_evaluation", "--dataset_name", str(dataset),
        "--predictions_path", str(predictions), "--max_workers", "1",
        "--run_id", "score", "--timeout", "360",
    ], cwd=directory, check=True, timeout=480)
    path = (directory / "logs/run_evaluation/score/guystack"
            / case["instance_id"] / "report.json")
    return json.loads(path.read_text())[case["instance_id"]]


def run_arm(case, manifest_dir, prompt, keep_patch=False):
    with tempfile.TemporaryDirectory() as directory:
        checkout = Path(directory) / "agent"
        clone_case(case, manifest_dir, checkout)
        row = {"exit": None, "passed": False}
        start = time.monotonic()
        try:
            result = subprocess.run(
                COMMAND + ["--", prompt], cwd=checkout, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=180,
            )
            row["exit"] = result.returncode
            data = json.loads(result.stdout)
            row["usage"] = data.get("usage")
            if result.returncode or data.get("is_error"):
                row["error"] = "Claude reported an unsuccessful run"
                return row
            changed = subprocess.check_output(
                ["git", "diff", "--name-only", "-z", "HEAD"], cwd=checkout,
                text=True, timeout=30,
            ).strip("\0").split("\0")
            allowed = set(case["allowed_paths"])
            implementation = [path for path in changed if path in allowed]
            row["excluded_paths"] = sorted(set(changed) - allowed - {""})
            if not implementation:
                raise ValueError("No changes in the frozen implementation paths")
            diff = subprocess.check_output(
                ["git", "--literal-pathspecs", "diff", "--binary", "HEAD", "--",
                 *implementation], cwd=checkout, timeout=30,
            )
            if not diff:
                raise ValueError("No implementation changes")
            if "swebench" in case:
                report = score_docker(case, diff, Path(directory))
                row["passed"] = report["resolved"]
                row["tests_status"] = report["tests_status"]
                if row["passed"] and keep_patch:
                    row["verified_patch"] = diff.decode("utf-8")
                return row
            scoring = Path(directory) / "scoring"
            clone_case(case, manifest_dir, scoring)
            subprocess.run(
                ["git", "apply", "--"], input=diff, cwd=scoring, check=True, timeout=30,
            )
            score_case(case, manifest_dir, scoring, regression_exit=0)
            row["passed"] = True
            if keep_patch:
                row["verified_patch"] = diff.decode("utf-8")
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            row["error"] = str(error)
        finally:
            row["seconds"] = round(time.monotonic() - start, 2)
        return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("instance_id")
    parser.add_argument("output", type=Path)
    parser.add_argument("--compare-retries", action="store_true",
                        help="Run matched retries only after a scored first-attempt failure")
    parser.add_argument("--max-tokens", type=int, required=True,
                        help="Stop launching attempts once reported tokens, "
                             "including cache traffic, might exceed this total")
    args = parser.parse_args()
    if args.max_tokens <= 0:
        parser.error("--max-tokens must be positive")
    report = usage.check("claude", datetime.now(timezone.utc), timedelta(minutes=15))
    print(usage.render(report), flush=True)
    if not report["decision"].eligible:
        parser.exit(1, "holdout: Claude usage check did not pass\n")
    manifest = args.manifest.resolve()
    cases = json.loads(manifest.read_text())
    matches = [(index, case) for index, case in enumerate(cases)
               if case["instance_id"] == args.instance_id]
    if len(matches) != 1:
        parser.error("Expected one matching case")
    index, case = matches[0]
    if "swebench" not in case:
        check_case(case, manifest.parent)
    rules = (Path.home() / ".claude/CLAUDE.md").read_text().split("<!-- guystack begin -->")[0]
    policies = {
        "base": "",
        "compact": (ROOT / "benchmark/paired/compact/POLICY.md").read_text(),
        "full": (ROOT / "POLICY.md").read_text(),
    }
    budget = TokenBudget(args.max_tokens)
    start = index % len(ARMS)
    rows = {}
    with args.output.open("x") as handle:
        def save(results):
            handle.seek(0)
            json.dump(results, handle, indent=2)
            handle.truncate()
            handle.flush()

        if args.compare_retries:
            prompt = "\n\n".join((
                rules, policies["full"], "Fix the issue in this checkout. Preserve compatibility.",
                case["problem_statement"],
            ))
            compare_retries(
                lambda instruction: run_arm(case, manifest.parent, instruction, keep_patch=True),
                prompt, index, save, case.get("public_reproduction"), budget,
            )
            return 0
        for arm in ARMS[start:] + ARMS[:start]:
            # Estimate the next arm from the costliest one so far. An
            # incomplete case is marked so the summary leaves it out.
            estimate = max((reported_tokens(row) or 0 for row in rows.values()), default=0)
            if rows and not budget.allows(estimate):
                rows["budget_stopped"] = {"spent": budget.spent, "limit": budget.limit}
                save(rows)
                print("stopped by token budget", rows["budget_stopped"], flush=True)
                break
            prompt = "\n\n".join((
                rules, policies[arm],
                "Fix the issue in this checkout. Preserve compatibility.",
                case["problem_statement"],
            ))
            rows[arm] = budget.charge(run_arm(case, manifest.parent, prompt))
            save(rows)
            print(arm, rows[arm], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
