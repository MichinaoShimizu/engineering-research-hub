#!/usr/bin/env python3
"""Check editorial scores without changing article content or publication IDs."""
import argparse
import json
from pathlib import Path
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
MAXIMA = dict(investment=25, evidence=25, measurement=20, improvement=15,
              novelty=10, transferability=5)


def front_matter(path):
    match = re.match(r"\A---\s*\n(.*?)\n---(?:\s*\n|$)", path.read_text(encoding="utf-8"), re.S)
    if not match:
        raise ValueError("front matter is missing")
    data = yaml.safe_load(match[1])
    if not isinstance(data, dict):
        raise ValueError("front matter must be a mapping")
    return data


def categories(data):
    value = data.get("categories", [])
    return value.split() if isinstance(value, str) else value


def article_url(path, data):
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})-(.+)\.md", path.name)
    if not match:
        raise ValueError("unexpected post filename")
    year, month, day, slug = match.groups()
    if data.get("permalink"):
        return data["permalink"]
    return "/" + "/".join([*categories(data), year, month, day, slug + ".html"])


def check_rating(rating, allowed_themes, label, errors, *, minimum=None):
    if not isinstance(rating, dict):
        errors.append(f"{label}: missing or invalid rating")
        return
    for key, maximum in MAXIMA.items():
        value = rating.get(key)
        if type(value) is not int or not 0 <= value <= maximum:
            errors.append(f"{label}: {key} must be an integer from 0 to {maximum}")
    score = rating.get("score")
    if type(score) is not int or not 0 <= score <= 100:
        errors.append(f"{label}: score must be an integer from 0 to 100")
    elif all(type(rating.get(key)) is int for key in MAXIMA):
        if score != sum(rating[key] for key in MAXIMA):
            errors.append(f"{label}: score differs from sum of components")
        if minimum is not None and score < minimum:
            errors.append(f"{label}: publication score is below {minimum}")
    themes = rating.get("themes")
    if (not isinstance(themes, list) or not themes or
            any(not isinstance(theme, str) or theme not in allowed_themes for theme in themes)):
        errors.append(f"{label}: themes must be a nonempty list of this topic's formal themes")
    for field in ("reason", "caveat"):
        if not isinstance(rating.get(field), str) or not rating[field].strip():
            errors.append(f"{label}: {field} is required")


def check_post(path, data, topic_themes, stored, reassessed, *, require=False):
    errors = []
    slugs = [slug for slug in categories(data) if slug in topic_themes]
    url = article_url(path, data)
    if not slugs:
        return errors
    label = str(path.name)
    raw_map = data.get("editorial_ratings_by_topic", {})
    stored_entry = stored.get(url, {})
    reassessed_entry = reassessed.get(url, {})
    for value, name in [(raw_map, "editorial_ratings_by_topic"),
                        (stored_entry, "stored rating"), (reassessed_entry, "reassessment")]:
        if not isinstance(value, dict):
            errors.append(f"{label}: {name} must be a mapping")
            return errors
    old_map = stored_entry.get("by_topic", {})
    reassessment_map = reassessed_entry.get("by_topic", {})
    for value, name in [(raw_map, "front matter"), (old_map, "stored ratings"),
                        (reassessment_map, "reassessments")]:
        if not isinstance(value, dict):
            errors.append(f"{label}: {name} must be a mapping")
            return errors
        for extra in set(value) - set(slugs):
            errors.append(f"{label}: {name} contains unrelated topic {extra}")
    multi = len(slugs) > 1
    if multi and (data.get("editorial_rating") or stored_entry.get("score") is not None or
                  reassessed_entry.get("score") is not None):
        errors.append(f"{label}: single rating cannot be used for multiple topics")
    if multi and require and set(raw_map) != set(slugs):
        errors.append(f"{label}: every new multi-topic post needs its own front matter rating")
    for slug in slugs:
        prefix = f"{label} [{slug}]"
        rating = raw_map.get(slug)
        if rating is None:
            rating = old_map.get(slug)
        if rating is None and not multi:
            rating = data.get("editorial_rating", stored_entry if "score" in stored_entry else None)
        if rating is None:
            if multi or require:
                errors.append(f"{prefix}: missing independent rating")
        else:
            check_rating(rating, topic_themes[slug], prefix, errors, minimum=80 if (multi or require) else None)
        review = reassessment_map.get(slug)
        if review is None and not multi and "score" in reassessed_entry:
            review = reassessed_entry
        if review is not None:
            check_rating(review, topic_themes[slug], prefix + " reassessment", errors)
            if isinstance(review, dict):
                if not isinstance(rating, dict) or review.get("original_score") != rating.get("score"):
                    errors.append(f"{prefix}: reassessment original_score differs from publication score")
                if not review.get("reassessed_on") or not review.get("reassessment_reason"):
                    errors.append(f"{prefix}: reassessment date and reason are required")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("posts", nargs="*", type=Path, help="Explicit new posts require ratings (80+)")
    args = parser.parse_args()
    topics = {}
    for path in sorted((ROOT / "_topics").glob("*.md")):
        topic = front_matter(path)
        topics[topic["slug"]] = {theme["name"] for theme in topic["themes"]}
    def read_json(name):
        path = ROOT / "_data" / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    stored = read_json("editorial_ratings.json")
    reassessed = read_json("editorial_reassessments.json")
    posts = args.posts or sorted((ROOT / "_posts").glob("*.md"))
    errors = []
    for path in posts:
        try:
            errors.extend(check_post(path, front_matter(path), topics, stored, reassessed, require=bool(args.posts)))
        except (ValueError, TypeError, KeyError, yaml.YAMLError) as exc:
            errors.append(f"{path}: {exc}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Editorial ratings: PASS ({len(posts)} posts checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
