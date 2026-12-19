"""Run mechanical checks on the exact staged snapshot, without publishing."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from prepare_publication import git, outside

def run(base, evidence):
    root = Path(git("rev-parse","--show-toplevel")).resolve()
    evidence = outside(evidence,root)
    if git("rev-parse","HEAD") != base:
        raise ValueError("HEAD differs from base")
    tree = git("write-tree")
    raw = subprocess.check_output(["git","diff","--cached","--name-status","-z","--no-renames",base,"--","_posts/"]).decode().split("\0")
    changes = list(zip(raw[:-1:2],raw[1:-1:2]))
    if not changes or any(s not in ("A","M") or Path(p).parent != Path("_posts") or not p.endswith(".md") for s,p in changes):
        raise ValueError("unsupported or empty article changes")
    targets = [p for s,p in changes]
    new = [p for s,p in changes if s=="A"]
    evidence.mkdir(parents=True,exist_ok=True)
    if any((evidence/(g+".json")).exists() for g in ("glossary","ratings","metrics","writing")):
        raise ValueError("evidence already exists")
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp)
        env = dict(os.environ,GIT_INDEX_FILE=str(snapshot/"index"))
        subprocess.run(["git","read-tree",tree],env=env,check=True)
        subprocess.run(["git","checkout-index","--all","--prefix="+tmp+"/"],env=env,check=True)
        for gate,script,subset in (("glossary","check_glossary.py",targets),("ratings","check_ratings.py",new),("metrics","check_metrics.py",targets),("writing","check_writing.py",targets)):
            script_path = snapshot/"scripts"/script
            if script_path.is_symlink():
                raise ValueError("unexpected checker symlink")
            script_path.write_bytes(subprocess.check_output(["git","show",base+":scripts/"+script]))
            results=[]
            for args in ([[] ,subset] if subset else [[]]):
                # -P: never prepend the staged scripts/ directory to sys.path, so staged
                # modules (e.g. scripts/yaml.py) cannot shadow the base checker's imports.
                proc=subprocess.run([sys.executable,"-P",str(script_path),*args],cwd=snapshot,capture_output=True,timeout=120)
                results.append(dict(args=args,returncode=proc.returncode,stdout_sha256=hashlib.sha256(proc.stdout).hexdigest(),stderr_sha256=hashlib.sha256(proc.stderr).hexdigest()))
                if proc.returncode:
                    sys.stderr.buffer.write(proc.stdout+proc.stderr)
            status="pass" if all(r["returncode"]==0 for r in results) else "fail"
            with (evidence/(gate+".json")).open("x") as out:
                json.dump(dict(status=status,base_sha=base,tree_sha=tree,results=results),out,indent=2)
            if status!="pass":
                raise ValueError("mechanical gate failed: "+gate)
    if git("write-tree") != tree or git("rev-parse","HEAD") != base:
        raise ValueError("staged state changed during checks")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--base",required=True)
    p.add_argument("--evidence",type=Path,required=True)
    a=p.parse_args()
    run(a.base,a.evidence)
