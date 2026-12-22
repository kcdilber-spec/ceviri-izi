import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from ceviri_izi import analyze, detect, read_jsonl, review, report
P=Path(__file__).parent
def rows(): return read_jsonl(P/"ornekler.jsonl")
class Tests(unittest.TestCase):
    def test_expected(self):
        for p in rows():
            with self.subTest(pair=p["id"]):
                self.assertEqual(set(p["expected_categories"]),{c["kind"] for c in analyze(p)})
    def test_offsets(self):
        for p in rows()+read_jsonl(P/"sinir_ornekleri.jsonl"):
            for c in analyze(p):
                for side in ["source","target"]:
                    for e in c[side+"_evidence"]:
                        self.assertEqual(e["text"],p[side][e["start"]:e["end"]])
                        if "person_span" in e:
                            z=e["person_span"]; self.assertEqual(z["text"],p[side][z["start"]:z["end"]])
    def test_review_required(self):
        for row in detect(rows()):
            for c in row["cards"]:
                self.assertEqual(c["status"],"inceleme_bekliyor")
                self.assertIsNone(c["decision"])
    def test_stable_ids(self):
        self.assertEqual(detect(rows()),detect(rows()))
        p=rows()[0]; old=analyze(p)[0]["card_id"]; p["source_revision"]="2"
        self.assertNotEqual(old,analyze(p)[0]["card_id"])
    def test_duplicate(self):
        with self.assertRaises(ValueError): detect([rows()[0],rows()[0]])
    def test_direction_and_empty_source(self):
        p=rows()[0]; p["target_lang"]="tr"
        with self.assertRaises(ValueError): analyze(p)
        p=rows()[0]; p["source"]=""
        with self.assertRaises(ValueError): analyze(p)
    def test_unmatched_scope(self):
        p=rows()[1]; p["target"]="They were ready."
        c=analyze(p)[0]; self.assertEqual(c["target_evidence"],[])
        self.assertEqual(c["target_scope"]["end"],len(p["target"]))
    def test_context_not_turned_into_evidence(self):
        p=rows()[6]; p["context_before_source"]="Anita said something."
        self.assertEqual(analyze(p),[])
    def test_review_appends_and_keeps_card(self):
        with tempfile.TemporaryDirectory() as d:
            cards=Path(d)/"cards.jsonl"; log=Path(d)/"log.jsonl"; r=detect([rows()[0]])
            cards.write_text(json.dumps(r[0],ensure_ascii=False)+"\n",encoding="utf-8")
            initial=cards.read_bytes(); cid=r[0]["cards"][0]["card_id"]
            for choice in ["kanıt_yetersiz","tercih_savunulabilir"]:
                review(cards,log,cid,"TEST-KURMACA",choice,"Test kararı")
            self.assertEqual([x["revision"] for x in read_jsonl(log)],[1,2])
            self.assertEqual(cards.read_bytes(),initial)
            with self.assertRaises(ValueError): review(cards,log,"bad","TEST","sorun","Test")
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/"cards.jsonl"; md=Path(d)/"r.md"
            proc=subprocess.run([sys.executable,str(P/"ceviri_izi.py"),"analyze",str(P/"ornekler.jsonl"),"--output",str(output),"--report",str(md)],check=True,capture_output=True,text=True)
            self.assertEqual(json.loads(proc.stdout)["pairs"],12)
            self.assertEqual(len(read_jsonl(output)),12)
            self.assertIn("kına",md.read_text())

