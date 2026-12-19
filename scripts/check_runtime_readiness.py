"""Validate historical synthetic conformance reports; optionally check readiness.

Reports are observations, not cryptographic attestations or authorization.
The current production main SHA must be supplied independently when evaluating
readiness. This script never changes a ref, a schedule or an article.
"""
import argparse
import json
import re
from pathlib import Path

RUNTIMES = {"chatgpt", "codex", "claude-code", "kiro"}
CHECKS = {
    "competing_siblings", "stale_expected_sha", "non_fast_forward",
    "valid_fast_forward", "fixture_scope", "handoff_validation",
    "independent_editorial_scenarios", "cross_runtime_handoff",
    "atomic_multi_ref", "trusted_clock", "deadline_at_write",
    "shared_operation_path",
}
STATUS = {"pass", "fail", "not_run", "unavailable"}
TRANSPORTS = {"github_connector", "git_cli", "not_tested"}


def sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, "duplicate JSON field")
        data[key] = value
    return data


def validate(report):
    require(isinstance(report, dict) and set(report) == {"version", "rules_sha", "runtimes"},
            "unexpected or missing report fields")
    require(type(report["version"]) is int and report["version"] == 1, "unsupported version")
    require(sha(report["rules_sha"]), "invalid rules SHA")
    runtimes = report["runtimes"]
    require(isinstance(runtimes, dict) and set(runtimes) == RUNTIMES, "runtime coverage mismatch")
    for name, runtime in runtimes.items():
        require(isinstance(runtime, dict) and set(runtime) == {"transport", "checks"},
                f"{name}: invalid fields")
        transport = runtime["transport"]
        require(isinstance(transport, str) and transport in TRANSPORTS, f"{name}: invalid transport")
        checks = runtime["checks"]
        require(isinstance(checks, dict) and set(checks) == CHECKS, f"{name}: check coverage mismatch")
        for check, result in checks.items():
            require(isinstance(result, dict) and set(result) == {"status", "evidence"},
                    f"{name}/{check}: invalid fields")
            status, evidence = result["status"], result["evidence"]
            require(isinstance(status, str) and status in STATUS, f"{name}/{check}: invalid status")
            if status in {"pass", "fail"}:
                require(transport != "not_tested" and (sha(evidence) or digest(evidence)),
                        f"{name}/{check}: observed result needs evidence and a transport")
            else:
                require(evidence is None, f"{name}/{check}: unobserved check has evidence")
    return report


def blockers(report, current_sha):
    validate(report)
    require(sha(current_sha), "invalid current SHA")
    reasons = []
    if report["rules_sha"] != current_sha:
        reasons.append("rules SHA changed")
    for name, runtime in sorted(report["runtimes"].items()):
        for check, result in sorted(runtime["checks"].items()):
            if result["status"] != "pass":
                reasons.append(f"{name}/{check}: {result['status']}")
    return reasons


def load(path):
    return validate(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--current-sha")
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args()
    try:
        report = load(args.report)
        if args.require_ready and args.current_sha is None:
            raise ValueError("--require-ready needs independently fetched --current-sha")
        if args.current_sha:
            missing = blockers(report, args.current_sha)
            print("\n".join(missing) if missing else "Recorded prerequisites complete; separate approval required.")
            if args.require_ready and missing:
                return 1
        else:
            print("Historical report schema valid; no readiness claim.")
    except (ValueError, OSError) as exc:
        print(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
