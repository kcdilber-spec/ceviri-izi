import unittest, json, subprocess, sys, copy
from pathlib import Path
from islev_kartlari import card_report, render
P=Path(__file__).parent
def load(): return json.loads((P/"tests/fixtures/synthetic_v02.json").read_text())
class Tests(unittest.TestCase):
    def test_three_independent_dimensions(self):
        r=card_report(load()); self.assertEqual([c["proposal"] for c in r["cards"]],["korundu","değişti","kısmen_korundu"])
        self.assertEqual(len({c["dimension"] for c in r["cards"]}),3)
    def test_secondary_blocks(self):
        self.assertTrue(all(c["evidence_gate"]=="birincil_nüsha_bekleniyor" for c in card_report(load())["cards"]))
    def test_missing_side(self):
        x=load();x["cards"][0]["anchors"]=x["cards"][0]["anchors"][:1]
        self.assertEqual(card_report(x)["cards"][0]["evidence_gate"],"eksik_çift_kanıtı")
    def test_bad_span(self):
        x=load();x["cards"][0]["anchors"][0]["end"]=999
        with self.assertRaises(ValueError):card_report(x)
    def test_wrong_quote(self):
        x=load();x["cards"][0]["anchors"][0]["quote"]="uydurma"
        with self.assertRaises(ValueError):card_report(x)
    def test_primary_does_not_approve(self):
        x=load()
        for d in x["documents"]:d["kind"]="birincil_transkripsiyon"
        c=card_report(x)["cards"][0]
        self.assertEqual(c["evidence_gate"],"uzman_incelemesi_bekleniyor")
        self.assertIsNone(c["analyst_decision"])
    def test_synthetic_not_primary(self):
        x=load();x["documents"][0]["kind"]="kurmaca"
        self.assertEqual(card_report(x)["cards"][0]["evidence_gate"],"kurmaca_deney")
    def test_duplicate(self):
        x=load();x["cards"].append(copy.deepcopy(x["cards"][0]))
        with self.assertRaises(ValueError): card_report(x)
    def test_stable_id(self):
        self.assertEqual(card_report(load()),card_report(load()))
    def test_cli_report(self):
        p=subprocess.run([sys.executable,str(P/"islev_kartlari.py"),str(P/"tests/fixtures/synthetic_v02.json"),"--report"],check=True,capture_output=True,text=True)
        self.assertIn("birincil_nüsha_bekleniyor",p.stdout)

