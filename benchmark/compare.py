"""Compare frozen baseline, 0.3 and 0.4 without calling providers."""
import json
from report import read, stats, root, truth

for name in ("codex","claude","gemini","grok"):
    p=root/"v04"/(name+".txt")
    if not p.exists():
        print(name,"missing")
        continue
    values=json.loads(p.read_text().strip().removeprefix("```json").strip().strip("`"))
    if len(values)!=len(truth) or any(type(v)!=int or v not in (0,1) for v in values):
        raise ValueError(name)
    print(name,"baseline",stats(read(name,"base"))["correct"],
          "v0.3",stats(read(name,"guided"))["correct"],"v0.4",stats(values))
