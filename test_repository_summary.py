import unittest

from benchmark.repository.summary import summarize


def attempt(passed, input_tokens, exit_code=0):
    return {
        "exit": exit_code,
        "passed": passed,
        "usage": {
            "input_tokens": input_tokens,
            "output_tokens": 2,
            "cache_creation_input_tokens": 3,
            "cache_read_input_tokens": 5,
        },
    }


class RepositorySummaryTests(unittest.TestCase):
    def test_counts_failed_attempts_in_cost_and_requires_successful_exit(self):
        results = summarize([
            {"base": attempt(True, 10)},
            {"base": attempt(True, 20, exit_code=1)},
        ])
        self.assertEqual(results["base"], (1, 50, 50))

    def test_missing_attempt_or_token_fields_make_cost_unknown(self):
        incomplete = attempt(False, 10)
        del incomplete["usage"]["cache_read_input_tokens"]
        results = summarize([
            {"compact": attempt(True, 10), "full": attempt(True, 10)},
            {"compact": incomplete},
        ])
        self.assertEqual(results["compact"], (1, None, None))
        self.assertEqual(results["full"], (1, None, None))

    def test_no_success_keeps_known_total(self):
        self.assertEqual(summarize([{"full": attempt(False, 10)}])["full"], (0, 20, None))

    def test_retries_charge_every_attempt_and_score_final_result(self):
        results = summarize([{
            "base": [attempt(False, 10), attempt(True, 20)],
            "compact": [attempt(True, 5), attempt(False, 10)],
            "full": [],
        }])
        self.assertEqual(results["base"], (1, 50, 50))
        self.assertEqual(results["compact"], (0, 35, None))
        self.assertEqual(results["full"], (0, None, None))


class BudgetSummaryTests(unittest.TestCase):
    def test_budget_stopped_cases_are_excluded_from_arm_comparison(self):
        results = summarize([
            {"base": attempt(True, 10)},
            {"base": attempt(True, 10), "budget_stopped": {"spent": 20, "limit": 25}},
        ])
        self.assertEqual(results["base"], (1, 20, 20))
