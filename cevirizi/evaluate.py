"""Uzman etiketleriyle sistem adaylarını karşılaştırır. Tek toplam puan üretmez.

Biçim: cevirizi.eval/2. Her vaka iki tarafın metnini, revizyonunu ve bu ikisinin
özetini taşır; bütün kanıt aralıkları ölçümden önce metne karşı doğrulanır.
Yazılım verinin gerçekten yayımlanmış ya da etiketleyicinin uzman ve bağımsız
olduğunu doğrulayamaz; bunlar beyandır.
"""
import json
from pathlib import Path

from .model import EFFECTS, ProjectError, digest

SCHEMA = "cevirizi.eval/2"
SIDES = ("source", "target")
SYSTEM_STATES = ("çalıştı", "çalışmadı", "kapsam_dışı")
PLACEHOLDERS = {"bilinmiyor", "bilinmeyen", "belirsiz", "belirtilmemiş", "kayıtta yok", "yok", "boş",
                "unknown", "none", "null", "nil", "n/a", "na", "tbd", "tba", "todo", "xxx",
                "not available", "not specified", "unspecified"}

def filled(value):
    """Gerçek bir metin mi? null, metin olmayan, boş, yalnız imli veya yer tutucu değerler sayılmaz.

    Biçim denetimidir; lisansın, kaynağın ya da kişinin gerçekliğini doğrulamaz.
    """
    if not isinstance(value, str) or not any(ch.isalnum() for ch in value):
        return False
    text = " ".join(value.split())
    forms = {text.replace("İ", "i").casefold(), text.replace("İ", "i").replace("I", "ı").casefold()}
    return not forms & PLACEHOLDERS

def person(value):
    return " ".join(value.split()).replace("İ", "i").casefold()

def ratio(a, b):
    return {"pay": a, "payda": b, "oran": round(a / b, 4) if b else None}

def kappa(pairs):
    if not pairs:
        return None
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    labels = {x for p in pairs for x in p}
    expected = sum((sum(a == l for a, _ in pairs) / n) * (sum(b == l for _, b in pairs) / n) for l in labels)
    return None if expected == 1 else round((observed - expected) / (1 - expected), 4)

def texts_digest(texts):
    return digest(texts)

def check_split(items):
    """Eser ve çevirmen geliştirme/kör test arasında paylaşılamaz."""
    problems = []
    for field in ("work", "translator"):
        dev = {i[field] for i in items if i["split"] == "geliştirme"}
        blind = {i[field] for i in items if i["split"] == "kör_test"}
        problems += [f"{field} iki bölümde birden: {v}" for v in sorted(dev & blind)]
    return problems

def segments_of(item):
    """Değişmez metni doğrular ve {(taraf, parça): metin} döndürür."""
    texts = item.get("texts")
    if not isinstance(texts, dict):
        return {}
    if item.get("text_sha256") != texts_digest(texts):
        raise ProjectError(f"{item['id']}: metin özeti eşleşmiyor; metin veya revizyon değişmiş")
    out = {}
    for side in SIDES:
        block = texts.get(side)
        if not isinstance(block, dict) or not filled(block.get("revision")) or not block.get("segments"):
            raise ProjectError(f"{item['id']}: {side} metni, revizyonu ve parçaları gerekli")
        for seg in block["segments"]:
            key = (side, seg["id"])
            if key in out or not isinstance(seg["text"], str) or not seg["text"]:
                raise ProjectError(f"{item['id']}: yinelenen veya boş parça {seg['id']}")
            out[key] = seg["text"]
    return out

def check_entries(item, field, entries, segments):
    if not isinstance(entries, list):
        raise ProjectError(f"{item['id']}: {field} liste olmalı")
    seen = set()
    for entry in entries:
        dim = entry["dimension"]
        if dim in seen:
            raise ProjectError(f"{item['id']}: {field} içinde aynı boyut iki kez; vakayı bölün")
        seen.add(dim)
        if entry["effect"] not in EFFECTS | ({"yok"} if field != "system" else set()):
            raise ProjectError(f"{item['id']}: {field} bilinmeyen etki {entry['effect']}")
        evidence = entry.get("evidence", [])
        if entry["effect"] != "yok" and not evidence:
            raise ProjectError(f"{item['id']}: {field}/{dim} kanıtsız")
        for a in evidence:
            text = segments.get((a.get("side"), a.get("segment")))
            lo, hi = a.get("start"), a.get("end")
            if (text is None or type(lo) is not int or type(hi) is not int or not 0 <= lo < hi <= len(text)
                    or text[lo:hi] != a.get("quote")):
                raise ProjectError(f"{item['id']}: {field}/{dim} kanıt aralığı metinde yok veya alıntı uyuşmuyor "
                                   f"({a.get('side')}/{a.get('segment')} [{lo}:{hi}])")

