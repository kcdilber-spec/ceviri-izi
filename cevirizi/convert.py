"""0.1 JSONL çiftlerini ve 0.2 kart dosyalarını 0.3 projesine aktarır (girdi değişmez)."""
from . import SCHEMA
from .model import ProjectError

def from_v01(rows, project_id):
    if not rows:
        raise ProjectError("Boş girdi")
    directions = {(r["source_lang"], r["target_lang"]) for r in rows}
    if len(directions) != 1:
        raise ProjectError("Tek proje tek dil yönü taşır; dosyayı yöne göre ayırın.")
    briefs = {r["brief"] for r in rows}
    if len(briefs) != 1:
        raise ProjectError("Kayıtların yönergeleri farklı; yönergeye göre ayırın.")
    documents, alignments = [], []
    for r in rows:
        ids = {}
        for side in ("source", "target"):
            ref = r[side + "_ref"]
            segments = []
            for position in ("before", side, "after"):
                key = side if position == side else f"context_{position}_{side}"
                if r.get(key):
                    sid = f"{r['id']}:{side}:{position}"
                    segments.append({"id": sid, "text": r[key], "paragraph": r["id"]})
                    if position == side:
                        ids[side] = sid
            documents.append({
                "id": f"{r['id']}:{side}", "side": side, "language": r[side + "_lang"],
                "kind": "kurmaca" if ref.startswith("sentetik:") else "yayımlanmış_metin",
                "title": ref, "edition": ref, "locator": ref,
                "url": next((v for v in (r.get(side + "_url"), r.get("url"), ref)
                             if isinstance(v, str) and v.startswith(("http://", "https://"))), ""),
                "translator": r.get("translator", "bilinmiyor"), "revision": r[side + "_revision"],
                "license": r.get("license", "kayıtta yok"), "segments": segments})
        alignments.append({"id": r["id"], "source": [ids["source"]], "target": [ids["target"]]})
    return {"schema": SCHEMA, "id": project_id, "title": "0.1 biçiminden aktarım: " + project_id,
            "brief": {"purpose": briefs.pop(), "audience": "belirtilmemiş",
                      "genre": "belirtilmemiş", "period": "belirtilmemiş"},
            "documents": documents, "alignments": alignments}

OPERATION_V02 = {"Z01": "aktarım", "Z02": "yerlileştirme"}

def from_v02(case):
    """0.2 kartlarında tek işlem sözlüğü yoktu; serbest metin operation_note olarak korunur."""
    docs = []
    for d in case["documents"]:
        docs.append({"id": d["id"], "side": d["side"], "language": d["language"], "kind": d["kind"],
                     "title": case["title"], "edition": d["edition"], "locator": d["locator"], "url": d["url"],
                     "translator": "0.2 kaydında yok", "revision": "0.2 kaydında yok",
                     "license": "0.2 kaydında yok",
                     "segments": [{"id": d["id"], "text": d["text"], "paragraph": d["id"]}]})
    cards = [{"id": c["id"], "dimension": c["dimension"], "operation": "belirlenemedi",
              "operation_note": c["operation"], "function": "0.2 kaydında ayrı alan yok",
              "effect": c["proposal"], "reason": c["reason"],
              "anchors": [{"segment": a["doc"], "start": a["start"], "end": a["end"], "quote": a["quote"]}
                          for a in c["anchors"]]} for c in case["cards"]]
    return {"schema": SCHEMA, "id": case["id"], "title": case["title"],
            "brief": {"purpose": case["brief"], "audience": "belirtilmemiş",
                      "genre": "belirtilmemiş", "period": "belirtilmemiş"},
            "documents": docs, "cards": cards}
