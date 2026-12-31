"""Score review, bug-finding and test-writing answers without a model judge."""
import ast
import json
import re

PASSED = {"PASSED", "XFAIL"}
FAILED = {"FAILED", "ERROR"}


def final_json(text):
    """Return the last JSON object in a model's final message, or None."""
    for match in reversed(list(re.finditer(r"\{[^{}]*\}", text or ""))):
        try:
            value = json.loads(match[0])
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return None


def score_review(answer, label):
    verdict = (answer or {}).get("verdict")
    if verdict not in ("approve", "request_changes"):
        return {"correct": False, "verdict": verdict, "reason": "no valid verdict"}
    expected = "approve" if label == "correct" else "request_changes"
    return {"correct": verdict == expected, "verdict": verdict,
            "false_alarm": label == "correct" and verdict == "request_changes",
            "missed": label == "incorrect" and verdict == "approve"}


def changed_lines(patch):
    """Map each file to the base-revision line numbers a patch removes or edits
    around. Pure insertions count the line they follow."""
    lines, path, old = {}, None, None
    for line in patch.splitlines():
        if line.startswith("--- "):
            path = line[6:] if line.startswith("--- a/") else None
        elif line.startswith("@@"):
            old = int(re.match(r"@@ -(\d+)", line)[1])
        elif path and old is not None:
            if line.startswith("-"):
                lines.setdefault(path, set()).add(old)
                old += 1
            elif line.startswith("+"):
                lines.setdefault(path, set()).add(max(old - 1, 1))
            elif not line.startswith("\\"):
                old += 1
    return lines


def function_spans(source, classes=False):
    """Return {name: [(start, end), ...]} for functions and methods, or classes."""
    kinds = (ast.ClassDef,) if classes else (ast.FunctionDef, ast.AsyncFunctionDef)
    spans = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, kinds):
            spans.setdefault(node.name, []).append((node.lineno, node.end_lineno))
    return spans


def target_lines(source, lines):
    """Changed lines that fall inside a function. A class name only counts for
    changes in the class body outside any method."""
    functions = [span for spans in function_spans(source).values() for span in spans]
    inside = {line for line in lines if any(a <= line <= b for a, b in functions)}
    return inside, set(lines) - inside


def score_locate(answer, gold_patch, read_base):
    """answer: {"file", "function"}. read_base(path) returns base source text."""
    answer = answer or {}
    gold = changed_lines(gold_patch)
    path = str(answer.get("file") or "").lstrip("./")
    if path not in gold:
        return {"file": False, "function": False, "gold_files": sorted(gold)}
    name = str(answer.get("function") or "").split(".")[-1].split("(")[0].strip()
    try:
        source = read_base(path)
        in_functions, outside = target_lines(source, gold[path])
        hit = any(a <= line <= b for a, b in function_spans(source).get(name, [])
                  for line in in_functions)
        hit = hit or any(a <= line <= b for a, b in function_spans(source, True).get(name, [])
                         for line in outside)
    except (OSError, SyntaxError, ValueError):
        hit = False
    return {"file": True, "function": hit, "gold_files": sorted(gold)}


def added_lines(diff):
    """Map each file to the post-image line numbers a diff adds."""
    lines, path, new = {}, None, None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            new = int(re.search(r"\+(\d+)", line)[1])
        elif path and new is not None:
            if line.startswith("+"):
                lines.setdefault(path, set()).add(new)
                new += 1
            elif not line.startswith(("-", "\\")):
                new += 1
    return lines


def added_test_names(diff, read_new=None):
    """Test functions containing an added line. read_new(path) returns the
    file after the diff. Without it, only newly defined tests count."""
    names = set(re.findall(r"(?m)^\+\s*(?:async\s+)?def\s+(test\w*)", diff))
    if read_new:
        for path, lines in added_lines(diff).items():
            try:
                spans = function_spans(read_new(path))
            except (OSError, SyntaxError, ValueError):
                continue
            names |= {name for name, ranges in spans.items() if name.startswith("test")
                      and any(a <= line <= b for a, b in ranges for line in lines)}
    return names


def _base_name(test_id):
    return re.sub(r"\[.*\]$", "", test_id.split("::")[-1]).split(".")[-1].strip()


def score_tests(diff, base_status, fix_status, read_new=None):
    """A test reproduces the issue if it fails without the fix and passes with
    it. The answer succeeds when at least one does and none of the agent's
    tests fail once the fix is applied."""
    names = added_test_names(diff, read_new)
    mine = {t for t in set(base_status) | set(fix_status) if _base_name(t) in names}
    reproducing = sorted(t for t in mine
                         if base_status.get(t, "FAILED") in FAILED and fix_status.get(t) in PASSED)
    broken = sorted(t for t in mine if fix_status.get(t) not in PASSED)
    return {"success": bool(reproducing) and not broken, "reproducing": reproducing,
            "broken_with_fix": broken, "tests_found": len(mine), "names": sorted(names)}
