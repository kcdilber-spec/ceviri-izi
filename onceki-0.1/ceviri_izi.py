"""Çeviri İzi 0.1.0: kısa, hizalanmış TR/EN pasajlarda kanıt kartı."""
import argparse, hashlib, json, re, sys
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.1.0"
LEX = [
 ("hitap_ilişki","abla",{"tr":r"\babla(?:m|sı|ya|yı|dan)?\b","en":r"\b(?:sis|(?:older |big )?sister|ma’am|ma'am)\b"}),
 ("hitap_ilişki","abi",{"tr":r"\b(?:abi|ağabey)(?:m|i|e|den)?\b","en":r"\b(?:bro|(?:older |big )?brother|sir)\b"}),
 ("hitap_ilişki","akrabalık",{"tr":r"\b(?:bacanak|yenge|enişte|teyze|amca)(?:m|sı|yı|ya)?\b","en":r"\b(?:brother-in-law|sister-in-law|aunt|uncle)\b"}),
 ("hitap_ilişki","emek_takdiri",{"tr":r"\beline sağlık\b","en":r"\b(?:thanks|thank you|well done|bless your hands)\b"}),
 ("ritüel_âdet","kına_gecesi",{"tr":r"\bkına gecesi(?:ne|ni|nde|nden)?\b","en":r"\b(?:henna night|hen(?:'s)? night|bachelorette party|pre-wedding celebration)\b"}),
 ("ritüel_âdet","bayram",{"tr":r"\b(?:ramazan |kurban )?bayram(?:ı|da|dan|ınız)?\b","en":r"\b(?:Eid(?: al-Fitr| al-Adha)?|religious holiday|festival|holiday)\b"}),
 ("ritüel_âdet","mevlit",{"tr":r"\b(?:mevlit|mevlid|mevlidi|mevlidi[nı])\b","en":r"\b(?:mawlid|mevlit|religious ceremony|prayer gathering)\b"}),
]
NAME=r"[A-ZÇĞİÖŞÜÂ][a-zçğıöşüâîû]+"
QUOTE=r"[“\"]([^”\"\n]{1,240})[”\"]"
SPEECH={
 "en":[r"\b(?P<person>"+NAME+r")\s+(?i:said|thought|asked|replied)\s*,\s*"+QUOTE,
       QUOTE+r"\s*,?\s*(?i:said|thought|asked|replied)\s+(?P<person>"+NAME+r")\b",
       r"\b(?i:according to)\s+(?P<person>"+NAME+r")\s*,",
       r"\b(?P<person>"+NAME+r")\s+(?i:thought|believed|decided)\b"],
 "tr":[r"\b(?P<person>"+NAME+r")[’'](?:y?[ae])\s+(?i:göre)\b",
       r"\b(?P<person>"+NAME+r")(?:\s+de)?\s*,?\s*"+QUOTE+r"\s*,?\s*(?i:dedi|demiş|diye düşünmüş|diye sormuş)\b",
       QUOTE+r"\s*,?\s*(?i:dedi|demiş|diye düşünmüş|diye sormuş)\s+(?P<person>"+NAME+r")\b",
       r"\b(?P<person>"+NAME+r")\s+(?i:düşündü|düşünmüş|sandığı|karar verdi|karar vermiş)\b"]
}
CUE={
 "en":r"\b(?:said|thought|believed|decided|asked|replied|cried|according to|to me|in my view|seemed|afraid)\b",
 "tr":r"\b(?:dedi|demiş|düşün\w*|göre|karar vermiş|karar verdi|söyle\w*|kork\w*|san\w*|diye)\b"
}

