# External repair pilot

[QuixBugs](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf), James Koppel, MIT (LICENSE). source, reference and tests are selected files from python_programs, correct_python_programs and json_testcases. Selection frozen in f434329 before inspecting the code. See PLAN.md.

GPT-6.3 Astra Low, Claude Sonnet and Gemini Helium Low each solved 6/6 with and without Guystack 9e867dc. All arms matched the published function ASTs. Original functions failed at least one check or timed out and all references passed. Grok skipped at 94.37%. No claims about broader agent performance.

Protocol deviations: two guided CLI attempts produced no output because of argument handling. They were rerun with an explicit end-of-options marker, so the successful Claude guided run followed its baseline. The preregistered all-example endpoint is incomplete. As in upstream python_testcases/test_knapsack.py and test_levenshtein.py we omitted knapsack row 10 and levenshtein row 4 for resource cost. The secondary score covers 43 of 45 examples. We did not discard any tasks.

Run python3 benchmark/repair/score.py to replay. Each function gets three seconds per suite. Candidate edits are data. The runner stops for manual inspection if a new function differs structurally from its reference. Matching the reference is an execution safeguard for these saved results, not a correctness metric. Tests are scored by actual outputs. No model calls. The examples in the buggy source remain visible. Public tasks may be memorized and no independent evaluator supervised this pilot.
