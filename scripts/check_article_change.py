"""Check identity and publication-time ratings in ordinary article updates.

Publication-time ratings are a record of the judgment made when an article
was published. Re-evaluating an article (including articles published before
the current rules) is allowed, but only by adding or updating an entry in
_data/editorial_reassessments.json while keeping original_score. Rewriting
the publication-time rating itself would erase that history and is rejected.
"""
import argparse
import json
from pathlib import Path
from check_ratings import front_matter

PROTECTED = ("date", "permalink", "categories", "slug", "id",
             "editorial_rating", "editorial_ratings_by_topic")


def validate(old, new):
    if old.name != new.name:
        raise ValueError("post filename changed")
    a, b = front_matter(old), front_matter(new)
    for key in PROTECTED:
        if a.get(key) != b.get(key):
            if key.startswith("editorial_rating"):
                raise ValueError("publication-time rating changed: " + key
                                 + " (record a reassessment instead)")
            raise ValueError("protected field changed: " + key)


def _mapping(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(isinstance(v, dict) for v in data.values()):
        raise ValueError(f"{path}: ledger must map article URLs to objects")
    return data


def ratings_ledger(old, new):
    """Existing publication-time ratings are immutable; new entries may be added."""
    for url, entry in old.items():
        if url not in new:
            raise ValueError("published rating removed: " + url)
        if new[url] != entry:
            raise ValueError("published rating changed: " + url
                             + " (record a reassessment instead)")


def _original_scores(entry):
    scores = {}
    if "original_score" in entry:
        scores[None] = entry["original_score"]
    by_topic = entry.get("by_topic", {})
    if isinstance(by_topic, dict):
        for topic, review in by_topic.items():
            if isinstance(review, dict) and "original_score" in review:
                scores[topic] = review["original_score"]
    return scores


def reassessment_ledger(old, new):
    """Reassessments may be added or revised; original_score and history stay."""
    for url, entry in old.items():
        if url not in new:
            raise ValueError("reassessment history removed: " + url)
        after = _original_scores(new[url])
        for topic, score in _original_scores(entry).items():
            if topic not in after:
                raise ValueError("reassessment history removed: " + url)
            if after[topic] != score:
                raise ValueError("original_score changed: " + url)


LEDGERS = {"ratings": ratings_ledger, "reassessments": reassessment_ledger}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("old", type=Path)
    p.add_argument("new", type=Path)
    p.add_argument("--ledger", choices=sorted(LEDGERS))
    args = p.parse_args()
    if args.ledger:
        LEDGERS[args.ledger](_mapping(args.old), _mapping(args.new))
        print("Publication-time rating history preserved.")
    else:
        validate(args.old, args.new)
        print("Identity check passed; semantic review still required.")
