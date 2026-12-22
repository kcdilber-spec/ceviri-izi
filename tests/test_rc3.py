"""CI-06 ve CI-07 sınır testleri.

GELİŞTİRME VERİSİ: bütün cümleler SENTETİK'tir; örnekler Can'ın RC2 raporundaki
senaryolardan uyarlanmış ve düzeltmeyi yapan yazarca genişletilmiştir.
"""
import unittest

from cevirizi.analyze import analyze
from cevirizi.evaluate import evaluate, texts_digest
from cevirizi.model import ProjectError, validate

from tests.test_v03 import project, span

SOURCE = "Ayşe benim öz ablamdı. Abla, bak."
FACT = "We shared parents"
PEOPLE = [{"id": "E1", "label": "Ayşe"}, {"id": "E2", "label": "Zeynep"}]
MODES = ("onceki", "odak", "butun")

def data(target, facts=(1,), mentions=((1, "Ayşe", "E1"),), aligned=None):
    """target: hedef parçaları; facts: ilişki kanıtının parça numaraları;
    mentions: (parça, alıntı, kişi); aligned: hizaya giren hedef parçaları."""
    rows = [(t, "p1") for t in target]
    ids = [f"t{i}" for i in (aligned or range(1, len(target) + 1))]
    return project([SOURCE], rows, align=[(["s1"], ids)], entities=PEOPLE,
                   mentions=[dict(span(SOURCE, "Abla", "s1"), entity="E1", role="muhatap")] + [
                       dict(span(target[n - 1], quote, f"t{n}"), entity=who, role="muhatap")
                       for n, quote, who in mentions],
                   relations=[{"id": f"R{n}", "entity": "E1", "role": "akraba", "asserted_by": "SENTETİK",
                               "evidence": [span(target[n - 1], FACT, f"t{n}")]} for n in facts])

def card(value, mode):
    return next(c for c in analyze(validate(value), mode)["cards"] if c.get("rule") == "akrabalık:seslenme")

def effects(value):
    return [card(value, mode)["effect"] for mode in MODES]

class CI06NameFocus(unittest.TestCase):
    def assert_later(self, value, segment):
        for mode in MODES:
            with self.subTest(mode):
                c = card(value, mode)
                self.assertEqual([a["segment"] for a in c["later_evidence"]], [segment])
                used = any(a["quote"] == FACT for a in c["anchors"])
                self.assertEqual(used, mode == "butun")
                flag = "ileri_bağlam_kanıtı_kullanıldı" if mode == "butun" else "sonraki_bağlamda_kanıt_var"
                self.assertIn(flag, c["flags"])

    def test_reported_case_next_sentence(self):
        value = data([f"Ayşe, look. {FACT}."])
        self.assertEqual(effects(value), ["belirsiz", "belirsiz", "korundu"])
        self.assert_later(value, "t1")

    def test_evidence_before_vocative_in_same_segment(self):
        value = data([f"{FACT}. Ayşe, look."])
        self.assertEqual(effects(value), ["korundu", "korundu", "korundu"])
        self.assertEqual(card(value, "onceki")["later_evidence"], [])

    def test_evidence_in_same_sentence(self):
        self.assertEqual(effects(data([f"Ayşe, look, {FACT}."])), ["korundu"] * 3)

    def test_one_to_many_later_segment(self):
        value = data(["Ayşe, look.", f"{FACT}."], facts=(2,))
        self.assertEqual(effects(value), ["belirsiz", "belirsiz", "korundu"])
        self.assert_later(value, "t2")

    def test_one_to_many_earlier_segment(self):
        value = data([f"{FACT}.", "Ayşe, look."], facts=(1,), mentions=((2, "Ayşe", "E1"),))
        self.assertEqual(effects(value), ["korundu"] * 3)

    def test_previous_segment_outside_alignment_separates_modes(self):
        value = data([f"{FACT}.", "Ayşe, look."], mentions=((2, "Ayşe", "E1"),), aligned=(2,))
        self.assertEqual(effects(value), ["korundu", "belirsiz", "korundu"])

    def test_following_segment_outside_alignment(self):
        value = data(["Ayşe, look.", f"{FACT}."], facts=(2,), aligned=(1,))
        self.assertEqual(effects(value), ["belirsiz", "belirsiz", "korundu"])

    def test_two_separate_mentions_stay_undecided(self):
        for target in ([f"{FACT}. Ayşe, look. Ayşe, listen."],):
            value = data(target, mentions=((1, "Ayşe, look", "E1"),))
            start = target[0].rindex("Ayşe")
            value["mentions"].append({"segment": "t1", "start": start, "end": start + 4, "quote": "Ayşe",
                                      "entity": "E1", "role": "muhatap"})
            self.assertEqual(effects(value), ["belirsiz"] * 3)
            self.assertEqual(card(value, "onceki")["referent"]["target"], "çok_odak")
        split = data([f"{FACT}. Ayşe, look.", "Ayşe, listen."], mentions=((1, "Ayşe", "E1"), (2, "Ayşe", "E1")))
        self.assertEqual(effects(split), ["belirsiz"] * 3)

    def test_overlapping_annotations_are_one_mention(self):
        value = data([f"{FACT}. Ayşe, look."], mentions=((1, "Ayşe", "E1"), (1, "Ayşe, look", "E1")))
        self.assertEqual(effects(value), ["korundu"] * 3)

    def test_two_people_stay_undecided(self):
        value = data([f"{FACT}. Ayşe, look. Zeynep, listen."], mentions=((1, "Ayşe", "E1"), (1, "Zeynep", "E2")))
        self.assertEqual(effects(value), ["belirsiz"] * 3)

    def test_human_card_is_not_filtered_by_mode(self):
        value = data([f"Ayşe, look. {FACT}."])
        value["cards"] = [{"id": "H", "dimension": "akrabalık", "operation": "aktarım", "operation_note": "n",
                           "function": "f", "effect": "korundu", "reason": "insan yorumu",
                           "anchors": [span(value["documents"][1]["segments"][0]["text"], FACT, "t1")]}]
        for mode in MODES:
            human = analyze(validate(value), mode)["cards"][0]
            self.assertEqual((human["origin"], human["effect"]), ("insan", "korundu"))

