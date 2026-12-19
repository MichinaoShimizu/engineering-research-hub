"""Local-only durable synthetic publication queue, not a production service."""
import json
import os
import sqlite3
import stat
import subprocess
import tempfile
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

from central_publication import Fence, Request, verified_request, decode
from check_preflight_receipt import GATES
from runtime_coordination import Conflict, sha

PACKAGE_FILES = {"request.json", "receipt.json"} | {f"evidence/{gate}.json" for gate in GATES}
BLOB = "fixture.blob"
MAX_FILE = 128 * 1024
STATES = {"submitted", "approved", "processing", "applied", "needs_review"}
SCHEMA = 2
ABSENT_FENCE = "absent"


def canonical(value):
    return (json.dumps(value, sort_keys=True) + "\n").encode()


def private_read(path):
    if path.is_symlink() or not path.is_file():
        raise Conflict("package file must be a regular non-symlink")
    with path.open("rb") as stream:
        raw = stream.read(MAX_FILE + 1)
    if len(raw) > MAX_FILE:
        raise Conflict("synthetic package file too large")
    return raw


def outside_git(path):
    for parent in (path, *path.parents):
        if ((parent / ".git").exists()
                or ((parent / "HEAD").is_file() and (parent / "objects").is_dir()
                    and (parent / "refs").is_dir())):
            raise Conflict("private state cannot be inside a Git repository")


def outside_publisher(path, publisher):
    for repo in (publisher.git.remote, publisher.git.client):
        if path == repo or repo in path.parents or path in repo.parents:
            raise Conflict("private queue and Git repositories must be separate")
    outside_git(path)


@dataclass(frozen=True)
class Item:
    request_id: str
    state: str
    commit_sha: str | None


