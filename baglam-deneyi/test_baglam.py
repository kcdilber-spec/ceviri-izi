import unittest,json,subprocess,sys
from pathlib import Path
from baglam import analyze,experiment,facts
P=Path(__file__).parent
def rows(): return json.loads((P/"kontrast.json").read_text())
class Tests(unittest.TestCase):
    def test_contrast(self):
        r=experiment(rows());self.assertEqual((r["without_context_matches"],r["with_context_matches"]),(2,6))
    def test_offsets(self):
        for p in rows():
            r=analyze(p)
            for side in ("source","target"):
                for e in r[side]["evidence"]:
                    self.assertEqual(e["text"],p[side]["context"][e["start"]:e["end"]])
    def test_different_name(self):
        self.assertIsNone(facts("Selin benim öz ablamdı.","tr","Ayşe")["role"])
    def test_negated(self):
        self.assertIsNone(facts("Ayşe benim öz ablamdı denemez.","tr","Ayşe")["role"])
    def test_embedded(self):
        self.assertIsNone(facts("O, Ayşe benim öz ablamdı dedi.","tr","Ayşe")["role"])
    def test_alignment(self):
        p=rows()[0];p["alignment_confirmed"]=False
        self.assertEqual(analyze(p)["label"],"belirsiz")
    def test_conflict(self):
        self.assertEqual(analyze(rows()[-1])["source"]["status"],"çelişkili")
    def test_same_focal_different_output(self):
        a,b=rows()[0],rows()[4]
        self.assertEqual((a["source"]["focal"],a["target"]["focal"]),(b["source"]["focal"],b["target"]["focal"]))
        self.assertNotEqual(analyze(a)["label"],analyze(b)["label"])
    def test_cli(self):
        r=subprocess.run([sys.executable,str(P/"baglam.py"),str(P/"kontrast.json")],check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(r.stdout)["count"],6)