def validate_item(item):
    if item["split"] not in ("geliştirme", "kör_test") or item["direction"] not in ("tr-en", "en-tr"):
        raise ProjectError(item["id"] + ": split/direction geçersiz")
    segments = segments_of(item)
    for field in ("gold", "gold_second"):
        if item.get(field) is not None:
            check_entries(item, field, item[field], segments)
    system = item.get("system")
    if system is not None:
        if not isinstance(system, dict) or system.get("status") not in SYSTEM_STATES:
            raise ProjectError(item["id"] + ": system.status " + "/".join(SYSTEM_STATES) + " olmalı")
        predictions = system.get("predictions", [])
        if system["status"] != "çalıştı" and predictions:
            raise ProjectError(item["id"] + ": çalışmayan sistemin tahmini olamaz")
        check_entries(item, "system", predictions, segments)

def unscorable(item):
    """Vaka neden puana giremez? None: girebilir."""
    if item.get("status", "kapsamda") != "kapsamda":
        return item["status"]
    if not item.get("texts"):
        return "metin_yok"
    if item.get("data_kind") not in ("gerçek", "sentetik"):
        return "veri_türü_belirsiz"
    if item["data_kind"] == "gerçek":
        provenance = item.get("provenance")
        if not isinstance(provenance, dict) or not all(
                filled(provenance.get(k)) for k in ("license", "source_ref", "target_ref")):
            return "köken_veya_lisans_eksik"
    if item.get("gold") is None:
        return "etiket_yok"
    if not filled(item.get("gold_by")):
        return "etiketleyici_belirsiz"
    return None

def present(entries):
    return {e["dimension"]: e for e in entries or [] if e["effect"] != "yok"}

def spans(entry, side):
    return {(a["segment"], a["start"], a["end"]) for a in entry.get("evidence", []) if a["side"] == side}

def covers(gold, system):
    return all(any(s[0] == g[0] and s[1] <= g[1] and g[2] <= s[2] for s in system) for g in gold)

def touches(gold, system):
    return any(s[0] == g[0] and g[1] < s[2] and s[1] < g[2] for g in gold for s in system)

