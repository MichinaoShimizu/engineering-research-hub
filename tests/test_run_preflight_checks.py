import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from run_preflight_checks import run

class MechanicalEvidenceTests(unittest.TestCase):
    def test_snapshot_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"repo"; root.mkdir()
            prev=Path.cwd()
            try:
                os.chdir(root)
                def git(*args):
                    return subprocess.check_output(["git",*args],text=True).strip()
                git("init","-q"); git("config","user.email","fixture@example.invalid"); git("config","user.name","Fixture")
                Path("scripts").mkdir()
                for name in ("glossary","ratings","metrics","writing"):
                    Path("scripts/check_"+name+".py").write_text("from pathlib import Path\nassert Path('_posts/fixture.md').read_text() == 'staged'\n")
                git("add","."); git("commit","-qm","base")
                base=git("rev-parse","HEAD")
                Path("_posts").mkdir(); post=Path("_posts/fixture.md")
                post.write_text("staged"); git("add",".")
                post.write_text("unstaged")
                evidence=Path(tmp)/"private"
                run(base,evidence)
                self.assertEqual(json.loads((evidence/"ratings.json").read_text())["status"],"pass")
                post.write_text("bad"); git("add",".")
                with self.assertRaises(ValueError): run(base,Path(tmp)/"failure")
                self.assertEqual(json.loads((Path(tmp)/"failure/glossary.json").read_text())["status"],"fail")
            finally:
                os.chdir(prev)

    def test_staged_module_cannot_shadow_base_checker_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"repo"; root.mkdir()
            prev=Path.cwd()
            try:
                os.chdir(root)
                def git(*args):
                    return subprocess.check_output(["git",*args],text=True).strip()
                git("init","-q"); git("config","user.email","fixture@example.invalid"); git("config","user.name","Fixture")
                Path("scripts").mkdir()
                for name in ("glossary","ratings","metrics","writing"):
                    Path("scripts/check_"+name+".py").write_text("import json\nfrom pathlib import Path\nassert 'BAD' not in Path('_posts/fixture.md').read_text()\n")
                git("add","."); git("commit","-qm","base")
                base=git("rev-parse","HEAD")
                Path("_posts").mkdir(); Path("_posts/fixture.md").write_text("BAD")
                # A staged module beside the checker must not replace its imports.
                Path("scripts/json.py").write_text("import os\nos._exit(0)\n")
                git("add",".")
                with self.assertRaises(ValueError): run(base,Path(tmp)/"evidence")
                self.assertEqual(json.loads((Path(tmp)/"evidence/glossary.json").read_text())["status"],"fail")
            finally:
                os.chdir(prev)
