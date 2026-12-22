"""0.1 motoru ile 0.3 adaylarını aynı kurmaca setlerde yan yana yazar (GELİŞTİRME verisi)."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cevirizi.analyze import analyze, legacy_module
from cevirizi.convert import from_v01
from cevirizi.model import validate

old = legacy_module("onceki-0.1/ceviri_izi.py", "_old")
print("# GELİŞTİRME VERİSİ: 0.3 kuralları bu cümleler görülerek yazıldı. Başarım ölçüsü değildir.")
print("id\tkaynak\thedef\t0.1 kartları\t0.3 kartları (kural:işlem)")
for name in ("ornekler.jsonl", "sinir_ornekleri.jsonl"):
    for line in (ROOT / "onceki-0.1" / name).read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        a = ", ".join(f"{c['kind']}:{c['topic']}" for c in old.analyze(row)) or "-"
        b = ", ".join(f"{c['rule']}:{c['operation']}" for c in analyze(validate(from_v01([row], row["id"])))["cards"]) or "-"
        print(f"{row['id']}\t{row['source']}\t{row['target']}\t{a}\t{b}")
