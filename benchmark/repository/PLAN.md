# Repository pilot

Freeze Requests 2317 from the same Verified dataset as the previous pilot. Run Claude Sonnet in fresh disposable checkouts with baseline, full and compact instructions. Both source edits and reads are available. No test answers in the checkout. Score the resulting change against a local bytes-method regression and unchanged string and POST behavior. Record all attempts and counters. One case per arm is exploratory and does not qualify as the 1.0 holdout.

## v0.7 holdout protocol

Use the test split of [SWE-bench Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified)
at revision `c104f840cc67f8b6eec6f759ebc8b2693d585d4a`. Take the first eligible instance IDs in lexicographic order from
Flask (one), pytest (two), Sphinx (one), and SymPy (two). The pinned split
contains only one Flask case and no Jinja cases. Initial candidates are
`pallets__flask-5014`, `pytest-dev__pytest-10051`,
`pytest-dev__pytest-10081`, `sphinx-doc__sphinx-10323`,
`sympy__sympy-11618`, and `sympy__sympy-12096`. Eligibility
requires a runnable historical environment, a failing baseline on the
dataset's FAIL_TO_PASS checks, and a passing baseline on PASS_TO_PASS.
Record excluded IDs and preflight failures. Lock the resulting manifest
before any model runs. Keep evaluation tests, reference patches, and later
history outside the agent checkout.

Use fresh Claude Sonnet sessions with the same model version, effort, tool
permissions, and 12-turn cap for baseline, compact, and full. Rotate arm order
by task index through baseline/compact/full, compact/full/baseline, and
full/baseline/compact. Evaluate both test groups. Resume transient
infrastructure failures with the same settings and record all attempts.
Never retry to improve a scored model result. Verify subscription billing and
all applicable quotas before launch and between tasks.

Judge verified outcomes first. A candidate with meaningfully better verified
completion or regression prevention may justify higher token use. Report the
quality gains and extra usage together and confirm the gain on a fresh holdout
before changing defaults. When verified quality is comparable, prefer lower
total reported tokens per verified success. Keep subscription and quota limits
in every arm. Missing arms or usage make the corresponding comparison
inconclusive. The six cases are a v0.7 gate. The 1.0 holdout remains separate.

## Locked cases and baseline checks

All six initial candidates passed baseline preflight with SWE-bench 4.1.0
using the published AMD64 instance images. Each target test was observed
failing and all listed compatibility tests were observed passing.

| Case | Target failures | Compatibility passes |
|---|---:|---:|
| pallets__flask-5014 | 1/1 | 59/59 |
| pytest-dev__pytest-10051 | 1/1 | 15/15 |
| pytest-dev__pytest-10081 | 1/1 | 63/63 |
| sphinx-doc__sphinx-10323 | 1/1 | 40/40 |
| sympy__sympy-11618 | 1/1 | 4/4 |
| sympy__sympy-12096 | 1/1 | 43/43 |
