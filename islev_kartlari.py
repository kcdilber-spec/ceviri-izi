"""Çeviri İzi 0.2: çok boyutlu, kaynak dereceli aday işlev kartları."""
import argparse, hashlib, json
from pathlib import Path

DIMENSIONS={"mizah","kültürel_gönderge","toplumsal_ilişki","söz_edimi","anlatı_sesi","söylem_işlevi","ritüel","motif"}
JUDGMENTS={"korundu","değişti","kısmen_korundu","belirsiz"}
KINDS={"birincil_transkripsiyon","ikincil_alıntı","ikincil_özet","kurmaca"}
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def require(obj,k):
    v=obj.get(k)
    if not isinstance(v,str) or not v.strip(): raise ValueError("Zorunlu metin: "+k)
    return v
def card_report(case):
    for k in ("id","title","scope","brief"): require(case,k)
    docs={}
    for x in case["documents"]:
        for k in ("id","side","language","edition","locator","url","kind","text"):
            require(x,k)
        if x["id"] in docs: raise ValueError("Yinelenen belge")
        if x["kind"] not in KINDS or x["side"] not in ("source","target"): raise ValueError("Belge türü/tarafı yanlış")
        docs[x["id"]]=x
    out=[]; ids=set()
    for item in case["cards"]:
        for k in ("id","dimension","proposal","reason","operation"): require(item,k)
        if item["id"] in ids: raise ValueError("Yinelenen kart")
        ids.add(item["id"])
        if item["dimension"] not in DIMENSIONS or item["proposal"] not in JUDGMENTS:
            raise ValueError("Bilinmeyen boyut veya öneri")
        ev=[]
        for a in item["anchors"]:
            doc=docs.get(a["doc"])
            if not doc: raise ValueError("Bilinmeyen belge")
            lo,hi=a["start"],a["end"]
            if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=len(doc["text"]):
                raise ValueError("Geçersiz kanıt aralığı")
            if doc["text"][lo:hi]!=a["quote"]: raise ValueError("Alıntı metin aralığıyla eşleşmiyor")
            ev.append({"doc":doc["id"],"side":doc["side"],"kind":doc["kind"],"edition":doc["edition"],
              "locator":doc["locator"],"url":doc["url"],"start":lo,"end":hi,"quote":a["quote"],
              "fragment_sha256":hashlib.sha256(doc["text"].encode()).hexdigest()})
        sides={a["side"] for a in ev}
        kinds={a["kind"] for a in ev}
        # Korumak/değiştirmek bir uzman önerisidir. Yazılım yalnız kayıt tutarlılığını denetler.
        if sides!={"source","target"}: gate="eksik_çift_kanıtı"
        elif "kurmaca" in kinds: gate="kurmaca_deney"
        elif kinds!={"birincil_transkripsiyon"}: gate="birincil_nüsha_bekleniyor"
        else: gate="uzman_incelemesi_bekleniyor"
        out.append({"card_id":digest([case["id"],item,ev])[:24],
            "id":item["id"],"dimension":item["dimension"],"proposal":item["proposal"],
            "operation":item["operation"],"reason":item["reason"],
            "evidence_gate":gate,"analyst_decision":None,
            "anchors":ev,"limit":"Metin parçasının iç bütünlüğü sınandı; sayfa doğruluğu ve yorum henüz uzman hükmü değildir."})
    return {"case_id":case["id"],"title":case["title"],"scope":case["scope"],"brief":case["brief"],
            "cards":out,"note":"Toplam başarı/kalite puanı yok. Gözlenen işlem ile önerilen işlev etkisi ayrıdır."}

def render(result):
    rows=["# "+result["title"],"",result["scope"],"",result["brief"],"",result["note"],""]
    for c in result["cards"]:
        rows += [f"## {c['dimension']} — {c['proposal']} (aday)",f"- Kart: {c['card_id']}",
                 f"- İşlem: {c['operation']}",f"- Gerekçe: {c['reason']}",
                 f"- Durum: {c['evidence_gate']}","- Kanıtlar:"]
        for a in c["anchors"]:
            rows.append(f"  - {a['side']} ({a['kind']}) [{a['edition']}, {a['locator']}]({a['url']}): {a['quote']} — yerel parça [{a['start']}:{a['end']}]")
        rows += ["",c["limit"],""]
    return "\n".join(rows)
def main():
    ps=argparse.ArgumentParser(description=__doc__)
    ps.add_argument("case");ps.add_argument("--report",action="store_true")
    args=ps.parse_args()
    result=card_report(json.loads(Path(args.case).read_text(encoding="utf-8")))
    print(render(result) if args.report else json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()

