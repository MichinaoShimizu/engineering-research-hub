from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_writing as cw

AFTER = "2026-12-20 09:00:00 +0900"
BEFORE = "2026-12-18 09:00:00 +0900"


def post(body, date=AFTER, cats="[engineering-economics]", title="合成記事", excerpt="合成の要約。"):
    return f'---\nlayout: post\ntitle: "{title}"\ndate: {date}\ncategories: {cats}\nexcerpt: "{excerpt}"\n---\n{body}'


def research_body(research_chars, rest_chars):
    return ("## 研究解説・分析\n\nWuらは" + "あ" * (research_chars - 4) + "。\n\n"
            "## 研究を読み解く6つの問い\n\n" + "い" * rest_chars + "\n\n## 出典・確認範囲\n\n- 確認した版。\n")


class WritingCheckTests(unittest.TestCase):
    def check(self, text, name="2026-12-20-fixture.md"):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / name
            p.write_text(text, encoding="utf-8")
            return cw.check(p)

    def test_length_within_range_passes(self):
        self.assertEqual(self.check(post(research_body(2500, 4500))), [])

    def test_length_over_upper_bound_fails_for_new_posts(self):
        errs = self.check(post(research_body(4000, 6000)))
        self.assertTrue(any("本文" in e for e in errs))
        self.assertTrue(any("研究解説・分析" in e for e in errs))

    def test_length_under_lower_bound_fails_for_new_posts(self):
        self.assertTrue(self.check(post(research_body(1000, 1000))))

    def test_length_not_applied_to_existing_posts(self):
        self.assertEqual(self.check(post(research_body(6000, 9000), date=BEFORE), "2026-12-18-fixture.md"), [])

    def test_length_not_applied_to_security_reports(self):
        self.assertEqual(self.check(post(research_body(6000, 9000), cats="[engineering-security]")), [])

    def test_self_research_phrase_fails(self):
        body = research_body(2500, 4500).replace("Wuらは", "216組織のデータを調べたところ差が大きかった。")
        self.assertTrue(any("調べたところ" in e for e in self.check(post(body))))

    def test_attributed_finding_passes(self):
        body = research_body(2500, 4500).replace("Wuらは", "Wuらの分析で差が大きいことが明らかになった。")
        self.assertEqual(self.check(post(body)), [])

    def test_editor_as_research_subject_fails(self):
        body = research_body(2500, 4500).replace("Wuらは", "編集部が216組織で効果を検証した。")
        self.assertTrue(any("編集部" in e for e in self.check(post(body))))

    def test_editor_as_object_passes(self):
        body = research_body(2500, 4500).replace("Wuらは", "関連研究は本記事の結果を再検証した資料として扱わない。")
        self.assertEqual(self.check(post(body)), [])

    def test_bare_author_subject_fails(self):
        body = research_body(2500, 4500).replace("Wuらは", "著者らは調査票を作った。")
        self.assertTrue(any("著者" in e for e in self.check(post(body))))

    def test_author_compounds_pass(self):
        body = research_body(2500, 4500).replace("Wuらは", "論文の著者の一人は企業所属で、共著者と第一著者が符号化した。")
        self.assertEqual(self.check(post(body)), [])

    def test_bare_author_in_excerpt_fails(self):
        errs = self.check(post(research_body(2500, 4500), excerpt="Wuらの研究では、著者らが203人を調べた。"))
        self.assertTrue(any("excerpt" in e for e in errs))

    def test_unattributed_excerpt_fails(self):
        errs = self.check(post(research_body(2500, 4500), excerpt="50万人の開発者の分析では効果が小さかった。"))
        self.assertTrue(any("excerpt" in e for e in errs))

    def test_attributed_excerpt_passes(self):
        self.assertEqual(self.check(post(research_body(2500, 4500), excerpt="50万人の開発者を分析した研究では効果が小さかった。")), [])

    def test_sources_and_corrections_are_not_scanned(self):
        body = research_body(2500, 4500) + "\n## 訂正記録\n\n- 編集部が原文を調べたところ誤りがあった。\n"
        self.assertEqual(self.check(post(body)), [])


if __name__ == "__main__":
    unittest.main()
