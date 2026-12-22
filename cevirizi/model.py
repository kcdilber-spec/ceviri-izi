"""Proje dosyası: belgeler, parçalar, hizalamalar, kişiler, ilişkiler, insan kartları."""
import hashlib
import json
from pathlib import Path

from . import SCHEMA
from .text import is_nfc

KINDS = {"birincil_transkripsiyon", "modern_edisyon", "yayımlanmış_metin",
         "ikincil_alıntı", "ikincil_özet", "kurmaca"}
DIMENSION_GROUPS = {
    "kültürel_nesne_ritüel": {"nesne", "ritüel", "yemek", "inanç", "tarih", "kültürel_gönderge"},
    "toplumsal_ilişki": {"hitap", "akrabalık", "statü", "nezaket", "söz_edimi", "toplumsal_ilişki", "misafirperverlik"},
    "figüratif_mizah": {"deyim", "atasözü", "metafor", "ironi", "mizah", "kalıp_söz"},
    "anlatı_sesi": {"anlatıcı_sesi", "karakter_sesi", "odaklanma", "yargı_sahibi", "kiplik",
                    "anlatı_sesi", "söylem_işlevi", "zamir_cinsiyet"},
    "metin_zaman": {"metinlerarasılık", "motif", "zaman", "geciktirilmiş_bilgi"},
}
DIMENSIONS = set().union(*DIMENSION_GROUPS.values())
OPERATIONS = {"aktarım", "ödünçleme", "yabancılaştırma", "yerlileştirme", "açıklama", "eksiltme",
              "ekleme", "genelleştirme", "özelleştirme", "ikame", "telafi", "belirlenemedi"}
EFFECTS = {"korundu", "değişti", "kısmen_korundu", "belirsiz", "uygulanamaz"}

class ProjectError(ValueError):
    pass

def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()

def group_of(dimension):
    return next(g for g, members in DIMENSION_GROUPS.items() if dimension in members)

def _need(obj, key, where):
    if not isinstance(obj, dict):
        raise ProjectError(f"{where}: nesne olmalı")
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ProjectError(f"{where}: zorunlu metin alanı eksik: {key}")
    return value

def _list(obj, key, where):
    value = obj.get(key, [])
    if not isinstance(value, list):
        raise ProjectError(f"{where}: {key} liste olmalı")
    return value

def check_anchor(anchor, segments, where):
    """Alıntının kaydedilen parça aralığıyla birebir eşleştiğini doğrular."""
    sid = _need(anchor, "segment", where)
    if sid not in segments:
        raise ProjectError(f"{where}: bilinmeyen parça {sid}")
    text = segments[sid]["text"]
    lo, hi = anchor.get("start"), anchor.get("end")
    if type(lo) is not int or type(hi) is not int or not 0 <= lo < hi <= len(text):
        raise ProjectError(f"{where}: geçersiz karakter aralığı ({sid})")
    if text[lo:hi] != anchor.get("quote"):
        raise ProjectError(f"{where}: alıntı metin aralığıyla birebir eşleşmiyor ({sid})")
    return sid, lo, hi

def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ProjectError(f"JSON okunamadı: {exc}") from exc
    return validate(data)

