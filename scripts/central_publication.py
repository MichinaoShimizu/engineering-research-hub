"""Sandbox-only central publisher: private request, independent scope, one Git ref.

This is not a production adapter. It accepts only new synthetic fixtures in a
local marked bare repository. No live GitHub credentials or URLs are used.
"""
import hashlib
import json
import re
import uuid
from dataclasses import dataclass, fields
from pathlib import Path

from check_preflight_receipt import GATES, validate as validate_receipt
from runtime_coordination import Conflict, MAIN, SandboxGit, sha

TOPICS = {"engineering-organization", "engineering-security"}
PREFIX = "Synthetic publication request "
FENCE = "refs/heads/publication-fence"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise Conflict("duplicate JSON field")
        data[key] = value
    return data


def decode(raw):
    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (ValueError, UnicodeError) as exc:
        raise Conflict("invalid JSON") from exc


@dataclass(frozen=True)
class Request:
    version: int
    mode: str
    request_id: str
    base_sha: str
    tree_sha: str
    receipt_sha256: str
    topic: str
    source_key: str

    @classmethod
    def parse(cls, raw):
        data = decode(raw)
        if not isinstance(data, dict) or set(data) != {f.name for f in fields(cls)}:
            raise Conflict("unexpected request fields")
        request = cls(**data)
        if (type(request.version) is not int or request.version != 1
                or request.mode != "sandbox"
                or not isinstance(request.topic, str) or request.topic not in TOPICS
                or not sha(request.request_id, 32)
                or not sha(request.base_sha) or not sha(request.tree_sha)
                or not sha(request.receipt_sha256, 64)
                or not isinstance(request.source_key, str)
                or not re.fullmatch(r"synthetic-[a-z0-9-]{1,50}", request.source_key)):
            raise Conflict("invalid request or not a synthetic fixture")
        return request

    @property
    def path(self):
        # Identity is topic-independent: the same source cannot be added twice.
        return self.source_key + ".json"

    def fixture(self):
        return {"request_id": self.request_id, "topic": self.topic, "source_key": self.source_key}


@dataclass(frozen=True)
class Fence:
    """Fence value observed when an attempt was claimed (None: ref absent).

    An attempt pushes main together with a child of this value, atomically and
    without force. Once recovery advances the fence, Git itself rejects the old
    attempt's push, whatever the attempt believes about its own state.
    """
    expected: str | None

    def __post_init__(self):
        if self.expected is not None and not sha(self.expected):
            raise Conflict("invalid fence value")


@dataclass(frozen=True)
class Result:
    status: str
    commit_sha: str


def private_file(path):
    if path.is_symlink() or not path.is_file():
        raise Conflict("private package requires regular files")
    return path.read_bytes()


def verified_request(package, approved_scope):
    """The publisher supplies scope separately, never trusts an approval in a request."""
    package = Path(package)
    if package.is_symlink() or not package.is_dir():
        raise Conflict("private package must be a directory")
    if set(x.name for x in package.iterdir()) != {"request.json", "receipt.json", "evidence"}:
        raise Conflict("unexpected package contents")
    request = Request.parse(private_file(package / "request.json"))
    if not isinstance(approved_scope, Request) or request != approved_scope:
        raise Conflict("request does not match separate approved scope")
    raw_receipt = private_file(package / "receipt.json")
    if digest(raw_receipt) != request.receipt_sha256:
        raise Conflict("receipt changed")
    receipt = decode(raw_receipt)
    try:
        validate_receipt(receipt, request.base_sha, request.tree_sha)
    except (ValueError, TypeError, KeyError) as exc:
        raise Conflict("preflight receipt rejected") from exc
    # Existing article updates are deliberately out of scope in the sandbox.
    if receipt["change_kind"] != "new":
        raise Conflict("sandbox supports new fixtures only")
    directory = package / "evidence"
    if directory.is_symlink() or not directory.is_dir():
        raise Conflict("invalid evidence directory")
    if set(x.name for x in directory.iterdir()) != {name + ".json" for name in GATES}:
        raise Conflict("missing or unexpected private evidence")
    for name in sorted(GATES):
        raw = private_file(directory / (name + ".json"))
        expected = receipt["gates"][name]
        item = decode(raw)
        if (not isinstance(item, dict)
                or digest(raw) != expected["evidence_sha256"]
                or item.get("status") != expected["status"]
                or item.get("base_sha") != request.base_sha
                or item.get("tree_sha") != request.tree_sha):
            raise Conflict("private gate evidence mismatch: " + name)
    return request


