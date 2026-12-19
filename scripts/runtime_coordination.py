"""Portable lease/state protocol and local-only Git integration harness.

No production adapter or publication authority is provided. Only an explicitly
initialized temporary bare repository can be used by the sandbox adapter.
"""
import hashlib
import json
import re
import subprocess
import tempfile
import uuid
from dataclasses import fields
from dataclasses import asdict, dataclass, replace
from pathlib import Path

MAIN = "refs/heads/main"
STATE = "refs/heads/runtime-coordination"
MARKER = "research-hub-runtime-sandbox"
PHASES = {"active", "prepared", "applied", "verified", "blocked"}
TERMINAL = {"verified", "blocked"}


class Conflict(ValueError):
    """A stale, expired or otherwise invalid operation; never retry blindly."""


def sha(value, length=40):
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{length}}}", value) is not None


@dataclass(frozen=True)
class Lease:
    version: int
    epoch: int
    token: str
    base_sha: str
    expires_at: int
    phase: str
    intent_sha: str | None = None
    evidence_sha256: str | None = None

    def validate(self):
        if type(self.version) is not int or self.version != 1:
            raise Conflict("unsupported state version")
        if type(self.epoch) is not int or self.epoch < 1 or not sha(self.token, 32):
            raise Conflict("invalid lease identity")
        if not sha(self.base_sha) or type(self.expires_at) is not int or self.expires_at <= 0:
            raise Conflict("invalid base or expiry")
        if self.phase not in PHASES:
            raise Conflict("invalid phase")
        if self.phase in {"prepared", "applied", "verified"}:
            if not sha(self.intent_sha) or not sha(self.evidence_sha256, 64):
                raise Conflict("missing bound intent or evidence")
        elif self.intent_sha is not None or self.evidence_sha256 is not None:
            raise Conflict("unexpected intent or evidence")
        return self

    @classmethod
    def decode(cls, raw):
        try:
            def unique(pairs):
                data = {}
                for key, value in pairs:
                    if key in data:
                        raise Conflict("duplicate state field")
                    data[key] = value
                return data
            data = json.loads(raw, object_pairs_hook=unique)
            if not isinstance(data, dict) or set(data) != {field.name for field in fields(cls)}:
                raise Conflict("unexpected or missing state fields")
            return cls(**data).validate()
        except (TypeError, ValueError) as exc:
            raise Conflict("invalid coordination state") from exc

    def encode(self):
        return json.dumps(asdict(self.validate()), sort_keys=True) + "\n"


def deadline(now, ttl):
    if type(now) is not int or now <= 0 or type(ttl) is not int or not 60 <= ttl <= 3600:
        raise Conflict("invalid lease time or TTL (60–3600 seconds)")
    return now + ttl


def acquire(old, base, now, ttl, *, recover=False, intent_reachable=False):
    if old:
        old.validate()
        if old.phase not in TERMINAL:
            if now < old.expires_at:
                raise Conflict("lease is held")
            if not recover:
                raise Conflict("expired lease requires explicit reconciliation")
        elif recover:
            raise Conflict("terminal state needs a new claim, not recovery")
    elif recover:
        raise Conflict("no lease to recover")
    token = uuid.uuid4().hex
    expiry = deadline(now, ttl)
    epoch = old.epoch + 1 if old else 1
    if recover and old.phase == "applied" and not intent_reachable:
        raise Conflict("applied commit is missing; investigate main history")
    if recover and old.phase in {"prepared", "applied"} and intent_reachable:
        # Preserve the actual applied intent; do not prepare/publish it again.
        return replace(old, epoch=epoch, token=token, expires_at=expiry, phase="applied").validate()
    return Lease(1, epoch, token, base, expiry, "active").validate()


def transition(old, token, action, main, now, *, ttl=600, intent=None, evidence=None,
               intent_reachable=False):
    if old is None or type(now) is not int or now <= 0:
        raise Conflict("missing state or invalid time")
    old.validate()
    if old.token != token or now >= old.expires_at or old.phase in TERMINAL:
        raise Conflict("stale, expired or terminal lease")
    if old.phase != "applied" and old.base_sha != main and action != "block":
        raise Conflict("main changed; revalidate under a new lease")
    if action == "renew":
        return replace(old, expires_at=deadline(now, ttl)).validate()
    if action == "prepare" and old.phase == "active":
        return replace(old, phase="prepared", intent_sha=intent, evidence_sha256=evidence).validate()
    if action == "apply" and old.phase == "prepared":
        # The adapter MUST atomically advance main and the coordination ref.
        return replace(old, phase="applied").validate()
    if action == "verify" and old.phase == "applied" and intent_reachable:
        return replace(old, phase="verified").validate()
    if action == "block" and old.phase in {"active", "prepared"} and not intent_reachable:
        return replace(old, phase="blocked", intent_sha=None, evidence_sha256=None).validate()
    raise Conflict("invalid transition or missing reconciliation evidence")


@dataclass(frozen=True)
class Snapshot:
    main: str
    state_head: str | None
    lease: Lease | None


