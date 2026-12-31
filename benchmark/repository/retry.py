"""Compare matched retries after a verified first-attempt failure."""


def compare_retries(run, prompt, index, save, public_reproduction=None, budget=None):
    attempts = {}
    first = budget.charge(run(prompt)) if budget else run(prompt)
    attempts["first"] = first
    save(attempts)
    status = first.get("tests_status")
    # Only evaluator-backed failures enter the comparison. Retry prompts
    # receive counts, so neither arm sees withheld test names or contents.
    if first["passed"] or not status or first.get("error"):
        return
    target = len(status["FAIL_TO_PASS"]["failure"])
    regressions = len(status["PASS_TO_PASS"]["failure"])
    if not (target or regressions):
        return
    # A pair is only comparable when complete, so estimate both retries from
    # the first attempt and skip the pair rather than run half of it.
    if budget and not budget.allows(2 * (budget.spent or 0)):
        attempts["budget_stopped"] = {"spent": budget.spent, "limit": budget.limit}
        save(attempts)
        return
    feedback = (
        f"An earlier attempt left {target} target checks failing and "
        f"{regressions} compatibility checks failing. Start from this clean checkout."
    )
    instruction = (
        "Before editing, identify a compatibility behavior implicated by the issue "
        "and check that behavior alongside a minimal reproduction of the bug."
        if regressions else
        "Before editing, trace the failing behavior to its caller and derive a minimal "
        "reproduction that reaches that code path. Check it again after editing."
    )
    if public_reproduction:
        script = public_reproduction["script"]
        observed = public_reproduction["observed"]
        expected = public_reproduction["expected"]
        feedback += (
            "\n\nA public-issue reproduction was checked on the original revision. "
            f"Its SYMPTOM line showed {observed!r}. Expected {expected!r}. "
            f"Run this with Python from the repository root.\n\n```python\n{script.rstrip()}\n```"
        )
        if not regressions:
            instruction = (
                "Run the supplied reproduction before editing and trace the wrong output "
                "to the first code path that loses the expected behavior. After editing, "
                "run it again and check one behavior that the fix should preserve."
            )
    prompts = {
        "ordinary": f"{prompt}\n\n{feedback}",
        "refined": f"{prompt}\n\n{feedback}\n\n{instruction}",
    }
    order = ("ordinary", "refined") if index % 2 == 0 else ("refined", "ordinary")
    for arm in order:
        result = run(prompts[arm])
        if budget:
            budget.charge(result)
        if arm == "refined":
            result = {**result, "instruction": instruction}
        attempts[arm] = result
        save(attempts)
