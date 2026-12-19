#!/usr/bin/env python3
"""Optional, private, single-coordinator timing. Never publishes or grants approval."""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import secrets
import statistics
import tempfile
import time

TOPICS = ("engineering-economics", "engineering-organization", "engineering-security")
STAGES = ("discovery", "review", "writing", "fact_check", "quality_review",
          "rights_review", "preflight", "publishing")
POST_STAGES = ("ci", "pages", "rss")
OUTCOMES = ("rejected", "blocked", "abandoned")
STAGE_OUTCOMES = ("passed", "failed", "blocked", "unconfirmed")
TRACE_NAME = "trace.json"
MODES = ("publish", "audit", "dry-run", "sandbox")
ALLOWED_MODES = {"live": {"publish", "audit", "dry-run"},
                 "synthetic": {"sandbox", "audit", "dry-run"}}


def boot_marker():
    """Linux boot identity, never reported. Other systems require same host/boot by contract."""
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return None


def init(topic, dataset, mode):
    if topic not in TOPICS or mode not in ALLOWED_MODES.get(dataset, set()):
        raise ValueError("invalid topic, dataset or mode combination")
    directory = Path(tempfile.mkdtemp(prefix="hub-timing-"))
    directory.chmod(0o700)
    trace = {"version": 2, "topic": topic, "dataset": dataset, "mode": mode,
             "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
             "origin_ns": time.monotonic_ns(), "boot": boot_marker(),
             "ended": None, "last_ns": 0, "candidates": {}}
    save(directory, trace)
    return directory


def location(raw):
    directory = Path(raw)
    if (not directory.name.startswith("hub-timing-") or directory.is_symlink()
            or not directory.is_dir() or directory.stat().st_mode & 0o077):
        raise ValueError("use the private directory returned by start")
    if hasattr(os, "getuid") and directory.stat().st_uid != os.getuid():
        raise ValueError("trace directory must be owned by the coordinator")
    return directory


def load(directory):
    directory = location(directory)
    path = directory / TRACE_NAME
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise ValueError("invalid private trace file")
    trace = json.loads(path.read_text())
    if (trace.get("version") != 2
            or trace.get("mode") not in ALLOWED_MODES.get(trace.get("dataset"), set())):
        raise ValueError("unsupported trace version or mode; do not infer the mode")
    return trace


def save(directory, trace):
    directory = location(directory)
    # Atomic replacement, not a multi-writer database. A coordinator serializes all commands.
    fd, name = tempfile.mkstemp(dir=directory, prefix=".trace-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps(trace, separators=(",", ":")) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, directory / TRACE_NAME)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def observe(trace, event, candidate=None, stage=None, outcome=None,
            *, now_ns=None, current_boot=None):
    """Record observed event; tests inject clock, CLI always uses the real clock."""
    if trace["ended"] is not None:
        raise ValueError("run already finished")
    if now_ns is None:
        now_ns = time.monotonic_ns()
        current_boot = boot_marker()
    elapsed = now_ns - trace["origin_ns"]
    if trace["boot"] != current_boot or elapsed < trace["last_ns"]:
        raise ValueError("monotonic clock continuity lost")
    candidates = trace["candidates"]
    if event == "candidate":
        candidate = secrets.token_hex(12)
        candidates[candidate] = {"start": elapsed, "end": None, "outcome": None,
                                 "commit": None, "active": None, "stages": []}
    elif event == "finish":
        # Missing close events stay missing, e.g. interrupted or abandoned work.
        trace["ended"] = elapsed
    else:
        if candidate not in candidates:
            raise ValueError("unknown candidate")
        item = candidates[candidate]
        if item["end"] is not None:
            raise ValueError("candidate already finished")
        if event == "begin":
            allowed = POST_STAGES if item["commit"] is not None else STAGES
            if trace["mode"] in ("audit", "dry-run") and stage == "publishing":
                raise ValueError("audit/dry-run cannot record publication")
            if stage not in allowed or item["active"] is not None:
                raise ValueError("invalid or overlapping stage")
            item["active"] = {"stage": stage, "start": elapsed}
        elif event == "end":
            if (outcome not in STAGE_OUTCOMES or item["active"] is None
                    or item["active"]["stage"] != stage):
                raise ValueError("no matching active stage or invalid outcome")
            item["stages"].append(dict(item["active"], end=elapsed, outcome=outcome))
            item["active"] = None
        elif event == "commit":
            if trace["mode"] in ("audit", "dry-run"):
                raise ValueError("audit/dry-run cannot record a commit")
            if item["commit"] is not None or item["active"] is not None:
                raise ValueError("commit already observed or stage still active")
            # An observation, not an authorization or substitute for Git verification.
            item["commit"] = elapsed
        elif event == "close":
            if item["active"] is not None:
                raise ValueError("close the active stage first")
            if item["commit"] is not None:
                if outcome != "committed":
                    raise ValueError("observed commits must not be recategorized")
            elif outcome not in OUTCOMES:
                raise ValueError("no observed commit or invalid terminal outcome")
            item["outcome"], item["end"] = outcome, elapsed
        else:
            raise ValueError("unknown event")
    trace["last_ns"] = elapsed
    return candidate