def validate(p):
    if not isinstance(p,dict): raise ValueError("Her kayıt nesne olmalı.")
    for k in ["id","source","target","source_lang","target_lang","source_ref","target_ref","source_revision","target_revision","brief"]:
        if k not in p or not isinstance(p[k],str): raise ValueError(f"Metin alanı gerekli: {k}")
    if any(not p[k].strip() for k in ["id","source","source_ref","target_ref","source_revision","target_revision","brief"]):
        raise ValueError("Kimlik, kaynak, referans, revizyon ve yönerge boş olamaz.")
    if {p["source_lang"],p["target_lang"]}!={"tr","en"}: raise ValueError("Yalnız TR/EN ve EN/TR desteklenir.")
    for k in ["context_before_source","context_before_target","context_after_source","context_after_target"]:
        if k in p and not isinstance(p[k],str): raise ValueError(k+" metin olmalı.")
    return p

def ev(text,m,group=0):
    a,b=m.span(group)
    return {"start":a,"end":b,"text":text[a:b]}

def matches(text,pat):
    return [ev(text,m) for m in re.finditer(pat,text,re.IGNORECASE)]

def speaker(text,lang):
    out=[]
    for pattern in SPEECH[lang]:
        for m in re.finditer(pattern,text):
            item=ev(text,m)
            item["person"]=m.group("person")
            item["person_span"]=ev(text,m,"person")
            if item not in out: out.append(item)
    return sorted(out,key=lambda x:(x["start"],x["end"]))

def stable(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def card(p,kind,topic,se,te,observation,question):
    # Kartın kimliği kaynak sürümlerine ve kanıt aralıklarına bağlıdır.
    kid=stable([VERSION,p,kind,topic,se,te])[:24]
    return {"card_id":kid,"pair_id":p["id"],"version":VERSION,"kind":kind,"topic":topic,
        "source_ref":p["source_ref"],"target_ref":p["target_ref"],
        "source_revision":p["source_revision"],"target_revision":p["target_revision"],
        "source_evidence":se,"target_evidence":te,
        "source_scope":{"start":0,"end":len(p["source"])},
        "target_scope":{"start":0,"end":len(p["target"])},
        "observation":observation,"review_question":question,
        "brief":p["brief"],"status":"inceleme_bekliyor",
        "decision":None}
 
def analyze(p):
    p=validate(p); s,t=p["source"],p["target"]; sl,tl=p["source_lang"],p["target_lang"]
    cs=[]
    for kind,topic,patterns in LEX:
        se,te=matches(s,patterns[sl]),matches(t,patterns[tl])
        if not (se or te): continue
        # Tek başına kelime eşleşmesi hizalama, denklik veya kültürel kayıp kanıtı değildir.
        obs=("İki tarafta aday işaret bulundu; aynı işlevi taşıdığı doğrulanmadı." if se and te
             else "Yalnız bir tarafta sözlük adayı bulundu; başka bir karşılık veya telafi olabilir.")
        q={"hitap_ilişki":"Akrabalık/mesafe, saygı ya da sözün işlevi bağlamda ne? Gerçek ilişkiyi doğrulayın.",
           "ritüel_âdet":"Aynı nesne veya ritüel mi? Yer, dönem, işlev ve okur yönergesi nedir?"}[kind]
        cs.append(card(p,kind,topic,se,te,obs,q))
    ss,ts=speaker(s,sl),speaker(t,tl)
    sc,tc=matches(s,CUE[sl]),matches(t,CUE[tl])
    if ss or ts or sc or tc:
        q="Sözü, düşünceyi veya değerlendirmeyi kim taşıyor? Bağlam, düşmüş özne ve gömülü sesi kontrol edin."
        ssn={x["person"].casefold() for x in ss}; tsn={x["person"].casefold() for x in ts}
        if len(ssn)==len(tsn)==1:
            obs=("İki tarafta aynı ad işareti bulundu; aynı yargıya bağlanması doğrulanmadı." if ssn==tsn
                 else "İki tarafta farklı ad işaretleri bulundu; kişi veya rol eşleşmesi doğrulanmadı.")
        else:
            obs="Atıf adayları var; kişi ve yargı eşlemesi için bağlam/insan incelemesi gerekli."
        cs.append(card(p,"yargının_sahibi","ses_atfı",ss+sc,ts+tc,obs,q))
    return cs

def read_jsonl(path):
    rows=[]
    for no,line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(),1):
        if line.strip():
            try: rows.append(json.loads(line))
            except json.JSONDecodeError as exc: raise ValueError(f"JSONL satır {no}: {exc}") from exc
    return rows

