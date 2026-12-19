import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from prepare_publication import build, GATES, outside

class PrepareTests(unittest.TestCase):
    def test_private_path(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve()
            with self.assertRaises(ValueError): outside(root/"receipt.json",root)
    def test_staged_tree_and_evidence(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/"repo"; root.mkdir()
            evidence=Path(t)/"private"; evidence.mkdir()
            previous=Path.cwd()
            try:
                os.chdir(root)
                def git(*args):
                    return subprocess.check_output(["git",*args],text=True).strip()
                git("init","-q")
                git("config","user.email","fixture@example.invalid")
                git("config","user.name","Fixture")
                Path("README").write_text("fixture")
                git("add","."); git("commit","-qm","base")
                base=git("rev-parse","HEAD")
                Path("_posts").mkdir()
                post=Path("_posts/2026-01-01-organization-fixture.md")
                post.write_text("synthetic")
                git("add",".")
                tree=git("write-tree")
                for name in GATES:
                    (evidence/(name+".json")).write_text(json.dumps(dict(status="pass",base_sha=base,tree_sha=tree)))
                self.assertEqual(build(base,evidence)["change_kind"],"new")
                post.write_text("changed"); git("add",".")
                with self.assertRaises(ValueError): build(base,evidence)
            finally:
                os.chdir(previous)
