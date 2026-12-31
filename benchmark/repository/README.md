# Requests repository pilot

Claude Sonnet edited disposable snapshots of [Requests issue 2317](https://github.com/psf/requests/issues/2317) from SWE-bench Verified. The baseline failed the bytes-method check. All three generated patches passed the bytes-method, string-method and POST body checks.

| Arm | Total reported tokens | Elapsed | Checks |
|---|---:|---:|---:|
| Baseline | 22,767 | 8.32 s | 3/3 |
| Compact | 29,493 | 6.83 s | 3/3 |
| Full | 32,629 | 8.24 s | 3/3 |

Compact used 9.6% fewer tokens than full and 29.5% more than baseline. Totals include Claude cache reads and creation. One case per arm with fixed order. The pilot used Claude's project-only settings from earlier baseline isolation testing. Full upstream tests and T3 handoffs remain unverified.

To replay, pass an extracted Verified JSON row for psf__requests-2317 and an output directory to run.py from the Guystack root. The runner allows up to twelve turns per arm. Check allowance, subscription authentication and billing before running. It downloads a public revision and tests in disposable directories. Existing result counters are in results.json.

The separate check_requests_headers.py for issue 1142 passes the upstream patch and rejects an edit that loses the empty POST header. Omit the data argument when exercising that version's empty-body behavior.

## Offline accounting

Run `python3 -B benchmark/repository/summary.py` from the Guystack root to
recompute token costs from the stored pilot. To aggregate more Claude cases, pass
one results file per distinct case, including any incomplete cases. Verified
success requires a passing check and a successful exit. Costs include failed
attempts with reported usage. A missing arm or token counter makes that arm's
aggregate cost unknown. Keep provider and model comparisons separate.

An arm can also contain a chronological array of attempts. The final attempt
determines verified success, and every attempt contributes to cost. Use an empty
array for an arm that never started.

## Holdout preflight

Run `python3 -B benchmark/repository/preflight.py manifest.json` with a
trusted local JSON array. Each case supplies `instance_id`, `checkout`
(a local Git repository), `base_commit` (full hash), `test_patch`, and
`pass_to_pass` and `fail_to_pass` argv arrays. Paths are relative to the
manifest. Use a test command that exits 1 for an assertion failure and
distinguishes collection or environment errors with other exit codes.
Preflight runs the commands in a disposable clone with the test patch applied.
It does not provision historical environments or launch Claude.

For live execution, add `problem_statement` and an `allowed_paths` array of
tracked implementation paths to each case. After confirming subscription
billing and each applicable quota window, run one case with
`python3 -B benchmark/repository/holdout.py manifest.json INSTANCE_ID results.json --max-tokens N`.

The runner checks Claude usage with `usage.py` before it starts and refuses to
run if the billing route is unverified, a reading is stale or missing, or a
window is at 95% or above. At 80% it prints a warning and continues.

`--max-tokens` is required. It caps reported tokens for the invocation, cache
traffic included. Before each later attempt the runner estimates its cost from
the costliest attempt so far and stops if it might exceed the cap. A matched
retry pair needs room for two retries at the first attempt's cost, or neither
runs. Unknown usage stops further attempts. Stopped cases carry
`budget_stopped` and the summary leaves them out of comparisons. The first
attempt is bounded only by the turn cap.
Choose a new output path for each case. The evaluator scores the tracked implementation diff in a fresh checkout.
Edits outside the listed implementation paths are recorded and excluded from
scoring so agent-authored tests cannot change the withheld checks.

For the locked Docker holdout, include the pinned dataset row as `swebench`
in each manifest entry and prepare a shallow local Git checkout at the
row's base commit. The runner sends the proposed diff to SWE-bench 4.1.0,
using its published AMD64 image and its compatibility and target checks.
The dataset row and reference patches stay outside the agent checkout.

## Six-case Claude Sonnet holdout

All 18 scored arms resolved their issue and passed the compatibility checks
in the SWE-bench 4.1.0 AMD64 Docker evaluator.

| Arm | Verified | Reported tokens, scored runs | Tokens per success including discarded attempts |
|---|---:|---:|---:|
| Baseline | 6/6 | 479,223 | 136,658 |
| Compact | 6/6 | 502,722 | 152,373 |
| Full | 6/6 | 543,373 | 161,985 |

The original runner discarded 15 attempts on five cases because the agent
edited files outside the implementation paths. After correcting the runner
to exclude those edits from scoring, all three arms on each affected case
were rerun. The original Flask runs had no such rejection and were retained.
The discarded attempts contribute to cost, but the evaluator did not score
their patches. Usage includes cache reads and writes. This holdout found no
difference in verified quality. The baseline used the fewest reported tokens.

## Matched retry pilot

Add `--compare-retries` to the holdout command. One full-policy attempt runs
first. Only an evaluator-backed failure triggers two fresh attempts, ordinary
and refined, in alternating order by manifest position. Both get the same
failure counts. The refined arm also gets one verification instruction chosen
from the observed failure group. The results retain passing diffs and the
exact refinement. No global instructions are edited. A passing initial attempt
or infrastructure failure does not enter the matched comparison.

Freeze candidates before running. For the first pilot the candidates are
`pytest-dev__pytest-10356`, `sympy__sympy-12419`, and `sympy__sympy-12481`
from the same pinned Verified revision as the six-case holdout. Report the
number eligible for retries and both recovery counts. Charge the shared first
attempt once in actual usage and include it when comparing the cost of either
retry strategy as a standalone workflow.

Summarize the pilot with `python3 -B benchmark/repository/summary.py --retries
RESULTS...`.

The three-case Sonnet pilot passed Docker preflight on all candidates.
Both SymPy first attempts passed. The pytest MRO case triggered a matched
pair. The initial attempt and both retries failed the same target check
while passing all 79 compatibility checks. Ordinary and refined each
recovered 0 of 1 cases. The five model attempts used 632,003 reported
tokens including cache traffic. This pilot verified the retry path and
showed no quality gain from the tested instruction. The feedback exposed
only failure counts, leaving the next experiment to test whether a
reproducible symptom from a public check helps locate the remaining defect.

### Symptom pilot

The case entry can now carry a `public_reproduction` with a script built from
the public issue, plus the wrong output it gave on the original revision and
the expected output. Both retry arms receive the reproduction. Without
compatibility failures, the refined arm's instruction asks the agent to run
the reproduction, trace the wrong output, and recheck one preserved behavior.
The first attempt never sees the reproduction, and neither arm sees withheld
tests.

The same three candidates were rerun on 2026-12-30 after Claude Pro showed
24% session and 10% weekly usage, with no API-key or cloud billing override.
The SymPy permutation first attempt passed. The SymPy matrix first attempt
failed its target check and 25 compatibility checks, though it passed in the
earlier pilot. Both of its retries passed. The pytest first attempt and both
retries again failed the target check while passing every compatibility
check. Ordinary and refined each recovered 1 of 2 cases. Including the shared
first attempt, ordinary used 608,911 reported tokens per recovery and refined
used 790,115. The eight attempts used 1,257,205 tokens including cache
traffic. The reproduction did not resolve the pytest case for either arm, and
the refined instruction showed no quality gain. The retry mode stays opt-in.
