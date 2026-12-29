"""Offline replay. Only run reviewed code equivalent to the bundled references."""
import ast
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
SKIP={("knapsack",10),("levenshtein",4)}
WORKER="""
import json,sys
name,code,cases=json.load(sys.stdin)
scope={}
exec(code,scope)
for args,expected in cases:
    try:
        if scope[name](*args)!=expected: sys.exit(1)
    except Exception:
        sys.exit(1)
"""


def run(name,code,cases):
    try:
        result=subprocess.run([sys.executable,"-I","-S","-c",WORKER],
            input=json.dumps([name,code,cases]),text=True,timeout=3)
        return result.returncode==0
    except subprocess.TimeoutExpired:
        return False


def tree(code):
    body=ast.parse(code).body
    if any(not (isinstance(x,ast.Expr) and isinstance(x.value,ast.Constant)) for x in body[1:]):
        sys.exit("Unexpected extra statements")
    return ast.dump(body[0])


def main():
    outputs={f.stem:json.loads(f.read_text()) for f in (ROOT/"outputs").glob("*.txt")}
    if set(outputs)!={f"{p}-{a}" for p in ("codex","claude","gemini") for a in ("base","guided")}:
        sys.exit("Incomplete response set")
    counts=dict.fromkeys(outputs,0)
    total=0
    for file in sorted((ROOT/"source").glob("*.py")):
        name=file.stem
        original=file.read_text()
        reference=(ROOT/"reference"/file.name).read_text()
        rows=(ROOT/"tests"/(name+".json")).read_text().splitlines()
        cases=[json.loads(row) for i,row in enumerate(rows,1) if (name,i) not in SKIP]
        total+=len(cases)
        if run(name,original,cases) or not run(name,reference,cases):
            sys.exit("Invalid control: "+name)
        for arm,edits in outputs.items():
            lines=original.splitlines()
            old,new=edits[name]
            if lines.count(old)!=1 or len(new.splitlines())!=1:
                continue
            lines[lines.index(old)]=new
            patched="\n".join(lines)
            if tree(patched)!=tree(reference):
                sys.exit("Unreviewed candidate, inspect before execution: "+arm+" "+name)
            counts[arm]+=run(name,patched,cases)
        print(name,len(cases),"checks, controls OK")
    print("Checks per arm:",total,"Upstream skips:",len(SKIP))
    print(counts)


if __name__=="__main__":
    main()