class CentralPublisher:
    """Only the central publisher applies an approved package; sandbox Git only."""

    def __init__(self, remote, client):
        self.git = SandboxGit(remote, client)

    def main(self):
        return self.git.snapshot().main

    def fence(self):
        """Read the remote fence ref; fetch it so children can be built."""
        line = self.git.run("ls-remote", "--", str(self.git.remote), FENCE)
        if not line:
            return None
        value, ref = line.split("\t")
        if ref != FENCE or not sha(value):
            raise Conflict("invalid fence ref")
        self.git.run("fetch", "--no-tags", "--", str(self.git.remote),
                     f"+{FENCE}:refs/remotes/sandbox/publication-fence")
        if self.git.run("rev-parse", "refs/remotes/sandbox/publication-fence") != value:
            raise Conflict("fence changed during read")
        return value

    def _fence_child(self, parent, purpose):
        content = json.dumps({"purpose": purpose, "nonce": uuid.uuid4().hex}) + "\n"
        return self.git.commit("fence.json", content, parent, "publication fence")

    def advance_fence(self):
        """Move the fence so every earlier claimed attempt can no longer push."""
        current = self.fence()
        child = self._fence_child(current, "recovery")
        # No force: a concurrent fence move makes this a rejected non-fast-forward.
        self.git.run("push", "--", str(self.git.remote), f"{child}:{FENCE}")
        return child

    def find(self, request, main):
        subject = PREFIX + request.request_id
        lines = self.git.run("log", "--format=%H%x09%s", main).splitlines()
        matches = [line.split("\t", 1)[0] for line in lines
                   if line.split("\t", 1)[-1] == subject]
        if not matches:
            return None
        if len(matches) != 1:
            raise Conflict("duplicate request identity in history")
        commit = matches[0]
        if (self.git.run("show", "-s", "--format=%P", commit) != request.base_sha
                or self.git.run("show", "-s", "--format=%T", commit) != request.tree_sha):
            raise Conflict("request identity already bound to different parent/tree")
        return commit

    def verify_tree(self, request):
        if self.git.run("cat-file", "-t", request.tree_sha) != "tree":
            raise Conflict("approved target is not a Git tree")
        if self.git.run("ls-tree", request.base_sha, "--", request.path):
            raise Conflict("source already exists across topics")
        changes = self.git.run("diff-tree", "--no-commit-id", "--name-status", "-r",
                               "--no-renames", "-z", request.base_sha, request.tree_sha)
        if changes.split("\0") != ["A", request.path, ""]:
            raise Conflict("scope violation: exactly one new synthetic fixture required")
        entry = self.git.run("ls-tree", request.tree_sha, "--", request.path)
        if not re.fullmatch(r"100644 blob [0-9a-f]{40}\t" + re.escape(request.path), entry):
            raise Conflict("fixture must be a regular non-executable blob")
        actual = decode(self.git.run("show", request.tree_sha + ":" + request.path))
        if actual != request.fixture():
            raise Conflict("fixture content differs from approved request")

    def apply(self, package, approved_scope=None, fence=None):
        package = Path(package)
        if package.is_symlink():
            raise Conflict("private package symlink refused")
        package = package.resolve()
        for repo in (self.git.remote, self.git.client):
            if package == repo or repo in package.parents:
                raise Conflict("private package must be outside Git repositories")
        request = verified_request(package, approved_scope)
        current = self.main()
        # The committed history is the durable result, not a separate lease ref.
        applied = self.find(request, current)
        if applied:
            return Result("already_applied", applied)
        if current != request.base_sha:
            raise Conflict("stale base; repeat review against latest main")
        self.verify_tree(request)
        commit = self.git.run("commit-tree", request.tree_sha, "-p", request.base_sha,
                              "-m", PREFIX + request.request_id,
                              "-m", "Synthetic attempt " + uuid.uuid4().hex)
        if (self.git.run("show", "-s", "--format=%P", commit) != request.base_sha
                or self.git.run("show", "-s", "--format=%T", commit) != request.tree_sha):
            raise Conflict("constructed commit differs from approved scope")
        # No force: competing publications with the same parent diverge.
        # Never refresh/rebase the reviewed tree automatically.
        if self.main() != request.base_sha:
            raise Conflict("main changed before update; re-review")
        spec = [f"{commit}:{MAIN}"]
        if fence is not None:
            if not isinstance(fence, Fence):
                raise Conflict("invalid fence")
            if fence.expected is not None:
                self.fence()  # make the expected parent available locally
            spec.append(f"{self._fence_child(fence.expected, 'publication')}:{FENCE}")
        try:
            # Atomic: main advances only if the fence still extends the claimed value.
            self.git.run("push", "--atomic", "--", str(self.git.remote), *spec)
        except Conflict as exc:
            # A lost response can mean the push succeeded. Inspect actual main
            # before reporting; never blindly issue a second push.
            observed = self.find(request, self.main())
            if observed:
                return Result("reconciled", observed)
            raise Conflict("update rejected or not confirmed; re-read main and re-review") from exc
        observed = self.find(request, self.main())
        if observed != commit:
            raise Conflict("update response not confirmed in main; investigate")
        return Result("applied", commit)
