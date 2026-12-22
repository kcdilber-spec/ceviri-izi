"""CI-01…CI-05 için hedefli regresyonlar.

GELİŞTİRME VERİSİ: bütün cümleler SENTETİK'tir ve düzeltmeler yapılırken yazılmıştır;
CI örnekleri Can'ın raporundaki senaryolardan uyarlanmıştır. Bağımsız test değildir.
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cevirizi import convert, report, store
from cevirizi.analyze import analyze
from cevirizi.evaluate import evaluate, texts_digest
from cevirizi.model import ProjectError, validate

from tests.test_v03 import project, span

ROOT = Path(__file__).resolve().parent.parent
PEOPLE = [{"id": "E1", "label": "Ayşe"}, {"id": "E2", "label": "Zeynep"}]
S_FACT, T_FACT = "Ayşe benim öz ablamdı.", "Ayşe was my older sister."

def run(data, mode="onceki"):
    return analyze(validate(data), mode)

def vocative(data, mode="onceki"):
    return next(c for c in run(data, mode)["cards"] if c.get("rule") == "akrabalık:seslenme")

def kin(source, target, mentions, entities=PEOPLE, **extra):
    """mentions: (metin_no, parça_kimliği, alıntı, kişi)."""
    rows = {f"s{i}": t for i, t in enumerate(source, 1)}
    rows.update({f"t{i}": t for i, t in enumerate(target, 1)})
    return project(source, target, entities=entities,
                   mentions=[dict(span(rows[s], q, s), entity=e, role="muhatap") for s, q, e in mentions], **extra)

class CI01Referent(unittest.TestCase):
    source = [f"{S_FACT} Zeynep benim öz ablamdı. Abla, bak."]
    target = [f"{T_FACT} Zeynep was my older sister. Sis, look."]

    def card(self, *mentions, target=None, entities=PEOPLE):
        return vocative(kin(self.source, target or self.target, mentions, entities))

    def test_different_target_person_gets_no_verdict(self):
        c = self.card(("s1", "Abla", "E1"), ("t1", "Sis", "E2"))
        self.assertEqual(c["effect"], "belirsiz")
        self.assertIn("farklı_gönderge", c["flags"])
        self.assertEqual(c["referent"], {"source": "E1", "target": "E2"})

    def test_same_person_still_compared(self):
        self.assertEqual(self.card(("s1", "Abla", "E1"), ("t1", "Sis", "E1"))["effect"], "korundu")

    def test_missing_target_or_source_mention(self):
        for mentions in ((("s1", "Abla", "E1"),), (("t1", "Sis", "E1"),), ()):
            with self.subTest(mentions):
                self.assertEqual(self.card(*mentions)["effect"], "belirsiz")

    def test_two_candidates_on_target(self):
        c = self.card(("s1", "Abla", "E1"), ("t1", "Sis", "E1"), ("t1", "Sis", "E2"))
        self.assertEqual((c["effect"], c["referent"]["target"]), ("belirsiz", "çok_aday"))

    def test_nearby_mention_that_does_not_overlap_is_not_linked(self):
        c = self.card(("s1", "bak", "E1"), ("t1", "look", "E1"))
        self.assertEqual(c["referent"], {"source": "yok", "target": "etiketsiz_seslenme"})

    def test_wide_mention_covering_two_kin_words_is_rejected(self):
        c = self.card(("s1", self.source[0], "E1"), ("t1", "Sis", "E1"))
        self.assertEqual((c["effect"], c["referent"]["source"]), ("belirsiz", "yok"))

    def test_unannotated_second_vocative_on_target(self):
        target = [f"{T_FACT} Sis, look. Sis, listen."]
        data = kin(self.source, target, [("s1", "Abla", "E1")])
        first = target[0].index("Sis")
        data["mentions"].append({"segment": "t1", "start": first, "end": first + 3, "quote": "Sis",
                                 "entity": "E1", "role": "muhatap"})
        self.assertEqual(vocative(data)["effect"], "belirsiz")

    def test_name_only_target_links_through_its_own_mention(self):
        source = [S_FACT + " Abla, bak."]
        target = ["Ayşe grew up with me. Ayşe, look."]
        data = kin(source, target, [("s1", "Abla", "E1"), ("t1", "Ayşe", "E1")],
                   relations=[{"id": "R", "entity": "E1", "role": "akraba", "asserted_by": "SENTETİK",
                               "evidence": [span(target[0], "grew up with me", "t1")]}])
        data["mentions"][1] = dict(span(target[0], "Ayşe, look", "t1"), entity="E1", role="muhatap")
        self.assertEqual(vocative(data)["effect"], "korundu")

    def test_name_beside_unlinked_kin_word_stays_uncertain(self):
        c = self.card(("s1", "Abla", "E1"), ("t1", "Ayşe, look", "E1"), target=[T_FACT + " Ayşe, look."])
        self.assertEqual((c["effect"], c["referent"]["target"]), ("belirsiz", "yok"))

    def test_same_label_for_two_people_disables_name_patterns(self):
        twins = [{"id": "E1", "label": "Ayşe"}, {"id": "E2", "label": "Ayşe"}]
        c = self.card(("s1", "Abla", "E1"), ("t1", "Sis", "E1"), entities=twins)
        self.assertEqual((c["effect"], c["relation"]["source"]), ("belirsiz", "kanıt_yok"))

class CI03Context(unittest.TestCase):
    def data(self, source=("Abla, bak.", S_FACT), target=("Sis, look.", T_FACT)):
        rows_s = [(t, f"p{i}") for i, t in enumerate(source)]
        rows_t = [(t, f"p{i}") for i, t in enumerate(target)]
        return project(rows_s, rows_t, entities=PEOPLE, mentions=[
            dict(span(source[n], "Abla", f"s{n + 1}"), entity="E1", role="muhatap")
            for n in range(len(source)) if "Abla" in source[n]] + [
            dict(span(target[n], "Sis", f"t{n + 1}"), entity="E1", role="muhatap")
            for n in range(len(target)) if "Sis" in target[n]])

    def test_later_paragraph_not_used_by_default(self):
        c = vocative(self.data())
        self.assertEqual((c["context_mode"], c["effect"]), ("onceki", "belirsiz"))
        self.assertEqual({a["segment"] for a in c["anchors"]}, {"s1", "t1"})
        self.assertEqual({a["segment"] for a in c["later_evidence"]}, {"s2", "t2"})
        self.assertIn("sonraki_bağlamda_kanıt_var", c["flags"])

    def test_later_sentence_in_same_segment_not_used(self):
        c = vocative(self.data((f"Abla, bak. {S_FACT}",), (f"Sis, look. {T_FACT}",)))
        self.assertEqual(c["effect"], "belirsiz")
        self.assertEqual(len(c["later_evidence"]), 2)

    def test_retrospective_is_explicit_and_labelled(self):
        data = self.data()
        result = run(data, "butun")
        c = vocative(data, "butun")
        self.assertEqual(c["effect"], "korundu")
        self.assertIn("ileri_bağlam_kanıtı_kullanıldı", c["flags"])
        self.assertIn("GERİYE DÖNÜK", result["warnings"][0])
        p = validate(data)
        for text in (report.markdown(p, result), report.html(p, result)):
            self.assertIn("GERİYE DÖNÜK", text)

    def test_prior_context_and_focus_only(self):
        data = self.data((S_FACT, "Abla, bak."), (T_FACT, "Sis, look."))
        self.assertEqual(vocative(data)["effect"], "korundu")
        self.assertEqual(vocative(data, "odak")["effect"], "belirsiz")

    def test_later_text_does_not_reach_function_signals(self):
        data = project([("Aşure.", "p1"), ("Komşulara dağıttı.", "p1")], [("Ashure.", "p1"), ("x", "p1")])
        card = next(c for c in run(data)["cards"] if c.get("rule") == "kavram:aşure")
        self.assertIn("belirlenemedi", card["function"])
        data = project([("Buyurun.", "p1"), ("Kapı açıktı.", "p1")], [("Yes.", "p1"), ("x", "p1")])
        card = next(c for c in run(data)["cards"] if c.get("rule") == "misafirperverlik")
        self.assertEqual(card["function"], "işlev belirsiz")

    def test_decision_does_not_cross_modes(self):
        data = self.data((S_FACT, "Abla, bak."), (T_FACT, "Sis, look."))
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "l.jsonl"
            retro = run(data, "butun")
            card = next(c for c in retro["cards"] if c.get("rule") == "akrabalık:seslenme")
            store.append(log, retro, card["card_id"], "T", "sorun", "n")
            default = store.attach(run(data), store.read(log))
            self.assertTrue(all(not c["history"] for c in default["cards"]))
            with self.assertRaises(ProjectError):
                store.append(log, default, card["card_id"], "T", "sorun", "n")

    def test_cli_mode_and_unknown_mode(self):
        out = subprocess.run([sys.executable, "-B", "izi.py", "analyze", "examples/sentetik_tr_en.json",
                              "--context-mode", "butun"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        self.assertIn("Bağlam kipi: **butun**", out)
        with self.assertRaises(ProjectError):
            run(self.data(), "hepsi")

def item(identifier="1", **kw):
    texts = {side: {"revision": "1", "segments": [{"id": side, "text": "Aşure pişti."}]}
             for side in ("source", "target")}
    base = {"id": identifier, "direction": "tr-en", "split": "kör_test", "work": "w", "translator": "t",
            "data_kind": "gerçek", "provenance": {"license": "test", "source_ref": "a", "target_ref": "b"},
            "texts": texts, "text_sha256": texts_digest(texts), "gold_by": "A"}
    return dict(base, **kw)

def ev(side, start=0, end=5, quote="Aşure", segment=None):
    return {"side": side, "segment": segment or side, "start": start, "end": end, "quote": quote}

def entry(effect="değişti", evidence=None, dimension="yemek"):
    return {"dimension": dimension, "effect": effect,
            "evidence": [ev("source"), ev("target")] if evidence is None else evidence}

def ran(*predictions):
    return {"status": "çalıştı", "predictions": list(predictions)}

def measure(*items):
    return evaluate({"schema": "cevirizi.eval/2", "items": list(items)})

class CI02Evaluation(unittest.TestCase):
    def row(self, *items):
        return measure(*items)["bölümler"]["gerçek/kör_test/tr-en"]

    def test_nonexistent_or_wrong_spans_rejected_everywhere(self):
        bad = [ev("source", 99, 100, "x", "never_exists"), ev("source", 0, 5, "uydur"),
               ev("source", 0, 99, "Aşure pişti."), ev("middle")]
        for anchor in bad:
            for field in ("gold", "gold_second", "system"):
                with self.subTest(field=field, anchor=anchor):
                    wrong = entry(evidence=[anchor])
                    kw = {"gold": [entry()], "system": ran(entry())}
                    kw[field] = ran(wrong) if field == "system" else [wrong]
                    with self.assertRaisesRegex(ProjectError, "kanıt aralığı"):
                        measure(item(**kw))

    def test_text_or_revision_change_rejected(self):
        data = item(gold=[entry()], system=ran(entry()))
        data["texts"]["source"]["revision"] = "2"
        with self.assertRaisesRegex(ProjectError, "özeti"):
            measure(data)

    def test_old_unbound_format_rejected(self):
        with self.assertRaisesRegex(ProjectError, "eval/2"):
            evaluate({"items": [{"id": "1", "split": "kör_test", "direction": "tr-en", "work": "w",
                                 "translator": "t", "synthetic": False, "gold": [], "system": []}]})

    def test_sides_and_pair_measured_separately(self):
        row = self.row(item(gold=[entry()], system=ran(entry(evidence=[ev("source")]))))
        self.assertEqual(row["kanıt"]["source"]["tam_kapsama"]["oran"], 1.0)
        self.assertEqual(row["kanıt"]["target"]["örtüşme"]["oran"], 0.0)
        self.assertEqual((row["kanıt"]["çift"]["tam_kapsama"]["oran"], row["kanıt"]["çift"]["örtüşme"]["oran"]),
                         (0.0, 0.0))

    def test_not_run_differs_from_empty_prediction(self):
        row = self.row(item("1", gold=[entry()], system=ran()),
                       item("2", gold=[entry()], system={"status": "çalışmadı"}), item("3", gold=[entry()]))
        self.assertEqual((row["puanlanan"], row["sistem_çalışmadı"]["pay"]), (1, 2))
        self.assertEqual(row["duyarlılık"]["payda"], 1)
        self.assertEqual(row["duyarlılık_çalışmayanlar_dahil"]["payda"], 3)

    def test_second_annotator_extra_dimension_lowers_agreement(self):
        row = self.row(item(gold=[entry()], system=ran(), gold_second_by="B",
                            gold_second=[entry(), entry(dimension="hitap")]))
        self.assertEqual(row["etiketleyici_uyumu_n"], 2)
        self.assertLess(row["etiketleyici_uyumu_kappa"], 1.0)

    def test_explicit_absence_and_same_annotator(self):
        none = {"dimension": "hitap", "effect": "yok", "evidence": []}
        row = self.row(item(gold=[entry(), none], system=ran(), gold_second_by="B", gold_second=[entry(), none]))
        self.assertEqual((row["etiketleyici_uyumu_n"], row["duyarlılık"]["payda"]), (2, 1))
        row = self.row(item(gold=[entry()], system=ran(), gold_second_by="A", gold_second=[entry()]))
        self.assertEqual(row["etiketleyici_uyumu_n"], 0)

    def test_missing_licence_or_annotator_is_unscored(self):
        for change, reason in (({"provenance": {"license": "bilinmiyor", "source_ref": "a", "target_ref": "b"}},
                                "köken_veya_lisans_eksik"),
                               ({"data_kind": None}, "veri_türü_belirsiz"),
                               ({"gold_by": ""}, "etiketleyici_belirsiz"), ({"texts": None}, "metin_yok")):
            with self.subTest(reason):
                data = item(gold=[], system=ran())
                data.update(change)
                if data["texts"] is None:
                    data.pop("gold")
                out = measure(data)
                row = next(iter(out["bölümler"].values()))
                self.assertEqual((row["puanlanan"], row["puanlanmayan"][0]["status"]), (0, reason))
                self.assertEqual(out["bağımsız_test"], "NOT_RUN")

    def test_status_labels(self):
        out = measure(item(data_kind="sentetik", gold=[], system=ran()))
        self.assertEqual((out["bağımsız_test"], out["uzman_doğrulaması"]), ("NOT_RUN", "NOT_VERIFIED"))
        out = measure(item(gold=[entry()], system=ran(entry())))
        self.assertEqual((out["bağımsız_test"], out["uzman_doğrulaması"]), ("BEYANA_DAYALI", "NOT_VERIFIED"))

class CI04Attribution(unittest.TestCase):
    def test_every_legacy_attribution_warning_is_kept(self):
        done = subprocess.run([sys.executable, "-B", "evaluation/atif_karsilastir.py", "onceki-0.1/ornekler.jsonl"],
                              cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)
        done = subprocess.run([sys.executable, "-B", "evaluation/atif_karsilastir.py",
                               "onceki-0.1/sinir_ornekleri.jsonl"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_unnamed_cue_is_uncertain_candidate_with_evidence(self):
        for source, target in (("Bana göre yanlış.", "It is wrong."), ("Yanlış.", "To me it is wrong.")):
            with self.subTest(source):
                c = next(c for c in run(project([source], [target]))["cards"] if c.get("rule") == "atıf")
                self.assertEqual((c["effect"], c["operation"]), ("belirsiz", "belirlenemedi"))
                self.assertIn("çıkarılamadı", c["operation_note"])
                self.assertTrue(c["anchors"])

    def test_omitted_target_keeps_warning_and_plain_text_stays_silent(self):
        data = project(["Ali dedi."], ["x"], align=[(["s1"], [])])
        self.assertTrue(any(c.get("rule") == "atıf" for c in run(data)["cards"]))
        self.assertEqual(run(project(["Kitaplar masadaydı."], ["The books were there."]))["cards"], [])

class CI05Sources(unittest.TestCase):
    def setUp(self):
        self.project = validate(json.loads((ROOT / "tests/fixtures/synthetic_v03.json").read_text()))
        self.result = analyze(self.project)

    def test_urls_locators_and_pages_in_both_formats(self):
        md = report.markdown(self.project, self.result)
        page = report.html(self.project, self.result)
        for document in self.project["documents"].values():
            url = document["url"]
            self.assertIn(f"]({url})", md)
            self.assertIn(f'href="{report.escape(url)}"', page)
            for text in (md, page):
                self.assertIn(document["locator"].split(" (")[0], text)
        for text in (md, page):
            self.assertIn("basılı s. 52", text)
            self.assertIn("dijital s. 8", text)

    def test_unsafe_url_is_text_only(self):
        for url in ("javascript:alert(1)", "data:text/html,x", "http://a b", "https://u:p@example.org/",
                    "file:///etc/passwd", "//example.org"):
            with self.subTest(url):
                data = project(["Aşure."], ["Ashure."])
                data["documents"][0]["url"] = url
                p = validate(data)
                result = analyze(p)
                md, page = report.markdown(p, result), report.html(p, result)
                self.assertNotIn("<a href", page)
                self.assertNotIn("](", md)

    def test_metadata_cannot_inject_links_or_markup(self):
        data = project(["[x](javascript:alert(1)) <img src=x> aşure"], ["x"])
        data["documents"][0]["locator"] = "[y](javascript:alert(2))"
        p = validate(data)
        md = report.markdown(p, analyze(p))
        self.assertIsNone(re.search(r"(?<!\\)\[[^\]\n]*(?<!\\)\]\(javascript", md))
        self.assertNotIn("<img", md.replace("\\<img", ""))

    def test_import_v01_keeps_http_reference_as_url(self):
        row = {"id": "g", "source_lang": "en", "target_lang": "tr", "source": "a", "target": "b",
               "source_ref": "https://example.org/a", "target_ref": "yerel:b", "source_revision": "1",
               "target_revision": "1", "brief": "b"}
        docs = convert.from_v01([row], "x")["documents"]
        self.assertEqual([(d["url"], d["locator"]) for d in docs],
                         [("https://example.org/a", "https://example.org/a"), ("", "yerel:b")])

if __name__ == "__main__":
    unittest.main()
