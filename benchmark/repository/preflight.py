"""Check historical fixtures in disposable clones without launching a model."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def clone_case(case, manifest_dir, checkout):
    source = (manifest_dir / case["checkout"]).resolve(strict=True)
    subprocess.run(
        ["git", "clone", "--quiet", "--no-local", "--", str(source), str(checkout)],
        check=True, timeout=120,
    )
    head = subprocess.check_output(
        ["git", "rev-parse", "--verify", case["base_commit"] + "^{commit}"],
        cwd=checkout, text=True, timeout=30,
    ).strip()
    if head != case["base_commit"]:
        raise ValueError("Expected a full base commit hash")
    subprocess.run(
        ["git", "checkout", "--quiet", "--detach", head],
        cwd=checkout, check=True, timeout=30,
    )


def score_case(case, manifest_dir, checkout, regression_exit):
    patch = (manifest_dir / case["test_patch"]).resolve(strict=True)
    subprocess.run(
        ["git", "apply", "--", str(patch)], cwd=checkout, check=True, timeout=30,
    )
    for name, expected in (("pass_to_pass", 0), ("fail_to_pass", regression_exit)):
        args = case[name]
        if not isinstance(args, list) or not args:
            raise ValueError(f"{name} must be a nonempty argv array")
        result = subprocess.run(args, cwd=checkout, timeout=300)
        if result.returncode != expected:
            raise ValueError(f"{name} exited {result.returncode}, expected {expected}")


def check_case(case, manifest_dir):
    with tempfile.TemporaryDirectory() as directory:
        checkout = Path(directory) / "checkout"
        clone_case(case, manifest_dir, checkout)
        score_case(case, manifest_dir, checkout, regression_exit=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Trusted local JSON fixture manifest")
    args = parser.parse_args()
    cases = json.loads(args.manifest.read_text())
    if not cases:
        parser.error("Provide at least one case")
    failures = []
    for case in cases:
        try:
            check_case(case, args.manifest.resolve().parent)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            failures.append(case["instance_id"])
            print(f'{case["instance_id"]}: preflight failed ({error})', flush=True)
        else:
            print(f'{case["instance_id"]}: preflight passed', flush=True)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
