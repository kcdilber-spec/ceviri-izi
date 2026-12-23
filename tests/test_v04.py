"""0.4 geliştirme testleri. Girdiler SENTETİK'tir; başarım ölçmez."""
import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cevirizi import VERSION, lexicon, report, store
from cevirizi.analyze import analyze
from cevirizi.model import load
from tests.test_v03 import cards, project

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

# 0.4 sözlük adayları: her biri için kurmaca bir cümle çifti ve beklenen işlem betimlemesi.
NEW_CONCEPTS = [
    ("türk_kahvesi", "Türk kahvesi içtik.", "We drank coffee.", "genelleştirme"),
    ("dolma_sarma", "Sarma sardık.", "We made dolma.", "ödünçleme"),
    ("mantı", "Mantı yaptık.", "We made dumplings.", "genelleştirme"),
    ("ayran", "Ayran içti.", "He drank ayran.", "ödünçleme"),
    ("semaver", "Semaveri yaktı.", "She lit the samovar.", "ödünçleme"),
    ("tespih", "Tespihini çekti.", "He fingered his rosary.", "ikame"),
    ("seccade", "Seccadeyi serdi.", "She spread the prayer rug.", "ödünçleme"),
    ("hamam", "Hamama gittiler.", "They went to the sauna.", "ikame"),
    ("mahalle", "Mahallede herkes tanırdı.", "Everyone in the neighbourhood knew.", "genelleştirme"),
    ("konak", "Konakta yaşardı.", "She lived in the mansion.", "genelleştirme"),
    ("kahvehane", "Kahvehanede oturdu.", "He sat in the pub.", "ikame"),
    ("kurban", "Kurban kesildi.", "The sacrifice was made.", "genelleştirme"),
    ("kız_isteme", "Kız istemeye gittiler.", "They went to propose.", "ikame"),
    ("sahur", "Sahura kalktık.", "We got up for breakfast.", "genelleştirme"),
    ("kısmet", "Bu bir kısmet.", "It was fate.", "genelleştirme"),
    ("muska", "Muskayı taktı.", "She wore the amulet.", "ödünçleme"),
    ("hacı", "Hacı amca geldi.", "The pilgrim came.", "genelleştirme"),
    ("hoca", "Hoca konuştu.", "The teacher spoke.", "genelleştirme"),
    ("kadı", "Kadı karar verdi.", "The judge decided.", "genelleştirme"),
    # ikinci dalga
    ("lahmacun", "Lahmacun yedik.", "We ate pizza.", "ikame"),
    ("pide", "Pide aldı.", "He bought flatbread.", "genelleştirme"),
    ("tarhana", "Tarhana pişti.", "The soup was ready.", "genelleştirme"),
    ("gözleme", "Gözleme yaptı.", "She made crepes.", "ikame"),
    ("salep", "Salep içtik.", "We drank salep.", "ödünçleme"),
    ("boza", "Boza içtiler.", "They had a drink.", "genelleştirme"),
    ("şerbet", "Şerbet ikram etti.", "She offered sherbet.", "ödünçleme"),
    ("nargile", "Nargile içti.", "He smoked a hookah.", "ödünçleme"),
    ("kilim", "Kilimi serdi.", "She laid the rug.", "genelleştirme"),
    ("mangal", "Mangalı yaktı.", "He lit the barbecue.", "ikame"),
    ("çeyiz", "Çeyizini hazırladı.", "She prepared her hope chest.", "ikame"),
    ("hıdrellez", "Hıdrellez geldi.", "May Day came.", "ikame"),
    ("nevruz", "Nevruz kutlandı.", "Nowruz was celebrated.", "ödünçleme"),
    ("kandil", "Kandil gecesi dua etti.", "She prayed on the holy night.", "genelleştirme"),
    ("adak", "Adağını yerine getirdi.", "She fulfilled her vow.", "genelleştirme"),
    ("unvan_saray", "Sadrazam geldi.", "The prime minister came.", "ikame"),
    # üçüncü dalga
    ("kebap", "Kebap yedik.", "We ate grilled meat.", "genelleştirme"),
    ("köfte", "Köfte yaptı.", "She made meatballs.", "genelleştirme"),
    ("kaymak", "Kaymak sürdü.", "He spread clotted cream.", "ikame"),
    ("pekmez", "Pekmez içti.", "He drank grape molasses.", "ödünçleme"),
    ("sucuk", "Sucuk kızarttı.", "She fried pepperoni.", "ikame"),
    ("pastırma", "Pastırma aldı.", "He bought pastrami.", "ikame"),
    ("künefe", "Künefe yedik.", "We ate dessert.", "genelleştirme"),
    ("şalvar", "Şalvarını giydi.", "He put on his baggy trousers.", "genelleştirme"),
    ("fes", "Fesini taktı.", "He put on his fez.", "ödünçleme"),
    ("sedir", "Sedire oturdu.", "She sat on the sofa.", "ikame"),
    ("cumba", "Cumbadan baktı.", "She looked from the bay window.", "ikame"),
    ("yalı", "Yalıda yaşardı.", "She lived in the waterside mansion.", "genelleştirme"),
    ("bedesten", "Bedestene gitti.", "He went to the market.", "genelleştirme"),
    ("kervansaray", "Kervansarayda kaldılar.", "They stayed at the inn.", "genelleştirme"),
    ("cenaze_namazı", "Cenaze namazı kılındı.", "The funeral was held.", "genelleştirme"),
    ("asker_uğurlama", "Asker uğurlamaya gittik.", "We went to the farewell party.", "ikame"),
    ("lohusa", "Lohusa kadın uyudu.", "The new mother slept.", "genelleştirme"),
    ("kurşun_dökme", "Kurşun döktürdüler.", "They did fortune-telling.", "ikame"),
    ("dilek_ağacı", "Dilek ağacına bez bağladı.", "She tied cloth to the wishing tree.", "ödünçleme"),
    ("derviş", "Derviş döndü.", "The mystic whirled.", "genelleştirme"),
    ("yeniçeri", "Yeniçeriler ayaklandı.", "The janissaries rebelled.", "ödünçleme"),
    ("molla", "Molla konuştu.", "The cleric spoke.", "genelleştirme"),
]

