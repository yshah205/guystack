# SDLC benchmark: review, bug finding and test writing

Compares a baseline arm (standing user rules only) with a Guystack arm (rules,
`POLICY.md` and `skills/guystack/SKILL.md`, plus the verification guide for
test writing) on Claude Sonnet. Scoring uses Docker test runs and reference
fixes. No model judges another model.

| Track | Agent gets | Tools | Scored by |
|---|---|---|---|
| `review` | An issue, the proposed patch applied in the checkout, and its diff | Read, Grep, Glob | `approve` must match a patch that passes the hidden tests. `request_changes` must match one that fails. False alarms and misses are reported separately. |
| `locate` | An issue and the checkout | Read, Grep, Glob | The named file and function must contain a line the reference fix changes. A class counts only for changes in its body outside any method. |
| `tests` | An issue and the checkout | Read, Edit, Write, Grep, Glob | The agent's test-file diff runs in the SWE-bench image without and with the reference fix. At least one of its tests must fail without and pass with it, and none may fail with the fix. This follows SWT-bench's criterion. |

## Sources

- Cases come from SWE-bench Verified (MIT), with images already used in the
  repository holdout.
- Review patches come from published SWE-bench submissions in
  [SWE-bench/experiments](https://github.com/SWE-bench/experiments), which has
  no license. They are used as local evaluation data only. Patches stay in
  `~/.cache/guystack/sdlc` and are not committed here. Each pair has a passing
  patch and a failing one that keeps every existing test green. Files outside
  the package, such as scratch scripts, are removed from the diff.
  `verify_labels.py` rescores every patch in Docker before it can be used.
- The test-writing criterion follows
  [SWT-bench](https://arxiv.org/abs/2406.12952) (MIT).

These cases are public, so the model may have seen the issues and fixes.
Treat absolute scores as optimistic. The comparison between arms is the
measurement.

## Running

1. `python3 -B benchmark/sdlc/verify_labels.py` rescores review patches. Model free.
2. `python3 -B benchmark/sdlc/check_cases.py` confirms that each reference fix
   maps to a function, the reference tests reproduce the issue, and a trivial
   passing test does not. Model free.
3. `python3 -B benchmark/sdlc/run.py TRACK results.json --max-tokens N --dry-run`
   builds every prompt and checkout without calling Claude.
4. Without `--dry-run`, the runner checks Claude usage with `usage.py`,
   alternates arm order by case and stops before an attempt might exceed the
   cap.
