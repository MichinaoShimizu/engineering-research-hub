import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_article_change import validate

class ArticleChangeTests(unittest.TestCase):
    def test_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/"old", Path(tmp)/"new"
            a.mkdir(); b.mkdir()
            old, new = a/"2026-01-01-fixture.md", b/"2026-01-01-fixture.md"
            header = "---\ndate: 2026-01-01\ncategories: engineering-organization\n---\n"
            old.write_text(header+"old")
            new.write_text(header+"new")
            validate(old,new)
            new.write_text(header.replace("2026-01-01","2026-01-02")+"new")
            with self.assertRaises(ValueError): validate(old,new)
    def test_rename(self):
        with self.assertRaises(ValueError): validate(Path("a.md"),Path("b.md"))
