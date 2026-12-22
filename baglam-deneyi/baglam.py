"""Çeviri İzi: açık ilişki kanıtını bağlamda sınayan bağımsız mikro deney."""
import argparse, json, re
from collections import Counter
from pathlib import Path

# Deneyde okur tarafından hizalanmış muhatap adı kullanılır.
# Yalnız açık, tek cümlelik beyanlardan aday ilişki çıkarılır.
PATTERNS={
 "tr":[("akraba",r"{n}\s+benim\s+(?:öz\s+)?ablamdı"),
       ("akraba_değil",r"{n}\s+(?:aileden\s+değildi;\s+komşumuzdu|akrabamız\s+değildi)"),
       ("akraba",r"{n}\s+benim\s+(?:öz\s+)?kardeşimdi")],
 "en":[("akraba",r"{n}\s+was\s+my\s+(?:older\s+|own\s+)?sister"),
       ("akraba_değil",r"{n}\s+was\s+our\s+neighbou?r,\s+not\s+a\s+relative"),
       ("akraba_değil",r"{n}\s+was\s+not\s+a\s+relative")]
}
# Başta ve sonda tam cümle sınırı aranır: gömülü söz veya olumsuzluk
# içeren bilinmeyen kalıplar için kanıt uydurulmaz.
def facts(text,lang,name):
    ev=[]
    for kind,pat in PATTERNS[lang]:
        pat=rf"(?<!\S)(?:{pat.format(n=re.escape(name))})(?=\s*[.!?](?:\s|$)|\s*$)"
        for m in re.finditer(pat,text,re.IGNORECASE):
            # Cümlenin ilk sözcüğü olmalı. Bir alıntı veya yan cümle içinden seçme.
            pre=text[:m.start()].rstrip()
            if pre and pre[-1] not in ".!?": continue
            ev.append({"role":kind,"start":m.start(),"end":m.end(),"text":m.group(),"field":"context"})
    roles={e["role"] for e in ev}
    # Tutarsızlık durumunda tek rol atama.
    return {"role":next(iter(roles)) if len(roles)==1 else None,
            "evidence":ev,"status":"açık" if len(roles)==1 else "çelişkili" if roles else "kanıt_yok"}

def analyze(p,with_context=True):
    s,t=p["source"],p["target"]
    if {s["lang"],t["lang"]}!={"tr","en"}: raise ValueError("Dil yönü TR/EN olmalı.")
    for side in (s,t):
        for key in ("referent","focal","context"):
            if not isinstance(side[key],str): raise ValueError(key)
        if not side["referent"].strip() or not side["focal"].strip(): raise ValueError("Boş muhatap veya pasaj")
    # Açık ön koşul: kullanıcı iki muhatabı hizalamalı, araç isim benzerliğinden bunu çıkarmaz.
    if p.get("alignment_confirmed") is not True:
        return {"id":p["id"],"label":"belirsiz","reason":"Muhatap hizası doğrulanmadı.","source":{"role":None,"evidence":[]},"target":{"role":None,"evidence":[]}}
    def f(side):
        return facts(side["context"] if with_context else "",side["lang"],side["referent"])
    a,b=f(s),f(t)
    if a["role"] is None or b["role"] is None:
        label="belirsiz"; reason="Bir veya iki tarafta açık ilişki kanıtı yetersiz/çelişkili."
    elif a["role"]==b["role"]:
        label="ilişki_korunuyor";reason="İki bağlam aynı akrabalık durumunu açıkça belirtiyor."
    else:
        label="ilişki_farklı";reason="İki bağlam hizalanmış muhatap için farklı akrabalık durumu belirtiyor."
    return {"id":p["id"],"label":label,"reason":reason,"source":a,"target":b,
            "note":"Yalnız akrabalık durumunu karşılaştırır; hitap tonu, ironi, eşdeğerlik veya çeviri hatası hükmü vermez."}
 
def experiment(rows):
    results=[]
    for p in rows:
        a,b=analyze(p,False),analyze(p,True)
        results.append({"id":p["id"],"expected":p["expected"],"without_context":a,"with_context":b})
    return {"count":len(results),
            "without_context_matches":sum(x["without_context"]["label"]==x["expected"] for x in results),
            "with_context_matches":sum(x["with_context"]["label"]==x["expected"] for x in results),
            "with_context_abstain":sum(x["with_context"]["label"]=="belirsiz" for x in results),
            "with_context_labels":dict(Counter(x["with_context"]["label"] for x in results)),
            "results":results}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input")
    args=ap.parse_args()
    rows=json.loads(Path(args.input).read_text(encoding="utf-8"))
    print(json.dumps(experiment(rows),ensure_ascii=False,indent=2))
if __name__=="__main__": main()

