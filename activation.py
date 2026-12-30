"""Install or remove only Guystack's managed section in user instruction files."""
import argparse
import os
from pathlib import Path
import tempfile

FILES = dict(codex=".codex/AGENTS.md", claude=".claude/CLAUDE.md",
             gemini=".gemini/GEMINI.md", grok=".grok/GROK.md")
START = b"<!-- guystack begin -->"
END = b"<!-- guystack end -->"
BLOCK = b"\n"+START+b"\n"+Path(__file__).with_name("POLICY.md").read_bytes()+END+b"\n"


def change(path, mode):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected existing regular file: {path}")
    raw = path.read_bytes()
    if raw.count(START)!=raw.count(END) or raw.count(START)>1:
        raise ValueError("Duplicate or partial policy")
    if START in raw and BLOCK not in raw:
        raise ValueError("Policy changed locally or version differs. Compare before replacing.")
    if mode=="status":
        return "installed" if BLOCK in raw else "absent"
    new = raw.replace(BLOCK,b"")
    if mode=="install":
        if b"95%" not in new or b"80%" not in new or b"subscription-based" not in new:
            raise ValueError("Review missing spending rules first")
        new += BLOCK
    if raw==new:
        return "unchanged"
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(new)
    try:
        tmp.chmod(path.stat().st_mode & 0o777)
        if path.read_bytes()!=raw:
            raise ValueError("Concurrent edit")
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
    return "updated"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["status","install","remove"])
    parser.add_argument("providers",nargs="*")
    args=parser.parse_args()
    if args.mode!="status" and not args.providers:
        parser.error("Specify providers explicitly")
    for name in args.providers or FILES:
        if name not in FILES:
            parser.error("Unknown provider")
        print(name,change(Path.home()/FILES[name],args.mode))
