import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from check_preflight_receipt import validate, GATES

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.r = dict(version=1, base_sha="a"*40, tree_sha="b"*40, mode="publish", change_kind="update", gates={g:dict(status="pass",evidence_sha256="c"*64) for g in GATES})
    def check(self):
        validate(self.r, "a"*40, "b"*40)
    def test_pass(self):
        self.check()
    def test_tree_changed(self):
        self.r["tree_sha"]="d"*40
        with self.assertRaises(ValueError): self.check()
    def test_base_changed(self):
        self.r["base_sha"]="d"*40
        with self.assertRaises(ValueError): self.check()
    def test_dry_run(self):
        self.r["mode"]="dry-run"
        with self.assertRaises(ValueError): self.check()
    def test_missing_gate(self):
        del self.r["gates"]["rights"]
        with self.assertRaises(ValueError): self.check()
    def test_failed_gate(self):
        self.r["gates"]["rights"]["status"]="fail"
        with self.assertRaises(ValueError): self.check()
    def test_update_requires_review(self):
        self.r["gates"]["change_review"]["status"]="not_applicable"
        with self.assertRaises(ValueError): self.check()
    def test_new_review_optional(self):
        self.r["change_kind"]="new"
        self.r["gates"]["change_review"]["status"]="not_applicable"
        self.check()
    def test_trial_reading_required(self):
        del self.r["gates"]["trial_reading"]
        with self.assertRaises(ValueError): self.check()
    def test_trial_reading_not_optional_for_new(self):
        self.r["change_kind"]="new"
        self.r["gates"]["change_review"]["status"]="not_applicable"
        self.r["gates"]["trial_reading"]["status"]="not_applicable"
        with self.assertRaises(ValueError): self.check()
    def test_private_field_rejected(self):
        self.r["private_notes"]="fixture"
        with self.assertRaises(ValueError): self.check()
