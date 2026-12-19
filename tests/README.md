# Isolated editorial tests

Run `python -m unittest discover -s tests -v` with PyYAML installed. All candidate fixtures are generated in temporary directories; no Economics posts are read or modified. Tests cover candidate validation and skill file structure, not semantic research quality, real publishing, concurrency, RSS or Mermaid rendering. Those require separate isolated integration or scenario tests. CI has read-only repository permissions.

## Runtime coordination

`python -m unittest discover -s tests -p test_runtime_coordination.py -v` uses two independent clients and a fresh local bare Git repository per test. It exercises real Git atomic pushes, divergent refs, lease contention, stale tokens, expiry, and interrupted synthetic updates. No production credentials, remotes, posts or state branches are used. This is a sandbox-only prototype; real agent adapters and deployment remain unverified.

## Runtime readiness records

`python -m unittest discover -s tests -p test_runtime_readiness.py -v` validates historical synthetic conformance report schemas and fail-closed readiness behavior. Historical incomplete reports are valid records, not activation grants. To evaluate prerequisites, use an independently fetched current main SHA and `--require-ready`. No GitHub writes are made by the tests.

## Central publication sandbox

`python -m unittest discover -s tests -p test_central_publication.py -v` tests a private synthetic request bound to an existing preflight receipt, independently supplied scope, exact tree, and single-ref update. It checks evidence tampering, duplicate source and request identity, competing pushes, lost responses, and replay. All repositories and packages are temporary and local; no production adapter, credentials, actual articles or notifications are used. It does not attest to independent approval, semantic research review, or production authority.

## Private publication queue sandbox

`python -m unittest discover -s tests -p test_private_publication_queue.py -v` uses a private temporary SQLite directory and local synthetic Git repositories. It exercises transactional queue state, independent supplied approval scope, exact payload restoration into a new Git client, competing OS processes, forced process exits before/after Git publication, history-based recovery, tampering rejection and aggregate-only counts. It makes no production writes and does not prove multi-host security, approval authenticity, or a private network transport.

## Private editorial timing

`python -m unittest discover -s tests -p test_editorial_timing.py -v` uses synthetic clocks and a real local CLI in temporary private directories, with no posts, network, or Git writes. Tests cover complete/partial traces, rejection, separate post-commit checks, repeat attempts, clock discontinuity, missing denominators, access modes and aggregate distributions. These are timing instrumentation tests, not actual live editorial performance or proof of publication.
