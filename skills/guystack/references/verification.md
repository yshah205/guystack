# Verify the user's outcome

Look for an existing verification guide in the target project. Inspect commands and their dependencies before running them. If no guide exists, say so and use the smallest safe local check. Offer to save a recipe when useful. Only create project files within the requested edit scope.

## Recipe for a new project

1. Record the working directory, prerequisites and disposable input. Avoid production accounts, real personal data and billable calls.
2. Document the launch command, readiness signal, timeout and safe cleanup. For a CLI, record arguments and expected exit status.
3. Drive the real entry point. For a UI, describe actions and visible results. For a CLI, capture output and inspect resulting files. For an API, use a local fixture and verify state after the request.
4. Exercise a failure or boundary case. Run a valid control case to catch fixes that simply disable behavior.
5. Report before and after observations, command or action, expected result and gaps. Redact secrets. If launch fails, distinguish setup failure from a reproduced bug. Clean up only resources created by this run.

Example acceptance check for an export with one row per operation: export A once, retry A, then export B. Count data rows excluding the header after each step. Expect 1, 1, 2. Check row identity too. These are expected values, not measured results.

## Verify Guystack itself

From the Guystack repository root with Python 3.9+ and Git:

    python3 test_evidence.py
    python3 skills/guystack/scripts/evidence.py HEAD --line README.md 1
    python3 skills/guystack/scripts/evidence.py HEAD --line ../outside 1

The fixture runs the actual CLI in a temporary repository. Expect a passing suite, then the committed heading '# Guystack' with status 0, then a path rejection with nonzero status. The last command is intentionally invalid. No application server or provider account is needed.
