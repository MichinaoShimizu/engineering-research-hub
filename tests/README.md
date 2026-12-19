# Isolated editorial tests

Run `python -m unittest discover -s tests -v` with PyYAML installed. All candidate fixtures are generated in temporary directories; no Economics posts are read or modified. Tests cover candidate validation and skill file structure, not semantic research quality, real publishing, concurrency, RSS or Mermaid rendering. Those require separate isolated integration or scenario tests. CI has read-only repository permissions.

## Runtime coordination

`python -m unittest discover -s tests -p test_runtime_coordination.py -v` uses two independent clients and a fresh local bare Git repository per test. It exercises real Git atomic pushes, divergent refs, lease contention, stale tokens, expiry, and interrupted synthetic updates. No production credentials, remotes, posts or state branches are used. This is a sandbox-only prototype; real agent adapters and deployment remain unverified.

## Runtime readiness records

`python -m unittest discover -s tests -p test_runtime_readiness.py -v` validates historical synthetic conformance report schemas and fail-closed readiness behavior. Historical incomplete reports are valid records, not activation grants. To evaluate prerequisites, use an independently fetched current main SHA and `--require-ready`. No GitHub writes are made by the tests.