def item(**kw):
    texts = {side: {"revision": "1", "segments": [{"id": side, "text": "Test."}]} for side in ("source", "target")}
    anchor = {"side": "source", "segment": "source", "start": 0, "end": 4, "quote": "Test"}
    entry = {"dimension": "hitap", "effect": "değişti", "evidence": [anchor]}
    base = {"id": "1", "direction": "tr-en", "split": "kör_test", "work": "W", "translator": "T",
            "data_kind": "gerçek", "provenance": {"license": "CC BY 4.0", "source_ref": "a", "target_ref": "b"},
            "texts": texts, "text_sha256": texts_digest(texts), "gold_by": "A", "gold": [entry],
            "system": {"status": "çalıştı", "predictions": [entry]}}
    base.update(kw)
    return base

def measure(value):
    out = evaluate({"schema": "cevirizi.eval/2", "items": [value]})
    return out, next(iter(out["bölümler"].values()))

BAD = (None, "", "   ", 0, 1, True, False, [], ["CC BY"], {}, {"a": 1}, 1.5, "-", "?", "...", "None", "null",
       "NULL", "N/A", "bilinmiyor", "BİLİNMİYOR", "Unknown", "TBD", "kayıtta yok", " yok ", "belirtilmemiş")

class CI07Metadata(unittest.TestCase):
    def assert_excluded(self, value, reason):
        out, row = measure(value)
        self.assertEqual((out["bağımsız_test"], row["puanlanan"], row["kesinlik"]["oran"]), ("NOT_RUN", 0, None))
        self.assertEqual(row["puanlanmayan"], [{"id": "1", "status": reason}])

    def test_valid_item_is_still_scored(self):
        out, row = measure(item())
        self.assertEqual((out["bağımsız_test"], row["puanlanan"], out["uzman_doğrulaması"]),
                         ("BEYANA_DAYALI", 1, "NOT_VERIFIED"))

    def test_each_provenance_field(self):
        good = item()["provenance"]
        for field in good:
            for bad in BAD:
                with self.subTest(field=field, bad=bad):
                    self.assert_excluded(item(provenance=dict(good, **{field: bad})), "köken_veya_lisans_eksik")

    def test_provenance_block_itself(self):
        for bad in (None, "CC BY", [], ["a"], 5, {}):
            with self.subTest(bad=bad):
                self.assert_excluded(item(provenance=bad), "köken_veya_lisans_eksik")

    def test_annotator(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                self.assert_excluded(item(gold_by=bad), "etiketleyici_belirsiz")

    def test_revision_stops_the_whole_run(self):
        for bad in BAD:
            with self.subTest(bad=bad):
                value = item()
                value["texts"]["target"]["revision"] = bad
                value["text_sha256"] = texts_digest(value["texts"])
                with self.assertRaisesRegex(ProjectError, "revizyonu"):
                    measure(value)

    def test_second_annotator(self):
        gold = item()["gold"]
        for bad in BAD + ("A", " a ", "A "):
            with self.subTest(bad=bad):
                _, row = measure(item(gold_second=gold, gold_second_by=bad))
                self.assertEqual((row["puanlanan"], row["etiketleyici_uyumu_n"]), (1, 0))
        _, row = measure(item(gold_second=gold, gold_second_by="B"))
        self.assertEqual(row["etiketleyici_uyumu_n"], 1)

if __name__ == "__main__":
    unittest.main()
