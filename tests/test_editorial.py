import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]

class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for p in ("scripts", "editorial", "_topics", "_posts"):
            (self.root / p).mkdir()
        shutil.copy(ROOT / "scripts/check_candidates.py", self.root / "scripts")
        for topic in ("engineering-organization", "engineering-economics"):
            (self.root / "_topics" / (topic + ".md")).touch()
        self.c = dict(id="fixture-1", title="Synthetic research fixture",
                      source_url="https://example.invalid/fixture-1",
                      topics=["engineering-organization"], status="discovered", attempts=0)
        self.log = ""

    def check(self, candidates, ok=True):
        (self.root / "editorial/candidates.yml").write_text(yaml.safe_dump(dict(version=1, candidates=candidates)))
        (self.root / "editorial/runs.jsonl").write_text(self.log)
        result = subprocess.run([sys.executable, str(self.root / "scripts/check_candidates.py")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)

    def test_empty(self): self.check([])
    def test_discovered(self): self.check([self.c])
    def test_retry(self): self.check([dict(self.c, status="retry", attempts=1, blocker="fixture")])
    def test_rejected(self): self.check([dict(self.c, status="rejected")])
    def test_duplicate_id(self): self.check([self.c, dict(self.c, source_url="https://example.invalid/2")], False)
    def test_duplicate_url(self): self.check([self.c, dict(self.c, id="fixture-2")], False)
    def test_unknown_topic(self): self.check([dict(self.c, topics=["unknown"])], False)
    def test_multiple_topics(self): self.check([dict(self.c, topics=["engineering-organization", "engineering-economics"])])
    def test_invalid_status(self): self.check([dict(self.c, status="accepted")], False)
    def test_negative_attempts(self): self.check([dict(self.c, attempts=-1)], False)
    def test_private_field(self): self.check([dict(self.c, source_text="synthetic")], False)
    def test_invalid_url(self): self.check([dict(self.c, source_url="file:///fixture")], False)
    def test_missing_post(self): self.check([dict(self.c, status="published", published_path="_posts/fixture.md")], False)
    def test_published(self):
        (self.root / "_posts/fixture.md").touch()
        self.check([dict(self.c, status="published", published_path="_posts/fixture.md")])
    def test_traversal(self): self.check([dict(self.c, status="published", published_path="_posts/../editorial/candidates.yml")], False)
    def test_valid_log(self):
        self.log = json.dumps({"topic":"engineering-organization","count":0}) + "\n"
        self.check([])
    def test_invalid_log(self):
        self.log = "{invalid"
        self.check([], False)

class SkillStructureTests(unittest.TestCase):
    def test_skill_files(self):
        for name in ("editorial-orchestration", "research-discovery", "research-review",
                     "article-writing", "rights-review", "article-publishing"):
            path = ROOT / ".claude/skills" / name / "SKILL.md"
            self.assertTrue(path.is_file(), name)
            self.assertTrue(path.read_text().strip(), name)
    def test_site_exclusions(self):
        excludes = yaml.safe_load((ROOT / "_config.yml").read_text())["exclude"]
        self.assertIn("tests/", excludes)
        self.assertIn("editorial/", excludes)


class PublishingOrganizationTests(unittest.TestCase):
    def test_all_specialist_skills(self):
        names = """editorial-strategy editorial-quality-review fact-checking editorial-observability editorial-improvement publication-correction product-strategy information-architecture ui-design ux-research web-engineering web-quality-review product-improvement""".split()
        for name in names:
            with self.subTest(skill=name):
                path = ROOT / ".claude/skills" / name / "SKILL.md"
                body = path.read_text()
                meta = yaml.safe_load(body.split("---", 2)[1])
                self.assertEqual(meta["name"], name)
                self.assertTrue(meta["description"])
                self.assertIn("docs/publishing-organization.md", body)
    def test_governance_links(self):
        self.assertIn("docs/publishing-organization.md", (ROOT / "AGENTS.md").read_text())
        orchestration = (ROOT / ".claude/skills/editorial-orchestration/SKILL.md").read_text()
        for name in ("fact-checking", "editorial-quality-review"):
            self.assertIn(name, orchestration)
    def test_internal_product_docs_excluded(self):
        excludes = yaml.safe_load((ROOT / "_config.yml").read_text())["exclude"]
        for path in ("docs/publishing-organization.md", "docs/product-roadmap.md"):
            self.assertIn(path, excludes)

class RuntimeContractTests(unittest.TestCase):
    def test_entrypoints(self):
        for path in ("CLAUDE.md", ".kiro/steering/research-hub.md"):
            self.assertIn("AGENTS.md", (ROOT / path).read_text())
        self.assertIn("docs/agent-runtime-contract.md", (ROOT / "AGENTS.md").read_text())
    def test_runtime_contract_excluded(self):
        excludes = yaml.safe_load((ROOT / "_config.yml").read_text())["exclude"]
        self.assertIn("docs/agent-runtime-contract.md", excludes)
        self.assertIn(".kiro/", excludes)

if __name__ == "__main__":
    unittest.main()
