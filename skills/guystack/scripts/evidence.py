"""Summarize Git status and read committed evidence. No checkout, external diff or text conversion."""
import argparse
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", "--no-pager", "--no-replace-objects", *args])


def commit(ref):
    if not ref or ref.startswith("-"):
        raise ValueError("expected a base ref")
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def local_scope():
    raw = git("--no-optional-locks", "status", "--porcelain=v1", "-z",
              "--no-renames", "--untracked-files=all", "--ignore-submodules=none")
    if not raw:
        print("Local changes: none")
        return
    print("Local changes outside committed diff (paths only):")
    groups = {key: [] for key in ("Conflicted", "Staged", "Unstaged", "Untracked")}
    for entry in raw.split(bytes([0])):
        if not entry:
            continue
        code = entry[:2]
        path = entry[3:].decode(errors="surrogateescape")
        if code == b"??":
            groups["Untracked"].append(path)
        elif b"U" in code or code in (b"AA", b"DD"):
            groups["Conflicted"].append(path)
        else:
            if code[:1] != b" ":
                groups["Staged"].append(path)
            if code[1:] != b" ":
                groups["Unstaged"].append(path)
    for label, paths in groups.items():
        if paths:
            print(f"{label} ({len(paths)})")
            for path in paths[:30]:
                print(" ", repr(path))
            if len(paths) > 30:
                print(f"  ... {len(paths) - 30} more")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    parser.add_argument("--line", nargs=2, metavar=("PATH", "NUMBER"))
    args = parser.parse_args()
    head = commit("HEAD")
    start = git("merge-base", commit(args.base), head).decode().strip()
    print("Start", start)
    print("Head", head)
    if not args.line:
        print(git("diff", "--no-ext-diff", "--no-textconv", "--stat", start, head, "--").decode())
        local_scope()
        return
    path, number = args.line
    index = int(number)
    if index < 1 or any(p in ("", ".", "..") for p in path.split("/")):
        raise ValueError("expected a repository-relative path and positive line")
    obj = head + ":" + path
    if git("cat-file", "-t", obj) != b"blob\n" or int(git("cat-file", "-s", obj)) > 2000000:
        raise ValueError("expected a blob of at most 2 MB")
    raw = git("cat-file", "blob", obj)
    if b"\0" in raw:
        raise ValueError("binary data")
    lines = raw.decode().removesuffix("\n").split("\n") if raw else []
    print(repr(lines[index - 1]))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, IndexError, subprocess.CalledProcessError) as exc:
        sys.exit("Cannot verify evidence: " + str(exc))
