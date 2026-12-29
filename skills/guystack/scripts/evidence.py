"""Read committed Git objects only. No checkout, external diff or text conversion."""
import argparse
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", "--no-pager", "--no-replace-objects", *args])


def commit(ref):
    if not ref or ref.startswith("-"):
        raise ValueError("expected a base ref")
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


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
