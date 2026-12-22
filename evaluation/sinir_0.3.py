"""SENTETİK sınır cümleleri: ilk kural seti yazıldıktan sonra üretildi (aynı yazar; bağımsız değil).

Beklenti: verilen kural öneki için kart çıkmalı (True) ya da çıkmamalı (False).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cevirizi.analyze import analyze
from cevirizi.convert import from_v01
from cevirizi.model import validate

CASES = [
 ("B01","Efendim, anlayamadım.","Pardon, I didn't catch that.","kavram:unvan_tarihî",False,"'efendim' burada unvan değil"),
 ("B02","Benim nazarımda bu yanlış.","In my view this is wrong.","kavram:nazar",False,"'nazarımda' = bence"),
 ("B03","Gümüş tepsiyi masaya koydu.","She put the silver tray on the table.","kiplik",False,"gümüş kip eki değil"),
 ("B04","Namaz vakti aşure pişti.","The pudding was ready at prayer time.","olumsuzluk",False,"namaz olumsuzluk değil"),
 ("B05","Bayram Bey erken geldi.","Mr Bayram came early.","kavram:bayram",False,"kişi adı"),
 ("B06","Aç mısın? Gel, sofraya otur.","Hungry? Come and sit at the table.","misafirperverlik",True,"örtük ikram"),
 ("B07","Bu gece bizde kalıyorsun, itiraz istemem.","You're staying with us tonight, no arguments.","misafirperverlik",True,"kalıpsız ağırlama"),
 ("B08","Anneannemin kazanda kaynattığı o buğdaylı tatlı kapı kapı dolaşırdı.","Grandma's wheat pudding went from door to door.","kavram:aşure",True,"adı anılmayan aşure"),
 ("B09","Dayı, bu otobüs nereye gider?","Mister, where does this bus go?","akrabalık:seslenme",True,"akraba olmayan hitap"),
 ("B10","Ne kadar da misafirperversiniz, kapıda bir saat beklettiniz!","How hospitable, you kept us at the door for an hour!","misafirperverlik",True,"ironi"),
 ("B11","Halanın evi uzaktaydı.","The aunt's house was far.","akrabalık",True,"ek zinciri"),
 ("B12","Kız kardeşiyle kınalar yakıldı.","Henna was applied with her sister.","kavram:kına_gecesi",True,"gece sözcüğü olmadan kına ritüeli"),
]

def run():
    ok, rows = 0, []
    for cid, s, t, rule, expected, why in CASES:
        row = {"id": cid, "source_lang": "tr", "target_lang": "en", "source": s, "target": t,
               "source_ref": "sentetik:" + cid, "target_ref": "sentetik:" + cid,
               "source_revision": "1", "target_revision": "1", "brief": "sınır"}
        cards = analyze(validate(from_v01([row], cid)))["cards"]
        if rule == "olumsuzluk":
            found = any("olumsuzluk_işareti" in c["flags"] for c in cards)
        else:
            found = any(c["rule"].startswith(rule) for c in cards)
        ok += found == expected
        rows.append(f"{cid}\t{'UYDU' if found == expected else 'UYMADI'}\tbeklenen={expected}\tçıkan={found}\t{rule}\t{why}\t{s}")
    return "\n".join(rows + [f"# {ok}/{len(CASES)} beklentiye uydu (SENTETİK; başarım ölçüsü değildir)"])

if __name__ == "__main__":
    print(run())
