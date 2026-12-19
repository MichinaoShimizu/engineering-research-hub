"""Validate the public bibliographic candidate queue (not article quality)."""
import json
from pathlib import Path
import sys
import yaml

root = Path(__file__).resolve().parents[1]
data = yaml.safe_load((root / "editorial/candidates.yml").read_text())
assert data["version"] == 1
assert isinstance(data["candidates"], list)
seen = set()
urls = set()
for c in data["candidates"]:
    assert set(c) <= {"id", "title", "source_url", "topics", "status", "attempts", "blocker", "published_path"}
    assert isinstance(c["id"], str) and c["id"] and c["id"] not in seen
    seen.add(c["id"])
    assert c["source_url"].startswith("https://") and c["source_url"] not in urls
    urls.add(c["source_url"])
    assert c["status"] in {"discovered", "retry", "rejected", "published"}
    assert isinstance(c["attempts"], int) and c["attempts"] >= 0
    assert c["topics"] and all((root / "_topics" / (t + ".md")).is_file() for t in c["topics"])
    if c["status"] == "published":
        p = c["published_path"]
        assert p.startswith("_posts/") and Path(p).parent == Path("_posts") and (root / p).is_file()
for line in (root / "editorial/runs.jsonl").read_text().splitlines():
    if line.strip():
        assert isinstance(json.loads(line), dict)
print("Candidate queue OK")
