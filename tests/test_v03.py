"""0.3 testleri. Buradaki tüm yeni metinler SENTETİK'tir; başarım ölçmez."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from cevirizi import convert, report, store
from cevirizi.analyze import analyze
from cevirizi.evaluate import evaluate, texts_digest
from cevirizi.model import ProjectError, validate
from cevirizi.server import make_server

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_v03.json"
DEMO = ROOT / "examples" / "sentetik_tr_en.json"

# Ayrıştırılmış yayın adayındaki sabit dosya ve simüle test girdisi özetleri.
RELEASE_HASHES = json.loads((ROOT / "tests" / "release_fixture_sha256.json").read_text(encoding="utf-8"))

def project(source, target, sl="tr", tl="en", align=None, **extra):
    """source/target: [metin] veya [(metin, paragraf)]."""
    def doc(side, lang, rows, prefix):
        segments = []
        for i, row in enumerate(rows, 1):
            text, para = row if isinstance(row, tuple) else (row, "p1")
            segments.append({"id": f"{prefix}{i}", "text": text, "paragraph": para})
        return {"id": prefix, "side": side, "language": lang, "kind": "kurmaca", "title": "SENTETİK",
                "edition": "SENTETİK", "translator": "yok", "revision": "1", "license": "proje kurmacası",
                "locator": "test", "segments": segments}
    if align is None:
        align = [([f"s{i}"], [f"t{i}"]) for i in range(1, len(source) + 1)]
    return dict({"schema": "cevirizi.project/0.3", "id": "T", "title": "SENTETİK test",
                 "brief": {"purpose": "test", "audience": "test", "genre": "test", "period": "test"},
                 "documents": [doc("source", sl, source, "s"), doc("target", tl, target, "t")],
                 "alignments": [{"id": f"a{i}", "source": a, "target": b} for i, (a, b) in enumerate(align, 1)]},
                **extra)

def cards(data, rule=""):
    return [c for c in analyze(validate(data))["cards"] if c.get("rule", "").startswith(rule)]

def span(text, quote, segment):
    lo = text.index(quote)
    return {"segment": segment, "start": lo, "end": lo + len(quote), "quote": quote}

class Regression(unittest.TestCase):
    def test_release_fixture_integrity(self):
        for name, expected in RELEASE_HASHES.items():
            with self.subTest(name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected)

    def test_legacy_entry_points_and_passthrough(self):
        direct = subprocess.run([sys.executable, "-B", "islev_kartlari.py", "tests/fixtures/synthetic_v02.json"], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout
        unified = subprocess.run([sys.executable, "-B", "izi.py", "kartlar", "tests/fixtures/synthetic_v02.json"], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout
        self.assertEqual(direct, unified)
        self.assertEqual(direct, (ROOT / "tests/fixtures/synthetic_v02_expected.json").read_text(encoding="utf-8"))
        out = subprocess.run([sys.executable, "-B", "izi.py", "baglam", "baglam-deneyi/kontrast.json"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out)["with_context_matches"], 6)

    def test_import_old_formats(self):
        rows = [json.loads(x) for x in (ROOT / "onceki-0.1/ornekler.jsonl").read_text().splitlines()]
        tr_en = [r for r in rows if r["source_lang"] == "tr"]
        validate(convert.from_v01(tr_en, "v01"))
        case = json.loads((ROOT / "tests/fixtures/synthetic_v02.json").read_text())
        result = analyze(validate(convert.from_v02(case)))
        self.assertEqual([c["effect"] for c in result["cards"]], ["korundu", "değişti", "kısmen_korundu"])

class Linguistic(unittest.TestCase):
    def kin_project(self, source_fact, target_fact):
        s = [source_fact + " Abla, bir bakar mısın?"]
        t = [target_fact + " Sis, could you take a look?"]
        return project(s, t, entities=[{"id": "E", "label": "Ayşe"}],
                       mentions=[dict(span(s[0], "Abla", "s1"), entity="E", role="muhatap"),
                                 dict(span(t[0], "Sis", "t1"), entity="E", role="muhatap")])

    def test_same_expression_different_function(self):
        kin = cards(self.kin_project("Ayşe benim öz ablamdı.", "Ayşe was my older sister."), "akrabalık:seslenme")[0]
        other = cards(self.kin_project("Ayşe aileden değildi; komşumuzdu.", "Ayşe was my older sister."),
                      "akrabalık:seslenme")[0]
        self.assertEqual((kin["effect"], other["effect"]), ("korundu", "değişti"))

    def test_same_word_vocative_vs_referential(self):
        usages = {c["rule"] for c in cards(project(["Teyze, gel.", "Teyzesi geldi."], ["Auntie, come.", "Her aunt came."]), "akrabalık")}
        self.assertEqual(usages, {"akrabalık:seslenme", "akrabalık:gönderimsel"})

    def test_different_expressions_same_function(self):
        found = cards(project(["Kapıda misafir vardı. Buyurun.", "Başımın üstünde yeriniz var.", "Misafire bir çay koyayım."],
                              ["Come in.", "Make yourself at home.", "Let me make you tea."]), "misafirperverlik")
        self.assertEqual(len(found), 3)
        self.assertEqual({c["function_group"] for c in found}, {"misafirperverlik"})

    def test_formula_without_context_stays_uncertain(self):
        c = cards(project(["Buyurun?"], ["Yes?"]), "misafirperverlik")[0]
        self.assertEqual((c["function"], c["effect"], c["operation"]), ("işlev belirsiz", "belirsiz", "belirlenemedi"))

    def test_unlinked_kinship_is_uncertain(self):
        c = cards(project(["Abla, bak."], ["Sis, look."]), "akrabalık")[0]
        self.assertEqual(c["effect"], "belirsiz")
        self.assertEqual(c["relation"]["source"], "bağlanamadı")

    def test_context_conflict(self):
        c = cards(self.kin_project("Ayşe benim öz ablamdı. Ayşe akrabamız değildi.", "Ayşe was my older sister."),
                  "akrabalık:seslenme")[0]
        self.assertEqual((c["relation"]["source"], c["effect"]), ("çelişkili", "belirsiz"))

    def test_quoted_and_dreamed_facts_rejected(self):
        for prefix in ("“Uyduruyorum. Ayşe benim öz ablamdı. Şaka!”", "Rüyamda şunu gördüm. Ayşe benim öz ablamdı."):
            with self.subTest(prefix):
                c = cards(self.kin_project(prefix, "Ayşe was my older sister."), "akrabalık:seslenme")[0]
                self.assertEqual((c["relation"]["source"], c["effect"]), ("kanıt_yok", "belirsiz"))

    def test_negation_flag(self):
        c = cards(project(["Aşure dağıtılmadı."], ["No dessert was handed out."]), "kavram:aşure")[0]
        self.assertIn("olumsuzluk_işareti", c["flags"])
        self.assertEqual(c["effect"], "belirsiz")

    def test_irony_marker_not_interpreted(self):
        c = cards(project(["Güya bayram yapacaktık."], ["Some holiday that was going to be."]), "kavram:bayram")[0]
        self.assertIn("çerçeve_veya_ironi_işareti", c["flags"])
        self.assertEqual(c["effect"], "belirsiz")

    def test_embedded_quote_flag(self):
        c = cards(project(["Kadın “Aşure getirdim” dedi."], ["The woman said, “I brought ashure.”"]), "kavram:aşure")[0]
        self.assertIn("gömülü_söz", c["flags"])

    def test_dropped_subject(self):
        c = cards(project(["Oturdu."], ["She sat down."]), "zamir:tr-en")[0]
        self.assertEqual((c["operation"], c["effect"]), ("ekleme", "belirsiz"))
        self.assertIn("düşmüş özne", c["operation_note"])

    def test_loan_gloss_generalisation_substitution(self):
        ops = [cards(project(["Aşure yedik."], [t]), "kavram:aşure")[0]["operation"]
               for t in ("We ate ashure.", "We ate ashure, a wheat pudding.", "We ate dessert.", "We ate.")]
        self.assertEqual(ops, ["ödünçleme", "açıklama", "genelleştirme", "belirlenemedi"])

    def test_turkish_suffixes_and_dotless_i(self):
        self.assertEqual(len(cards(project(["Amcasıyla ablasının evi."], ["House."]), "akrabalık")), 2)
        self.assertEqual(cards(project(["Yengeç ve abı hayat."], ["Crab and elixir."]), "akrabalık"), [])
        self.assertEqual(cards(project(["Hala bekliyorum, ağaç altında."], ["I am still waiting."]), "akrabalık"), [])

    def test_plain_control_and_english_thanks(self):
        self.assertEqual(cards(project(["Kitaplar masadaydı."], ["The books were on the table."])), [])
        self.assertEqual(cards(project(["Thanks for the file, sir. It was a holiday."],
                                       ["Dosya için teşekkürler."], "en", "tr"), "akrabalık"), [])

    def test_known_false_matches_stay_fixed(self):
        for text, prefix in (("Efendim, anlayamadım.", "kavram:unvan"), ("Benim nazarımda yanlış.", "kavram:nazar"),
                             ("Gümüş tepsi.", "kiplik"), ("Bayram Bey geldi.", "kavram:bayram")):
            with self.subTest(text):
                self.assertEqual(cards(project([text], ["x"]), prefix), [])
        flags = cards(project(["Namaz vakti aşure pişti."], ["x"]), "kavram:aşure")[0]["flags"]
        self.assertNotIn("olumsuzluk_işareti", flags)

    def test_other_language_pair_has_no_engine_cards(self):
        result = analyze(validate(project(["Aşure."], ["Aschura."], "tr", "de")))
        self.assertEqual(result["cards"], [])
        self.assertIn("yalnız TR↔EN", result["warnings"][0])

class Structure(unittest.TestCase):
    def test_alignment_shapes_and_unaligned(self):
        data = project(["a.", "b.", "c.", "d.", "e."], ["1.", "2.", "3.", "4.", "5."],
                       align=[(["s1"], ["t1", "t2"]), (["s2", "s3"], ["t3"]), (["s4"], []), ([], ["t4"])])
        p = validate(data)
        self.assertEqual([a["shape"] for a in p["alignments"]], ["1:n", "n:1", "n:0", "0:n"])
        self.assertEqual(p["unaligned"], ["s5", "t5"])

    def test_omission_alignment(self):
        c = cards(project(["Aşure pişti."], ["x"], align=[(["s1"], [])]), "kavram:aşure")[0]
        self.assertEqual((c["operation"], c["evidence_gate"]), ("eksiltme", "kurmaca_deney"))

    def test_segment_in_two_alignments_rejected(self):
        with self.assertRaises(ProjectError):
            validate(project(["a."], ["b."], align=[(["s1"], ["t1"]), (["s1"], [])]))

    def test_every_anchor_matches_text(self):
        for path in (FIXTURE, DEMO):
            p = validate(json.loads(path.read_text()))
            for card in analyze(p)["cards"]:
                for a in card["anchors"]:
                    self.assertEqual(p["segments"][a["segment"]]["text"][a["start"]:a["end"]], a["quote"])
                    for key in ("edition", "translator", "revision", "license", "locator", "kind"):
                        self.assertTrue(a[key])

    def test_bad_quote_and_non_nfc_rejected(self):
        data = json.loads(FIXTURE.read_text())
        data["cards"][0]["anchors"][0]["quote"] = "uydurma"
        with self.assertRaises(ProjectError):
            validate(data)
        with self.assertRaises(ProjectError):
            validate(project(["s\u0327"], ["x"]))

    def test_missing_provenance_rejected(self):
        data = json.loads(FIXTURE.read_text())
        del data["documents"][0]["license"]
        with self.assertRaises(ProjectError):
            validate(data)

    def test_simulated_source_gates_stay_open(self):
        result = analyze(validate(json.loads(FIXTURE.read_text())))
        self.assertEqual([(c["dimension"], c["effect"]) for c in result["cards"]],
                         [("mizah", "korundu"), ("kültürel_gönderge", "değişti"), ("söylem_işlevi", "kısmen_korundu")])
        self.assertEqual({c["evidence_gate"] for c in result["cards"]}, {"birincil_nüsha_bekleniyor"})
        self.assertEqual({a["kind"] for c in result["cards"] for a in c["anchors"] if a["side"] == "target"},
                         {"ikincil_alıntı"})

class Decisions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = Path(self.tmp.name) / "log.jsonl"
        self.data = json.loads(FIXTURE.read_text())
        self.result = analyze(validate(self.data))
        self.cid = self.result["cards"][0]["card_id"]

    def add(self, decision="kanıt_yetersiz"):
        return store.append(self.log, self.result, self.cid, "TEST", decision, "gerekçe")

    def test_versions_append(self):
        self.add()
        first = self.log.read_bytes()
        self.assertEqual(self.add("sorun")["revision"], 2)
        self.assertTrue(self.log.read_bytes().startswith(first))

    def test_tampering_detected_and_blocks_append(self):
        self.add(); self.add()
        self.log.write_text(self.log.read_text().replace("gerekçe", "değişmiş", 1))
        for action in (lambda: store.read(self.log), self.add):
            with self.assertRaises(ProjectError):
                action()

    def test_change_does_not_carry_decision(self):
        self.add()
        changes = {
            "text": lambda d: d["documents"][2]["segments"][1].update(text="Köyde harman şenliği yapılıyor. Evet."),
            "revision": lambda d: d["documents"][0].update(revision="2"),
            "brief": lambda d: d["brief"].update(purpose="başka amaç"),
        }
        for name, change in changes.items():
            with self.subTest(name):
                data = copy.deepcopy(self.data)
                change(data)
                result = store.attach(analyze(validate(data)), store.read(self.log))
                self.assertTrue(all(not c["history"] for c in result["cards"]))
                self.assertEqual(len(result["stale_decisions"]), 1)
                self.assertEqual(result["cards"][0]["prior_decisions_not_carried"], 1)
                with self.assertRaises(ProjectError):
                    store.append(self.log, result, self.cid, "T", "sorun", "n")

    def test_concurrent_appends(self):
        threads = [threading.Thread(target=self.add) for _ in range(12)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual([e["seq"] for e in store.read(self.log)], list(range(1, 13)))

    def test_cli_review_and_report(self):
        run = lambda *a: subprocess.run([sys.executable, "-B", "izi.py", *a], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(run("review", str(FIXTURE), str(self.log), self.cid, "--reviewer", "T",
                             "--decision", "sorun", "--note", "not").returncode, 0)
        out = run("analyze", str(FIXTURE), "--log", str(self.log)).stdout
        self.assertIn("T: sorun — not", out)
        bad = run("analyze", str(FIXTURE), "--md", str(FIXTURE))
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn("Traceback", bad.stderr)

    def test_server(self):
        server = make_server(str(FIXTURE), str(self.log), 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_address[1]}"
        self.assertIn("SENTETİK KANIT TESTİ", urllib.request.urlopen(url).read().decode())
        form = {"token": server.token, "card_id": self.cid, "reviewer": "<b>x</b>",
                "decision": "sorun", "note": "<script>alert(1)</script>"}

        def post(values, headers=()):
            request = urllib.request.Request(url + "/review", urllib.parse.urlencode(values).encode(), dict(headers))
            return urllib.request.urlopen(request)
        for values, headers in ((dict(form, token="yanlış"), ()), (form, {"Host": "evil.example"}.items())):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                post(values, headers)
            self.assertEqual(ctx.exception.code, 403)
            ctx.exception.close()
        self.assertEqual(store.read(self.log), [])
        page = post(form).read().decode()
        self.assertEqual(len(store.read(self.log)), 1)
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;script&gt;alert", page)

class Evaluation(unittest.TestCase):
    def item(self, i, split, work, **kw):
        texts = {side: {"revision": "1", "segments": [{"id": side[0], "text": "Aşure pişti."}]}
                 for side in ("source", "target")}
        return dict({"id": i, "direction": "tr-en", "split": split, "work": work, "translator": work,
                     "data_kind": "sentetik", "texts": texts, "text_sha256": texts_digest(texts),
                     "gold": [], "gold_by": "A", "system": {"status": "çalıştı", "predictions": []}}, **kw)

    def test_metrics_are_separate(self):
        ev = [{"side": "source", "segment": "s", "start": 0, "end": 5, "quote": "Aşure"}]
        gold = [{"dimension": "yemek", "effect": "değişti", "evidence": ev}]
        said = lambda d: {"status": "çalıştı", "predictions": [{"dimension": d, "effect": "belirsiz", "evidence": ev}]}
        data = {"schema": "cevirizi.eval/2", "items": [
            self.item("1", "geliştirme", "A", gold=gold, system=said("yemek")),
            self.item("2", "geliştirme", "A", control=True, system=said("hitap")),
            self.item("3", "geliştirme", "A", status="çalışmadı")]}
        out = evaluate(data)
        row = out["bölümler"]["sentetik/geliştirme/tr-en"]
        self.assertEqual((row["kesinlik"]["oran"], row["duyarlılık"]["oran"], row["kontrol_yanlış_alarm"]["oran"]),
                         (0.5, 1.0, 1.0))
        self.assertEqual(row["puanlanmayan"], [{"id": "3", "status": "çalışmadı"}])
        self.assertIn("SENTETİK", out["uyarı"])
        self.assertNotIn("toplam_puan", row)

    def test_leakage_rejected(self):
        with self.assertRaisesRegex(ProjectError, "sızıntısı"):
            evaluate({"schema": "cevirizi.eval/2",
                      "items": [self.item("1", "geliştirme", "A"), self.item("2", "kör_test", "A")]})

    def test_empty_plan_gives_no_result(self):
        data = json.loads((ROOT / "evaluation" / "manifest_48.json").read_text())
        out = evaluate(data)
        self.assertEqual(len(data["items"]), 48)
        self.assertIn("YOKTUR", out["uyarı"])

if __name__ == "__main__":
    unittest.main()