def detect(rows):
    seen=set(); out=[]
    for p in rows:
        validate(p)
        if p["id"] in seen: raise ValueError("Yinelenen çift kimliği: "+p["id"])
        seen.add(p["id"])
        out.append({"pair_id":p["id"],"pair":p,"cards":analyze(p)})
    return out

def review(cards_path,log_path,card_id,reviewer,decision,note):
    if Path(cards_path).resolve()==Path(log_path).resolve(): raise ValueError("Kart ve karar günlüğü farklı dosyalar olmalı.")
    if not reviewer.strip() or not note.strip(): raise ValueError("İnceleyen adı ve gerekçe gerekli.")
    rows=read_jsonl(cards_path)
    cards=[c for row in rows for c in row["cards"] if c["card_id"]==card_id]
    if len(cards)!=1: raise ValueError("Tek bir geçerli kart seçin.")
    logs=read_jsonl(log_path) if Path(log_path).exists() else []
    prev=[x for x in logs if x["card_id"]==card_id]
    event={"card_id":card_id,"reviewer":reviewer,"decision":decision,"note":note,
           "revision":len(prev)+1,"time":datetime.now(timezone.utc).isoformat()}
    with Path(log_path).open("a",encoding="utf-8") as file:
        file.write(json.dumps(event,ensure_ascii=False)+"\n")
    return event

def report(rows):
    out=["# Çeviri İzi — aday kartlar","", "Kartlar nihai çeviri hükmü değildir; aday işaretlerin inceleme kaydıdır.",""]
    for row in rows:
        p=row["pair"]; out += [f"## {p['id']} ({p['source_lang']} → {p['target_lang']})","",f"Kaynak: {p['source']}",f"Hedef: {p['target']}",""]
        for side in ("source","target"):
            for pos in ("before","after"):
                value=p.get(f"context_{pos}_{side}", "")
                if value: out += [f"Bağlam ({side}, {pos}): {value}", ""]
        if not row["cards"]: out+=["Aday işaret bulunamadı; sorun yok anlamına gelmez.",""]
        for c in row["cards"]:
            def show(e): return "; ".join(f"{x['text']} [{x['start']}:{x['end']}]" for x in e) or "Eşleşen işaret yok"
            out += [f"### {c['kind']} · {c['topic']}",f"- Kart kimliği: {c['card_id']}",f"- Kaynak adayı: {show(c['source_evidence'])}",f"- Hedef adayı: {show(c['target_evidence'])}",
                     f"- Gözlem: {c['observation']}",f"- Soru: {c['review_question']}",""]
    return "\n".join(out)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("analyze"); p.add_argument("input"); p.add_argument("--output",required=True); p.add_argument("--report")
    r=sub.add_parser("review"); r.add_argument("cards"); r.add_argument("log"); r.add_argument("card_id")
    r.add_argument("--reviewer",required=True); r.add_argument("--decision",required=True,choices=["tercih_savunulabilir","sorun","kanıt_yetersiz","yanlış_alarm"]);r.add_argument("--note",required=True)
    args=ap.parse_args()
    try:
        if args.cmd=="analyze":
            paths=[Path(x).resolve() for x in [args.input,args.output,args.report] if x]
            if len(paths)!=len(set(paths)): raise ValueError("Girdi, çıktı ve rapor ayrı dosyalar olmalı.")
            rows=detect(read_jsonl(args.input))
            Path(args.output).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
            if args.report: Path(args.report).write_text(report(rows),encoding="utf-8")
            print(json.dumps({"pairs":len(rows),"cards":sum(len(x["cards"]) for x in rows)},ensure_ascii=False))
        else: print(json.dumps(review(args.cards,args.log,args.card_id,args.reviewer,args.decision,args.note),ensure_ascii=False))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        ap.exit(2,f"Hata: {exc}\n")
    return 0
if __name__=="__main__": sys.exit(main())

