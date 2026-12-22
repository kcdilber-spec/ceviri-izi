#!/usr/bin/env python3
"""0.1 atıf uyarılarının birleşik yolda korunup korunmadığını çift çift gösterir.

    python3 -B evaluation/atif_karsilastir.py gercek_onceki_pilot.jsonl

Yalnız davranış karşılaştırmasıdır; başarım ölçmez. Atıf dışındaki boyutlar ayrı
sütundadır ve "korunan" sayısına katılmaz. Korunmayan çift varsa çıkış kodu 1.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cevirizi.analyze import analyze, legacy_module
from cevirizi.convert import from_v01
from cevirizi.model import validate

def main(path):
    old = legacy_module("onceki-0.1/ceviri_izi.py", "_atif_old")
    raw = Path(path).read_bytes()
    had = kept = 0
    lines = [f"# girdi: {Path(path).name}  sha256={hashlib.sha256(raw).hexdigest()}",
             "id\t0.1 atıf\t0.3 atıf\t0.3 diğer boyutlar (ayrı; atıf sayılmaz)"]
    for text in raw.decode("utf-8").split("\n"):
        if not text.strip():
            continue
        row = json.loads(text)
        before = any(c["kind"] == "yargının_sahibi" for c in old.analyze(row))
        cards = analyze(validate(from_v01([row], row["id"])))["cards"]
        after = any(c["dimension"] == "yargı_sahibi" for c in cards)
        others = sorted({c["dimension"] for c in cards} - {"yargı_sahibi"})
        had += before
        kept += before and after
        lines.append(f"{row['id']}\t{'var' if before else '-'}\t{'var' if after else '-'}\t{', '.join(others) or '-'}")
    lines.append(f"# 0.1'in atıf uyarısı verdiği {had} çiftten {kept} tanesinde 0.3 atıf uyarısı var")
    print("\n".join(lines))
    return 0 if had == kept else 1

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
