"""0.4 geliştirme testleri. Girdiler SENTETİK'tir; başarım ölçmez."""
import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cevirizi import VERSION, report, store
from cevirizi.analyze import analyze
from cevirizi.model import load

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "examples" / "sentetik_tr_en.json"

def run(*args):
    return subprocess.run([sys.executable, "-B", "izi.py", *args], cwd=ROOT, capture_output=True, text=True)

class V04(unittest.TestCase):
    def test_version_flag(self):
        out = run("--version")
        self.assertEqual(out.returncode, 0)
        self.assertIn(VERSION, out.stdout)

    def test_csv_one_row_per_card_with_quotes(self):
        result = analyze(load(DEMO), "onceki")
        rows = list(csv.DictReader(io.StringIO(report.csv_text(result))))
        self.assertEqual(len(rows), len(result["cards"]))
        self.assertEqual(tuple(rows[0].keys()), report.CSV_FIELDS)
        for row, card in zip(rows, result["cards"]):
            self.assertEqual(row["card_id"], card["card_id"])
            for a in card["anchors"]:
                col = "source_quotes" if a["side"] == "source" else "target_quotes"
                self.assertIn(a["quote"], row[col])

    def test_csv_carries_last_decision(self):
        project = load(DEMO)
        result = analyze(project, "onceki")
        card = result["cards"][0]["card_id"]
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "kararlar.jsonl"
            store.append(log, result, card, "SENTETİK uzman", store.DECISIONS[0], "test notu")
            fresh = analyze(project, "onceki")
            store.attach(fresh, store.read(log))
            rows = list(csv.DictReader(io.StringIO(report.csv_text(fresh))))
        row = next(r for r in rows if r["card_id"] == card)
        self.assertEqual(row["last_decision"], store.DECISIONS[0])
        self.assertEqual(row["last_reviewer"], "SENTETİK uzman")

    def test_csv_neutralises_formula_cells(self):
        fake = {"cards": [{"card_id": "x", "reason": "=HYPERLINK(1)", "function": "@a", "operation": "+1",
                           "anchors": [{"side": "source", "quote": "-2"}]}]}
        row = next(csv.DictReader(io.StringIO(report.csv_text(fake))))
        self.assertEqual(row["reason"], "'=HYPERLINK(1)")
        self.assertEqual(row["function"], "'@a")
        self.assertEqual(row["operation"], "'+1")
        self.assertEqual(row["source_quotes"], "'-2")
        self.assertEqual(row["card_id"], "x")

    def test_cli_csv_file_and_distinct_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "kartlar.csv"
            done = run("analyze", str(DEMO), "--csv", str(out))
            self.assertEqual(done.returncode, 0, done.stderr)
            text = out.read_text(encoding="utf-8-sig")
            self.assertTrue(text.startswith("card_id,"))
            clash = run("analyze", str(DEMO), "--csv", str(out), "--md", str(out))
            self.assertEqual(clash.returncode, 2)

if __name__ == "__main__":
    unittest.main()