def validate(data):
    """Projeyi doğrular ve arama dizinleri eklenmiş bir görünüm döndürür."""
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ProjectError(f"schema alanı {SCHEMA} olmalı")
    for key in ("id", "title"):
        _need(data, key, "proje")
    brief = data.get("brief")
    if not isinstance(brief, dict):
        raise ProjectError("brief nesne olmalı (purpose, audience, genre, period)")
    for key in ("purpose", "audience", "genre", "period"):
        _need(brief, key, "brief")
    documents, segments, order = {}, {}, []
    for doc in _list(data, "documents", "proje"):
        for key in ("id", "side", "language", "kind", "title", "edition", "translator",
                    "revision", "license", "locator"):
            _need(doc, key, f"belge {doc.get('id', '?') if isinstance(doc, dict) else '?'}")
        if doc["id"] in documents:
            raise ProjectError("Yinelenen belge kimliği: " + doc["id"])
        if doc["side"] not in ("source", "target"):
            raise ProjectError(f"belge {doc['id']}: side source/target olmalı")
        if doc["kind"] not in KINDS:
            raise ProjectError(f"belge {doc['id']}: bilinmeyen kanıt türü {doc['kind']}")
        documents[doc["id"]] = doc
        for index, seg in enumerate(_list(doc, "segments", "belge " + doc["id"])):
            sid = _need(seg, "id", "parça")
            text = _need(seg, "text", "parça " + sid)
            if sid in segments:
                raise ProjectError("Yinelenen parça kimliği: " + sid)
            if not is_nfc(text):
                raise ProjectError(f"parça {sid}: metin Unicode NFC biçiminde değil; ofsetler kayar")
            segments[sid] = dict(seg, doc=doc["id"], side=doc["side"], language=doc["language"],
                                 index=index, paragraph=str(seg.get("paragraph", sid)))
            order.append(sid)
    if not segments:
        raise ProjectError("En az bir metin parçası gerekli")

    alignments, used, seen = [], set(), set()
    for al in _list(data, "alignments", "proje"):
        aid = _need(al, "id", "hizalama")
        if aid in seen:
            raise ProjectError("Yinelenen hizalama: " + aid)
        seen.add(aid)
        src, tgt = _list(al, "source", aid), _list(al, "target", aid)
        if not src and not tgt:
            raise ProjectError(aid + ": iki taraf da boş")
        for side, ids in (("source", src), ("target", tgt)):
            for sid in ids:
                if sid not in segments or segments[sid]["side"] != side:
                    raise ProjectError(f"{aid}: {sid} {side} tarafında bir parça değil")
                if sid in used:
                    raise ProjectError(f"{aid}: {sid} birden çok hizalamada")
                used.add(sid)
        shape = ("0:n" if not src else "n:0" if not tgt else
                 "1:1" if len(src) == len(tgt) == 1 else
                 "1:n" if len(src) == 1 else "n:1" if len(tgt) == 1 else "n:n")
        alignments.append({"id": aid, "source": src, "target": tgt, "shape": shape})

    entities = {}
    for ent in _list(data, "entities", "proje"):
        eid = _need(ent, "id", "kişi")
        _need(ent, "label", "kişi " + eid)
        if eid in entities:
            raise ProjectError("Yinelenen kişi: " + eid)
        entities[eid] = ent
    mentions = _list(data, "mentions", "proje")
    for m in mentions:
        check_anchor(m, segments, "anma")
        if _need(m, "entity", "anma") not in entities:
            raise ProjectError("anma: bilinmeyen kişi " + m["entity"])
        if _need(m, "role", "anma") not in ("muhatap", "zamir", "ad", "konuşan", "yargı_sahibi"):
            raise ProjectError("anma: bilinmeyen rol " + m["role"])
    relations = _list(data, "relations", "proje")
    for rel in relations:
        rid = _need(rel, "id", "ilişki")
        if _need(rel, "entity", rid) not in entities:
            raise ProjectError(rid + ": bilinmeyen kişi")
        if _need(rel, "role", rid) not in ("akraba", "akraba_değil"):
            raise ProjectError(rid + ": role akraba/akraba_değil olmalı")
        _need(rel, "asserted_by", rid)
        if not _list(rel, "evidence", rid):
            raise ProjectError(rid + ": ilişki kaydı metin kanıtı ister")
        for anchor in rel["evidence"]:
            check_anchor(anchor, segments, rid)

    cards, seen = _list(data, "cards", "proje"), set()
    for card in cards:
        cid = _need(card, "id", "kart")
        if cid in seen:
            raise ProjectError("Yinelenen kart: " + cid)
        seen.add(cid)
        for key in ("dimension", "operation", "operation_note", "function", "effect", "reason"):
            _need(card, key, cid)
        if card["dimension"] not in DIMENSIONS:
            raise ProjectError(f"{cid}: bilinmeyen boyut {card['dimension']}")
        if card["operation"] not in OPERATIONS:
            raise ProjectError(f"{cid}: bilinmeyen işlem {card['operation']}")
        if card["effect"] not in EFFECTS:
            raise ProjectError(f"{cid}: bilinmeyen etki {card['effect']}")
        for alt in _list(card, "alternatives", cid):
            if _need(alt, "effect", cid) not in EFFECTS:
                raise ProjectError(cid + ": alternatif etki bilinmiyor")
            _need(alt, "reason", cid)
        anchors = _list(card, "anchors", cid)
        if not anchors:
            raise ProjectError(cid + ": kanıtsız kart kabul edilmez")
        for anchor in anchors:
            check_anchor(anchor, segments, cid)
    return {"raw": data, "documents": documents, "segments": segments, "order": order,
            "alignments": alignments, "entities": entities, "mentions": mentions,
            "relations": relations, "cards": cards,
            "unaligned": [s for s in order if s not in used]}

def languages(project):
    return {side: sorted({d["language"] for d in project["documents"].values() if d["side"] == side})
            for side in ("source", "target")}

def project_digest(project):
    """Metin, baskı, revizyon, yönerge, hizalama veya bağlam kaydı değişirse değişir."""
    raw = project["raw"]
    return digest({k: raw.get(k) for k in
                   ("id", "brief", "documents", "alignments", "entities", "mentions", "relations")})
