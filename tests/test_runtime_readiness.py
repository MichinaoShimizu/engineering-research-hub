import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_runtime_readiness import CHECKS, RUNTIMES, blockers, load, validate

SHA = "a" * 40


def fixture():
    return {
        "version": 1, "rules_sha": SHA,
        "runtimes": {name: {"transport": "git_cli", "checks": {
            check: {"status": "pass", "evidence": "b" * 64}
            for check in CHECKS}} for name in RUNTIMES},
    }


class ReadinessTests(unittest.TestCase):
    def test_all_recorded_prerequisites(self):
        self.assertEqual(blockers(fixture(), SHA), [])

    def test_wrong_sha_blocks(self):
        self.assertIn("rules SHA changed", blockers(fixture(), "c" * 40))

    def test_unavailable_atomic_write_blocks_even_when_single_ref_passes(self):
        data = fixture()
        data["runtimes"]["chatgpt"]["checks"]["atomic_multi_ref"] = {
            "status": "unavailable", "evidence": None}
        self.assertIn("chatgpt/atomic_multi_ref: unavailable", blockers(data, SHA))

    def test_missing_clock_fence_blocks(self):
        for check in ("trusted_clock", "deadline_at_write"):
            data = fixture()
            data["runtimes"]["kiro"]["checks"][check] = {"status": "not_run", "evidence": None}
            self.assertIn(f"kiro/{check}: not_run", blockers(data, SHA))

    def test_fail_blocks(self):
        data = fixture()
        data["runtimes"]["codex"]["checks"]["fixture_scope"]["status"] = "fail"
        self.assertIn("codex/fixture_scope: fail", blockers(data, SHA))

    def test_missing_runtime_or_check_rejected(self):
        data = fixture()
        del data["runtimes"]["kiro"]
        with self.assertRaises(ValueError):
            validate(data)
        data = fixture()
        del data["runtimes"]["chatgpt"]["checks"]["shared_operation_path"]
        with self.assertRaises(ValueError):
            validate(data)

    def test_unobserved_runtime_cannot_claim_pass(self):
        data = fixture()
        data["runtimes"]["codex"]["transport"] = "not_tested"
        with self.assertRaises(ValueError):
            validate(data)

    def test_unknown_fields_and_missing_evidence_rejected(self):
        data = fixture()
        data["private_notes"] = "synthetic"
        with self.assertRaises(ValueError):
            validate(data)
        data = fixture()
        data["runtimes"]["codex"]["checks"]["fixture_scope"]["evidence"] = None
        with self.assertRaises(ValueError):
            validate(data)

    def test_duplicate_keys_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "report.json"
            p.write_text(json.dumps(fixture()).replace('"version": 1', '"version": 1, "version": 1'))
            with self.assertRaises(ValueError):
                load(p)

    def test_historical_reports_valid(self):
        paths = list((ROOT / "tests/runtime-conformance-results").glob("*.json"))
        self.assertTrue(paths)
        for p in paths:
            load(p)

    def test_cli_distinguishes_schema_from_readiness(self):
        data = fixture()
        data["runtimes"]["chatgpt"]["checks"]["atomic_multi_ref"] = {
            "status": "not_run", "evidence": None}
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "report.json"
            p.write_text(json.dumps(data))
            cmd = [sys.executable, str(ROOT / "scripts/check_runtime_readiness.py"), str(p)]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run(cmd + ["--require-ready"], capture_output=True).returncode, 1)
            self.assertEqual(subprocess.run(cmd + ["--require-ready", "--current-sha", SHA],
                                            capture_output=True).returncode, 1)
