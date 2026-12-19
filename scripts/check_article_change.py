"""Check identity preservation in ordinary article updates."""
import argparse
from pathlib import Path
from check_ratings import front_matter

def validate(old, new):
    if old.name != new.name:
        raise ValueError("post filename changed")
    a, b = front_matter(old), front_matter(new)
    for key in ("date", "permalink", "categories", "slug", "id"):
        if a.get(key) != b.get(key):
            raise ValueError("protected field changed: " + key)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("old", type=Path)
    p.add_argument("new", type=Path)
    args = p.parse_args()
    validate(args.old, args.new)
    print("Identity check passed; semantic review still required.")
