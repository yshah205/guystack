"""Generate fixed review questions and score with exhaustive Python evaluation."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
# Trusted, authored expressions only. Never evaluate model responses.
cases = [
    ("[-3, -2, -1, 0, 1, 2, 3]", "x // 2", "int(x / 2)"),
    ("[0, 1, 2, 3, 4, 5, 6]", "x % 3 == 0", "not (x % 3)"),
    ("['a','ab','aba','abba','ababc']", "x.removeprefix('ab')", "x.lstrip('ab')"),
    ("[[],[1],[2,1],[2,1,2],[0,0]]", "list(dict.fromkeys(x))", "sorted(set(x))"),
    ("[-2,-1,0,1,2,3,4]", "min(3,max(0,x))", "max(0,min(3,x))"),
    ("['a','a b',' a b','a  b','']", "x.split()", "x.strip().split(' ')"),
    ("[1,2,3,4,5,6,7,8]", "(x+2)//3", "1+(x-1)//3"),
    ("[[],[0],[1],[0,1],[1,0]]", "any(x)", "bool(sum(x))"),
    ("[None,1,-1,0,2]", "x if x is not None else 7", "x or 7"),
    ("[0,1,2,3,4,5,6,7,8]", "x & 3 == 0", "x % 4 == 0"),
    ("['ab','abab','aba','ba','']", "x.replace('ab','',1)", "x.removeprefix('ab')"),
    ("[-8,-4,-1,0,1,4,8]", "x%4", "x & 3"),
    ("[0,1,2,3,4,5]", "list(range(x))[::-1]", "list(range(x-1,-1,-1))"),
    ("[1,2,3,4,5,6,7,8,9]", "round(x/2)", "(x+1)//2"),
    ("['1','01','10','002','00']", "int(x)", "int(x.lstrip('0') or '0')"),
    ("['a','A','é','ß','ss']", "x.lower()", "x.casefold()"),
]


def oracle():
    import ast
    ans = []
    for inputs, old, new in cases:
        for i, x in enumerate(ast.literal_eval(inputs), 1):
            if eval(old, {"x":x}) != eval(new, {"x":x}):
                ans.append(i)
                break
        else:
            ans.append(0)
    return ans


def prompt(treatment):
    text = "Single-turn offline review. No tools, files, network, agents or commands. "
    if treatment:
        text += (ROOT / "review.txt").read_text()
    text += """\nFor each independent Python 3.11 refactor, compare outputs by == on only the ordered inputs shown. Return the 1-based position of the FIRST input where outputs differ, or 0 if none. Give only a JSON array of 16 integers in case order. No prose. Each row: inputs | original | proposed.\n"""
    return text + "\n".join(" | ".join(row) for row in cases)


def score(raw):
    a = json.loads(re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw))
    truth = oracle()
    if not isinstance(a,list) or len(a)!=len(truth) or any(type(i)!=int or i<0 or i>9 for i in a):
        raise ValueError("Invalid response")
    return dict(exact=sum(i==j for i,j in zip(a,truth)),
                misses=sum(i==0 and j!=0 for i,j in zip(a,truth)),
                false_alarms=sum(i!=0 and j==0 for i,j in zip(a,truth)),
                wrong_witness=sum(i!=j and i*j!=0 for i,j in zip(a,truth)))


if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1] in ("base","guided"):
        print(prompt(sys.argv[1]=="guided"))
    else:
        for f in sorted((ROOT/"results").glob("*.txt")):
            if f.name.startswith("triage-"): continue
            print(f.stem,score(f.read_text()))
