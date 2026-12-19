"""Private durable queue regressions: temporary local Git and synthetic data only."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from central_publication import CentralPublisher
from private_publication_queue import PrivateQueue
from runtime_coordination import Conflict, SandboxGit
import test_central_publication as fixtures


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.remote = SandboxGit.init(self.root / "origin.git")
        self.a = CentralPublisher(self.remote, self.root / "submitter")
        self.b = CentralPublisher(self.remote, self.root / "publisher")
        self.base = self.a.main()
        self.queue = PrivateQueue.init(self.root / "private")

    def package(self, *args, **kwargs):
        # Reuse the existing exact synthetic package builder; no actual articles.
        return fixtures.CentralTests.package(self, *args, **kwargs)

    def submit(self, *args, **kwargs):
        package, request = self.package(*args, **kwargs)
        item = self.queue.submit(self.a, package)
        self.assertEqual(item.state, "submitted")
        return package, request

    def approve(self, *args, **kwargs):
        package, req = self.submit(*args, **kwargs)
        self.queue.approve(req.request_id, req)
        return package, req

    def worker(self, code):
        env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"))
        return subprocess.run([sys.executable, "-c", code, str(self.queue.root),
                               str(self.remote), str(self.root / "worker")],
                              env=env, capture_output=True, text=True)

    def test_submitted_needs_separate_matching_approval(self):
        _, req = self.submit()
        self.assertIsNone(self.queue.process_next(self.b))
        with self.assertRaises(Conflict):
            self.queue.approve(req.request_id, replace(req, tree_sha="a" * 40))
        self.assertEqual(self.queue.status(req.request_id).state, "submitted")
        self.assertEqual(self.b.main(), self.base)

    def test_reopen_and_publish_without_submitter_objects_or_files(self):
        package, req = self.approve()
        shutil.rmtree(package)
        shutil.rmtree(self.a.git.client)
        with self.assertRaises(Conflict):
            self.b.git.run("cat-file", "-t", req.tree_sha)
        reopened = PrivateQueue(self.queue.root)
        result = reopened.process_next(self.b)
        self.assertEqual(result.state, "applied")
        self.assertEqual(self.b.main(), result.commit_sha)
        self.assertEqual(reopened.status(req.request_id), result)
        self.assertIsNone(reopened.process_next(self.b))
        self.assertEqual(self.b.git.run("show", "-s", "--format=%T", result.commit_sha), req.tree_sha)

    def test_aggregate_counts_do_not_expose_payload(self):
        _, req = self.submit()
        self.assertEqual(self.queue.counts()["submitted"], 1)
        self.queue.approve(req.request_id, req)
        self.assertEqual(self.queue.counts()["approved"], 1)
        self.queue.process_next(self.b)
        counts = self.queue.counts()
        self.assertEqual(counts["applied"], 1)
        self.assertEqual(sum(counts.values()), 1)
        self.assertNotIn(req.request_id, str(counts))

    def test_exact_resubmission_idempotent_but_not_reapproved(self):
        package, req = self.approve()
        self.assertEqual(self.queue.submit(self.a, package).state, "approved")
        with self.assertRaises(Conflict):
            self.queue.approve(req.request_id, req)

    def test_duplicate_request_with_different_payload_refused(self):
        _, req = self.submit()
        package, other = self.package(source="synthetic-other", request_id=req.request_id)
        self.assertNotEqual(req, other)
        with self.assertRaises(Conflict):
            self.queue.submit(self.a, package)

    def test_duplicate_source_across_topics_refused_in_queue(self):
        self.submit()
        package, _ = self.package(topic="engineering-security")
        with self.assertRaises(Conflict):
            self.queue.submit(self.a, package)

    def test_approved_fifo_and_stale_second_request(self):
        _, first = self.approve()
        _, second = self.approve(source="synthetic-second")
        result = self.queue.process_next(self.b)
        self.assertEqual(result.request_id, first.request_id)
        with self.assertRaises(Conflict):
            self.queue.process_next(self.b)
        self.assertEqual(self.queue.status(second.request_id).state, "processing")
        self.assertEqual(self.queue.recover(self.b).state, "processing")
        self.assertEqual(self.queue.recover(self.b, confirmed_stopped=True).state, "needs_review")
        self.assertEqual(self.b.main(), result.commit_sha)

    def test_claim_blocks_other_publishers_until_reconciled(self):
        _, req = self.approve()
        _, other = self.approve(source="synthetic-other")
        claim = self.queue._claim(self.b)
        self.assertEqual(claim[0], req.request_id)
        with self.assertRaises(Conflict):
            PrivateQueue(self.queue.root).process_next(self.b)
        self.assertEqual(self.queue.status(other.request_id).state, "approved")
        self.assertEqual(self.queue.recover(self.b).state, "processing")

    def test_actual_process_exit_before_push_requires_explicit_recovery(self):
        _, req = self.approve()
        proc = self.worker(
            "import os,sys; from private_publication_queue import PrivateQueue; "
            "from central_publication import CentralPublisher; "
            "q=PrivateQueue(sys.argv[1]); q._claim(CentralPublisher(sys.argv[2],sys.argv[3])); os._exit(71)")
        self.assertEqual(proc.returncode, 71, proc.stderr)
        reopened = PrivateQueue(self.queue.root)
        self.assertEqual(reopened.status(req.request_id).state, "processing")
        self.assertEqual(reopened.recover(self.b).state, "processing")
        self.assertEqual(self.b.main(), self.base)
        self.assertEqual(reopened.recover(self.b, confirmed_stopped=True).state, "needs_review")
        self.assertIsNone(reopened.process_next(self.b))
        # A fresh review and request, not revival of the old approval.
        package, fresh = self.package()
        self.assertEqual(reopened.submit(self.a, package).state, "submitted")
        reopened.approve(fresh.request_id, fresh)
        self.assertEqual(reopened.process_next(self.b).state, "applied")

    def test_actual_process_exit_after_push_reconciles_without_republish(self):
        package, req = self.approve()
        shutil.rmtree(package)
        proc = self.worker(
            "import os,sys; from central_publication import CentralPublisher; "
            "from private_publication_queue import PrivateQueue; "
            "q=PrivateQueue(sys.argv[1]); p=CentralPublisher(sys.argv[2],sys.argv[3]); "
            "q._finish=lambda *a,**k: os._exit(72); q.process_next(p)")
        self.assertEqual(proc.returncode, 72, proc.stderr)
        reopened = PrivateQueue(self.queue.root)
        self.assertEqual(reopened.status(req.request_id).state, "processing")
        before = self.b.main()
        self.assertNotEqual(before, self.base)
        result = reopened.recover(self.b)
        self.assertEqual((result.state, result.commit_sha), ("applied", before))
        self.assertIsNone(reopened.process_next(self.b))
        self.assertEqual(self.b.main(), before)
        self.assertEqual(self.b.git.run("rev-list", "--count", self.base + ".." + before), "1")

    def test_failed_git_read_during_recovery_never_assumes_absence(self):
        _, req = self.approve()
        self.queue._claim(self.b)
        with patch.object(self.b, "main", side_effect=Conflict("unreachable sandbox")):
            with self.assertRaises(Conflict):
                self.queue.recover(self.b, confirmed_stopped=True)
        self.assertEqual(self.queue.status(req.request_id).state, "processing")

    def test_old_attempt_cannot_overwrite_recovered_state(self):
        _, req = self.approve()
        rid, token = self.queue._claim(self.b)
        self.queue.recover(self.b, confirmed_stopped=True)
        with self.assertRaises(Conflict):
            self.queue._finish(rid, token, "applied", "a" * 40)
        self.assertEqual(self.queue.status(req.request_id).state, "needs_review")

    def test_premature_stop_confirmation_fences_old_attempt_in_git(self):
        _, req = self.approve()
        real_apply = CentralPublisher.apply

        def apply_after_mistaken_recovery(publisher, package, scope, fence=None):
            # Operator wrongly confirms "stopped" after the attempt passed the
            # queue's own token check: only Git can still stop this push.
            self.assertEqual(self.queue.recover(self.b, confirmed_stopped=True).state, "needs_review")
            return real_apply(publisher, package, scope, fence)

        with patch.object(CentralPublisher, "apply", apply_after_mistaken_recovery):
            with self.assertRaises(Conflict):
                self.queue.process_next(self.b)
        self.assertEqual(self.b.main(), self.base)
        self.assertEqual(self.queue.status(req.request_id).state, "needs_review")
        self.assertIsNone(self.queue.recover(self.b))

    def test_stale_fence_rejected_by_git_even_without_queue_check(self):
        package, req = self.approve()
        from central_publication import Fence
        # The submitter client holds the reviewed tree; only the fence differs.
        claimed = Fence(self.a.fence())
        self.b.advance_fence()
        with self.assertRaises(Conflict) as stale:
            self.a.apply(package, req, claimed)
        self.assertIn("not confirmed", str(stale.exception))
        self.assertIn("publication-fence", str(stale.exception.__cause__))
        self.assertEqual(self.a.main(), self.base)
        result = self.a.apply(package, req, Fence(self.a.fence()))
        self.assertEqual((result.status, self.a.main()), ("applied", result.commit_sha))

    def test_publication_outside_queue_reconciled_from_history(self):
        package, req = self.approve()
        self.queue._claim(self.b)
        self.assertEqual(self.queue.recover(self.b, confirmed_stopped=True).state, "needs_review")
        # e.g. a manual or legacy unfenced publication of the same package
        published = self.a.apply(package, req).commit_sha
        result = self.queue.recover(self.b)
        self.assertEqual((result.state, result.commit_sha), ("applied", published))
        self.assertEqual(self.queue.status(req.request_id), result)
        self.assertIsNone(self.queue.recover(self.b))

    def test_unpublished_review_stays_needs_review(self):
        _, req = self.approve()
        self.queue._claim(self.b)
        self.queue.recover(self.b, confirmed_stopped=True)
        self.assertIsNone(self.queue.recover(self.b))
        self.assertEqual(self.queue.status(req.request_id).state, "needs_review")
        self.assertEqual(self.b.main(), self.base)

    def test_stored_evidence_tampering_blocks_publish(self):
        _, req = self.approve()
        with self.queue.tx() as conn:
            conn.execute("UPDATE payloads SET content=? WHERE request_id=? AND name=?",
                         (b"{}", req.request_id, "evidence/rights.json"))
        with self.assertRaises(Conflict):
            self.queue.process_next(self.b)
        self.assertEqual(self.b.main(), self.base)
        self.assertEqual(self.queue.status(req.request_id).state, "processing")

    def test_fixture_changed_even_same_json_rejected(self):
        _, req = self.approve()
        with self.queue.tx() as conn:
            files = self.queue._payloads(conn, req.request_id)
            conn.execute("UPDATE payloads SET content=? WHERE request_id=? AND name='fixture.blob'",
                         (files["fixture.blob"] + b" ", req.request_id))
        with self.assertRaises(Conflict):
            self.queue.process_next(self.b)
        self.assertEqual(self.b.main(), self.base)

    def test_invalid_submission_never_persists(self):
        package, req = self.package()
        (package / "evidence" / "facts.json").write_bytes(b"{}")
        with self.assertRaises(Conflict):
            self.queue.submit(self.a, package)
        with self.assertRaises(Conflict):
            self.queue.status(req.request_id)

    def test_private_files_and_scope(self):
        self.assertEqual(self.queue.root.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.queue.db.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(Conflict):
            PrivateQueue.init(self.a.git.client / "inside")
        self.queue.db.chmod(0o644)
        with self.assertRaises(Conflict):
            PrivateQueue(self.queue.root)

    def test_real_concurrent_claim_only_one_winner(self):
        _, first = self.approve()
        self.approve(source="synthetic-other")
        code = ("import sys; from private_publication_queue import PrivateQueue; "
                "from central_publication import CentralPublisher; "
                "q=PrivateQueue(sys.argv[1]); print(q._claim(CentralPublisher(sys.argv[2],sys.argv[3])))")
        env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"))
        cmds = [[sys.executable, "-c", code, str(self.queue.root), str(self.remote),
                 str(self.root / f"claimer-{i}")] for i in range(2)]
        workers = [subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True) for cmd in cmds]
        outputs = [worker.communicate(timeout=10) for worker in workers]
        self.assertEqual(sorted(w.returncode for w in workers), [0, 1])
        self.assertIn("processing request must be reconciled", outputs[[w.returncode for w in workers].index(1)][1])
        self.assertEqual(self.queue.status(first.request_id).state, "processing")


if __name__ == "__main__":
    unittest.main()
