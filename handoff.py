"""Write or read a handoff note so another agent can resume interrupted work.

The writing agent supplies what only it knows as JSON on stdin:
  {"goal": "...", "next": "...",
   "planned": [...], "built": [...], "verified": [...],
   "running": [...], "risks": [...]}
goal and next are required. The script adds the time, provider, folder, Git
state and, unless --no-usage is given, the provider's usage check. Notes live
outside the repository in ~/.guystack/handoffs, one per folder; the previous
note is kept as .prev.md.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HANDOFFS = Path.home() / ".guystack/handoffs"
LISTS = ("planned", "built", "verified", "running", "risks")
HEADINGS = {"planned": "Planned, not built", "built": "Built, not verified",
            "verified": "Verified", "running": "Still running",
            "risks": "Risks and unverified claims"}
PROVIDERS = ("claude", "codex", "gemini")


def note_path(folder, root=None):
    root = root or HANDOFFS
    folder = Path(folder).resolve()
    slug = re.sub(r"[^A-Za-z0-9]+", "-", folder.name).strip("-") or "root"
    digest = hashlib.sha256(str(folder).encode()).hexdigest()[:10]
    return root / f"{slug}-{digest}.md"


def git_state(folder):
    def git(*args):
        result = subprocess.run(["git", *args], cwd=folder, capture_output=True,
                                text=True, timeout=20)
        return result.stdout.strip() if result.returncode == 0 else None
    head = git("rev-parse", "HEAD")
    if head is None:
        return None
    return {"branch": git("branch", "--show-current") or "(detached)", "head": head,
            "changes": git("status", "--porcelain=v1", "--untracked-files=all") or "",
            # Status alone misses further edits to an already-modified file.
            "fingerprint": (git("status", "--porcelain=v1", "--untracked-files=all") or "")
            + (git("diff", "HEAD", "--binary") or "")}


def validate(fields):
    if not isinstance(fields, dict):
        raise ValueError("Expected a JSON object")
    unknown = set(fields) - {"goal", "next", *LISTS}
    if unknown:
        raise ValueError("Unknown fields: " + ", ".join(sorted(unknown)))
    for key in ("goal", "next"):
        if not isinstance(fields.get(key), str) or not fields[key].strip():
            raise ValueError(f"'{key}' must be a non-empty string")
    for key in LISTS:
        value = fields.get(key, [])
        if not (isinstance(value, list) and all(isinstance(i, str) and i.strip() for i in value)):
            raise ValueError(f"'{key}' must be a list of non-empty strings")
    return fields


def render(fields, provider, folder, now, git, usage_text):
    meta = {"written": now.isoformat(timespec="seconds"), "provider": provider,
            "folder": str(Path(folder).resolve())}
    if git:
        meta.update(branch=git["branch"], head=git["head"],
                    changes=hashlib.sha256(git["fingerprint"].encode()).hexdigest()[:16])
    lines = ["<!-- guystack-handoff " + json.dumps(meta, sort_keys=True) + " -->",
             f"# Handoff from {provider}", "",
             f"Written {now.astimezone().strftime('%b %d %H:%M %Z')} in `{meta['folder']}`.",
             "", "## Goal", "", fields["goal"].strip(), "",
             "## Next step", "", fields["next"].strip(), ""]
    for key in LISTS:
        if fields.get(key):
            lines += [f"## {HEADINGS[key]}", ""] + [f"- {i.strip()}" for i in fields[key]] + [""]
    if git:
        changes = git["changes"].splitlines()
        lines += ["## Git", "", f"Branch `{git['branch']}` at `{git['head'][:12]}`.",
                  f"{len(changes)} changed or untracked path(s) at writing."]
        if changes:
            lines += ["", "```"] + changes[:50] + (["..."] if len(changes) > 50 else []) + ["```"]
        lines.append("")
    if usage_text:
        lines += ["## Usage at writing", "", "```", usage_text.strip(), "```", ""]
    return "\n".join(lines)


def read_meta(text):
    match = re.match(r"<!-- guystack-handoff (\{.*?\}) -->", text)
    return json.loads(match[1]) if match else None


def drift(meta, git, now):
    """Describe how the folder changed since the note was written."""
    notes = []
    age = now - datetime.fromisoformat(meta["written"])
    notes.append(f"Note is {_age(age)} old.")
    if "head" in meta:
        if git is None:
            notes.append("Folder is no longer a Git checkout.")
        else:
            if git["branch"] != meta["branch"]:
                notes.append(f"Branch changed: {meta['branch']} -> {git['branch']}.")
            if git["head"] != meta["head"]:
                notes.append(f"HEAD moved: {meta['head'][:12]} -> {git['head'][:12]}.")
            if hashlib.sha256(git["fingerprint"].encode()).hexdigest()[:16] != meta["changes"]:
                notes.append("Working-tree changes differ from the note. Check them before continuing.")
    return notes


def _age(delta):
    minutes = int(delta.total_seconds() // 60)
    return f"{minutes} min" if minutes < 120 else f"{minutes // 60} h"


def usage_summary(provider):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import usage
    report = usage.check(provider, datetime.now(timezone.utc), timedelta(minutes=15))
    return usage.render(report)


def main(argv=None, stdin=sys.stdin, now=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    write = sub.add_parser("write", help="Write a note from JSON on stdin")
    write.add_argument("--provider", required=True, choices=PROVIDERS)
    write.add_argument("--no-usage", action="store_true", help="Skip the usage check")
    show = sub.add_parser("show", help="Print the note for this folder with drift warnings")
    for command in (write, show):
        command.add_argument("--folder", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    now = now or datetime.now(timezone.utc)
    path = note_path(args.folder)
    if args.command == "write":
        try:
            fields = validate(json.loads(stdin.read()))
        except ValueError as error:
            parser.exit(2, f"handoff: {error}\n")
        usage_text = None if args.no_usage else usage_summary(args.provider)
        text = render(fields, args.provider, args.folder, now, git_state(args.folder), usage_text)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            path.replace(path.with_suffix(".prev.md"))
        path.write_text(text)
        print(path)
        return 0
    if not path.exists():
        print(f"No handoff note for {Path(args.folder).resolve()}")
        return 1
    text = path.read_text()
    meta = read_meta(text)
    if meta:
        for line in drift(meta, git_state(args.folder), now):
            print(f"! {line}")
        print()
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
