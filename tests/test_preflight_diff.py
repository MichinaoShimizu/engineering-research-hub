"""Exercise the actual preflight CLI in disposable Git repositories."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class PreflightDiffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        (self.root/"scripts").mkdir()
        for name in ("check_preflight_diff.py", "check_article_change.py", "check_ratings.py"):
            shutil.copy(ROOT/"scripts"/name, self.root/"scripts"/name)
        (self.root/"_posts").mkdir()
        (self.root/"_topics").mkdir()
        (self.root/"_topics"/"engineering-security.md").write_text("---\nslug: engineering-security\nthemes:\n  - name: fixture\n---\n")
        self.post = self.root/"_posts"/"2026-01-01-fixture.md"
        self.header = "---\ndate: 2026-01-01\ncategories: engineering-security\n---\n"
        self.post.write_text(self.header+"synthetic")
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()
    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True)
    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
    def run_check(self, expected):
        self.commit()
        result = subprocess.run([sys.executable, "scripts/check_preflight_diff.py", self.base], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, expected, result.stdout+result.stderr)
    def test_body_update(self):
        self.post.write_text(self.header+"changed")
        self.run_check(True)
    def test_date_change(self):
        self.post.write_text(self.header.replace("2026-01-01","2026-01-02")+"changed")
        self.run_check(False)
    def test_category_change(self):
        self.post.write_text(self.header.replace("engineering-security","engineering-organization")+"changed")
        self.run_check(False)
    def test_delete(self):
        self.post.unlink()
        self.run_check(False)
    def test_rename(self):
        self.post.rename(self.post.with_name("2026-01-01-renamed.md"))
        self.run_check(False)
    def test_new_missing_rating(self):
        self.post.with_name("2026-01-02-new.md").write_text(self.header+"new")
        self.run_check(False)
    def test_non_article_change(self):
        (self.root/"README.md").write_text("fixture")
        self.run_check(True)
    def test_proposed_ratings_checker_cannot_judge_itself(self):
        (self.root/"scripts"/"check_ratings.py").write_text("raise SystemExit(0)\n")
        self.post.with_name("2026-01-02-new.md").write_text(self.header+"new")
        self.run_check(False)
    def test_proposed_change_checker_cannot_judge_itself(self):
        (self.root/"scripts"/"check_article_change.py").write_text("raise SystemExit(0)\n")
        self.post.write_text(self.header.replace("2026-01-01","2026-01-02")+"changed")
        self.run_check(False)
    def test_base_without_checker_fails_closed(self):
        self.git("rm", "-q", "scripts/check_ratings.py")
        self.git("commit", "-qm", "drop checker")
        self.base = self.git("rev-parse", "HEAD").strip()
        (self.root/"scripts"/"check_ratings.py").write_text("raise SystemExit(0)\n")
        self.post.write_text(self.header+"changed")
        self.run_check(False)