class PrivateQueue:
    """Local SQLite transaction log and payload store; no network or real articles."""

    def __init__(self, root):
        root = Path(root)
        if root.is_symlink():
            raise Conflict("queue root symlink refused")
        self.root = root.resolve()
        self.db = self.root / "queue.sqlite3"
        outside_git(self.root)
        for path, kind in ((self.root, "directory"), (self.db, "file")):
            if (path.is_symlink() or not (path.is_dir() if kind == "directory" else path.is_file())
                    or stat.S_IMODE(path.stat().st_mode) & 0o077):
                raise Conflict("queue requires a private directory and database")
        with self.tx() as conn:
            if conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA:
                raise Conflict("unsupported queue schema")

    @classmethod
    def init(cls, root):
        root = Path(root).resolve()
        outside_git(root)
        root.mkdir(mode=0o700)  # fresh directory only
        db = root / "queue.sqlite3"
        fd = os.open(db, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        conn = sqlite3.connect(db)
        try:
            conn.executescript("""
                PRAGMA synchronous=FULL;
                CREATE TABLE requests (
                    seq INTEGER PRIMARY KEY,
                    request_id TEXT NOT NULL UNIQUE,
                    source_key TEXT NOT NULL,
                    request BLOB NOT NULL,
                    approval BLOB,
                    state TEXT NOT NULL CHECK(state IN
                        ('submitted','approved','processing','applied','needs_review')),
                    token TEXT,
                    commit_sha TEXT,
                    fence TEXT,
                    CHECK((state='processing') = (token IS NOT NULL)),
                    CHECK((state='processing') = (fence IS NOT NULL)),
                    CHECK((state='applied') = (commit_sha IS NOT NULL)),
                    CHECK((state='submitted') = (approval IS NULL))
                );
                CREATE UNIQUE INDEX one_processing ON requests(state)
                    WHERE state='processing';
                CREATE UNIQUE INDEX one_active_source ON requests(source_key)
                    WHERE state!='needs_review';
                CREATE TABLE payloads (
                    request_id TEXT NOT NULL REFERENCES requests(request_id),
                    name TEXT NOT NULL,
                    content BLOB NOT NULL,
                    PRIMARY KEY(request_id,name)
                );
                PRAGMA user_version=2;
            """)
            conn.commit()
        finally:
            conn.close()
        return cls(root)

    @contextmanager
    def tx(self):
        conn = sqlite3.connect(self.db.as_uri() + "?mode=rw", uri=True,
                               timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA synchronous=FULL")
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _row(self, conn, request_id):
        if not sha(request_id, 32):
            raise Conflict("invalid request id")
        row = conn.execute("SELECT * FROM requests WHERE request_id=?", (request_id,)).fetchone()
        if row is None:
            raise Conflict("unknown request")
        return row

    def _payloads(self, conn, request_id):
        data = {r["name"]: r["content"] for r in conn.execute(
            "SELECT name,content FROM payloads WHERE request_id=?", (request_id,))}
        if (set(data) != PACKAGE_FILES | {BLOB}
                or any(not isinstance(v, bytes) or len(v) > MAX_FILE for v in data.values())):
            raise Conflict("invalid stored package")
        return data

    @staticmethod
    def _read_package(package):
        if package.is_symlink() or not package.is_dir():
            raise Conflict("private package must be a directory")
        if {p.name for p in package.iterdir()} != {"request.json", "receipt.json", "evidence"}:
            raise Conflict("unexpected package contents")
        evidence = package / "evidence"
        if evidence.is_symlink() or not evidence.is_dir():
            raise Conflict("invalid evidence directory")
        if {p.name for p in evidence.iterdir()} != {gate + ".json" for gate in GATES}:
            raise Conflict("invalid evidence files")
        return {name: private_read(package / name) for name in PACKAGE_FILES}

    @contextmanager
    def _materialize(self, data):
        with tempfile.TemporaryDirectory(dir=self.root, prefix="package-") as temp:
            directory = Path(temp)
            (directory / "evidence").mkdir(mode=0o700)
            for name in PACKAGE_FILES:
                path = directory / name
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as f:
                    f.write(data[name])
            yield directory

    def submit(self, submitter, package):
        outside_publisher(self.root, submitter)
        original = Path(package)
        if original.is_symlink():
            raise Conflict("package symlink refused")
        package = original.resolve()
        outside_publisher(package, submitter)
        if self.root == package or self.root in package.parents or package in self.root.parents:
            raise Conflict("input package must be outside queue")
        data = self._read_package(package)
        request = Request.parse(data["request.json"])
        # This step only verifies package consistency, NOT authorization.
        with self._materialize(data) as copied:
            verified_request(copied, request)
        submitter.verify_tree(request)
        target = request.tree_sha + ":" + request.path
        if int(submitter.git.run("cat-file", "-s", target)) > MAX_FILE:
            raise Conflict("fixture too large")
        fixture = subprocess.check_output(["git", "cat-file", "blob", target],
                                          cwd=submitter.git.client)
        if len(fixture) > MAX_FILE or decode(fixture) != request.fixture():
            raise Conflict("invalid synthetic fixture")
        data[BLOB] = fixture
        with self.tx() as conn:
            previous = conn.execute("SELECT * FROM requests WHERE request_id=?",
                                    (request.request_id,)).fetchone()
            if previous:
                if self._payloads(conn, request.request_id) != data:
                    raise Conflict("request identity already bound to different payload")
                return self._item(previous)
            try:
                conn.execute("INSERT INTO requests(request_id,source_key,request,state) VALUES (?,?,?,'submitted')",
                             (request.request_id, request.source_key, data["request.json"]))
                conn.executemany("INSERT INTO payloads VALUES (?,?,?)",
                                 ((request.request_id, name, raw) for name, raw in data.items()))
            except sqlite3.IntegrityError as exc:
                raise Conflict("source already in active queue") from exc
            return Item(request.request_id, "submitted", None)

    @staticmethod
    def _item(row):
        if row["state"] not in STATES:
            raise Conflict("invalid queue state")
        return Item(row["request_id"], row["state"], row["commit_sha"])

    def status(self, request_id):
        with self.tx() as conn:
            return self._item(self._row(conn, request_id))

    def counts(self):
        """Aggregate queue state only; no private content or individual scores."""
        with self.tx() as conn:
            result = {state: 0 for state in sorted(STATES)}
            for row in conn.execute("SELECT state,COUNT(*) AS n FROM requests GROUP BY state"):
                if row["state"] not in STATES:
                    raise Conflict("invalid queue state")
                result[row["state"]] = row["n"]
            return result

    def approve(self, request_id, approved_scope):
        with self.tx() as conn:
            row = self._row(conn, request_id)
            request = Request.parse(row["request"])
            if row["state"] != "submitted" or approved_scope != request or not isinstance(approved_scope, Request):
                raise Conflict("approval must match submitted request exactly")
            data = self._payloads(conn, request_id)
            with self._materialize(data) as package:
                if verified_request(package, approved_scope) != request:
                    raise Conflict("stored request mismatch")
            conn.execute("UPDATE requests SET state='approved',approval=? WHERE request_id=?",
                         (canonical(asdict(approved_scope)), request_id))
            return Item(request_id, "approved", None)

    def _claim(self, publisher):
        outside_publisher(self.root, publisher)
        with self.tx() as conn:
            if conn.execute("SELECT 1 FROM requests WHERE state='processing'").fetchone():
                raise Conflict("processing request must be reconciled before next publication")
            row = conn.execute("SELECT * FROM requests WHERE state='approved' ORDER BY seq LIMIT 1").fetchone()
            if row is None:
                return None
            # Read inside the claim transaction: recovery can only see this
            # attempt after commit, so any fence it advances is strictly newer.
            fence = publisher.fence()
            token = uuid.uuid4().hex
            conn.execute("UPDATE requests SET state='processing',token=?,fence=? WHERE request_id=?",
                         (token, fence or ABSENT_FENCE, row["request_id"]))
            return row["request_id"], token

    def _processing(self, request_id, token):
        with self.tx() as conn:
            row = self._row(conn, request_id)
            if row["state"] != "processing" or row["token"] != token:
                raise Conflict("processing attempt fenced")
            request = Request.parse(row["request"])
            if request.request_id != request_id or row["source_key"] != request.source_key:
                raise Conflict("stored request identity mismatch")
            approval = Request.parse(row["approval"])
            data = self._payloads(conn, request_id)
            if approval != request or Request.parse(data["request.json"]) != request:
                raise Conflict("stored approval or payload mismatch")
            fence = Fence(None if row["fence"] == ABSENT_FENCE else row["fence"])
            return request, approval, data, fence

    def _finish(self, request_id, token, state, commit=None):
        if state not in {"applied", "needs_review"} or (state == "applied" and not sha(commit)):
            raise Conflict("invalid completion state")
        with self.tx() as conn:
            cursor = conn.execute(
                "UPDATE requests SET state=?,token=NULL,fence=NULL,commit_sha=? WHERE request_id=? AND state='processing' AND token=?",
                (state, commit, request_id, token))
            if cursor.rowcount != 1:
                raise Conflict("processing attempt fenced")
        return Item(request_id, state, commit)

    @staticmethod
    def _restore_tree(publisher, request, fixture):
        if decode(fixture) != request.fixture():
            raise Conflict("stored fixture differs from approved request")
        publisher.main()  # fetch the base history into a fresh publisher client
        blob = subprocess.check_output(["git", "hash-object", "-w", "--stdin"],
                                       input=fixture, cwd=publisher.git.client).decode().strip()
        entries = publisher.git.run("ls-tree", request.base_sha).splitlines()
        if any(line.endswith("\t" + request.path) for line in entries):
            raise Conflict("duplicate source in reviewed base")
        entries.append(f"100644 blob {blob}\t{request.path}")
        tree = publisher.git.run("mktree", input="\n".join(entries) + "\n")
        if tree != request.tree_sha:
            raise Conflict("restored tree differs from approved tree")

    def process_next(self, publisher):
        outside_publisher(self.root, publisher)
        claim = self._claim(publisher)
        if claim is None:
            return None
        request_id, token = claim
        request, approval, data, fence = self._processing(request_id, token)
        # Deliberately leave processing on exceptions/interruption; never reset
        # automatically to approved or issue another update after uncertainty.
        with self._materialize(data) as package:
            verified_request(package, approval)
            self._restore_tree(publisher, request, data[BLOB])
            self._processing(request_id, token)  # reject a fenced attempt before apply
            result = publisher.apply(package, approval, fence)
        if publisher.find(request, publisher.main()) != result.commit_sha:
            raise Conflict("publication result not observed")
        return self._finish(request_id, token, "applied", result.commit_sha)

    def recover(self, publisher, *, confirmed_stopped=False):
        """Reconcile only. No push. Unapplied recovery requires operator confirmation."""
        outside_publisher(self.root, publisher)
        with self.tx() as conn:
            row = conn.execute("SELECT * FROM requests WHERE state='processing'").fetchone()
            if row is not None:
                request_id, token = row["request_id"], row["token"]
        if row is None:
            return self._reconcile_reviews(publisher)
        request, approval, data, _ = self._processing(request_id, token)
        with self._materialize(data) as package:
            verified_request(package, approval)
        commit = publisher.find(request, publisher.main())
        if commit:
            return self._finish(request_id, token, "applied", commit)
        if confirmed_stopped is not True:
            return Item(request_id, "processing", None)
        # Fence first, then observe: an attempt that has not pushed yet can no
        # longer push; one that already pushed is visible in main below.
        publisher.advance_fence()
        commit = publisher.find(request, publisher.main())
        if commit:
            return self._finish(request_id, token, "applied", commit)
        return self._finish(request_id, token, "needs_review")

    def _reconcile_reviews(self, publisher):
        """Read-only history check: a needs_review request already in main is applied.

        Covers a mistaken operator stop confirmation while an attempt was still
        pushing. Never pushes; absent requests stay needs_review.
        """
        with self.tx() as conn:
            rows = conn.execute("SELECT request_id,request FROM requests "
                                "WHERE state='needs_review' ORDER BY seq").fetchall()
        main = publisher.main()
        for row in rows:
            commit = publisher.find(Request.parse(row["request"]), main)
            if commit:
                with self.tx() as conn:
                    cursor = conn.execute(
                        "UPDATE requests SET state='applied',commit_sha=? "
                        "WHERE request_id=? AND state='needs_review'",
                        (commit, row["request_id"]))
                    if cursor.rowcount != 1:
                        raise Conflict("review state changed during reconciliation")
                return Item(row["request_id"], "applied", commit)
        return None
