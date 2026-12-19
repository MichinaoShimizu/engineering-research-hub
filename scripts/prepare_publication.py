"""Build and verify private receipts from staged Git content and review evidence."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from check_preflight_receipt import GATES, validate

def git(*args):
    return subprocess.check_output(["git", *args]).decode().strip()

def outside(path, root):
    path = path.resolve()
    if path == root or root in path.parents:
        raise ValueError("private evidence must be outside repository")
    return path

def build(base, evidence):
    root = Path(git("rev-parse", "--show-toplevel")).resolve()
    evidence = outside(evidence, root)
    if git("rev-parse", "HEAD") != base:
        raise ValueError("HEAD differs from supplied base")
    tree = git("write-tree")
    raw = subprocess.check_output(["git","diff","--cached","--name-status","-z","--no-renames",base,"--","_posts/"]).decode()
    fields = raw.split("\0")
    statuses = set(fields[:-1:2])
    if not statuses or not statuses <= {"A","M"}:
        raise ValueError("no article changes or unsupported change")
    kind = "mixed" if len(statuses)==2 else ("new" if "A" in statuses else "update")
    gates = {}
    for name in sorted(GATES):
        data = (evidence/(name+".json")).read_bytes()
        item = json.loads(data)
        if item.get("base_sha") != base or item.get("tree_sha") != tree:
            raise ValueError("stale evidence: "+name)
        gates[name] = {"status":item["status"],"evidence_sha256":hashlib.sha256(data).hexdigest()}
    receipt = dict(version=1,base_sha=base,tree_sha=tree,mode="publish",change_kind=kind,gates=gates)
    validate(receipt,base,tree)
    return receipt

def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["create","verify"])
    p.add_argument("--base",required=True)
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--receipt",type=Path,required=True)
    args=p.parse_args()
    path=outside(args.receipt,Path(git("rev-parse","--show-toplevel")).resolve())
    receipt=build(args.base,args.evidence)
    if args.command=="create":
        with path.open("x") as out:
            json.dump(receipt,out,indent=2)
    elif json.loads(path.read_text()) != receipt:
        raise ValueError("receipt differs from current evidence or staged tree")
    print("Prepared/verified; no commit or push performed.")

if __name__=="__main__":
    main()
