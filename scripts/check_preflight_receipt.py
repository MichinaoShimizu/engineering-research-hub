"""Validate a private preflight receipt against the intended Git tree."""
import argparse
import json
import re
from pathlib import Path

GATES = {"facts", "editorial", "rights", "ratings", "glossary", "metrics", "display", "rss", "change_review", "trial_reading"}
def validate(receipt, base, tree):
    if not isinstance(receipt, dict) or set(receipt) != {"version","base_sha","tree_sha","mode","change_kind","gates"}:
        raise ValueError("invalid receipt fields")
    if type(receipt["version"]) is not int or receipt["version"] != 1:
        raise ValueError("invalid version")
    for value in (base, tree, receipt["base_sha"], receipt["tree_sha"]):
        if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{40}", value):
            raise ValueError("invalid SHA")
    if receipt["base_sha"] != base or receipt["tree_sha"] != tree:
        raise ValueError("reviewed base/tree differs")
    if receipt["mode"] != "publish" or receipt["change_kind"] not in ("new","update","mixed"):
        raise ValueError("invalid publication mode or change kind")
    gates = receipt["gates"]
    if not isinstance(gates, dict) or set(gates) != GATES:
        raise ValueError("missing or unknown gates")
    for name, gate in gates.items():
        if not isinstance(gate, dict) or set(gate) != {"status","evidence_sha256"}:
            raise ValueError("invalid gate: "+name)
        allowed = {"pass"}
        if name == "change_review" and receipt["change_kind"] == "new":
            allowed.add("not_applicable")
        if gate["status"] not in allowed:
            raise ValueError("gate not passed: "+name)
        if not isinstance(gate["evidence_sha256"], str) or not re.fullmatch("[0-9a-f]{64}", gate["evidence_sha256"]):
            raise ValueError("invalid evidence digest: "+name)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("receipt", type=Path)
    p.add_argument("--base", required=True)
    p.add_argument("--tree", required=True)
    args = p.parse_args()
    validate(json.loads(args.receipt.read_text()), args.base, args.tree)
    print("Receipt structure and supplied SHA match; evidence and authority require separate verification.")
