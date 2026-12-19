"""No production paths, credentials, network, articles or repository writes."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from runtime_coordination import (Conflict, Lease, MAIN, STATE, SandboxGit,
                                  acquire, transition)

NOW = 1_800_000_000


class StateTests(unittest.TestCase):
    def setUp(self):
        self.lease = acquire(None, "a" * 40, NOW, 60)

    def test_unknown_fields_and_invalid_state_rejected(self):
        with self.assertRaises(Conflict):
            Lease.decode(self.lease.encode().replace('"version": 1', '"version": 1, "private": "note"'))
        with self.assertRaises(Conflict):
            Lease.decode(self.lease.encode().replace('"phase": "active"', '"phase": "applied"'))

    def test_active_cannot_skip_prepare(self):
        with self.assertRaises(Conflict):
            transition(self.lease, self.lease.token, "apply", self.lease.base_sha, NOW)

    def test_prepare_requires_bound_sha_and_evidence(self):
        with self.assertRaises(Conflict):
            transition(self.lease, self.lease.token, "prepare", self.lease.base_sha, NOW,
                       intent="b" * 40, evidence="missing")

    def test_stale_token_or_expiry_rejected(self):
        for token, now in [("0" * 32, NOW), (self.lease.token, NOW + 60)]:
            with self.assertRaises(Conflict):
                transition(self.lease, token, "renew", self.lease.base_sha, now)

    def test_clock_boundary(self):
        for ttl in [0, 59, 3601, True]:
            with self.assertRaises(Conflict):
                acquire(None, "a" * 40, NOW, ttl)


class GitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.remote = SandboxGit.init(root / "origin.git")
        self.a = SandboxGit(self.remote, root / "a")
        self.b = SandboxGit(self.remote, root / "b")

    def test_second_holder_rejected(self):
        lease = self.a.claim(NOW)
        with self.assertRaises(Conflict):
            self.b.claim(NOW)
        self.assertEqual(self.b.snapshot().lease, lease)

    def test_real_push_race_rejects_divergent_lease(self):
        s = self.a.snapshot()
        other = self.b.snapshot()
        candidate = acquire(None, s.main, NOW, 60)
        competing = acquire(None, other.main, NOW, 60)
        original = self.a.run
        def interleave(*args, **kwargs):
            if args[0] == "push":
                self.b.save(other, competing)
            return original(*args, **kwargs)
        with patch.object(self.a, "run", side_effect=interleave):
            with self.assertRaises(Conflict):
                self.a.save(s, candidate)
        self.assertEqual(self.b.snapshot().lease, competing)

    def test_expiry_explicit_recovery_fences_old_holder(self):
        lease = self.a.claim(NOW, 60)
        with self.assertRaises(Conflict):
            self.b.claim(NOW + 60)
        next_lease = self.b.claim(NOW + 60, recover=True)
        self.assertEqual(next_lease.epoch, lease.epoch + 1)
        self.assertNotEqual(next_lease.token, lease.token)
        with self.assertRaises(Conflict):
            self.a.advance(lease.token, "renew", NOW + 61)

    def test_renew_prevents_takeover(self):
        lease = self.a.claim(NOW, 60)
        renewed = self.a.advance(lease.token, "renew", NOW + 59)
        self.assertGreater(renewed.expires_at, NOW + 60)
        with self.assertRaises(Conflict):
            self.b.claim(NOW + 60, recover=True)

    def test_atomic_apply_and_verify(self):
        lease = self.a.claim(NOW)
        prepared = self.a.prepare_fixture(lease.token, NOW + 1)
        applied = self.a.advance(lease.token, "apply", NOW + 2)
        snap = self.b.snapshot()
        self.assertEqual(snap.main, prepared.intent_sha)
        self.assertEqual(snap.lease, applied)
        self.assertEqual(self.b.advance(lease.token, "verify", NOW + 3).phase, "verified")
        with self.assertRaises(Conflict):
            self.a.advance(lease.token, "apply", NOW + 4)

    def test_rules_change_rejects_apply_and_can_block(self):
        lease = self.a.claim(NOW)
        prepared = self.a.prepare_fixture(lease.token, NOW + 1)
        self.b.snapshot()
        new = self.b.commit("fixture.txt", "rules changed", lease.base_sha, "fixture update")
        self.b.run("push", "--", str(self.remote), f"{new}:{MAIN}")
        with self.assertRaises(Conflict):
            self.a.advance(lease.token, "apply", NOW + 2)
        self.assertEqual(self.a.advance(lease.token, "block", NOW + 3).phase, "blocked")
        retry = self.b.claim(NOW + 4)
        self.assertEqual(retry.base_sha, new)
        self.assertIsNone(retry.intent_sha)
        self.assertNotEqual(retry.base_sha, prepared.base_sha)

    def test_main_races_after_precheck_atomic_push_leaves_state_unapplied(self):
        lease = self.a.claim(NOW)
        prepared = self.a.prepare_fixture(lease.token, NOW + 1)
        self.b.snapshot()
        new = self.b.commit("fixture.txt", "concurrent main", lease.base_sha, "other")
        original = self.a.run
        def interleave(*args, **kwargs):
            if args[0] == "push":
                self.b.run("push", "--", str(self.remote), f"{new}:{MAIN}")
            return original(*args, **kwargs)
        with patch.object(self.a, "run", side_effect=interleave):
            with self.assertRaises(Conflict):
                self.a.advance(lease.token, "apply", NOW + 2)
        self.assertEqual(self.b.snapshot().main, new)
        self.assertEqual(self.b.snapshot().lease, prepared)

    def test_lease_races_after_precheck_atomic_push_leaves_main_unchanged(self):
        lease = self.a.claim(NOW, 60)
        self.a.prepare_fixture(lease.token, NOW + 1)
        original = self.a.run
        def interleave(*args, **kwargs):
            if args[0] == "push":
                self.b.claim(NOW + 60, recover=True)
            return original(*args, **kwargs)
        with patch.object(self.a, "run", side_effect=interleave):
            with self.assertRaises(Conflict):
                self.a.advance(lease.token, "apply", NOW + 59)
        self.assertEqual(self.b.snapshot().main, lease.base_sha)
        self.assertEqual(self.b.snapshot().lease.epoch, lease.epoch + 1)

    def test_recovery_of_unapplied_intent_discards_stale_review(self):
        lease = self.a.claim(NOW, 60)
        self.a.prepare_fixture(lease.token, NOW + 1)
        recovered = self.b.claim(NOW + 60, recover=True)
        self.assertEqual(recovered.phase, "active")
        self.assertIsNone(recovered.evidence_sha256)
        self.assertEqual(self.b.snapshot().main, lease.base_sha)

    def test_lost_success_response_confirmed_without_republication(self):
        lease = self.a.claim(NOW, 60)
        prepared = self.a.prepare_fixture(lease.token, NOW + 1)
        original = self.a.run
        def lost_response(*args, **kwargs):
            result = original(*args, **kwargs)
            if args[0] == "push":
                raise Conflict("synthetic lost success response")
            return result
        with patch.object(self.a, "run", side_effect=lost_response):
            with self.assertRaises(Conflict):
                self.a.advance(lease.token, "apply", NOW + 2)
        # A separate client reconciles the real refs.
        recovered = self.b.claim(NOW + 60, recover=True)
        self.assertEqual(recovered.phase, "applied")
        self.assertEqual(recovered.intent_sha, prepared.intent_sha)
        self.assertEqual(self.b.advance(recovered.token, "verify", NOW + 61).phase, "verified")
        self.assertEqual(self.b.snapshot().main, prepared.intent_sha)

    def test_applied_verification_survives_later_fast_forward(self):
        lease = self.a.claim(NOW)
        self.a.prepare_fixture(lease.token, NOW + 1)
        applied = self.a.advance(lease.token, "apply", NOW + 2)
        self.b.snapshot()
        new = self.b.commit("fixture.txt", "later synthetic change", applied.intent_sha, "later")
        self.b.run("push", "--", str(self.remote), f"{new}:{MAIN}")
        self.assertEqual(self.b.advance(lease.token, "verify", NOW + 3).phase, "verified")

    def test_applied_but_missing_intent_stops_recovery(self):
        old = acquire(None, "a" * 40, NOW, 60)
        prepared = transition(old, old.token, "prepare", old.base_sha, NOW,
                              intent="b" * 40, evidence="c" * 64)
        applied = transition(prepared, old.token, "apply", old.base_sha, NOW)
        with self.assertRaises(Conflict):
            acquire(applied, "d" * 40, NOW + 60, 60, recover=True,
                    intent_reachable=False)

    def test_unmarked_repository_refused(self):
        with self.assertRaises(Conflict):
            SandboxGit(self.remote.parent, self.remote.parent / "other")


if __name__ == "__main__":
    unittest.main()
