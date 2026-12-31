import unittest

from benchmark.sdlc import score

PATCH = """diff --git a/pkg/mod.py b/pkg/mod.py
--- a/pkg/mod.py
+++ b/pkg/mod.py
@@ -2,3 +2,3 @@ def first():
     a = 1
-    return a
+    return a + 1

@@ -10,2 +10,3 @@ class Box:
     def size(self):
+        self.check()
         return 0
"""
BASE = """def first():
    a = 1
    return a


def unrelated():
    return 2

class Box:
    def size(self):
        return 0
"""


class ReviewScoreTests(unittest.TestCase):
    def test_final_json_takes_last_valid_object(self):
        text = 'I looked at {"x": 1}. Not json {oops}.\n{"verdict": "approve", "reason": "ok"}'
        self.assertEqual(score.final_json(text), {"verdict": "approve", "reason": "ok"})
        self.assertIsNone(score.final_json("no answer"))

    def test_verdicts_against_labels(self):
        ok = score.score_review({"verdict": "approve"}, "correct")
        self.assertTrue(ok["correct"])
        alarm = score.score_review({"verdict": "request_changes"}, "correct")
        self.assertTrue(alarm["false_alarm"] and not alarm["correct"])
        missed = score.score_review({"verdict": "approve"}, "incorrect")
        self.assertTrue(missed["missed"] and not missed["correct"])
        self.assertTrue(score.score_review({"verdict": "request_changes"}, "incorrect")["correct"])
        self.assertFalse(score.score_review({"verdict": "lgtm"}, "correct")["correct"])
        self.assertFalse(score.score_review(None, "incorrect")["correct"])


class LocateScoreTests(unittest.TestCase):
    def test_class_counts_only_for_changes_outside_its_methods(self):
        patch = "--- a/m.py\n+++ b/m.py\n@@ -2,1 +2,1 @@\n-    x = 1\n+    x = 2\n"
        source = "class C:\n    x = 1\n    def f(self):\n        pass\n"
        hit = score.score_locate({"file": "m.py", "function": "C"}, patch, lambda p: source)
        self.assertTrue(hit["function"])

    def test_changed_lines_use_base_numbering(self):
        # line 3 is replaced; the insertion after base line 10 counts line 10.
        self.assertEqual(score.changed_lines(PATCH), {"pkg/mod.py": {3, 10}})

    def test_file_and_function_must_contain_a_changed_line(self):
        read = lambda path: BASE
        hit = score.score_locate({"file": "pkg/mod.py", "function": "first"}, PATCH, read)
        self.assertEqual((hit["file"], hit["function"]), (True, True))
        method = score.score_locate({"file": "./pkg/mod.py", "function": "Box.size()"}, PATCH, read)
        self.assertTrue(method["function"])
        wrong_fn = score.score_locate({"file": "pkg/mod.py", "function": "unrelated"}, PATCH, read)
        self.assertEqual((wrong_fn["file"], wrong_fn["function"]), (True, False))
        whole_class = score.score_locate({"file": "pkg/mod.py", "function": "Box"}, PATCH, read)
        self.assertFalse(whole_class["function"])
        wrong_file = score.score_locate({"file": "pkg/other.py", "function": "first"}, PATCH, read)
        self.assertFalse(wrong_file["file"])
        self.assertFalse(score.score_locate(None, PATCH, read)["file"])


TEST_DIFF = """--- a/tests/test_mod.py
+++ b/tests/test_mod.py
@@ -2,1 +2,4 @@ def test_existing():
     assert True
+
+def test_new(value):
+    assert value
"""


class TestWritingScoreTests(unittest.TestCase):
    def test_names_come_from_added_lines_not_hunk_context(self):
        after = "def test_existing():\n    assert True\n\ndef test_new(value):\n    assert value\n"
        # The hunk header names test_existing, but no added line is inside it.
        self.assertEqual(score.added_test_names(TEST_DIFF, lambda p: after), {"test_new"})
        self.assertEqual(score.added_test_names(TEST_DIFF), {"test_new"})

    def test_edited_existing_test_counts(self):
        diff = ("--- a/tests/test_mod.py\n+++ b/tests/test_mod.py\n"
                "@@ -1,2 +1,3 @@\n def test_existing():\n+    check()\n     assert True\n")
        after = "def test_existing():\n    check()\n    assert True\n"
        self.assertEqual(score.added_test_names(diff, lambda p: after), {"test_existing"})

    def test_reproduces_when_failing_without_fix_and_passing_with_it(self):
        result = score.score_tests(TEST_DIFF,
                                   {"tests/test_mod.py::test_new[1]": "FAILED",
                                    "tests/test_mod.py::test_existing": "PASSED"},
                                   {"tests/test_mod.py::test_new[1]": "PASSED",
                                    "tests/test_mod.py::test_existing": "PASSED"})
        self.assertTrue(result["success"])
        self.assertEqual(result["reproducing"], ["tests/test_mod.py::test_new[1]"])

    def test_test_that_already_passes_does_not_reproduce(self):
        status = {"test_new": "PASSED", "test_existing": "PASSED"}
        self.assertFalse(score.score_tests(TEST_DIFF, status, status)["success"])

    def test_missing_at_base_counts_as_failing_but_failing_with_fix_breaks(self):
        self.assertTrue(score.score_tests(TEST_DIFF, {}, {"test_new": "PASSED"})["success"])
        broken = score.score_tests(TEST_DIFF, {"test_new[1]": "FAILED", "test_new[2]": "FAILED"},
                                   {"test_new[1]": "PASSED", "test_new[2]": "FAILED"})
        self.assertFalse(broken["success"])
        self.assertEqual(broken["broken_with_fix"], ["test_new[2]"])

    def test_other_tests_are_ignored(self):
        result = score.score_tests(TEST_DIFF, {"test_other": "FAILED"}, {"test_other": "PASSED"})
        self.assertFalse(result["success"])
        self.assertEqual(result["tests_found"], 0)


if __name__ == "__main__":
    unittest.main()
