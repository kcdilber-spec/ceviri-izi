"""Aday kart üretimi ve insan kartlarının aynı modele yerleştirilmesi.

Motor yalnız "gözlenen işlem adayı" üretir; işlev etkisini belirsiz bırakır.
Tek istisna, iki tarafta da açık metin kanıtı bulunan akrabalık durumudur.
"""
import importlib.util
import re
from pathlib import Path

from . import MODEL_VERSION, RULE_VERSION, VERSION
from . import lexicon as lx
from .model import ProjectError, digest, group_of, languages, project_digest
from .text import context_flags, fold, inside, quote_spans, sentence_end

ROOT = Path(__file__).resolve().parent.parent

def legacy_module(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def find(project, sids, pattern, lang):
    """Parçalarda kalıbı arar; her sonuç özgün metinden alınan bir kanıt aralığıdır."""
    hits = []
    if not pattern:
        return hits
    for sid in sids:
        text = project["segments"][sid]["text"]
        for m in re.finditer(pattern, fold(text, lang)):
            hits.append({"segment": sid, "start": m.start(), "end": m.end(), "quote": text[m.start():m.end()]})
    return hits

CONTEXT_MODES = ("odak", "onceki", "butun")

def context_ids(project, sids, mode):
    """Odak hizasındaki parçalar için bağlam havuzu.

    odak: yalnız odak parçaları. onceki (varsayılan): aynı paragrafın odağa kadarki
    kısmı ve bir önceki paragraf. butun: geriye dönük, belgenin tamamı.
    """
    segs = project["segments"]
    out = []
    for doc in dict.fromkeys(segs[s]["doc"] for s in sids):
        ids = [s for s in project["order"] if segs[s]["doc"] == doc]
        focus = [s for s in sids if segs[s]["doc"] == doc]
        if mode == "butun":
            wanted = ids
        elif mode == "odak":
            wanted = [s for s in ids if s in focus]
        else:
            first = min(ids.index(s) for s in focus)
            last = max(ids.index(s) for s in focus)
            paragraphs = list(dict.fromkeys(segs[s]["paragraph"] for s in ids))
            at = paragraphs.index(segs[ids[first]]["paragraph"])
            keep = set(paragraphs[max(0, at - 1):at]) | {segs[s]["paragraph"] for s in focus}
            wanted = [s for s in ids[:last + 1] if segs[s]["paragraph"] in keep]
        out += [s for s in wanted if s not in out]
    return out

def is_later(project, evidence, focus):
    """Kanıt, odak bulgusunu içeren cümleden sonra mı geliyor? (okuma sırası)"""
    order, segs = project["order"], project["segments"]
    a, b = order.index(evidence["segment"]), order.index(focus["segment"])
    if a != b:
        return a > b
    return evidence["start"] >= sentence_end(segs[focus["segment"]]["text"], focus["start"])

def visible(project, hits, focus, mode):
    """Kipin izin verdiği bağlam kanıtları. Bütün eser kipi dışında sonrası elenir."""
    if mode == "butun":
        return hits
    return [h for h in hits if not is_later(project, h, focus)]

def focus_end(project, sids):
    """Bir tarafta sözcük bulgusu yoksa odak: hizanın son parçasının sonu."""
    sid = max(sids, key=project["order"].index)
    text = project["segments"][sid]["text"]
    return {"segment": sid, "start": len(text) - 1, "end": len(text)}

def candidate(al, dimension, operation, note, function, anchors, *, rule, effect="belirsiz",
              reason, flags=(), extra=None):
    card = {"origin": "motor", "rule": rule, "alignment": al["id"], "alignment_shape": al["shape"],
            "dimension": dimension, "operation": operation, "operation_note": note,
            "function": function, "effect": effect, "reason": reason,
            "anchors": anchors, "flags": sorted(set(flags)), "alternatives": []}
    card.update(extra or {})
    return card

def hit_flags(project, hits, lang):
    return [f for h in hits for f in context_flags(project["segments"][h["segment"]]["text"],
                                                   lang, h["start"], h["end"])]

def concept_cards(project, al, sl, tl, mode):
    cards = []
    ctx_ids = context_ids(project, al["source"], mode)
    for c in lx.CONCEPTS:
        src = find(project, al["source"], c[sl], sl)
        if sl == "tr":
            src = [h for h in src
                   if not re.fullmatch(lx.EXCLUDE.get(c["key"], r"(?!)"), fold(h["quote"], "tr"))
                   and not re.match(lx.PERSON_TITLE_AFTER,
                                    project["segments"][h["segment"]]["text"][h["end"]:])
                   and not re.match(lx.EXCLUDE_AFTER.get(c["key"], r"(?!)"),
                                    fold(project["segments"][h["segment"]]["text"][h["end"]:], "tr"))
                   and not re.search(lx.EXCLUDE_BEFORE.get(c["key"], r"(?!)"),
                                     fold(project["segments"][h["segment"]]["text"][:h["start"]], "tr"))]
        if not src:
            continue
        functions, support = [], []
        for pat, label in c["signals"].get(sl, {}).items():
            found = find(project, ctx_ids, r"(?<!\w)(?:" + pat + r")\w*", sl)
            if found:
                functions.append(label)
                support += found
        function = c["function"] + (": " + "; ".join(functions) if functions else
                                    ": bağlamdaki işlev belirlenemedi")
        if tl == "en":
            classes = [("borrow", "ödünçleme", "Hedefte yerleşik ad veya ödünçleme biçimi"),
                       ("substitute", "ikame", "Hedef kültürden başka bir öge"),
                       ("general", "genelleştirme", "Hedefte üst kavram")]
        else:
            classes = [("tr", "aktarım", "Hedefte Türkçe karşılık"),
                       ("general_tr", "genelleştirme", "Hedefte üst kavram")]
        operation, note, tgt = "belirlenemedi", "", []
        for field, op, label in classes:
            tgt = find(project, al["target"], c[field], tl)
            if tgt:
                operation, note = op, label + " adayı; aynı gönderge olduğu doğrulanmadı."
                break
        if operation == "ödünçleme" and any(
                re.match(r"\s*(?:,|\(|—|–)\s*(?:a|an|the)\s", project["segments"][h["segment"]]["text"][h["end"]:])
                for h in tgt):
            operation, note = "açıklama", "Ödünçlemeyi izleyen açıklayıcı ek öbek adayı."
        if not al["target"]:
            operation, note = "eksiltme", "Kaynak parçanın hizalanmış hedefi yok (n:0); başka yerde telafi aranmalı."
        elif not tgt:
            note = "Listede karşılık bulunamadı; eksiltme, başka sözcükle aktarım veya telafi olabilir."
        cards.append(candidate(
            al, {"yemek": "yemek", "ritüel": "ritüel", "inanç": "inanç", "tarih": "tarih", "nesne": "nesne",
                 "kültürel_gönderge": "kültürel_gönderge"}[c["function"]],
            operation, note, function, src + support + tgt, rule="kavram:" + c["key"],
            reason="Sözlük işareti" + (" ve paragraf bağlamı işareti." if functions else
                                      "; bağlamla ilişkilendirilemedi."),
            flags=hit_flags(project, src, sl) + hit_flags(project, tgt, tl),
            extra={"context_segments": ctx_ids, "function_group": c["function"]}))
    return cards

def kin_usage(text, lo, hi):
    before, after = text[:lo].rstrip(), text[hi:]
    word = fold(text[lo:hi], "tr")
    if re.search(r"(?:^|\s)[A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]+$", before) and not re.search(r"(?:^|[.!?]\s+)\S+$", before):
        return "unvan_gibi_kullanım"
    if re.match(r"\s*[,!?]", after) and (not before or before[-1] in ",.!?:;…“”\"«»—–"):
        return "seslenme"
    if before.endswith(",") and re.match(r"\s*(?:[.!?…”\"»]|$)", after):
        return "seslenme"
    if re.search(r"(?:s[ıi]|m|n|miz|mız|niz|nız)(?:n?[ıi]n|y?[ae]|y?[ıi]|d[ae]n?|y?l[ae])?$", word):
        return "gönderimsel"
    return "belirlenemedi"

def narrator_facts(project, segment_ids, lang, label, baglam):
    """0.2 bağlam deneyinin açık kalıpları; tırnak içi ve çerçeveli cümleler elenir."""
    found = []
    for sid in segment_ids:
        text = project["segments"][sid]["text"]
        spans = quote_spans(text)
        for ev in baglam.facts(text, lang, label)["evidence"]:
            previous = text[:ev["start"]].rstrip()
            previous = re.split(r"(?<=[.!?…])\s+", previous)[-1] if previous else ""
            framed = re.search(lx_frame(lang), fold(previous, lang))
            if inside(spans, ev["start"], ev["end"]) or framed:
                continue
            found.append({"role": ev["role"], "segment": sid, "start": ev["start"], "end": ev["end"],
                          "quote": ev["text"], "asserted_by": "0.2 açık kalıp"})
    return found

def lx_frame(lang):
    from .text import FRAME
    return FRAME[lang]

def relation_for(project, entity, side, lang, al, baglam, focus, mode):
    """(durum, kullanılan kanıtlar, kipin dışında bırakılan sonraki kanıtlar)."""
    segs = project["segments"]
    doc_ids = {segs[s]["doc"] for s in al[side]}
    scope = [s for s in project["order"] if segs[s]["doc"] in doc_ids]
    if mode == "odak":
        scope_used = set(al[side])
    else:
        scope_used = set(scope)
    label = project["entities"][entity]["label"]
    facts = []
    if sum(fold(e["label"], lang) == fold(label, lang) for e in project["entities"].values()) == 1:
        facts = narrator_facts(project, scope, lang, label, baglam)  # aynı adlı iki kişide ada güvenilmez
    for rel in project["relations"]:
        if rel["entity"] != entity:
            continue
        for a in rel["evidence"]:
            if a["segment"] in scope:
                facts.append(dict(a, role=rel["role"], asserted_by=rel["asserted_by"]))
    later = [f for f in facts if is_later(project, f, focus)]
    if mode != "butun":
        facts = [f for f in facts if f["segment"] in scope_used and f not in later]
    roles = {f["role"] for f in facts}
    status = next(iter(roles)) if len(roles) == 1 else "çelişkili" if roles else "kanıt_yok"
    return status, facts, later

def overlaps(a, b):
    return a["segment"] == b["segment"] and a["start"] < b["end"] and b["start"] < a["end"]

def addressee(project, hits, all_hits):
    """Bulguların her biri tek bir 'muhatap' anmasıyla örtüşüyorsa o kişi.

    Dönüş: (durum, kişi). Başka bir akrabalık sözcüğünü de kapsayan geniş anma sayılmaz.
    """
    mentions = [m for m in project["mentions"] if m["role"] == "muhatap"]
    found = set()
    for hit in hits:
        linked = {m["entity"] for m in mentions
                  if overlaps(m, hit) and sum(overlaps(m, other) for other in all_hits) == 1}
        if len(linked) != 1:
            return ("çok_aday" if linked else "yok"), None
        found |= linked
    if len(found) != 1:
        return ("çok_aday" if found else "yok"), None
    return "tek", found.pop()

def segment_addressee(project, sids):
    """Hedefte akrabalık sözcüğü yoksa (ör. adla seslenme): hizalı parçalardaki muhatap anması.

    Dönüş: (durum, kişi, odak aralığı). Odak anmanın kendi aralığıdır. Örtüşen
    etiketler tek anma sayılır; ayrı iki anma, aynı kişiyi gösterse de, hangisinin
    odak olduğunu belirsiz bırakır.
    """
    order = project["order"]
    mentions = sorted((m for m in project["mentions"] if m["role"] == "muhatap" and m["segment"] in sids),
                      key=lambda m: (order.index(m["segment"]), m["start"], m["end"]))
    if not mentions:
        return "yok", None, None
    if len({m["entity"] for m in mentions}) != 1:
        return "çok_aday", None, None
    first, end = mentions[0], mentions[0]["end"]
    for m in mentions[1:]:
        if m["segment"] != first["segment"] or m["start"] >= end:
            return "çok_odak", None, None
        end = max(end, m["end"])
    return "tek", first["entity"], {"segment": first["segment"], "start": first["start"], "end": end}

def target_addressee(project, hits, all_hits):
    """Hedefteki karşılık sözcükleri arasında anmayla bağlanan tek kişi.

    Anlatım sözcükleri ("my sister") anma istemez; etiketsiz bir seslenme ise
    hangi hedef sözcüğün karşılık olduğunu belirsiz bırakır.
    """
    linked = []
    for hit in hits:
        entity = addressee(project, [hit], all_hits)
        text = project["segments"][hit["segment"]]["text"]
        if entity[0] == "tek":
            linked.append((entity[1], hit))
        elif entity[0] == "çok_aday":
            return "çok_aday", None, None
        elif kin_usage(text, hit["start"], hit["end"]) == "seslenme":
            return "etiketsiz_seslenme", None, None
    people = {entity for entity, _ in linked}
    if len(people) != 1:
        return ("çok_aday" if people else "yok"), None, None
    first = min((hit for _, hit in linked), key=lambda h: (project["order"].index(h["segment"]), h["start"]))
    return "tek", people.pop(), first

def kin_cards(project, al, sl, tl, baglam, mode):
    cards = []
    ctx_ids = context_ids(project, al["source"], mode)
    pattern = lx.TR_KIN_ANY if sl == "tr" else lx.EN_KIN
    target_pattern = lx.EN_KIN if tl == "en" else lx.TR_KIN_ANY
    source_hits = find(project, al["source"], pattern, sl)
    target_hits = find(project, al["target"], target_pattern, tl)
    for hit in source_hits:
        text = project["segments"][hit["segment"]]["text"]
        word = fold(hit["quote"], sl)
        flags = context_flags(text, sl, hit["start"], hit["end"])
        usage = kin_usage(text, hit["start"], hit["end"]) if sl == "tr" else (
            "seslenme" if re.match(r"\s*[,!?.]", text[hit["end"]:]) and
            (hit["start"] == 0 or text[:hit["start"]].rstrip()[-1:] in ",“\"") else "belirlenemedi")
        if sl == "tr" and word.startswith("hala") and usage not in ("seslenme", "unvan_gibi_kullanım", "gönderimsel"):
            continue  # "hala" çoğunlukla "hâlâ"dır; açık kullanım yoksa kart açılmaz
        if sl == "tr" and any(word.startswith(k) and re.match(p, fold(text[hit["end"]:], "tr"))
                              for k, p in lx.KIN_EXCLUDE_AFTER.items()):
            continue  # özel ad (ör. Dede Korkut)
        if sl == "tr":
            english = next((v["en"] for k, v in lx.KIN.items() if re.match("(?:" + k + ")", word)), None)
            tgt = find(project, al["target"], lx.en(english) if english else None, tl)
        else:
            tgt = target_hits
        src_state, src_entity = addressee(project, [hit], source_hits)
        tgt_focus = None
        if tgt:
            tgt_state, tgt_entity, tgt_focus = target_addressee(project, tgt, target_hits)
        else:
            tgt_state, tgt_entity, tgt_focus = segment_addressee(project, al["target"])
        relation = {"source": "bağlanamadı", "target": "bağlanamadı"}
        referent = {"source": src_entity or src_state, "target": tgt_entity or tgt_state}
        effect, facts, later = "belirsiz", [], []
        if not al["target"]:
            reason = "Hizalı hedef yok; gönderge karşılaştırılamaz."
        elif src_state != "tek" or tgt_state != "tek":
            reason = ("Kaynak ve hedef muhatabı, kendi metin aralığındaki tek bir 'muhatap' anmasıyla bağlanmadı "
                      f"(kaynak: {src_state}, hedef: {tgt_state}); akrabalık denkliği hükmü yok.")
        elif src_entity != tgt_entity:
            flags.append("farklı_gönderge")
            reason = (f"Kaynak muhatap {src_entity}, hedef muhatap {tgt_entity}: farklı kişiler; "
                      "akrabalık durumları karşılaştırılmaz.")
        else:
            for side, lang, focus in (("source", sl, hit), ("target", tl, tgt_focus)):
                relation[side], used, after = relation_for(project, src_entity, side, lang, al, baglam, focus, mode)
                facts += used
                later += [dict({k: f[k] for k in ("segment", "start", "end", "quote")}, role=f["role"],
                               side=side) for f in after]
            both = {relation["source"], relation["target"]}
            if both <= {"akraba", "akraba_değil"}:
                effect = "korundu" if len(both) == 1 else "değişti"
                reason = "Yalnız akrabalık durumu: iki tarafta açık metin kanıtı karşılaştırıldı; ton ve nezaket kapsam dışı."
            else:
                reason = "Bu bağlam kipinde akrabalık kanıtı bir tarafta yok veya çelişkili."
        if later:
            if mode == "butun":
                flags.append("ileri_bağlam_kanıtı_kullanıldı")
                reason += " GERİYE DÖNÜK: odaktan sonra gelen kanıt hesaba katıldı."
            else:
                flags.append("sonraki_bağlamda_kanıt_var")
        operation = "eksiltme" if not al["target"] else "aktarım" if tgt else "belirlenemedi"
        note = ("Hedefte akrabalık sözcüğü var; kullanım ve ilişki denkliği doğrulanmadı." if tgt else
                "Hedefte listedeki akrabalık sözcüğü yok; ad, başka hitap veya telafi olabilir.")
        anchors = [hit] + tgt + [{k: f[k] for k in ("segment", "start", "end", "quote")} for f in facts]
        cards.append(candidate(al, "akrabalık" if usage == "gönderimsel" else "hitap", operation, note,
                               "kullanım: " + usage, anchors, rule="akrabalık:" + usage, effect=effect,
                               reason=reason, flags=flags + hit_flags(project, tgt, tl),
                               extra={"relation": relation, "referent": referent, "context_segments": ctx_ids,
                                      "later_evidence": later}))
    return cards

def hospitality_cards(project, al, sl, tl, mode):
    ctx_ids = context_ids(project, al["source"], mode)
    guest = find(project, ctx_ids, lx.HOSPITALITY["guest"][sl], sl)
    strong = find(project, al["source"], lx.HOSPITALITY["strong"][sl], sl)
    weak = find(project, al["source"], lx.HOSPITALITY["weak"][sl], sl)
    offer = find(project, al["source"], lx.HOSPITALITY["offer"][sl], sl)
    out = []
    if strong:
        out.append((strong, "misafirperverlik adayı (kalıp ifade)", "Kalıplaşmış karşılama ifadesi.", guest))
    elif weak:
        function = ("misafirperverlik adayı (örtük)" if guest else "işlev belirsiz")
        why = ("Kısa davet sözü ile paragrafta ev/misafir işareti birlikte." if guest else
               "Davet sözü tek başına telefon yanıtı, söz verme veya buyruk da olabilir.")
        out.append((weak, function, why, guest))
    elif offer and guest:
        out.append((offer, "misafirperverlik adayı (örtük)",
                    "İkram/teklif ile paragrafta ev/misafir işareti birlikte; ayrı bir kalıp söz yok.", guest))
    cards = []
    for hits, function, why, context_hits in out:
        tgt = []
        for kind in ("strong", "weak", "offer"):
            tgt += find(project, al["target"], lx.HOSPITALITY[kind][tl], tl)
        operation = "eksiltme" if not al["target"] else "aktarım" if tgt else "belirlenemedi"
        cards.append(candidate(
            al, "misafirperverlik", operation,
            "Hedefte davet/ikram işareti var." if tgt else "Hedefte listedeki davet/ikram işareti yok.",
            function, hits + context_hits + tgt, rule="misafirperverlik", reason=why,
            flags=hit_flags(project, hits, sl),
            extra={"context_segments": ctx_ids, "function_group": "misafirperverlik"}))
    return cards

def formula_cards(project, al, sl, tl):
    cards = []
    for pattern, label in lx.FORMULAS[sl].items():
        hits = find(project, al["source"], r"(?<!\w)(?:" + pattern + r")(?!\w)", sl)
        if not hits:
            continue
        cards.append(candidate(
            al, "kalıp_söz" if "atasözü" not in label else "atasözü",
            "eksiltme" if not al["target"] else "belirlenemedi",
            "Karşılığın işlevi sözlükle belirlenemez; hizalı hedef okunmalı.", label, hits,
            rule="kalıp", reason="Listede kayıtlı kalıp ifade.", flags=hit_flags(project, hits, sl),
            extra={"target_scope": al["target"]}))
    return cards

def gender_cards(project, al, sl, tl, mode):
    ctx_ids = context_ids(project, al["source"], mode)
    if not al["target"]:
        return []
    if sl == "tr":
        tgt = find(project, al["target"], lx.EN_GENDERED, "en")
        bare = [s for s in al["source"] if not find(project, [s], lx.TR_GENDER_NOUN, "tr")]
        if not tgt or not bare:
            return []
        antecedent = visible(project, find(project, ctx_ids, lx.TR_GENDER_NOUN, "tr"),
                             focus_end(project, bare), mode)
        explicit = find(project, bare, lx.TR_PRONOUN, "tr")
        src = explicit or [{"segment": s, "start": 0, "end": len(project["segments"][s]["text"]),
                            "quote": project["segments"][s]["text"]} for s in bare]
        form = "cinsiyetsiz zamir" if explicit else "özne sözcükle belirtilmemiş olabilir (düşmüş özne adayı)"
        return [candidate(
            al, "zamir_cinsiyet", "ekleme", f"Kaynakta {form}; hedefte cinsiyetli zamir.",
            "kişi göndergesi", src + tgt, rule="zamir:tr-en",
            reason=("Önceki bağlamda cinsiyet bildirebilen bir ad var; gönderge eşleşmesi doğrulanmalı."
                    if antecedent else "Paragraf bağlamında cinsiyet dayanağı bulunamadı; özel adlar çözümlenmez."),
            extra={"context_segments": ctx_ids})]
    src = find(project, al["source"], lx.EN_GENDERED, "en")
    if not src or find(project, al["target"], lx.TR_GENDER_NOUN, "tr"):
        return []
    return [candidate(al, "zamir_cinsiyet", "belirlenemedi",
                      "Kaynak zamirinin cinsiyet bilgisi hedef parçada sözcükle görülmüyor.",
                      "kişi göndergesi", src, rule="zamir:en-tr",
                      reason="Türkçe zamir cinsiyet bildirmez; bağlamda telafi aranmalı.",
                      extra={"context_segments": ctx_ids})]

def voice_cards(project, al, sl, tl, ceviri_izi):
    """Atıf inceleme uyarısı 0.1 ile aynı tetiklerden (speaker + CUE) açılır."""
    cards = []
    attribution, cues = {}, []
    for side, lang in (("source", sl), ("target", tl)):
        attribution[side] = []
        for sid in al[side]:
            text = project["segments"][sid]["text"]
            for item in ceviri_izi.speaker(text, lang):
                attribution[side].append({"segment": sid, "start": item["start"], "end": item["end"],
                                          "quote": item["text"], "person": item["person"]})
            for item in ceviri_izi.matches(text, ceviri_izi.CUE[lang]):
                cues.append({"segment": sid, "start": item["start"], "end": item["end"], "quote": item["text"]})
    named = attribution["source"] + attribution["target"]
    if named or cues:
        a = {x["person"].casefold() for x in attribution["source"]}
        b = {x["person"].casefold() for x in attribution["target"]}
        if not named:
            note = "Atıf/yargı işareti var; kimin olduğu çıkarılamadı."
        elif a and a == b:
            note = "Aynı ad işareti; aynı yargıya bağlandığı doğrulanmadı."
        else:
            note = "Ad işaretleri farklı veya tek taraflı."
        anchors = [{k: x[k] for k in ("segment", "start", "end", "quote")} for x in named] + cues
        cards.append(candidate(al, "yargı_sahibi", "belirlenemedi", note, "söz/yargı atfı", anchors,
                               rule="atıf", reason="0.1 atıf kalıpları ve işaret sözcükleri; kişi ve rol çözümü yapılmaz."))
    if not al["target"]:
        return cards
    ms, mt = ([h for h in find(project, al[side], lx.MODALITY[lang], lang)
               if fold(h["quote"], lang) not in lx.NOT_MODAL]
              for side, lang in (("source", sl), ("target", tl)))
    if bool(ms) != bool(mt):
        cards.append(candidate(
            al, "kiplik", "eksiltme" if ms else "ekleme",
            "Kiplik/kanıtsallık işareti yalnız " + ("kaynakta." if ms else "hedefte."),
            "kesinlik derecesi veya aktarım kipi", ms + mt, rule="kiplik",
            reason="Yüzeysel işaret farkı; -mIş duyulan geçmiş, sıfat-fiil veya anlatı kipi olabilir.",
            flags=hit_flags(project, ms, sl) + hit_flags(project, mt, tl)))
    return cards

def addition_cards(project, al, sl, tl):
    """Kaynakta tetik yokken hedefte kültüre özgü öge."""
    cards = []
    for c in lx.CONCEPTS:
        if tl == "tr":
            tgt = find(project, al["target"], c["tr"], "tr")
            src = []
            for field in ("en", "borrow", "general", "substitute"):
                src += find(project, al["source"], c[field], "en")
        else:
            tgt = find(project, al["target"], c["borrow"], "en")
            src = find(project, al["source"], c["tr"], "tr")
        if not tgt or (tl == "en" and src):
            continue
        if tl == "tr" and find(project, al["source"], c["en"], "en"):
            continue  # kaynak tetikli kart zaten var
        operation = "yerlileştirme" if src and tl == "tr" else "ekleme"
        cards.append(candidate(
            al, c["function"], operation,
            "Hedefte kültüre özgü öge; kaynakta " + ("daha genel/başka bir söz." if src else "listede karşılığı yok."),
            c["function"] + ": bağlamdaki işlev belirlenemedi", src + tgt, rule="ekleme:" + c["key"],
            reason="Yalnız sözlük işareti."))
    return cards

def engine_cards(project, mode):
    """(kartlar, uyarılar). TR↔EN dışında otomatik aday üretilmez."""
    langs = languages(project)
    pair = (tuple(langs["source"]), tuple(langs["target"]))
    if pair not in ((("tr",), ("en",)), (("en",), ("tr",))):
        return [], [f"Otomatik çözümleme yalnız TR↔EN içindir; bu proje {langs['source']}→{langs['target']}. "
                    "Yalnız insan kartları gösterilir."]
    sl, tl = pair[0][0], pair[1][0]
    baglam = legacy_module("baglam-deneyi/baglam.py", "_izi_baglam")
    ceviri_izi = legacy_module("onceki-0.1/ceviri_izi.py", "_izi_v01")
    cards = []
    for al in project["alignments"]:
        if al["source"]:
            cards += concept_cards(project, al, sl, tl, mode)
            cards += kin_cards(project, al, sl, tl, baglam, mode)
            cards += hospitality_cards(project, al, sl, tl, mode)
            cards += formula_cards(project, al, sl, tl)
            cards += gender_cards(project, al, sl, tl, mode)
            cards += voice_cards(project, al, sl, tl, ceviri_izi)
        if al["target"]:
            cards += addition_cards(project, al, sl, tl)
    warnings = []
    if not project["alignments"]:
        warnings.append("Hizalama yok; otomatik aday üretilmedi.")
    return cards, warnings

def evidence_gate(sides, kinds, shape):
    if "kurmaca" in kinds:
        return "kurmaca_deney"
    if sides != {"source", "target"}:
        return "tek_taraflı_hizalama" if shape in ("n:0", "0:n") else "eksik_çift_kanıtı"
    if kinds != {"birincil_transkripsiyon"}:
        return "birincil_nüsha_bekleniyor"
    return "uzman_incelemesi_bekleniyor"

def finalize(project, card, pdigest):
    anchors, seen = [], set()
    for a in card["anchors"]:
        key = (a["segment"], a["start"], a["end"])
        if key in seen:
            continue
        seen.add(key)
        seg = project["segments"][a["segment"]]
        doc = project["documents"][seg["doc"]]
        anchors.append({"doc": doc["id"], "segment": a["segment"], "side": doc["side"],
                        "start": a["start"], "end": a["end"], "quote": a["quote"],
                        "kind": doc["kind"], "edition": doc["edition"], "translator": doc["translator"],
                        "revision": doc["revision"], "license": doc["license"],
                        "locator": doc["locator"], "page": seg.get("page", ""),
                        "page_printed": seg.get("page_printed", ""), "page_digital": seg.get("page_digital", ""),
                        "url": doc.get("url", "")})
    sides = {a["side"] for a in anchors}
    kinds = {a["kind"] for a in anchors}
    out = dict(card, anchors=anchors, group=group_of(card["dimension"]),
               evidence_gate=evidence_gate(sides, kinds, card.get("alignment_shape", "")),
               software_version=VERSION,
               rule_version=RULE_VERSION if card["origin"] == "motor" else "insan_girişi",
               model_version=MODEL_VERSION, project_digest=pdigest)
    out["card_id"] = digest([RULE_VERSION, pdigest, {k: v for k, v in out.items() if k != "software_version"}])[:24]
    out["lineage"] = digest([project["raw"]["id"], card["origin"], card.get("rule", card.get("id")),
                             card["dimension"], sorted({a["segment"] for a in anchors})])[:16]
    return out

def analyze(project, context_mode="onceki"):
    if context_mode not in CONTEXT_MODES:
        raise ProjectError("Bilinmeyen bağlam kipi: " + str(context_mode))
    pdigest = project_digest(project)
    engine, warnings = engine_cards(project, context_mode)
    engine = [dict(c, context_mode=context_mode) for c in engine]  # kip kart kimliğine girer
    by_segment = {s: al for al in project["alignments"] for s in al["source"] + al["target"]}
    human = []
    for card in project["cards"]:
        al = by_segment.get(card["anchors"][0]["segment"])
        human.append(dict(card, origin="insan", alignment=al["id"] if al else "",
                          alignment_shape=al["shape"] if al else "", flags=card.get("flags", []),
                          alternatives=card.get("alternatives", [])))
    cards = [finalize(project, c, pdigest) for c in human + engine]
    if project["unaligned"]:
        warnings.append("Hizalanmamış parçalar (eksiltme sayılmaz, çözümlenmez): " + ", ".join(project["unaligned"]))
    if context_mode == "butun":
        warnings.insert(0, "GERİYE DÖNÜK KİP (butun): odaktan sonra gelen metin de kanıt sayıldı; "
                           "okurun o anda bildiği olarak yorumlamayın.")
    return {"context_mode": context_mode, "project_id": project["raw"]["id"], "title": project["raw"]["title"],
            "brief": project["raw"]["brief"], "project_digest": pdigest,
            "software_version": VERSION, "rule_version": RULE_VERSION, "model_version": MODEL_VERSION,
            "alignments": project["alignments"], "warnings": warnings, "cards": cards,
            "note": "Toplam puan yok. İşlem gözlemi, işlev ve etki ayrı alanlardır; aday kart hata hükmü değildir."}