class Lexicon04(unittest.TestCase):
    def test_every_concept_function_is_a_known_dimension(self):
        from cevirizi.model import DIMENSION_GROUPS
        for c in lexicon.CONCEPTS:
            with self.subTest(c["key"]):
                self.assertIn(c["function"], DIMENSION_GROUPS[c["group"]])

    def test_new_concepts_tr_en(self):
        self.assertEqual({k for k, *_ in NEW_CONCEPTS} - {c["key"] for c in lexicon.CONCEPTS}, set())
        for key, src, tgt, op in NEW_CONCEPTS:
            with self.subTest(key):
                found = cards(project([src], [tgt]), "kavram:" + key)
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["operation"], op)
                self.assertEqual(found[0]["effect"], "belirsiz")

    def test_new_concepts_en_tr_do_not_break(self):
        for key, src, tgt, _ in NEW_CONCEPTS:
            with self.subTest(key):
                cards(project([tgt], [src], sl="en", tl="tr"))

    def test_new_kinship_terms(self):
        for src, tgt in (("Babaannem geldi.", "My grandmother came."), ("Dedem uyudu.", "Grandpa slept."),
                         ("Görümcesi aradı.", "Her sister-in-law called."),
                         ("Kayınvalidesi geldi.", "Her mother-in-law came."),
                         ("Kayınpederi sustu.", "His father-in-law was silent.")):
            with self.subTest(src):
                self.assertTrue(cards(project([src], [tgt]), "akrabalık"))

    def test_new_formulas(self):
        for src, tgt in (("Afiyet olsun.", "Enjoy your meal."), ("Hayırlı olsun.", "Congratulations."),
                         ("Allah rahmet eylesin.", "May he rest in peace."), ("Güle güle kullan.", "Enjoy it."),
                         ("Kervan yolda düzülür.", "We will sort it out on the way.")):
            with self.subTest(src):
                self.assertTrue(cards(project([src], [tgt]), "kalıp"))
        self.assertTrue(cards(project(["Speak of the devil."], ["İti an çomağı hazırla."], sl="en", tl="tr"), "kalıp"))

    def test_second_wave_formulas(self):
        for src, tgt in (("Kusura bakmayın.", "Sorry."), ("Ağzına sağlık.", "Well said."),
                         ("Çok yaşa!", "Bless you!"), ("Hayırlısı olsun.", "Let us hope for the best.")):
            with self.subTest(src):
                self.assertTrue(cards(project([src], [tgt]), "kalıp"))
        for src in ("Let the cat out of the bag.", "It's all Greek to me.", "Bite the bullet.",
                    "I feel under the weather."):
            with self.subTest(src):
                self.assertTrue(cards(project([src], ["SENTETİK"], sl="en", tl="tr"), "kalıp"))

    def test_exclusions_for_everyday_uses(self):
        self.assertEqual(cards(project(["Hocam, ödevi getirdim."], ["Professor, I brought it."]), "kavram:hoca"), [])
        self.assertEqual(len(cards(project(["Hoca konuştu."], ["The teacher spoke."]), "kavram:hoca")), 1)
        self.assertEqual(cards(project(["Sana kurban olayım."], ["I adore you."]), "kavram:kurban"), [])
        self.assertEqual(len(cards(project(["Kurban kesildi."], ["The sacrifice was made."]), "kavram:kurban")), 1)

    def test_third_wave_formulas_and_kin(self):
        for src, tgt in (("Ellerin dert görmesin.", "Thank you."), ("Allah'a emanet ol.", "Take care."),
                         ("Nazar değmesin.", "Touch wood."), ("Ayağını yorganına göre uzat.", "Live within your means.")):
            with self.subTest(src):
                self.assertTrue(cards(project([src], [tgt]), "kalıp"))
        for src in ("The ball is in your court.", "Stop beating around the bush.", "I will hit the sack.",
                    "When pigs fly."):
            with self.subTest(src):
                self.assertTrue(cards(project([src], ["SENTETİK"], sl="en", tl="tr"), "kalıp"))
        self.assertTrue(cards(project(["Torunu geldi."], ["Her grandson came."]), "akrabalık"))

    def test_sarma_verb_and_dede_korkut_excluded(self):
        self.assertEqual(cards(project(["Yarasını sarmaya başladı."], ["She began to bandage it."]),
                               "kavram:dolma_sarma"), [])
        self.assertEqual(len(cards(project(["Sarma sardık."], ["We made dolma."]), "kavram:dolma_sarma")), 1)
        self.assertEqual(cards(project(["Dede Korkut anlattı."], ["Dede Korkut told."]), "akrabalık"), [])
        self.assertEqual(len(cards(project(["Dedem uyudu."], ["Grandpa slept."]), "akrabalık")), 1)

    def test_rule_version_marks_development(self):
        from cevirizi import RULE_VERSION
        self.assertTrue(RULE_VERSION.startswith("kural-0.4"))

if __name__ == "__main__":
    unittest.main()
