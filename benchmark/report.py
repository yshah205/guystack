"""Rescore saved anonymous decisions without calling any provider."""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parent
truth = sum(json.loads((root/'labels.json').read_text()), [])


def read(name, arm):
    raw = (root/'results'/f'triage-{name}-{arm}.txt').read_text()
    values = json.loads(re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw))
    if len(values)!=len(truth) or any(type(v)!=int or v not in (0,1) for v in values):
        raise ValueError(name)
    return values


def stats(pred):
    pairs=list(zip(pred,truth))
    return dict(correct=pairs.count((1,1))+pairs.count((0,0)),
                missed=pairs.count((0,1)), false_alarms=pairs.count((1,0)))


def summarize(name):
    a,b=read(name,'base'),read(name,'guided')
    changed=[(x,y,t) for x,y,t in zip(a,b,truth) if x!=y]
    return dict(base=stats(a), guided=stats(b),
                fixed=sum(y==t for x,y,t in changed),
                regressed=sum(x==t for x,y,t in changed))


if __name__=='__main__':
    print(json.dumps({name:summarize(name) for name in ('codex','claude','gemini','grok')}))