def score(chosen):
    tp = fp = fn = fn_not_run = effect_right = effect_said = abstain = predicted = 0
    controls = control_alarm = not_run = scorable = 0
    side_counts = {s: {"n": 0, "full": 0, "overlap": 0, "sys": 0, "sys_hit": 0} for s in SIDES}
    pair_n = pair_full = pair_overlap = 0
    agreement, failures, unscored = [], [], []
    for item in chosen:
        reason = unscorable(item)
        if reason:
            unscored.append({"id": item["id"], "status": reason})
            continue
        scorable += 1
        gold = present(item["gold"])
        # Uzman uyumu sistemden bağımsızdır: iki uzmanın boyut birleşimi, eksik olan "yok".
        second_by = item.get("gold_second_by")
        if (item.get("gold_second") is not None and filled(second_by)
                and person(second_by) != person(item["gold_by"])):
            first = {e["dimension"]: e["effect"] for e in item["gold"]}
            second = {e["dimension"]: e["effect"] for e in item["gold_second"]}
            union = first.keys() | second.keys()
            agreement += [(first.get(d, "yok"), second.get(d, "yok")) for d in sorted(union)] or [("yok", "yok")]
        system = item.get("system")
        if not system or system["status"] != "çalıştı":
            not_run += 1
            fn_not_run += len(gold)
            unscored.append({"id": item["id"], "status": "sistem_" + (system["status"] if system else "çalışmadı")})
            continue
        guess = present(system.get("predictions"))
        predicted += len(guess)
        abstain += sum(g["effect"] == "belirsiz" for g in guess.values())
        if item.get("control"):
            controls += 1
            control_alarm += bool(guess)
        tp += len(gold.keys() & guess.keys())
        fp += len(guess.keys() - gold.keys())
        fn += len(gold.keys() - guess.keys())
        if gold.keys() != guess.keys():
            failures.append({"id": item["id"], "kaçan": sorted(gold.keys() - guess.keys()),
                             "fazla": sorted(guess.keys() - gold.keys())})
        for dim in gold.keys() & guess.keys():
            results = {}
            for side in SIDES:
                g, s = spans(gold[dim], side), spans(guess[dim], side)
                counts = side_counts[side]
                counts["sys"] += len(s)
                counts["sys_hit"] += sum(touches(g, {x}) for x in s)
                if g:
                    results[side] = (covers(g, s), touches(g, s))
                    counts["n"] += 1
                    counts["full"] += results[side][0]
                    counts["overlap"] += results[side][1]
            if len(results) == 2:
                pair_n += 1
                pair_full += all(r[0] for r in results.values())
                pair_overlap += all(r[1] for r in results.values())
            if guess[dim]["effect"] != "belirsiz":
                effect_said += 1
                effect_right += guess[dim]["effect"] == gold[dim]["effect"]
    evidence = {side: {"tam_kapsama": ratio(c["full"], c["n"]), "örtüşme": ratio(c["overlap"], c["n"]),
                       "sistem_aralığı_isabeti": ratio(c["sys_hit"], c["sys"])}
                for side, c in side_counts.items()}
    evidence["çift"] = {"tam_kapsama": ratio(pair_full, pair_n), "örtüşme": ratio(pair_overlap, pair_n)}
    return {"toplam_vaka": len(chosen), "puanlanan": scorable - not_run, "puanlanmayan": unscored,
            "sistem_çalışmadı": ratio(not_run, scorable),
            "kesinlik": ratio(tp, tp + fp), "duyarlılık": ratio(tp, tp + fn),
            "duyarlılık_çalışmayanlar_dahil": ratio(tp, tp + fn + fn_not_run),
            "kanıt": evidence,
            "kontrol_yanlış_alarm": ratio(control_alarm, controls), "kararsızlık": ratio(abstain, predicted),
            "karar_verilen_etki_doğruluğu": ratio(effect_right, effect_said),
            "etiketleyici_uyumu_kappa": kappa(agreement), "etiketleyici_uyumu_n": len(agreement),
            "başarısız_vakalar": failures}

def evaluate(data):
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise ProjectError("items listesi boş")
    ids = [i["id"] for i in items]
    if len(ids) != len(set(ids)):
        raise ProjectError("Yinelenen değerlendirme kimliği")
    for i in items:
        if i["split"] not in ("geliştirme", "kör_test"):
            raise ProjectError(i["id"] + ": split geçersiz")
    problems = check_split(items)
    if problems:
        raise ProjectError("Veri sızıntısı: " + "; ".join(problems))
    if data.get("schema") != SCHEMA:
        raise ProjectError(f"schema alanı {SCHEMA} olmalı; metne bağlanmamış eski biçim puanlanmaz")
    for item in items:  # hiçbir sayı üretilmeden önce tüm vakalar doğrulanır
        validate_item(item)
    groups = {}
    for kind in ("gerçek", "sentetik", None):
        for split in ("geliştirme", "kör_test"):
            for direction in ("tr-en", "en-tr"):
                chosen = [i for i in items if i["split"] == split and i["direction"] == direction
                          and (i.get("data_kind") if i.get("data_kind") in ("gerçek", "sentetik") else None) == kind]
                if chosen:
                    groups[f"{kind or 'türü_yok'}/{split}/{direction}"] = score(chosen)
    total = sum(g["puanlanan"] for g in groups.values())
    real_blind = sum(g["puanlanan"] for k, g in groups.items() if k.startswith("gerçek/kör_test/"))
    warning = ("Etiketli ve sistemin çalıştığı vaka yok; ölçüm sonucu YOKTUR." if not total else
               "Sonuç yalnız bu kümeye aittir; köken ve etiketleyici bilgisi beyandır, doğrulanmamıştır.")
    if any(k.startswith("sentetik/") for k in groups):
        warning += " SENTETİK bölümler çeviri başarımı DEĞİLDİR."
    return {"bağımsız_test": "BEYANA_DAYALI" if real_blind else "NOT_RUN",
            "uzman_doğrulaması": "NOT_VERIFIED", "uyarı": warning, "bölümler": groups}

def load_and_evaluate(path):
    try:
        return evaluate(json.loads(Path(path).read_text(encoding="utf-8")))
    except (KeyError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        raise ProjectError(f"Değerlendirme dosyası geçersiz: {exc!r}") from exc
