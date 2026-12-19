"""Inspect proposed post changes without writing to the repository.

The delegated checkers (check_article_change.py, check_ratings.py) are taken
from BASE, never from the proposed change, so a pull request cannot relax the
checks that judge it. This script and the workflow that calls it still run
from the proposed change: changes to them need independent review.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CHECKERS = ("check_article_change.py", "check_ratings.py")
# Publication-time rating ledgers: history is preserved, see check_article_change.
LEDGERS = {"_data/editorial_ratings.json": "ratings",
           "_data/editorial_reassessments.json": "reassessments"}


def git(*args):
    return subprocess.check_output(["git", *args])


# The site is served under site.baseurl (/engineering-research-hub). On the
# Jekyll version GitHub Pages uses, post_url does not add it, and a
# root-relative Markdown link bypasses it: both 404 in production.
BARE_POST_URL = re.compile(r"(?<!\{\{ site\.baseurl \}\})\{%-?\s*post_url\b")
ROOT_RELATIVE_LINK = re.compile(r"\]\(/(?!/)")


def internal_links(path):
    text = Path(path).read_text(encoding="utf-8")
    if BARE_POST_URL.search(text):
        raise ValueError(f"{path}: post_url needs a {{{{ site.baseurl }}}} prefix")
    if ROOT_RELATIVE_LINK.search(text):
        raise ValueError(f"{path}: root-relative link misses baseurl; use relative_url")


def changes(base):
    raw = git("diff", "--name-status", "-z", "--no-renames", base, "HEAD", "--", "_posts/")
    fields = raw.decode("utf-8").split("\0")
    if fields[-1] != "" or (len(fields)-1) % 2:
        raise ValueError("unexpected git diff output")
    return list(zip(fields[:-1:2], fields[1:-1:2]))


def snapshot(base, directory):
    """Check out HEAD privately; its scripts/ holds only BASE's checkers.

    Checkers locate the repository from their own path, so they must sit in
    scripts/ of a full tree. Nothing else stays in scripts/, so the proposed
    change cannot add modules that their imports would pick up.
    """
    env = dict(os.environ, GIT_INDEX_FILE=str(directory.parent / "index"))
    subprocess.run(["git", "read-tree", "HEAD"], env=env, check=True)
    subprocess.run(["git", "checkout-index", "--all", f"--prefix={directory}/"],
                   env=env, check=True)
    scripts = directory / "scripts"
    if scripts.is_symlink() or scripts.is_file():
        scripts.unlink()
    elif scripts.exists():
        shutil.rmtree(scripts)
    scripts.mkdir()
    for name in CHECKERS:
        try:
            content = git("show", f"{base}:scripts/{name}")
        except subprocess.CalledProcessError as exc:
            raise ValueError("base lacks checker: " + name) from exc
        (scripts / name).write_bytes(content)
    return scripts


def main(base):
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "tree"
        checkers = snapshot(base, tree)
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
            internal_links(path)
            if status == "M":
                old_dir = Path(tmp) / "old"
                old_dir.mkdir(exist_ok=True)
                old = old_dir / path.name
                old.write_bytes(git("show", base + ":" + name))
                # sys.path[0] is the snapshot's scripts/, holding BASE files only.
                subprocess.run([sys.executable, str(checkers / "check_article_change.py"),
                                str(old), name], cwd=tree, check=True)
            else:
                subprocess.run([sys.executable, str(checkers / "check_ratings.py"), name],
                               cwd=tree, check=True)
        for name, kind in LEDGERS.items():
            if not git("diff", "--name-only", base, "HEAD", "--", name).strip():
                continue
            try:
                previous = git("show", f"{base}:{name}")
            except subprocess.CalledProcessError:
                continue  # newly created ledger: no published history to protect
            if not (tree / name).is_file() or (tree / name).is_symlink():
                raise ValueError("rating ledger removed or replaced: " + name)
            old = Path(tmp) / ("ledger-" + kind + ".json")
            old.write_bytes(previous)
            subprocess.run([sys.executable, str(checkers / "check_article_change.py"),
                            "--ledger", kind, str(old), name], cwd=tree, check=True)
    print("Diff checks passed; independent semantic and rights reviews still required.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_preflight_diff.py BASE_SHA")
    main(sys.argv[1])
