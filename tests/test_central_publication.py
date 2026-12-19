"""All updates target a temporary bare sandbox: never a live repository."""
import hashlib
import json
import sys
import tempfile
import unittest
import uuid
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from central_publication import CentralPublisher, Request, verified_request
from check_preflight_receipt import GATES
from runtime_coordination import Conflict, SandboxGit


def raw(value):
    return (json.dumps(value, sort_keys=True) + "\n").encode()


def digest(value):
    return hashlib.sha256(value).hexdigest()


class CentralTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.remote = SandboxGit.init(self.root / "origin.git")
        self.a = CentralPublisher(self.remote, self.root / "a")
        self.b = CentralPublisher(self.remote, self.root / "b")
        self.base = self.a.main()

    def package(self, publisher=None, source="synthetic-example", topic="engineering-organization",
                request_id=None, base=None, extra=False, change_kind="new", mode="sandbox",
                file_mode="100644", fixture_topic=None):
        publisher = publisher or self.a
        current = publisher.main()
        base = base or current
        request_id = request_id or uuid.uuid4().hex
        path = source + ".json"
        fixture = {"request_id": request_id, "topic": fixture_topic or topic, "source_key": source}
        git = publisher.git
        blob = git.run("hash-object", "-w", "--stdin", input=raw(fixture).decode())
        entries = git.run("ls-tree", base).splitlines()
        entries = [line for line in entries if not line.endswith("\t" + path)]
        entries.append(f"{file_mode} blob {blob}\t{path}")
        if extra:
            entries.append(f"100644 blob {blob}\textra.json")
        tree = git.run("mktree", input="\n".join(entries) + "\n")
        package = self.root / ("package-" + uuid.uuid4().hex)
        directory = package / "evidence"
        directory.mkdir(parents=True)
        gates = {}
        for gate in GATES:
            status = "not_applicable" if gate == "change_review" and change_kind == "new" else "pass"
            evidence = raw({"status": status, "base_sha": base, "tree_sha": tree,
                            "fixture": True})
            (directory / (gate + ".json")).write_bytes(evidence)
            gates[gate] = {"status": status, "evidence_sha256": digest(evidence)}
        receipt = raw({"version": 1, "base_sha": base, "tree_sha": tree,
                       "mode": "publish", "change_kind": change_kind, "gates": gates})
        (package / "receipt.json").write_bytes(receipt)
        request = Request(1, mode, request_id, base, tree, digest(receipt), topic, source)
        (package / "request.json").write_bytes(raw(asdict(request)))
        return package, request

    def test_apply_and_replay_after_later_publication(self):
        package, approval = self.package()
        result = self.a.apply(package, approval)
        self.assertEqual(result.status, "applied")
        self.assertEqual(self.b.main(), result.commit_sha)
        other, other_approval = self.package(self.b, "synthetic-later", "engineering-security")
        later = self.b.apply(other, other_approval)
        replay = self.a.apply(package, approval)
        self.assertEqual((replay.status, replay.commit_sha), ("already_applied", result.commit_sha))
        self.assertEqual(self.a.main(), later.commit_sha)

    def test_separate_approval_required_and_bound(self):
        package, approval = self.package()
        for scope in (None, replace(approval, topic="engineering-security"),
                      replace(approval, tree_sha="a" * 40),
                      replace(approval, receipt_sha256="b" * 64)):
            with self.assertRaises(Conflict):
                self.a.apply(package, scope)
        self.assertEqual(self.a.main(), self.base)

    def test_tampered_receipt_or_evidence_rejected(self):
        package, approval = self.package()
        rights = package / "evidence" / "rights.json"
        rights.write_bytes(rights.read_bytes() + b" ")
        with self.assertRaises(Conflict):
            self.a.apply(package, approval)
        package, approval = self.package()
        receipt = package / "receipt.json"
        receipt.write_bytes(receipt.read_bytes() + b" ")
        with self.assertRaises(Conflict):
            self.a.apply(package, approval)
        self.assertEqual(self.a.main(), self.base)

    def test_missing_evidence_rejected(self):
        package, approval = self.package()
        (package / "evidence" / "facts.json").unlink()
        with self.assertRaises(Conflict):
            self.a.apply(package, approval)

    def test_failed_gate_rejected_even_if_hashes_match(self):
        package, approval = self.package()
        p = package / "evidence" / "rights.json"
        data = json.loads(p.read_bytes())
        data["status"] = "fail"
        p.write_bytes(raw(data))
        receipt = json.loads((package / "receipt.json").read_bytes())
        receipt["gates"]["rights"] = {"status": "fail", "evidence_sha256": digest(p.read_bytes())}
        receipt_raw = raw(receipt)
        (package / "receipt.json").write_bytes(receipt_raw)
        approval = replace(approval, receipt_sha256=digest(receipt_raw))
        (package / "request.json").write_bytes(raw(asdict(approval)))
        with self.assertRaises(Conflict):
            self.a.apply(package, approval)
        self.assertEqual(self.a.main(), self.base)

    def test_evidence_base_mismatch_even_with_recomputed_digest(self):
        package, approval = self.package()
        p = package / "evidence" / "facts.json"
        item = json.loads(p.read_bytes())
        item["base_sha"] = "a" * 40
        p.write_bytes(raw(item))
        receipt = json.loads((package / "receipt.json").read_bytes())
        receipt["gates"]["facts"]["evidence_sha256"] = digest(p.read_bytes())
        receipt_raw = raw(receipt)
        (package / "receipt.json").write_bytes(receipt_raw)
        approval = replace(approval, receipt_sha256=digest(receipt_raw))
        (package / "request.json").write_bytes(raw(asdict(approval)))
        with self.assertRaises(Conflict):
            self.a.apply(package, approval)

    def test_unapproved_tree_paths_rejected(self):
        for kwargs in ({"extra": True}, {"file_mode": "100755"},
                       {"fixture_topic": "engineering-security"}):
            package, approval = self.package(**kwargs)
            with self.assertRaises(Conflict):
                self.a.apply(package, approval)
        self.assertEqual(self.a.main(), self.base)

    def test_no_real_mode_or_updates(self):
        for params in ({"mode": "publish"}, {"change_kind": "update"}):
            package, approval = self.package(**params)
            with self.assertRaises(Conflict):
                self.a.apply(package, approval)
        self.assertEqual(self.a.main(), self.base)

    def test_private_package_and_symlink_boundary(self):
        package, approval = self.package()
        link = self.root / "link"
        link.symlink_to(package, target_is_directory=True)
        with self.assertRaises(Conflict):
            self.a.apply(link, approval)
        rights = package / "evidence" / "rights.json"
        target = self.root / "external.json"
        rights.rename(target)
        rights.symlink_to(target)
        with self.assertRaises(Conflict):
            self.a.apply(package, approval)
        with self.assertRaises(Conflict):
            self.a.apply(self.a.git.client, approval)

    def test_request_id_reuse_different_tree_rejected(self):
        package, approval = self.package()
        self.a.apply(package, approval)
        other, altered = self.package(self.b, "synthetic-other", request_id=approval.request_id)
        head = self.b.main()
        with self.assertRaises(Conflict):
            self.b.apply(other, altered)
        self.assertEqual(self.b.main(), head)

    def test_duplicate_source_across_topics_rejected(self):
        package, approval = self.package()
        self.a.apply(package, approval)
        other, second = self.package(self.b, topic="engineering-security")
        with self.assertRaises(Conflict):
            self.b.apply(other, second)

    def test_stale_base_blocks_new_request(self):
        old, approval = self.package()
        other, second = self.package(self.b, source="synthetic-other")
        result = self.b.apply(other, second)
        with self.assertRaises(Conflict):
            self.a.apply(old, approval)
        self.assertEqual(self.a.main(), result.commit_sha)

    def test_competing_push_after_final_read_rejects_stale_candidate(self):
        a, first = self.package()
        b, second = self.package(self.b, source="synthetic-other")
        original = self.a.git.run
        winners = []
        def interleave(*args, **kwargs):
            if args[0] == "push":
                winners.append(self.b.apply(b, second))
            return original(*args, **kwargs)
        with patch.object(self.a.git, "run", side_effect=interleave):
            with self.assertRaises(Conflict):
                self.a.apply(a, first)
        self.assertEqual(self.a.main(), winners[0].commit_sha)
        self.assertIsNone(self.a.find(first, self.a.main()))

    def test_lost_response_reconciles_without_repeat_push(self):
        package, approval = self.package()
        original = self.a.git.run
        pushes = []
        def lost(*args, **kwargs):
            result = original(*args, **kwargs)
            if args[0] == "push":
                pushes.append(1)
                raise Conflict("synthetic transport failure after accepted update")
            return result
        with patch.object(self.a.git, "run", side_effect=lost):
            result = self.a.apply(package, approval)
        self.assertEqual(result.status, "reconciled")
        self.assertEqual(len(pushes), 1)
        self.assertEqual(self.b.apply(package, approval).status, "already_applied")
        self.assertEqual(self.b.main(), result.commit_sha)

    def test_unconfirmed_push_not_automatically_retried(self):
        package, approval = self.package()
        original = self.a.git.run
        pushes = []
        def refused(*args, **kwargs):
            if args[0] == "push":
                pushes.append(1)
                raise Conflict("synthetic rejected write")
            return original(*args, **kwargs)
        with patch.object(self.a.git, "run", side_effect=refused):
            with self.assertRaises(Conflict):
                self.a.apply(package, approval)
        self.assertEqual(len(pushes), 1)
        self.assertEqual(self.b.main(), self.base)
        self.assertIsNone(self.b.git.snapshot().state_head)

    def test_same_request_concurrent_attempts_only_one_commit(self):
        package, approval = self.package()
        package_b, approval_b = self.package(self.b, request_id=approval.request_id)
        self.assertEqual(approval, approval_b)
        original = self.a.git.run
        winners = []
        def interleave(*args, **kwargs):
            if args[0] == "push":
                winners.append(self.b.apply(package_b, approval_b))
            return original(*args, **kwargs)
        with patch.object(self.a.git, "run", side_effect=interleave):
            losing = self.a.apply(package, approval)
        self.assertEqual(losing.status, "reconciled")
        self.assertEqual(losing.commit_sha, winners[0].commit_sha)
        self.assertEqual(self.a.git.run("rev-list", "--count", self.base + ".." + self.a.main()), "1")

    def test_unknown_fields_not_accepted(self):
        package, approval = self.package()
        request = asdict(approval)
        request["approval"] = True
        (package / "request.json").write_bytes(raw(request))
        with self.assertRaises(Conflict):
            verified_request(package, approval)

    def test_refuse_unmarked_repository(self):
        with self.assertRaises(Conflict):
            CentralPublisher(self.root, self.root / "invalid")
