import unittest

from benchmark.repository.retry import compare_retries


class RetryTests(unittest.TestCase):
    def test_matched_feedback_and_counterbalanced_order(self):
        calls = []
        saved = []
        first = {
            "passed": False,
            "tests_status": {
                "FAIL_TO_PASS": {"failure": ["withheld target"]},
                "PASS_TO_PASS": {"failure": ["withheld compatibility"]},
            },
        }

        def run(prompt):
            calls.append(prompt)
            return first if len(calls) == 1 else {"passed": True}

        compare_retries(
            run, "Task", 1, lambda rows: saved.append(dict(rows)),
            {"script": "print('public')", "observed": "wrong", "expected": "right"},
        )
        self.assertEqual(list(saved[-1]), ["first", "refined", "ordinary"])
        self.assertTrue(calls[1].startswith(calls[2] + "\n\n"))
        self.assertNotIn("withheld", "".join(calls))
        self.assertNotIn("print('public')", calls[0])
        self.assertIn("print('public')", calls[1])
        self.assertIn("print('public')", calls[2])

    def test_no_retry_after_pass_or_infrastructure_error(self):
        for first in ({"passed": True}, {"passed": False, "error": "timeout"}):
            with self.subTest(first=first):
                saved = []
                compare_retries(lambda _: first, "Task", 0, lambda rows: saved.append(dict(rows)))
                self.assertEqual(saved, [{"first": first}])


class RetryBudgetTests(unittest.TestCase):
    failed = {
        "passed": False,
        "usage": {"input_tokens": 100, "output_tokens": 0,
                  "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0},
        "tests_status": {"FAIL_TO_PASS": {"failure": ["t"]},
                         "PASS_TO_PASS": {"failure": []}},
    }

    def run_with(self, limit, first=None):
        from benchmark.repository.summary import TokenBudget
        calls, saved = [], []

        def run(prompt):
            calls.append(prompt)
            return first or self.failed

        budget = TokenBudget(limit)
        compare_retries(run, "Task", 0, lambda rows: saved.append(dict(rows)), budget=budget)
        return calls, saved[-1], budget

    def test_runs_pair_when_both_retries_fit(self):
        calls, rows, budget = self.run_with(300)
        self.assertEqual(len(calls), 3)
        self.assertEqual(budget.spent, 300)
        self.assertNotIn("budget_stopped", rows)

    def test_skips_whole_pair_when_it_might_not_fit(self):
        calls, rows, budget = self.run_with(299)
        self.assertEqual(len(calls), 1)
        self.assertEqual(rows["budget_stopped"], {"spent": 100, "limit": 299})

    def test_unknown_usage_fails_closed(self):
        unknown = {**self.failed, "usage": None}
        calls, rows, _ = self.run_with(10**9, unknown)
        self.assertEqual(len(calls), 1)
        self.assertIn("budget_stopped", rows)
