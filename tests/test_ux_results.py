import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from check_ux_results import evaluate

class UXResultsTests(unittest.TestCase):
    def setUp(self):
        self.spec={"version":1,"tasks":[{"id":"discover","required":True}]}
        self.report={"version":1,"method":"synthetic","width":390,"results":[]}
    def test_missing(self):
        result=evaluate(self.spec,self.report)
        self.assertIsNone(result["success_rate"])
        self.assertEqual(result["blocked"],["discover"])
    def test_pass(self):
        self.report["results"]=[{"id":"discover","status":"pass","actions":2}]
        self.assertEqual(evaluate(self.spec,self.report)["blocked"],[])
    def test_fail(self):
        self.report["results"]=[{"id":"discover","status":"fail"}]
        self.assertEqual(evaluate(self.spec,self.report)["success_rate"],0)
    def test_duplicate(self):
        self.report["results"]=[{"id":"discover","status":"pass"}]*2
        with self.assertRaises(ValueError): evaluate(self.spec,self.report)
