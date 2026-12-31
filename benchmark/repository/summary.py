"""Summarize matched Claude repository runs without starting a model."""
import argparse
import json
from pathlib import Path

ARMS = ("base", "compact", "full")
TOKEN_FIELDS = (
    "input_tokens", "output_tokens", "cache_creation_input_tokens",
    "cache_read_input_tokens",
)


def reported_tokens(row):
    usage = row.get("usage") or {}
    counts = [usage.get(field) for field in TOKEN_FIELDS]
    if all(type(count) is int and count >= 0 for count in counts):
        return sum(counts)
    return None


class TokenBudget:
    """Fail closed: stop launching attempts once the next one might not fit."""

    def __init__(self, limit):
        self.limit = limit
        self.spent = 0
        self.unknown = False

    def charge(self, row):
        count = reported_tokens(row)
        if count is None:
            self.unknown = True
        else:
            self.spent += count
        return row

    def allows(self, estimate):
        return (not self.unknown and estimate is not None
                and self.spent + estimate <= self.limit)


def summarize(cases):
    results = {}
    cases = [case for case in cases if "budget_stopped" not in case]
    for arm in ARMS:
        rows = [case.get(arm, {}) for case in cases]
        attempts = [row if isinstance(row, list) else [row] for row in rows]
        successes = sum(
            bool(group) and group[-1].get("exit") == 0 and group[-1].get("passed") is True
            for group in attempts
        )
        counts = [
            reported_tokens(attempt)
            for group in attempts
            for attempt in (group or [{}])
        ]
        total = None if None in counts else sum(counts)
        results[arm] = (
            successes,
            total,
            total / successes if total is not None and successes else None,
        )
    return results


def show_retries(cases):
    paired = [case for case in cases if {"ordinary", "refined"} <= case.keys()]
    initial_passes = sum(case.get("first", {}).get("passed") is True for case in cases)
    attempts = [case[key] for case in cases
                for key in ("first", "ordinary", "refined") if key in case]
    counts = [reported_tokens(row) for row in attempts]
    actual = "unknown" if None in counts else f"{sum(counts):,}"
    print(f"Initial successes: {initial_passes}/{len(cases)}")
    print(f"Matched retries: {len(paired)}")
    skipped = sum("budget_stopped" in case for case in cases)
    if skipped:
        print(f"Retries skipped by token budget: {skipped}")
    for arm in ("ordinary", "refined"):
        successes = sum(case[arm].get("passed") is True for case in paired)
        costs = [reported_tokens(case[key]) for case in paired for key in ("first", arm)]
        cost = f"{sum(costs) / successes:,.1f}" if successes and None not in costs else "unknown"
        print(f"{arm}: {successes}/{len(paired)} recovered, {cost} tokens per recovery")
    print(f"Actual reported tokens across all attempts: {actual}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "results", nargs="*", type=Path, help="One results.json per distinct matched case"
    )
    parser.add_argument("--retries", action="store_true", help="Summarize matched retry results")
    args = parser.parse_args()
    if args.retries and not args.results:
        parser.error("Supply the retry result files")
    paths = [path.resolve() for path in args.results] or [
        Path(__file__).with_name("results.json")
    ]
    if len(paths) != len(set(paths)):
        parser.error("Give each result file once")
    cases = [json.loads(path.read_text()) for path in paths]
    if args.retries:
        show_retries(cases)
        return
    stopped = sum("budget_stopped" in case for case in cases)
    if stopped:
        print(f"Excluded {stopped} case(s) stopped by the token budget")
    print("Arm       Verified    Total tokens    Tokens/success")
    for arm, (successes, total, per_success) in summarize(cases).items():
        verified = f"{successes}/{len(cases)}"
        total_text = "unknown" if total is None else f"{total:,}"
        per_success_text = "unknown" if per_success is None else f"{per_success:,.1f}"
        print(f"{arm:<10}{verified:<12}{total_text:<16}{per_success_text}")


if __name__ == "__main__":
    main()
