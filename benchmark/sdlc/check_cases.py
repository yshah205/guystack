"""Model-free checks that each locate and tests case can be scored.

locate: the reference fix must land inside a named function in the base file.
tests:  the reference tests must reproduce the issue, and a trivial always-passing
        test must not.
"""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "benchmark/repository"), str(HERE)]
from preflight import clone_case  # noqa: E402
import score  # noqa: E402
from evaluate_tests import evaluate  # noqa: E402

CACHE = Path.home() / ".cache/guystack"


def gold_answers(case, checkout):
    """Every (file, function) pair that contains a line the reference fix changes."""
    answers = []
    for path, lines in score.changed_lines(case["swebench"]["patch"]).items():
        source = (checkout / path).read_text()
        inside, outside = score.target_lines(source, lines)
        names = {name for name, ranges in score.function_spans(source).items()
                 if any(a <= line <= b for a, b in ranges for line in inside)}
        names |= {name for name, ranges in score.function_spans(source, True).items()
                  if any(a <= line <= b for a, b in ranges for line in outside)}
        answers += [(path, name) for name in sorted(names)]
    return answers


def trivial_test(case):
    """A passing test appended to the first file the reference test patch touches."""
    path = re.search(r"(?m)^\+\+\+ b/(\S+)", case["swebench"]["test_patch"])[1]
    return path, "\n\ndef test_guystack_trivial():\n    assert True\n"


def main():
    cases = {c["instance_id"]: c for c in json.loads((CACHE / "cases/manifest.json").read_text())}
    selection = json.loads((CACHE / "sdlc/selection.json").read_text())
    report, ok = {}, True
    for cid in selection["locate"]:
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory) / "repo"
            clone_case(cases[cid], CACHE / "cases", checkout)
            answers = gold_answers(cases[cid], checkout)
        good = bool(answers) and all(
            score.score_locate({"file": f, "function": n}, cases[cid]["swebench"]["patch"],
                               lambda p, c=cases[cid]: _base_text(c, p))["function"]
            for f, n in answers)
        report.setdefault(cid, {})["locate"] = {"answers": answers, "ok": good}
        ok &= good
        print(cid, "locate", answers, "ok" if good else "FAIL", flush=True)
    for cid in selection["tests"]:
        case = cases[cid]
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory) / "repo"
            clone_case(case, CACHE / "cases", checkout)
            subprocess.run(["git", "apply", "-"], input=case["swebench"]["test_patch"],
                           text=True, cwd=checkout, check=True)
            gold = score.score_tests(case["swebench"]["test_patch"],
                                     *[r["status"] for r in evaluate(case["swebench"],
                                       case["swebench"]["test_patch"], Path(directory) / "gold")],
                                     lambda p: (checkout / p).read_text())
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory) / "repo"
            clone_case(case, CACHE / "cases", checkout)
            path, body = trivial_test(case)
            with (checkout / path).open("a") as handle:
                handle.write(body)
            diff = subprocess.check_output(["git", "diff", "--", path], cwd=checkout, text=True)
            trivial = score.score_tests(diff, *[r["status"] for r in evaluate(
                case["swebench"], diff, Path(directory) / "trivial")],
                lambda p: (checkout / p).read_text())
        good = gold["success"] and not trivial["success"] and trivial["tests_found"] == 1
        report.setdefault(cid, {})["tests"] = {"gold": gold, "trivial": trivial, "ok": good}
        ok &= good
        print(cid, "tests gold", gold["reproducing"], "trivial", trivial["success"],
              "ok" if good else "FAIL", flush=True)
    (CACHE / "sdlc/preflight.json").write_text(json.dumps(report, indent=1))
    return 0 if ok else 1


def _base_text(case, path):
    return subprocess.check_output(
        ["git", "show", f"{case['base_commit']}:{path}"],
        cwd=(CACHE / "cases" / case["checkout"]), text=True)


if __name__ == "__main__":
    raise SystemExit(main())
