"""Inspect proposed post changes without writing to the repository."""
import subprocess
import sys
import tempfile
from pathlib import Path
from check_article_change import validate

def git(*args):
    return subprocess.check_output(["git", *args])

def changes(base):
    raw = git("diff", "--name-status", "-z", "--no-renames", base, "HEAD", "--", "_posts/")
    fields = raw.decode("utf-8").split("\0")
    if fields[-1] != "" or (len(fields)-1) % 2:
        raise ValueError("unexpected git diff output")
    return list(zip(fields[:-1:2], fields[1:-1:2]))

def main(base):
    for status, name in changes(base):
        path = Path(name)
        if path.parent != Path("_posts") or path.suffix != ".md":
            raise ValueError("unexpected post path: " + name)
        if status == "D":
            raise ValueError("ordinary preflight prohibits post deletion: " + name)
        if status not in ("A", "M"):
            raise ValueError("unsupported change: " + status)
        if not path.is_file() or path.is_symlink():
            raise ValueError("invalid post file: " + name)
        if status == "M":
            with tempfile.TemporaryDirectory() as tmp:
                old = Path(tmp) / path.name
                old.write_bytes(git("show", base + ":" + name))
                validate(old, path)
        else:
            subprocess.run([sys.executable, "scripts/check_ratings.py", name], check=True)
    print("Diff checks passed; independent semantic and rights reviews still required.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_preflight_diff.py BASE_SHA")
    main(sys.argv[1])
