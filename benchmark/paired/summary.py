"""Offline accounting, never starts an agent."""
import json
from pathlib import Path


def total(provider, usage):
    count = usage["input_tokens"] + usage["output_tokens"]
    if provider == "claude":
        count += usage["cache_creation_input_tokens"] + usage["cache_read_input_tokens"]
    return count


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("usage.json").read_text())
    for provider in ("codex", "claude"):
        a, b = (rows[provider+"-"+arm] for arm in ("base", "guided"))
        baseline, guided = (total(provider, row["usage"]) for row in (a, b))
        print(provider, baseline, guided, f"{guided/baseline-1:+.1%}",
              "identical edits" if a["edit_sha256"] == b["edit_sha256"] else "edits differ")
