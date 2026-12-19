import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import editorial_timing as timing


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.path = timing.init("engineering-organization", "synthetic", "sandbox")
        self.addCleanup(shutil.rmtree, self.path)
        self.trace = timing.load(self.path)
        self.t = 0

    def event(self, event, candidate=None, stage=None, outcome=None, seconds=1):
        self.t += seconds * 10**9
        return timing.observe(self.trace, event, candidate, stage, outcome,
                              now_ns=self.trace["origin_ns"] + self.t,
                              current_boot=self.trace["boot"])

    def test_complete_candidate_and_post_publication(self):
        c = self.event("candidate")
        for stage in timing.STAGES:
            self.event("begin", c, stage)
            self.event("end", c, stage, "passed", seconds=2)
        self.event("commit", c)
        self.event("begin", c, "ci")
        self.event("end", c, "ci", "unconfirmed", seconds=9)
        self.event("close", c, outcome="committed")
        self.event("finish")
        r = timing.report(self.trace)
        self.assertEqual(r["run_to_first_commit_seconds"], 26)
        self.assertEqual(r["candidate_to_commit"]["median_seconds"], 25)
        self.assertEqual(r["unassigned_precommit"]["median_seconds"], 9)
        self.assertEqual(r["stages"]["ci"]["median_seconds"], 9)
        self.assertEqual(r["stages"]["ci"]["outcomes"]["unconfirmed"], 1)
        self.assertEqual(r["stages"]["rss"]["candidates_without_completed_span"], 1)
        self.assertNotIn(c, json.dumps(r))

    def test_missing_is_not_zero_and_rejection_is_not_commit(self):
        c = self.event("candidate")
        self.event("begin", c, "rights_review")
        self.event("end", c, "rights_review", "failed")
        self.event("close", c, outcome="rejected")
        self.event("candidate")
        self.event("finish")
        r = timing.report(self.trace)
        self.assertEqual(r["candidate_outcomes"]["rejected"], 1)
        self.assertEqual(r["candidates_unclosed"], 1)
        self.assertEqual(r["candidate_to_commit"]["n"], 0)
        self.assertIsNone(r["candidate_to_commit"]["p90_seconds"])
        self.assertIsNone(r["run_to_first_commit_seconds"])

    def test_partial_trace_and_retry_do_not_impute_gaps(self):
        c = self.event("candidate")
        self.event("begin", c, "review")
        self.event("end", c, "review", "failed")
        self.event("begin", c, "review")
        self.event("end", c, "review", "passed")
        self.event("commit", c)
        r = timing.report(self.trace)
        self.assertFalse(r["run_finished"])
        self.assertIsNone(r["run_elapsed_seconds"])
        self.assertEqual(r["stages"]["review"]["n"], 2)
        self.assertIsNone(r["unassigned_precommit"]["median_seconds"])
        self.assertEqual(r["commits_observed"], 1)

    def test_invalid_event_sequence(self):
        c = self.event("candidate")
        with self.assertRaises(ValueError):
            self.event("close", c, outcome="committed")
        with self.assertRaises(ValueError):
            self.event("begin", c, "rss")
        self.event("begin", c, "writing")
        with self.assertRaises(ValueError):
            self.event("begin", c, "review")
        with self.assertRaises(ValueError):
            self.event("commit", c)
        self.event("end", c, "writing", "passed")
        self.event("commit", c)
        with self.assertRaises(ValueError):
            self.event("commit", c)
        with self.assertRaises(ValueError):
            self.event("close", c, outcome="blocked")
        self.event("close", c, outcome="committed")
        self.event("finish")
        with self.assertRaises(ValueError):
            self.event("candidate")

    def test_lost_clock_and_unknown_candidate(self):
        self.event("candidate")
        with self.assertRaises(ValueError):
            timing.observe(self.trace, "finish", now_ns=self.trace["origin_ns"],
                           current_boot=self.trace["boot"])
        with self.assertRaises(ValueError):
            timing.observe(self.trace, "finish",
                           now_ns=self.trace["origin_ns"] + self.t,
                           current_boot="different")
        with self.assertRaises(ValueError):
            self.event("commit", "unknown")

    def test_private_permissions_and_cli(self):
        script = Path(timing.__file__)
        def cli(*args):
            return subprocess.check_output([sys.executable, str(script), *map(str, args)],
                                           text=True).strip()
        c = cli("candidate", self.path)
        cli("begin", self.path, c, "preflight")
        cli("end", self.path, c, "preflight", "blocked")
        cli("close", self.path, c, "blocked")
        cli("finish", self.path)
        r = json.loads(cli("report", self.path))
        self.assertEqual(r["dataset"], "synthetic")
        self.assertEqual(r["candidate_outcomes"]["blocked"], 1)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.path / timing.TRACE_NAME).stat().st_mode & 0o777, 0o600)
        self.path.chmod(0o755)
        with self.assertRaises(ValueError):
            timing.load(self.path)
        self.path.chmod(0o700)

    def test_modes_are_distinct_and_nonpublishing_is_fail_closed(self):
        for dataset, mode in (("live", "audit"), ("live", "dry-run"),
                              ("synthetic", "audit"), ("synthetic", "dry-run")):
            directory = timing.init("engineering-organization", dataset, mode)
            self.addCleanup(shutil.rmtree, directory)
            trace = timing.load(directory)
            candidate = timing.observe(trace, "candidate")
            with self.assertRaises(ValueError):
                timing.observe(trace, "begin", candidate, "publishing")
            with self.assertRaises(ValueError):
                timing.observe(trace, "commit", candidate)
            self.assertIsNone(trace["candidates"][candidate]["commit"])
            self.assertEqual(timing.report(trace)["mode"], mode)
        for dataset, mode in (("synthetic", "publish"), ("live", "sandbox")):
            with self.assertRaises(ValueError):
                timing.init("engineering-organization", dataset, mode)

    def test_legacy_trace_does_not_infer_publication_mode(self):
        self.trace["version"] = 1
        del self.trace["mode"]
        timing.save(self.path, self.trace)
        with self.assertRaises(ValueError):
            timing.load(self.path)

    def test_distribution_and_dataset_validation(self):
        self.assertEqual(timing.distribution([i * 10**9 for i in range(1, 11)]),
                         {"n": 10, "median_seconds": 5.5, "p90_seconds": 9.0})
        with self.assertRaises(ValueError):
            timing.init("unknown", "live", "publish")
        with self.assertRaises(ValueError):
            timing.init("engineering-organization", "guess", "publish")


if __name__ == "__main__":
    unittest.main()
