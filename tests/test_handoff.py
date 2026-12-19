import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_handoff import validate

class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.fixture = dict(version=1, work_id="synthetic-organization-1", rules_sha="a"*40,
                            mode="dry-run", completed=["research-discovery"],
                            pending_gates=["source", "rights"], next_skill="research-review")
    def test_valid(self): self.assertEqual(validate(self.fixture), self.fixture)
    def test_private_field(self):
        with self.assertRaises(ValueError): validate(dict(self.fixture, source_text="synthetic"))
    def test_invalid_sha(self):
        with self.assertRaises(ValueError): validate(dict(self.fixture, rules_sha="main"))
    def test_unknown_skill(self):
        with self.assertRaises(ValueError): validate(dict(self.fixture, next_skill="../unknown"))
    def test_unknown_gate(self):
        with self.assertRaises(ValueError): validate(dict(self.fixture, pending_gates=["skip"]))
    def test_duplicate_gate(self):
        with self.assertRaises(ValueError): validate(dict(self.fixture, pending_gates=["rights","rights"]))
    def test_invalid_mode(self):
        with self.assertRaises(ValueError): validate(dict(self.fixture, mode="publish"))
    def test_wrong_version(self):
        with self.assertRaises(ValueError): validate(dict(self.fixture, version=True))
