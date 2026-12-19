"""Real local CLI/Git smoke test on synthetic inputs; no actual articles or remote writes."""
import json
from dataclasses import asdict, replace
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

import test_central_publication as central
from central_publication import verified_request
from runtime_coordination import Conflict

ROOT = Path(__file__).resolve().parents[1]
TIMING = ROOT / "scripts/editorial_timing.py"


class EditorialWorkflowSmoke(unittest.TestCase):
    def setUp(self):
        # The existing fixture builds a marked temporary bare repository.
        self.fixture = central.CentralTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.local = Path(self.fixture.temp.name)
        self.base = self.fixture.base
        # Keep the checker's repository-relative topic and data lookups inside
        # a fixture root. Only canonical Organization/Security topic rules are copied.
        self.checker_root = self.local / "rating-fixture"
        (self.checker_root / "scripts").mkdir(parents=True)
        (self.checker_root / "_topics").mkdir()
        shutil.copy(ROOT / "scripts/check_ratings.py", self.checker_root / "scripts")
        for topic in ("engineering-organization", "engineering-security"):
            shutil.copy(ROOT / "_topics" / (topic + ".md"), self.checker_root / "_topics")

    def cli(self, *args, expected=0):
        r = subprocess.run([sys.executable, str(TIMING), *map(str, args)],
                           text=True, capture_output=True)
        self.assertEqual(r.returncode, expected, r.stderr)
        return r.stdout.strip()

    def trace(self, mode):
        path = Path(self.cli("start", "--topic", "engineering-organization",
                             "--dataset", "synthetic", "--mode", mode))
        self.addCleanup(shutil.rmtree, path)
        return path

    def rating(self, score):
        # Explicit fixture paths outside the production repository, using the
        # actual topic definition and real ratings CLI (not a quality judgment).
        post = self.checker_root / "2026-01-01-fixture.md"
        rating = dict(investment=20, evidence=20, measurement=16, improvement=12,
                      novelty=7, transferability=4, score=score,
                      themes=["組織設計と協働"], reason="synthetic", caveat="synthetic")
        rating["investment"] += score - 79
        post.write_text("---\n" + yaml.safe_dump(
            dict(categories=["engineering-organization"], editorial_rating=rating),
            allow_unicode=True) + "---\nSynthetic only.\n", encoding="utf-8")
        return subprocess.run([sys.executable, str(self.checker_root / "scripts/check_ratings.py"), str(post)],
                              capture_output=True, text=True)

    def test_audit_stops_even_with_eligible_score(self):
        t = self.trace("dry-run")
        c = self.cli("candidate", t)
        self.cli("begin", t, c, "review")
        self.assertEqual(self.rating(80).returncode, 0)
        self.cli("end", t, c, "review", "passed")
        self.cli("begin", t, c, "preflight")
        package, scope = self.fixture.package()
        receipt = json.loads((package / "receipt.json").read_bytes())
        receipt["mode"] = "dry-run"
        raw_receipt = central.raw(receipt)
        (package / "receipt.json").write_bytes(raw_receipt)
        scope = replace(scope, receipt_sha256=central.digest(raw_receipt))
        (package / "request.json").write_bytes(central.raw(asdict(scope)))
        # Actual receipt validator rejects the mode before any write.
        with self.assertRaises(Conflict):
            verified_request(package, scope)
        self.cli("end", t, c, "preflight", "blocked")
        self.cli("begin", t, c, "publishing", expected=1)
        self.cli("commit", t, c, expected=1)
        self.cli("close", t, c, "blocked")
        self.cli("finish", t)
        r = json.loads(self.cli("report", t))
        self.assertEqual(r["mode"], "dry-run")
        self.assertEqual(r["commits_observed"], 0)
        self.assertIsNone(r["candidate_to_commit"]["median_seconds"])
        self.assertEqual(self.fixture.a.main(), self.base)
        self.assertEqual(r["candidate_outcomes"]["blocked"], 1)

    def test_sandbox_reject_block_and_verified_local_git(self):
        t = self.trace("sandbox")
        c = self.cli("candidate", t)
        self.cli("begin", t, c, "review")
        result = self.rating(79)
        self.assertEqual(result.returncode, 1)
        self.assertIn("below 80", result.stderr)
        self.cli("end", t, c, "review", "failed")
        self.cli("close", t, c, "rejected")
        self.assertEqual(self.fixture.a.main(), self.base)

        c = self.cli("candidate", t)
        self.cli("begin", t, c, "review")
        self.assertEqual(self.rating(80).returncode, 0)
        self.cli("end", t, c, "review", "passed")
        self.cli("begin", t, c, "preflight")
        package, scope = self.fixture.package(source="synthetic-rights-block")
        # Make the simulated failed rights evidence internally consistent so
        # the actual receipt checker must reject the failed status itself.
        evidence = package / "evidence/rights.json"
        item = json.loads(evidence.read_bytes())
        item["status"] = "fail"
        evidence_raw = central.raw(item)
        evidence.write_bytes(evidence_raw)
        receipt = json.loads((package / "receipt.json").read_bytes())
        receipt["gates"]["rights"] = {"status": "fail",
                                      "evidence_sha256": central.digest(evidence_raw)}
        raw_receipt = central.raw(receipt)
        (package / "receipt.json").write_bytes(raw_receipt)
        scope = replace(scope, receipt_sha256=central.digest(raw_receipt))
        (package / "request.json").write_bytes(central.raw(asdict(scope)))
        with self.assertRaises(Conflict):
            verified_request(package, scope)
        self.cli("end", t, c, "preflight", "blocked")
        self.cli("close", t, c, "blocked")
        self.assertEqual(self.fixture.a.main(), self.base)

        c = self.cli("candidate", t)
        self.cli("begin", t, c, "review")
        self.assertEqual(self.rating(80).returncode, 0)
        self.cli("end", t, c, "review", "passed")
        self.cli("begin", t, c, "preflight")
        package, scope = self.fixture.package(source="synthetic-smoke")
        self.assertEqual(verified_request(package, scope), scope)
        self.cli("end", t, c, "preflight", "passed")
        self.cli("begin", t, c, "publishing")
        result = self.fixture.a.apply(package, scope)
        # Real local Git observation by a second client before recording.
        self.assertEqual(self.fixture.b.main(), result.commit_sha)
        self.assertEqual(self.fixture.b.find(scope, self.fixture.b.main()), result.commit_sha)
        self.cli("end", t, c, "publishing", "passed")
        self.cli("commit", t, c)
        self.cli("close", t, c, "committed")
        self.cli("finish", t)
        r = json.loads(self.cli("report", t))
        self.assertEqual(r["dataset"], "synthetic")
        self.assertEqual(r["mode"], "sandbox")
        self.assertEqual(r["candidate_outcomes"],
                         {"committed": 1, "rejected": 1, "blocked": 1, "abandoned": 0})
        self.assertEqual(r["commits_observed"], 1)
        self.assertEqual(r["candidate_to_commit"]["n"], 1)
        self.assertGreaterEqual(r["candidate_to_commit"]["median_seconds"], 0)
        self.assertEqual(r["stages"]["review"]["outcomes"]["failed"], 1)
        self.assertEqual(r["stages"]["preflight"]["outcomes"]["blocked"], 1)
        self.assertIsNone(r["unassigned_precommit"]["median_seconds"])
        for name in ("ci", "pages", "rss"):
            self.assertEqual(r["stages"][name]["n"], 0)
        self.assertEqual(self.fixture.b.git.run("rev-list", "--count",
                                              self.base + ".." + self.fixture.b.main()), "1")
        # No candidate IDs, source text, or raw trace in this output.
        print("Synthetic smoke aggregates:", json.dumps({
            "dataset": r["dataset"], "mode": r["mode"],
            "outcomes": r["candidate_outcomes"], "run_seconds": r["run_elapsed_seconds"],
            "candidate_to_local_git": r["candidate_to_commit"],
            "post_checks_observed": 0}))


if __name__ == "__main__":
    unittest.main()
