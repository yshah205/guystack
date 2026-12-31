"""Re-score each selected review patch in Docker so labels do not rest on the
published reports. No model is called."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "repository"))
from holdout import score_docker  # noqa: E402

CACHE = Path.home() / ".cache/guystack"


def verify(entry, cases):
    case = cases[entry["instance_id"]]
    diff = (CACHE / "sdlc" / entry["patch"]).read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        try:
            report = score_docker(case, diff, Path(directory))
        except Exception as error:  # record and keep going; an unscored label is unusable
            return {**entry, "verified": None, "error": str(error)}
    status = {k: len(v["failure"]) for k, v in report["tests_status"].items()}
    return {**entry, "verified": report["resolved"], "failures": status}


def main():
    cases = {c["instance_id"]: c for c in json.loads((CACHE / "cases/manifest.json").read_text())}
    selection = json.loads((CACHE / "sdlc/review-selection.json").read_text())
    # The evaluator names containers by case, so one case's patches run in turn.
    groups = {}
    for entry in selection:
        groups.setdefault(entry["instance_id"], []).append(entry)
    with ThreadPoolExecutor(max_workers=3) as pool:
        done = pool.map(lambda group: [verify(e, cases) for e in group], groups.values())
        rows = [row for group in done for row in group]
    (CACHE / "sdlc/review-verified.json").write_text(json.dumps(rows, indent=1))
    for row in rows:
        agrees = row["verified"] == (row["label"] == "correct")
        print(row["instance_id"], row["label"], "verified" if agrees else "MISMATCH",
              row.get("failures") or row.get("error"))
    return 0 if all(r["verified"] == (r["label"] == "correct") for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
