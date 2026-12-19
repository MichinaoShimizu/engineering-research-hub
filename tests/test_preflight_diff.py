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
        (self.root/"_topics"/"engineering-organization.md").write_text("---\nslug: engineering-organization\nthemes:\n  - name: fixture\n---\n")
        self.post = self.root/"_posts"/"2026-01-01-fixture.md"
        self.header = "---\ndate: 2026-01-01\ncategories: engineering-organization\n---\n"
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
        self.post.write_text(self.header.replace("engineering-organization","engineering-economics")+"changed")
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
    def test_post_url_without_baseurl(self):
        self.post.write_text(self.header+"[x]({% post_url 2026-01-01-fixture %})")
        self.run_check(False)
    def test_post_url_with_baseurl(self):
        self.post.write_text(self.header+"[x]({{ site.baseurl }}{% post_url 2026-01-01-fixture %})")
        self.run_check(True)
    def test_root_relative_link(self):
        self.post.write_text(self.header+"[x](/engineering-organization/2026/01/01/fixture.html)")
        self.run_check(False)
    def test_relative_url_filter_and_external_links(self):
        self.post.write_text(self.header+"[x]({{ '/a.html' | relative_url }}) [y](https://example.com/) [z](//cdn.example/)")
        self.run_check(True)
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

class RatingHistoryTests(PreflightDiffTests):
    """Re-evaluation is recorded as a reassessment; publication-time ratings stay."""
    URL = "/engineering-organization/2026/01/01/fixture.html"

    def setUp(self):
        super().setUp()
        (self.root/"_data").mkdir()
        self.rating = "editorial_rating:\n  score: 80\n  reason: fixture\n"
        self.header = "---\ndate: 2026-01-01\ncategories: engineering-organization\n" + self.rating + "---\n"
        self.post.write_text(self.header+"synthetic")
        self.ledgers({self.URL: {"score": 85}}, {self.URL: {"score": 86, "original_score": 85,
                                                            "reassessed_on": "2026-01-02"}})
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()

    def ledgers(self, ratings=None, reassessments=None):
        import json
        if ratings is not None:
            (self.root/"_data"/"editorial_ratings.json").write_text(json.dumps(ratings))
        if reassessments is not None:
            (self.root/"_data"/"editorial_reassessments.json").write_text(json.dumps(reassessments))

    def test_front_matter_rating_rewrite(self):
        self.post.write_text(self.header.replace("score: 80", "score: 84")+"synthetic")
        self.run_check(False)

    def test_front_matter_rating_removed(self):
        self.post.write_text(self.header.replace(self.rating, "")+"synthetic")
        self.run_check(False)

    def test_stored_rating_rewrite(self):
        self.ledgers(ratings={self.URL: {"score": 90}})
        self.run_check(False)

    def test_stored_rating_removed(self):
        self.ledgers(ratings={})
        self.run_check(False)

    def test_new_stored_rating_allowed(self):
        self.ledgers(ratings={self.URL: {"score": 85}, "/other.html": {"score": 81}})
        self.run_check(True)

    def test_reassessment_revision_allowed(self):
        self.ledgers(reassessments={self.URL: {"score": 88, "original_score": 85,
                                               "reassessed_on": "2026-02-01"}})
        self.run_check(True)

    def test_new_reassessment_of_older_article_allowed(self):
        self.ledgers(reassessments={self.URL: {"score": 86, "original_score": 85},
                                    "/older.html": {"score": 70, "original_score": 82,
                                                    "by_topic": {"engineering-organization":
                                                                 {"score": 70, "original_score": 82}}}})
        self.run_check(True)

    def test_original_score_rewrite(self):
        self.ledgers(reassessments={self.URL: {"score": 86, "original_score": 86}})
        self.run_check(False)

    def test_reassessment_history_removed(self):
        self.ledgers(reassessments={})
        self.run_check(False)

    def test_ledger_deleted(self):
        (self.root/"_data"/"editorial_ratings.json").unlink()
        self.run_check(False)