class SandboxGit:
    """Real Git CAS/atomic push, restricted to a locally initialized fixture."""

    def __init__(self, remote, client):
        self.remote = Path(remote).resolve()
        self.client = Path(client).resolve()
        if not (self.remote / MARKER).is_file() or self.remote == self.client:
            raise Conflict("only a dedicated local sandbox is supported")
        if self.git("--git-dir=" + str(self.remote), "rev-parse", "--is-bare-repository") != "true":
            raise Conflict("sandbox remote must be bare")
        self.client.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "--object-format=sha1", str(self.client))
        self.run("config", "user.name", "Synthetic runtime harness")
        self.run("config", "user.email", "fixture@example.invalid")

    @staticmethod
    def git(*args, input=None, cwd=None):
        result = subprocess.run(["git", *args], input=input, cwd=cwd, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            raise Conflict("git operation rejected: " + result.stderr.strip())
        return result.stdout.strip()

    def run(self, *args, input=None):
        return self.git(*args, input=input, cwd=self.client)

    @classmethod
    def init(cls, directory):
        remote = Path(directory).resolve()
        if remote.exists():
            raise Conflict("sandbox path must not exist")
        cls.git("init", "-q", "--bare", "--object-format=sha1", str(remote))
        cls.git("--git-dir=" + str(remote), "config", "receive.denyDeletes", "true")
        cls.git("--git-dir=" + str(remote), "config", "receive.denyNonFastForwards", "true")
        (remote / MARKER).touch()
        with tempfile.TemporaryDirectory() as d:
            adapter = cls(remote, d)
            base = adapter.commit("fixture.txt", "synthetic Organization/Security\n",
                                  None, "fixture base")
            adapter.run("push", "--", str(remote), f"{base}:{MAIN}")
        return remote

    def commit(self, filename, content, parent, message):
        blob = self.run("hash-object", "-w", "--stdin", input=content)
        tree = self.run("mktree", input=f"100644 blob {blob}\t{filename}\n")
        parents = ["-p", parent] if parent else []
        return self.run("commit-tree", tree, *parents, "-m", message)

    def snapshot(self):
        # Fetch the advertised refs; absent state is allowed only before init.
        refs = self.run("ls-remote", "--", str(self.remote), MAIN, STATE)
        advertised = {ref: h for h, ref in (line.split("\t") for line in refs.splitlines())}
        if MAIN not in advertised or any(not sha(h) for h in advertised.values()):
            raise Conflict("missing or invalid sandbox main")
        remote_refs = ["+refs/heads/main:refs/remotes/sandbox/main"]
        if STATE in advertised:
            remote_refs.append("+refs/heads/runtime-coordination:refs/remotes/sandbox/runtime-coordination")
        self.run("fetch", "--no-tags", "--", str(self.remote), *remote_refs)
        main = self.run("rev-parse", "refs/remotes/sandbox/main")
        head = self.run("rev-parse", "refs/remotes/sandbox/runtime-coordination") if STATE in advertised else None
        # Detect a change between discovery and fetch; caller must reread.
        if main != advertised[MAIN] or head != advertised.get(STATE):
            raise Conflict("refs changed during read")
        lease = Lease.decode(self.run("show", f"{head}:state.json")) if head else None
        return Snapshot(main, head, lease)

    def reachable(self, intent, main):
        if intent is None:
            return False
        # Prepared intent objects may not exist in another client after a crash.
        # Inspect ancestors of fetched main rather than treating a Git error as absence.
        return intent in self.run("rev-list", main).splitlines()

    def save(self, snap, lease, *, main_target=None):
        head = self.commit("state.json", lease.encode(), snap.state_head, "runtime state")
        spec = [f"{head}:{STATE}"]
        if main_target is not None:
            if lease.phase != "applied" or lease.intent_sha != main_target:
                raise Conflict("main update requires bound applied state")
            parents = self.run("show", "-s", "--format=%P", main_target).split()
            if parents != [snap.main] or snap.main != lease.base_sha:
                raise Conflict("intent must have exactly the expected main parent")
            spec.append(f"{main_target}:{MAIN}")
        # No force. Both new commits must extend the observed refs. Explicit
        # pre-check rejects an already-existing/newly-created state ref; a
        # concurrent divergent advance is rejected by receive-pack.
        current = self.snapshot()
        if current != snap:
            raise Conflict("snapshot changed; read and reconcile")
        self.run("push", "--atomic", "--", str(self.remote), *spec)
        return head

    def claim(self, now, ttl=600, recover=False):
        snap = self.snapshot()
        old = snap.lease
        reachable = bool(old and self.reachable(old.intent_sha, snap.main))
        lease = acquire(old, snap.main, now, ttl, recover=recover, intent_reachable=reachable)
        self.save(snap, lease)
        return lease

    def prepare_fixture(self, token, now):
        snap = self.snapshot()
        # Synthetic change only. No article or caller-controlled document.
        intent = self.commit("fixture.txt", "synthetic Security fixture " + token + "\n",
                             snap.main, "synthetic intent")
        evidence = hashlib.sha256(("synthetic-only:" + intent).encode()).hexdigest()
        lease = transition(snap.lease, token, "prepare", snap.main, now,
                           intent=intent, evidence=evidence)
        self.save(snap, lease)
        return lease

    def advance(self, token, action, now, ttl=600):
        snap = self.snapshot()
        if snap.lease is None:
            raise Conflict("no active state")
        reachable = self.reachable(snap.lease.intent_sha, snap.main)
        lease = transition(snap.lease, token, action, snap.main, now, ttl=ttl,
                           intent_reachable=reachable)
        target = lease.intent_sha if action == "apply" else None
        self.save(snap, lease, main_target=target)
        return lease
