"""Run agent-written tests in the SWE-bench image, without and with the reference fix.

The agent's diff replaces the case's test patch, so the evaluator runs exactly
the test files the agent touched. The evaluator skips empty predictions, so the
"without fix" run applies a placeholder file outside the package instead.
"""
import json
from pathlib import Path
import subprocess
import sys

UV = ["uv", "run", "--offline", "--no-project", "--python", "3.12",
      "--with", "swebench==4.1.0", "python"]
PLACEHOLDER = ("diff --git a/guystack_placeholder.txt b/guystack_placeholder.txt\n"
               "new file mode 100644\n--- /dev/null\n+++ b/guystack_placeholder.txt\n"
               "@@ -0,0 +1 @@\n+placeholder\n")
PARSE = r"""
import json, sys
from swebench.harness.grading import get_logs_eval
from swebench.harness.test_spec.test_spec import make_test_spec
instance = json.load(open(sys.argv[1]))
status, ok = get_logs_eval(make_test_spec(instance), sys.argv[2])
if ok and instance["repo"] == "sympy/sympy":
    # SymPy marks the last test of each file with a "[OK]"/"[FAIL]" file
    # summary, which SWE-bench's parser misses. Recover those lines.
    import re
    words = {"ok": "PASSED", "F": "FAILED", "E": "ERROR"}
    for name, word in re.findall(r"(?m)^\s*(test_\w+) (ok|F|E)\s+\[\w+\]\s*$",
                                 open(sys.argv[2]).read()):
        status.setdefault(name, words[word])
print(json.dumps({"applied": ok, "status": status}))
"""


def run_once(instance, model_patch, run_id, directory):
    dataset = directory / f"{run_id}.jsonl"
    predictions = directory / f"{run_id}-pred.jsonl"
    dataset.write_text(json.dumps(instance) + "\n")
    predictions.write_text(json.dumps({"instance_id": instance["instance_id"],
                                       "model_name_or_path": "guystack",
                                       "model_patch": model_patch}) + "\n")
    subprocess.run(UV + ["-m", "swebench.harness.run_evaluation",
                         "--dataset_name", str(dataset), "--predictions_path", str(predictions),
                         "--max_workers", "1", "--run_id", run_id, "--timeout", "360"],
                   cwd=directory, check=True, timeout=600, capture_output=True)
    log = (directory / "logs/run_evaluation" / run_id / "guystack"
           / instance["instance_id"] / "test_output.txt")
    if not log.exists():
        return {"applied": False, "status": {}}
    out = subprocess.run(UV + ["-c", PARSE, str(dataset), str(log)], cwd=directory,
                         check=True, timeout=300, capture_output=True, text=True).stdout
    return json.loads(out.strip().splitlines()[-1])


def evaluate(swebench_row, test_diff, directory):
    instance = {**swebench_row, "test_patch": test_diff,
                "FAIL_TO_PASS": [], "PASS_TO_PASS": []}
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    base = run_once(instance, PLACEHOLDER, "tests-base", directory)
    fix = run_once(instance, swebench_row["patch"], "tests-fix", directory)
    return base, fix


if __name__ == "__main__":
    row = json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(evaluate(row, Path(sys.argv[2]).read_text(), Path(sys.argv[3]))))
