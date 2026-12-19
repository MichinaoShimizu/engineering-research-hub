"""Validate portable handoff metadata; never grants write permission."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"version", "work_id", "rules_sha", "mode", "completed", "pending_gates", "next_skill"}
MODES = {"dry-run", "review", "implementation"}
GATES = {"source", "fact-check", "editorial-quality", "trial-reading", "rights", "glossary", "metrics", "ratings", "web-quality", "approval", "conflict", "publication-verification"}

def validate(data):
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ValueError("unexpected or missing fields")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("unsupported version")
    if not isinstance(data["work_id"], str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", data["work_id"]):
        raise ValueError("invalid work id")
    if not isinstance(data["rules_sha"], str) or not re.fullmatch(r"[0-9a-f]{40}", data["rules_sha"]):
        raise ValueError("invalid rules SHA")
    if not isinstance(data["mode"], str) or data["mode"] not in MODES:
        raise ValueError("invalid mode")
    skills = {p.parent.name for p in (ROOT / ".claude/skills").glob("*/SKILL.md")}
    for key, allowed in (("completed", skills), ("pending_gates", GATES)):
        values = data[key]
        if not isinstance(values, list) or any(not isinstance(v, str) or v not in allowed for v in values) or len(set(values)) != len(values):
            raise ValueError("invalid " + key)
    if not isinstance(data["next_skill"], str) or data["next_skill"] not in skills:
        raise ValueError("unknown next skill")
    return data

if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: check_handoff.py FILE.json")
        validate(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
        print("Metadata valid; authorization and evidence must be checked separately.")
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
