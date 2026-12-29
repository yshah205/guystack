"""Check local skill paths without modifying agent configuration."""
from pathlib import Path

source = (Path(__file__).resolve().parent / "skills/guystack/SKILL.md")
for folder in (".agents", ".claude", ".grok", ".gemini/antigravity"):
    path = Path.home() / folder / "skills/guystack/SKILL.md"
    state = "missing"
    if path.is_file():
        state = "shared" if path.samefile(source) else "separate copy"
    print(folder, state)