def distribution(values):
    """Nearest-rank p90; seconds, explicit sample sizes and null for missing."""
    if not values:
        return {"n": 0, "median_seconds": None, "p90_seconds": None}
    values = sorted(v / 1e9 for v in values)
    return {"n": len(values), "median_seconds": round(statistics.median(values), 3),
            "p90_seconds": round(values[math.ceil(len(values) * .9) - 1], 3)}


def report(trace):
    candidates = list(trace["candidates"].values())
    commits = [c["commit"] for c in candidates if c["commit"] is not None]
    stages = {}
    for stage in STAGES + POST_STAGES:
        spans = [s for c in candidates for s in c["stages"] if s["stage"] == stage]
        stages[stage] = {
            **distribution([s["end"] - s["start"] for s in spans]),
            "outcomes": {o: sum(s["outcome"] == o for s in spans) for o in STAGE_OUTCOMES},
            "candidates_without_completed_span": sum(
                not any(s["stage"] == stage for s in c["stages"])
                for c in candidates if stage in STAGES or c["commit"] is not None),
        }
    gaps = []
    for c in candidates:
        pre = [s for s in c["stages"] if s["stage"] in STAGES]
        if c["commit"] is not None and set(s["stage"] for s in pre) == set(STAGES):
            gaps.append(c["commit"] - c["start"] -
                        sum(s["end"] - s["start"] for s in pre))
    return {
        "version": 2, "topic": trace["topic"], "dataset": trace["dataset"],
        "mode": trace["mode"],
        "started_utc": trace["started_utc"],
        "run_finished": trace["ended"] is not None,
        "run_elapsed_seconds": None if trace["ended"] is None else round(trace["ended"] / 1e9, 3),
        "candidates_started": len(candidates), "commits_observed": len(commits),
        "candidate_outcomes": {o: sum(c["outcome"] == o for c in candidates)
                               for o in ("committed",) + OUTCOMES},
        "candidates_unclosed": sum(c["end"] is None for c in candidates),
        "run_to_first_commit_seconds": round(min(commits) / 1e9, 3) if commits else None,
        "run_to_last_observed_commit_seconds": round(max(commits) / 1e9, 3) if commits else None,
        "candidate_to_commit": distribution([c["commit"] - c["start"]
                                            for c in candidates if c["commit"] is not None]),
        "unassigned_precommit": distribution(gaps),
        "stages": stages,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    start = sub.add_parser("start")
    start.add_argument("--topic", choices=TOPICS, required=True)
    start.add_argument("--dataset", choices=("live", "synthetic"), required=True)
    start.add_argument("--mode", choices=MODES, required=True)
    for event in ("candidate", "begin", "end", "commit", "close", "finish", "report"):
        cmd = sub.add_parser(event)
        cmd.add_argument("trace", type=Path)
        if event in ("begin", "end", "commit", "close"):
            cmd.add_argument("candidate")
        if event in ("begin", "end"):
            cmd.add_argument("stage", choices=STAGES + POST_STAGES)
        if event in ("end", "close"):
            cmd.add_argument("outcome", choices=STAGE_OUTCOMES if event == "end"
                             else ("committed",) + OUTCOMES)
    args = p.parse_args()
    try:
        if args.command == "start":
            print(init(args.topic, args.dataset, args.mode))
            return
        trace = load(args.trace)
        if args.command == "report":
            print(json.dumps(report(trace), ensure_ascii=False, indent=2))
            return
        candidate = observe(trace, args.command, getattr(args, "candidate", None),
                            getattr(args, "stage", None), getattr(args, "outcome", None))
        save(args.trace, trace)
        if args.command == "candidate":
            print(candidate)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.exit(1, f"timing unavailable: {exc}\n")


if __name__ == "__main__":
    main()
