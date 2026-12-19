import unittest
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]

class OrganizationTests(unittest.TestCase):
    def test_every_skill_has_one_division(self):
        data = yaml.safe_load((ROOT / "editorial/organization.yml").read_text())
        self.assertEqual(data["version"], 1)
        names = [n for d in data["divisions"].values() for n in d["skills"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), {p.parent.name for p in (ROOT / ".claude/skills").glob("*/SKILL.md")})
    def test_review_is_separate(self):
        divisions = yaml.safe_load((ROOT / "editorial/organization.yml").read_text())["divisions"]
        self.assertIn("organizational-change-review", divisions["quality-governance"]["skills"])
        self.assertIn("skill-development", divisions["organization-development"]["skills"])
    def test_development_rules_excluded(self):
        self.assertIn("docs/organization-development.md", yaml.safe_load((ROOT / "_config.yml").read_text())["exclude"])
